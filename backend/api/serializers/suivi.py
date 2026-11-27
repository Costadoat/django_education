from rest_framework import serializers

from django_education.models import Etudiant, note_suivi


class EtudiantResumeSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='pk', read_only=True)
    nom = serializers.CharField(source='user.last_name', read_only=True)
    prenom = serializers.CharField(source='user.first_name', read_only=True)

    class Meta:
        model = Etudiant
        fields = ('id', 'nom', 'prenom', 'annee')


class AutoEvaluationSerializer(serializers.Serializer):
    note = serializers.FloatField(min_value=0, max_value=5, allow_null=True)


class NoteSuiviSerializer(serializers.ModelSerializer):
    class Meta:
        model = note_suivi
        fields = ('id', 'date', 'note')
