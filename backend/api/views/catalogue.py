"""Endpoints publics : séquences, ressources, compétences, systèmes, DS, vidéos, progression."""
from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import is_student
from api.serializers.catalogue import (
    ApplicationSerializer, CompetenceSerializer, DSSerializer, FamilleCompetenceSerializer,
    QuizResumeSerializer, RessourceInfoSerializer, RessourceSerializer,
    SequenceSerializer, SystemeSerializer, TpSerializer, TypeFichierSerializer, VideoSerializer,
    VideoYoutubeSerializer,
)
from api.services.progression import construire_progression
from api.services.resultats import NON_TRAITE
from django_education.models import (
    DS, Etudiant, Note, application, competence, cours, cours_info, famille_competence,
    fichier_systeme, fiche_synthese, ilot, image_systeme, khole, parametre, ressource, sequence,
    systeme, td, td_info, tp, tp_info, type_de_fichier, video, videoyoutube,
)
from django_quiz.quiz.models import Quiz


class PublicReadOnly:
    permission_classes = [AllowAny]


def _contexte_ressources(ressource_ids):
    """Index partagés par les sérialiseurs de ressources (évite les N+1)."""
    video_ids = set(video.objects.filter(ressource_id__in=ressource_ids)
                    .values_list('ressource_id', flat=True))
    fiche_ids = {}
    for fid, rid in fiche_synthese.objects.filter(ressource_id__in=ressource_ids) \
            .order_by('id').values_list('id', 'ressource_id'):
        fiche_ids.setdefault(rid, fid)
    return {'video_ressource_ids': video_ids, 'fiche_ids': fiche_ids}


# ── Séquences ──────────────────────────────────────────────────────────────
class SequenceViewSet(PublicReadOnly, viewsets.ReadOnlyModelViewSet):
    """GET /sequences/ et GET /sequences/{id}/"""
    queryset = sequence.objects.all()
    serializer_class = SequenceSerializer

    def retrieve(self, request, *args, **kwargs):
        seq = self.get_object()
        ressource_ids = list(ressource.objects.filter(sequence=seq).values_list('id', flat=True))
        ctx = {'request': request, **_contexte_ressources(ressource_ids)}

        tps = list(tp.objects.filter(sequence=seq).select_related('sequence'))
        ilots_by_tp = {}
        for il in ilot.objects.filter(tp__in=tps).select_related('tp__sequence', 'systeme'):
            ilots_by_tp.setdefault(il.tp_id, []).append(il)
        ctx['ilots_by_tp'] = ilots_by_tp

        def ressources(model):
            return RessourceSerializer(model.objects.filter(sequence=seq).select_related('sequence'),
                                       many=True, context=ctx).data

        quizzes = Quiz.objects.filter(category__category__startswith='SI-S%02d' % seq.numero, draft=False)
        data = SequenceSerializer(seq).data
        data.update({
            'cours': ressources(cours),
            'tds': ressources(td),
            'tps': TpSerializer(tps, many=True, context=ctx).data,
            'kholes': ressources(khole),
            'videos_count': video.objects.filter(ressource__sequence=seq).count(),
            'videos_youtube': VideoYoutubeSerializer(videoyoutube.objects.filter(sequence=seq), many=True).data,
            'applications': ApplicationSerializer(application.objects.filter(sequence=seq), many=True).data,
            'quizzes': QuizResumeSerializer(quizzes, many=True).data,
        })
        return Response(data)

    @action(detail=True, methods=['get'])
    def videos(self, request, pk=None):
        """GET /sequences/{id}/videos/"""
        seq = self.get_object()
        videos = video.objects.filter(ressource__sequence=seq).select_related('ressource__sequence')
        return Response({
            'titre': 'la séquence %s : %s' % (seq.str_numero(), seq.nom),
            'sequence': SequenceSerializer(seq).data,
            'ressource_id': None,
            'videos': VideoSerializer(videos, many=True).data,
        })


