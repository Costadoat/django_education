"""Comptes rendus de TP : dépôt par groupe, consultation, correction (voir services/comptes_rendus.py)."""
from collections import defaultdict
from datetime import timedelta

from django.http import FileResponse, Http404, HttpResponse
from django.conf import settings
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.negotiation import BaseContentNegotiation
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsStudent, IsTeacher, is_teacher
from api.services import comptes_rendus as svc
from api.services.notifications import notifier_correction
from django_education.models import CompteRendu, Etudiant, groupe_actuel, ilot


def _erreur(exc):
    return Response({'error': {'code': exc.code, 'message': exc.message, 'details': None}}, status=exc.status)


def _charger(request, pk):
    """CR demandé ; 404 (et non 403) s'il est masqué, pour ne pas révéler son existence."""
    cr = get_object_or_404(svc.requete_base(), pk=pk)
    if not svc.peut_voir(request.user, cr):
        raise NotFound()
    return cr


def debut_semaine(d):
    """Lundi de la semaine de d."""
    return d - timedelta(days=d.weekday())  # lundi=0


class MesComptesRendusView(APIView):
    """GET /comptes-rendus/mes/ — groupe actuel, ilots disponibles et CR de mes groupes (élèves)."""
    permission_classes = [IsStudent]

    def get(self, request):
        etu = get_object_or_404(Etudiant, pk=request.user.pk)
        groupe = groupe_actuel(etu)
        deposes = set(CompteRendu.objects.filter(groupe=groupe).values_list('ilot_id', flat=True)) if groupe else set()
        ilots = ilot.objects.select_related('tp__sequence', 'systeme') \
            .order_by('tp__sequence__numero', 'tp__numero', 'numero')
        crs = svc.requete_base().filter(groupe__in=etu.groupes.all())
        return Response({
            'groupe': None if not groupe else {
                'id': groupe.id, 'lettre': groupe.lettre, 'annee': groupe.annee, 'date': groupe.date,
                'membres': [str(e) for e in groupe.etudiants.select_related('user')]},
            'ilots': [{**svc.ilot_en_dict(i), 'deja_depose': i.id in deposes} for i in ilots],
            'comptes_rendus': [svc.en_dict(cr, request.user) for cr in crs],
        })


class ListeEtDepotView(APIView):
    """GET /comptes-rendus/ (enseignants : file de correction) ; POST (élèves : dépôt)."""

    def get_permissions(self):
        return [IsTeacher()] if self.request.method == 'GET' else [IsStudent()]

    def get(self, request):
        qs = svc.requete_base()
        p = request.query_params
        if p.get('corrige') in ('0', '1'):
            qs = qs.filter(note__isnull=True, commentaire='') if p['corrige'] == '0' else \
                qs.exclude(note__isnull=True, commentaire='')
        for cle, champ in (('systeme', 'ilot__systeme_id'), ('ilot', 'ilot_id'), ('groupe', 'groupe_id')):
            if p.get(cle, '').isdigit():
                qs = qs.filter(**{champ: int(p[cle])})
        return Response([svc.en_dict(cr, request.user) for cr in qs[:500]])


    def post(self, request):
        etu = get_object_or_404(Etudiant, pk=request.user.pk)
        groupe = groupe_actuel(etu)
        if groupe is None:
            return _erreur(svc.CRError('no_group', "Vous n'appartenez à aucun groupe : contactez votre enseignant.", 409))
        ident = str(request.data.get('ilot', ''))
        if not ident.isdigit():
            return _erreur(svc.CRError('validation_error', "Choisissez un ilot."))
        cible = get_object_or_404(ilot.objects.select_related('tp__sequence', 'systeme'), pk=int(ident))
        try:
            fichier = request.FILES.get('fichier')
            svc.valider_pdf(fichier)
        except svc.CRError as exc:
            return _erreur(exc)
        if CompteRendu.objects.filter(groupe=groupe, ilot=cible).exists():
            return _erreur(svc.CRError('already_exists',
                                       "Votre groupe a déjà déposé un compte rendu pour cet ilot : remplacez-le.", 409))
        cr = CompteRendu(groupe=groupe, ilot=cible, depose_par=request.user,
                         nom_original=(fichier.name or '')[:255], taille=fichier.size)
        try:
            with transaction.atomic():
                cr.fichier.save(fichier.name, fichier, save=False)
                cr.save()
        except IntegrityError:  # deux dépôts simultanés
            cr.fichier.delete(save=False)
            return _erreur(svc.CRError('already_exists', "Un compte rendu existe déjà pour cet ilot.", 409))
        return Response(svc.en_dict(_charger(request, cr.pk), request.user), status=status.HTTP_201_CREATED)


