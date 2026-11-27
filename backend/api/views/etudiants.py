"""Données propres à un élève : résultats, auto-évaluation, fiche de suivi."""
import logging

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsTeacher, get_accessible_etudiant, is_student
from api.serializers.suivi import AutoEvaluationSerializer, EtudiantResumeSerializer, NoteSuiviSerializer
from api.services import mot_de_passe, resultats
from django_education.models import AutoEvaluation, Etudiant, competence, note_suivi


class EtudiantListView(APIView):
    """GET /etudiants/?annee=PTSI — liste des élèves (enseignants)."""
    permission_classes = [IsTeacher]

    def get(self, request):
        qs = Etudiant.objects.filter(annee=request.query_params.get('annee', resultats.ANNEE_COURANTE)) \
            .select_related('user').order_by('user__last_name', 'user__first_name')
        return Response(EtudiantResumeSerializer(qs, many=True).data)


class _EtudiantView(APIView):
    """Base : charge l'élève et vérifie les droits d'accès."""

    def get_etudiant(self, request, etudiant_id):
        return get_accessible_etudiant(request, etudiant_id)


class ResultatsGeneralView(_EtudiantView):
    """GET /etudiants/{id}/resultats/general/ — radar par famille de compétences."""

    def get(self, request, etudiant_id):
        etu = self.get_etudiant(request, etudiant_id)
        return Response({'etudiant': EtudiantResumeSerializer(etu).data, **resultats.radar_general(etu)})


class ResultatsCompetencesView(_EtudiantView):
    """GET /etudiants/{id}/resultats/competences/ — détail par compétence."""

    def get(self, request, etudiant_id):
        etu = self.get_etudiant(request, etudiant_id)
        return Response({'etudiant': EtudiantResumeSerializer(etu).data, **resultats.detail_competences(etu)})


class ResultatsDSView(_EtudiantView):
    """GET /etudiants/{id}/resultats/ds/ — notes détaillées par DS."""

    def get(self, request, etudiant_id):
        etu = self.get_etudiant(request, etudiant_id)
        # Le classement est visible par l'élève lui-même et par les enseignants.
        autorise_classement = (
            is_student(request.user) and request.user.pk == etu.pk
        ) or request.user.is_teacher or request.user.is_superuser

        return Response({
            'etudiant': EtudiantResumeSerializer(etu).data,
            'ds': resultats.resultats_ds(
                etu,
                avec_classement=autorise_classement
            )
        })

class AutoevaluationView(_EtudiantView):
    """GET /etudiants/{id}/autoevaluation/?sequence=<id>"""

    def get(self, request, etudiant_id):
        etu = self.get_etudiant(request, etudiant_id)
        seq = request.query_params.get('sequence')
        data = resultats.autoevaluation(etu, int(seq) if seq and seq.isdigit() else None)
        return Response({'etudiant': EtudiantResumeSerializer(etu).data, **data})


class AutoevaluationCompetenceView(_EtudiantView):
    """PUT /etudiants/{id}/autoevaluation/{competence_id}/ — réservé à l'élève lui-même."""

    def put(self, request, etudiant_id, competence_id):
        if not (is_student(request.user) and request.user.pk == int(etudiant_id)):
            raise PermissionDenied("Seul l'élève peut modifier son auto-évaluation.")
        etu = self.get_etudiant(request, etudiant_id)
        comp = get_object_or_404(competence, pk=competence_id)
        data = AutoEvaluationSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        note = data.validated_data['note']
        if note is None:
            AutoEvaluation.objects.filter(etudiant=etu, competence=comp).delete()
        else:
            AutoEvaluation.objects.update_or_create(etudiant=etu, competence=comp, defaults={'note': note})
        return Response({'competence_id': comp.id, 'note': note})


class SuiviView(APIView):
    """Fiche de suivi d'un élève — strictement réservée aux enseignants.

    GET  /etudiants/{id}/suivi/  -> notes de suivi
    POST /etudiants/{id}/suivi/  -> ajoute une note {date, note}
    """
    permission_classes = [IsTeacher]

    def get(self, request, etudiant_id):
        etu = get_object_or_404(Etudiant.objects.select_related('user'), pk=etudiant_id)
        notes = note_suivi.objects.filter(etudiant=etu).order_by('-date', '-id')
        return Response({'etudiant': EtudiantResumeSerializer(etu).data,
                         'notes': NoteSuiviSerializer(notes, many=True).data})

    def post(self, request, etudiant_id):
        etu = get_object_or_404(Etudiant, pk=etudiant_id)
        data = NoteSuiviSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        data.save(etudiant=etu)
        return Response(data.data, status=status.HTTP_201_CREATED)


logger = logging.getLogger(__name__)


class ReinitialiserMotDePasseView(APIView):
    """POST /etudiants/{id}/reinitialiser-mot-de-passe/ — l'enseignant génère un nouveau mot de passe.

    Le mot de passe n'est renvoyé qu'ici, une seule fois (jamais stocké en clair, ni journalisé)."""
    permission_classes = [IsTeacher]

    def post(self, request, etudiant_id):
        etu = get_object_or_404(Etudiant.objects.select_related('user'), pk=etudiant_id)
        nouveau = mot_de_passe.generer_mot_de_passe()
        etu.user.set_password(nouveau)
        etu.user.save(update_fields=['password'])
        logger.info("Mot de passe de l'élève %s réinitialisé par l'enseignant %s", etu.pk, request.user.pk)
        reponse = Response({'etudiant': EtudiantResumeSerializer(etu).data, 'identifiant': etu.user.username,
                            'email': etu.user.email, 'mot_de_passe': nouveau})
        reponse['Cache-Control'] = 'no-store'
        return reponse