class RessourceVideosView(PublicReadOnly, APIView):
    """GET /ressources/{id}/videos/"""

    def get(self, request, pk):
        res = get_object_or_404(ressource.objects.select_related('sequence'), pk=pk)
        videos = video.objects.filter(ressource=res).select_related('ressource__sequence')
        nom_type = res.type_de_ressource()[0]
        return Response({
            'titre': 'le %s %s : %s' % (nom_type, res.str_numero(), res.nom),
            'sequence': SequenceSerializer(res.sequence).data,
            'ressource_id': res.id,
            'videos': VideoSerializer(videos, many=True).data,
        })


class InformatiqueView(PublicReadOnly, APIView):
    """GET /informatique/ — cours, TD, TP et quiz d'informatique."""

    def get(self, request):
        quizzes = Quiz.objects.filter(category__category__iexact='info', draft=False)
        return Response({
            'cours': RessourceInfoSerializer(cours_info.objects.select_related('sequence'), many=True).data,
            'tds': RessourceInfoSerializer(td_info.objects.select_related('sequence'), many=True).data,
            'tps': RessourceInfoSerializer(tp_info.objects.select_related('sequence'), many=True).data,
            'quizzes': QuizResumeSerializer(quizzes, many=True).data,
        })


# ── Compétences ────────────────────────────────────────────────────────────
class FamilleCompetenceViewSet(PublicReadOnly, viewsets.ReadOnlyModelViewSet):
    """GET /familles-competences/ et GET /familles-competences/{id}/"""
    queryset = famille_competence.objects.all().order_by('id')
    serializer_class = FamilleCompetenceSerializer

    def retrieve(self, request, *args, **kwargs):
        famille = self.get_object()
        data = FamilleCompetenceSerializer(famille).data
        data['competences'] = CompetenceSerializer(
            competence.objects.filter(famille=famille), many=True).data
        return Response(data)


class CompetenceViewSet(PublicReadOnly, viewsets.ReadOnlyModelViewSet):
    """GET /competences/{id}/ — ressources, DS liés et (élève) évolution des notes."""
    queryset = competence.objects.select_related('famille')
    serializer_class = CompetenceSerializer

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        famille = request.query_params.get('famille')
        if famille:
            qs = qs.filter(famille_id=famille)
        return Response(CompetenceSerializer(qs, many=True).data)

    def retrieve(self, request, *args, **kwargs):
        comp = self.get_object()
        ids = list(ressource.objects.filter(competence=comp).values_list('id', flat=True))
        ctx = {'request': request, **_contexte_ressources(ids)}

        def ressources(model):
            return RessourceSerializer(model.objects.filter(competence=comp).select_related('sequence'),
                                       many=True, context=ctx).data

        tps = list(tp.objects.filter(competence=comp).select_related('sequence'))
        ilots_by_tp = {}
        for il in ilot.objects.filter(tp__in=tps).select_related('tp__sequence', 'systeme'):
            ilots_by_tp.setdefault(il.tp_id, []).append(il)

        # DS dans lesquels la compétence est évaluée, avec les numéros de questions
        questions = {}
        for ds_id, numero in Note.objects.filter(competence=comp) \
                .values_list('ds_id', 'numero').distinct().order_by('numero'):
            questions.setdefault(ds_id, []).append(numero)
        dss = DS.objects.filter(id__in=questions).prefetch_related(
            'sujet_support__systeme', 'sujet_support__concours__filiere')
        ds_data = [{'ds': DSSerializer(ds).data, 'questions': questions[ds.id]} for ds in dss]

        mes_notes = None
        user = request.user
        if is_student(user) and Etudiant.objects.filter(pk=user.pk).exists():
            mes_notes = [
                {'label': '%s (%s)' % (n['ds__date'], n['numero']), 'value': float(n['value'])}
                for n in Note.objects.filter(competence=comp, etudiant_id=user.pk)
                .exclude(value__isnull=True).exclude(value=NON_TRAITE)
                .order_by('ds__date', 'numero').values('ds__date', 'numero', 'value')
            ]

        data = CompetenceSerializer(comp).data
        data.update({
            'famille': FamilleCompetenceSerializer(comp.famille).data,
            'cours': ressources(cours), 'tds': ressources(td),
            'tps': TpSerializer(tps, many=True, context={**ctx, 'ilots_by_tp': ilots_by_tp}).data,
            'kholes': ressources(khole),
            'ds': ds_data,
            'mes_notes': mes_notes,
        })
        return Response(data)