class DetailView(APIView):
    """GET /comptes-rendus/{id}/ ; PUT (remplacer le PDF) ; DELETE."""

    def get(self, request, pk):
        return Response(svc.en_dict(_charger(request, pk), request.user))

    def put(self, request, pk):
        cr = _charger(request, pk)
        if not svc.est_membre(request.user, cr):
            raise PermissionDenied("Seul le groupe peut remplacer son compte rendu.")
        if cr.verrouille:
            return _erreur(svc.CRError('locked', "Ce compte rendu est verrouillé (corrigé) : il n'est plus modifiable.", 403))
        fichier = request.FILES.get('fichier')
        try:
            svc.valider_pdf(fichier)
        except svc.CRError as exc:
            return _erreur(exc)
        ancien = cr.fichier.name
        cr.fichier.save(fichier.name, fichier, save=False)
        cr.nom_original, cr.taille = (fichier.name or '')[:255], fichier.size
        cr.modifie_le, cr.depose_par = timezone.now(), request.user
        cr.annote_par, cr.annote_le = None, None  # le nouveau fichier est celui du groupe
        cr.save()
        cr.fichier.storage.delete(ancien)
        return Response(svc.en_dict(_charger(request, pk), request.user))

    def delete(self, request, pk):
        cr = _charger(request, pk)
        membre = svc.est_membre(request.user, cr)
        if not (is_teacher(request.user) or membre):
            raise PermissionDenied("Seul le groupe peut supprimer son compte rendu.")
        if membre and not is_teacher(request.user) and cr.verrouille:
            return _erreur(svc.CRError('locked', "Ce compte rendu est verrouillé (corrigé) : il ne peut plus être supprimé.", 403))
        cr.fichier.delete(save=False)
        cr.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class _AucuneNegociation(BaseContentNegotiation):
    """Un navigateur qui ouvre un PDF n'envoie pas toujours un `Accept` compatible avec le JSON."""

    def select_parser(self, request, parsers):
        return parsers[0]

    def select_renderer(self, request, renderers, format_suffix=None):
        return renderers[0], renderers[0].media_type


class FichierView(APIView):
    """GET /comptes-rendus/{id}/fichier/ — le PDF, après contrôle d'accès.

    Avec CR_XACCEL=1, Django ne fait que valider l'accès et nginx envoie le fichier (X-Accel-Redirect)."""
    content_negotiation_class = _AucuneNegociation

    def get(self, request, pk):
        cr = _charger(request, pk)
        nom = 'CR_%s_%s.pdf' % (cr.groupe.lettre, cr.ilot.nom_tp().split(' ')[0])
        if settings.CR_XACCEL:
            reponse = HttpResponse(content_type='application/pdf')
            reponse['X-Accel-Redirect'] = settings.CR_XACCEL_PREFIX + cr.fichier.name
        else:
            try:
                reponse = FileResponse(cr.fichier.open('rb'), content_type='application/pdf')
            except FileNotFoundError:
                raise Http404()
        reponse['Content-Disposition'] = 'inline; filename="%s"' % nom
        reponse['X-Frame-Options'] = 'SAMEORIGIN'  # affichage dans la page de correction
        reponse['Cache-Control'] = 'private, no-store'
        return reponse


class CorrectionSerializer(serializers.Serializer):
    note = serializers.DecimalField(max_digits=4, decimal_places=2, min_value=0, max_value=20,
                                    allow_null=True, required=False, coerce_to_string=False)
    commentaire = serializers.CharField(max_length=5000, allow_blank=True, required=False)
    notifier = serializers.BooleanField(default=True)


class CorrectionView(APIView):
    """PATCH /comptes-rendus/{id}/correction/ — note /20 par groupe + commentaire global."""
    permission_classes = [IsTeacher]

    def patch(self, request, pk):
        cr = _charger(request, pk)
        data = CorrectionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data
        nouvelle_note = v.get('note', cr.note)
        nouveau_commentaire = v.get('commentaire', cr.commentaire)
        change = nouvelle_note != cr.note or nouveau_commentaire != cr.commentaire
        mails = 0
        if change:
            cr.note, cr.commentaire = nouvelle_note, nouveau_commentaire
            cr.corrige_par, cr.corrige_le = request.user, timezone.now()
#            if cr.note is not None or cr.commentaire:
#                cr.verrouille = True  # verrouillage automatique ; seul un enseignant peut le lever
            cr.save()
            if v['notifier'] and (cr.note is not None or cr.commentaire):
                mails = notifier_correction(cr)
        return Response({**svc.en_dict(_charger(request, pk), request.user), 'mails_envoyes': mails})


