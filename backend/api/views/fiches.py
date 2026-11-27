"""Fiches de synthèse : consultation, saisie des réponses, export PDF."""
from types import SimpleNamespace

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsTeacher, is_student, is_teacher
from api.serializers.fiches import FicheSyntheseSerializer, ReponsesSerializer, serialiser_item
from api.serializers.suivi import EtudiantResumeSerializer
from django_education.models import Etudiant, fiche_synthese, item_synthese, reponse_item_synthese

try:
    from django_tex.exceptions import TexError
    from django_tex.shortcuts import render_to_pdf
except Exception:  # pragma: no cover
    TexError, render_to_pdf = Exception, None


def _fiches():
    return fiche_synthese.objects.select_related('ressource__sequence').order_by(
        'ressource__sequence__numero', 'ressource__numero', 'id')


def _cible(request):
    """Élève dont on consulte/édite la fiche.

    - élève : lui-même (jamais un autre) ;
    - enseignant : l'élève passé en `?etudiant=`, ou None (= corrigé).
    """
    param = request.query_params.get('etudiant')
    user = request.user
    if is_student(user):
        if param and int(param) != user.pk:
            raise PermissionDenied("Vous ne pouvez consulter que vos propres fiches.")
        return get_object_or_404(Etudiant.objects.select_related('user'), pk=user.pk)
    if is_teacher(user):
        if param and param.isdigit():
            return get_object_or_404(Etudiant.objects.select_related('user'), pk=int(param))
        return None
    raise PermissionDenied()


def _reponses(items, etudiant):
    if etudiant is None:
        return {}
    return {r.item_synthese_id: r.reponse for r in
            reponse_item_synthese.objects.filter(item_synthese__in=items, etudiant=etudiant)}


class FicheListView(APIView):
    """GET /fiches/ — fiches existantes (+ `rempli` pour un élève)."""

    def get(self, request):
        fiches = list(_fiches())
        data = FicheSyntheseSerializer(fiches, many=True).data
        if is_student(request.user):
            remplies = set(reponse_item_synthese.objects
                           .filter(etudiant_id=request.user.pk).exclude(reponse__isnull=True).exclude(reponse='')
                           .values_list('item_synthese__fiche_synthese_id', flat=True))
            for row in data:
                row['rempli'] = row['id'] in remplies
        return Response(data)


class FicheSuiviView(APIView):
    """GET /fiches/suivi/ — tableau élèves × fiches (enseignants)."""
    permission_classes = [IsTeacher]

    def get(self, request):
        eleves = Etudiant.objects.filter(annee='PTSI').select_related('user') \
            .order_by('user__last_name', 'user__first_name')
        remplies = {}
        for etu_id, fiche_id in reponse_item_synthese.objects \
                .exclude(reponse__isnull=True).exclude(reponse='') \
                .values_list('etudiant_id', 'item_synthese__fiche_synthese_id').distinct():
            remplies.setdefault(etu_id, []).append(fiche_id)
        return Response({
            'fiches': FicheSyntheseSerializer(_fiches(), many=True).data,
            'eleves': [{**EtudiantResumeSerializer(e).data, 'fiches_remplies': remplies.get(e.pk, [])}
                       for e in eleves],
        })


class FicheDetailView(APIView):
    """GET /fiches/{id}/?etudiant=<id>"""

    def get(self, request, pk):
        fiche = get_object_or_404(_fiches(), pk=pk)
        etu = _cible(request)
        items = list(item_synthese.objects.filter(fiche_synthese=fiche).order_by('numero'))
        reponses = _reponses(items, etu)
        corrige = etu is None  # enseignant sans élève : affiche le corrigé
        return Response({
            'fiche': FicheSyntheseSerializer(fiche).data,
            'etudiant': EtudiantResumeSerializer(etu).data if etu else None,
            'modifiable': bool(etu),
            'items': [serialiser_item(i, reponses.get(i.id), inclure_modele=corrige) for i in items],
        })


class FicheReponsesView(APIView):
    """PUT /fiches/{id}/reponses/?etudiant=<id> — enregistre les réponses."""

    def put(self, request, pk):
        fiche = get_object_or_404(_fiches(), pk=pk)
        etu = _cible(request)
        if etu is None:
            raise PermissionDenied("Aucun élève sélectionné.")
        data = ReponsesSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        items = {str(i.id): i for i in item_synthese.objects.filter(fiche_synthese=fiche)}
        inconnus = [k for k in data.validated_data['reponses'] if k not in items]
        if inconnus:
            return Response({'error': {'code': 'invalid_items', 'message': 'Questions inconnues pour cette fiche.',
                                       'details': inconnus}}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            for item_id, texte in data.validated_data['reponses'].items():
                reponse_item_synthese.objects.update_or_create(
                    item_synthese=items[item_id], etudiant=etu, defaults={'reponse': texte})
        return Response(status=status.HTTP_204_NO_CONTENT)


class FichePdfView(APIView):
    """GET /fiches/{id}/pdf/?etudiant=<id> — nécessite une installation LaTeX sur le serveur."""

    def get(self, request, pk):
        fiche = get_object_or_404(_fiches(), pk=pk)
        etu = _cible(request)
        items = list(item_synthese.objects.filter(fiche_synthese=fiche).order_by('numero'))
        reponses = {r.item_synthese_id: r for r in
                    reponse_item_synthese.objects.filter(item_synthese__in=items, etudiant=etu)} if etu else {}
        contexte = {
            'Fiche': fiche,
            'Items': [[i, reponses.get(i.id)] for i in items],
            'edit': False,
            'Utilisateur': etu if etu else SimpleNamespace(user=request.user),
            'prof_etudiant': bool(etu and is_teacher(request.user)),
        }
        try:
            return render_to_pdf(request, 'fiche_pdf_template.tex', contexte,
                                 filename='%s_Fiche.pdf' % fiche.reference())
        except (TexError, OSError) as exc:
            return Response({'error': {'code': 'pdf_unavailable',
                                       'message': "La génération du PDF a échoué (LaTeX indisponible ou erreur de compilation).",
                                       'details': str(exc)[:500]}},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