# ── Systèmes ───────────────────────────────────────────────────────────────
def _ligne_usage(type_, label, obj, sequence_numero=None):
    return {'type': type_, 'label': label, 'sequence_numero': sequence_numero,
            'url_pdf': obj.url_pdf() if hasattr(obj, 'url_pdf') else obj.url_ds_pdf(),
            'url_prive': obj.url_prive() if hasattr(obj, 'url_prive') else obj.url_ds_prive(),
            'url_git': obj.url_git() if hasattr(obj, 'url_git') else obj.url_ds_git()}


class SystemeViewSet(PublicReadOnly, viewsets.ReadOnlyModelViewSet):
    """GET /systemes/?nom=&type_fichier= et GET /systemes/{id}/"""
    serializer_class = SystemeSerializer

    def get_queryset(self):
        qs = systeme.objects.annotate(uses_count=Count('ressource', distinct=True)).order_by('nom')
        nom = self.request.query_params.get('nom')
        if nom:
            qs = qs.filter(nom__icontains=nom)
        type_fichier = self.request.query_params.get('type_fichier')
        if type_fichier and type_fichier.isdigit():
            qs = qs.filter(fichier_systeme__type_de_fichier__id=int(type_fichier)).distinct()
        return qs

    def retrieve(self, request, *args, **kwargs):
        sys_ = self.get_object()
        usage = []
        for model, nom in ((cours, 'cours'), (td, 'td'), (khole, 'khole')):
            for r in model.objects.filter(systeme=sys_).select_related('sequence'):
                usage.append(_ligne_usage(nom, str(r), r, r.sequence.numero))
        for il in ilot.objects.filter(systeme=sys_).select_related('tp__sequence', 'systeme'):
            usage.append(_ligne_usage('tp', il.nom_tp(), il, il.tp.sequence.numero))
        dss = DS.objects.filter(sujet_support__systeme=sys_).prefetch_related(
            'sujet_support__systeme', 'sujet_support__concours__filiere').distinct()
        for ds in dss:
            usage.append(_ligne_usage('ds', str(ds), ds))

        data = SystemeSerializer(sys_).data
        data.update({
            'github_url': sys_.url(),
            'usage': usage,
            'parametres': [
                {'grandeur': p.grandeur.nom, 'valeur': p.valeur, 'unite': p.grandeur.unite}
                for p in parametre.objects.filter(systeme=sys_).select_related('grandeur')],
            'fichiers': [
                {'id': f.id, 'nom': f.nom, 'url': f.url_fichier(),
                 'type': TypeFichierSerializer(f.type_de_fichier).data}
                for f in fichier_systeme.objects.filter(systeme=sys_).select_related('type_de_fichier')],
            'images': [
                {'id': i.id, 'nom': i.nom, 'url': i.url_image(),
                 'type': i.type_image_systeme.nom, 'extension': i.type_image_systeme.extension,
                 'is_video': i.type_image_systeme.extension.lower() in ('mp4', 'webm')}
                for i in image_systeme.objects.filter(systeme=sys_).select_related('type_image_systeme')],
        })
        return Response(data)


class TypeFichierView(PublicReadOnly, APIView):
    """GET /types-fichiers/ — pour le filtre de la liste des systèmes."""

    def get(self, request):
        return Response(TypeFichierSerializer(type_de_fichier.objects.order_by('nom'), many=True).data)


# ── DS ─────────────────────────────────────────────────────────────────────
class DSViewSet(PublicReadOnly, viewsets.ReadOnlyModelViewSet):
    """GET /ds/ — annales (du plus récent au plus ancien)."""
    serializer_class = DSSerializer
    queryset = DS.objects.prefetch_related('sujet_support__systeme', 'sujet_support__concours__filiere')


# ── Progression ────────────────────────────────────────────────────────────
class ProgressionView(PublicReadOnly, APIView):
    """GET /progression/ — planning de l'année."""

    def get(self, request):
        return Response(construire_progression())