class AnnotationsView(APIView):
    """PUT /comptes-rendus/{id}/annotations/ — remplace le PDF par la version annotée par l'enseignant.

    Un seul fichier : la version annotée remplace l'original. Ne touche ni à `modifie_le`
    (récapitulatif hebdomadaire), ni à `cree_le` (visibilité), ni à `depose_par` / `nom_original`.
    Possible même si le CR est verrouillé."""
    permission_classes = [IsTeacher]

    def put(self, request, pk):
        cr = _charger(request, pk)
        fichier = request.FILES.get('fichier')
        try:
            svc.valider_pdf(fichier, max_bytes=svc.max_bytes_annote())
        except svc.CRError as exc:
            return _erreur(exc)
        ancien = cr.fichier.name
        cr.fichier.save(fichier.name, fichier, save=False)  # nouveau nom unique (cr_upload_path)
        cr.taille = fichier.size
        cr.annote_par, cr.annote_le = request.user, timezone.now()
        cr.save(update_fields=['fichier', 'taille', 'annote_par', 'annote_le'])
        cr.fichier.storage.delete(ancien)
        return Response(svc.en_dict(_charger(request, pk), request.user))


class VerrouView(APIView):
    """POST /comptes-rendus/{id}/verrou/ {verrouille: bool} — verrouiller / déverrouiller."""
    permission_classes = [IsTeacher]

    def post(self, request, pk):
        cr = _charger(request, pk)
        if not isinstance(request.data.get('verrouille'), bool):
            return _erreur(svc.CRError('validation_error', "`verrouille` doit être true ou false."))
        cr.verrouille = request.data['verrouille']
        cr.save(update_fields=['verrouille'])
        return Response(svc.en_dict(_charger(request, pk), request.user))


class SystemeComptesRendusView(APIView):
    """GET /systemes/{id}/comptes-rendus/ — CR des ilots de ce système (connectés uniquement).

    Les CR des autres groupes déposés cette semaine n'apparaissent pas."""

    def get(self, request, pk):
        qs = svc.visibles_par(request.user, svc.requete_base().filter(ilot__systeme_id=pk)).order_by('-cree_le')
        return Response([svc.en_dict(cr, request.user) for cr in qs])


class ManquantsView(APIView):
    """GET /comptes-rendus/manquants/ — par semaine (lundi → vendredi, date limite le vendredi) :
    les groupes de l'année qui n'ont déposé aucun compte rendu cette semaine-là.

    Les groupes sont comparés par LETTRE (et non par identifiant) : si un groupe a été recomposé
    en cours d'année, l'ancien et le nouveau « B » comptent comme un seul groupe B.
    Sont listées la semaine en cours (toujours) et les semaines passées où au moins un groupe
    a déposé (les vacances disparaissent d'elles-mêmes). `groupes` est vide si tout le monde a déposé."""
    permission_classes = [IsTeacher]

    def get(self, request):
        Groupe = CompteRendu._meta.get_field('groupe').related_model

        deposes = defaultdict(set)  # (annee, lundi) -> lettres des groupes ayant déposé
        for lettre, annee, cree_le in CompteRendu.objects.values_list('groupe__lettre', 'groupe__annee', 'cree_le'):
            deposes[(annee, debut_semaine(timezone.localdate(cree_le)))].add(lettre)

        # Semaine en cours toujours présente, pour l'année du dernier CR déposé (à défaut, du dernier groupe créé)
        aujourd_hui = timezone.localdate()
        annee_courante = (CompteRendu.objects.order_by('-cree_le').values_list('groupe__annee', flat=True).first()
                          or Groupe.objects.order_by('-id').values_list('annee', flat=True).first())
        if annee_courante is not None:
            deposes[(annee_courante, debut_semaine(aujourd_hui))]  # crée l'entrée vide si besoin

        # Une entrée par lettre et par année : la composition la plus récente du groupe
        par_lettre = {}  # (annee, lettre) -> groupe
        for g in (Groupe.objects.filter(annee__in={a for a, _ in deposes})
                  .prefetch_related('etudiants__user').order_by('id')):
            par_lettre[(g.annee, g.lettre)] = g  # le dernier créé l'emporte

        resultat = []
        for (annee, lundi), lettres in deposes.items():
            manquants = sorted((g for (a, l), g in par_lettre.items() if a == annee and l not in lettres),
                               key=lambda g: g.lettre)
            vendredi = lundi + timedelta(days=4)
            resultat.append({
                'annee': annee,
                'debut': lundi.isoformat(),
                'fin': vendredi.isoformat(),
                'en_cours': lundi <= aujourd_hui <= vendredi,
                'groupes': [{'id': g.id, 'lettre': g.lettre, 'membres': [str(e) for e in g.etudiants.all()]}
                            for g in manquants],
            })
        resultat.sort(key=lambda r: r['debut'], reverse=True)  # plus récente en premier
        return Response(resultat)
