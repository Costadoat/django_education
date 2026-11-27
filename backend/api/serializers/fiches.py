from rest_framework import serializers

from api.serializers.catalogue import media_url
from django_education.models import fiche_synthese


class FicheSyntheseSerializer(serializers.ModelSerializer):
    reference = serializers.CharField(read_only=True)
    nom_court = serializers.CharField(read_only=True)
    sequence_id = serializers.IntegerField(source='ressource.sequence_id', read_only=True)
    sequence_numero = serializers.IntegerField(source='ressource.sequence.numero', read_only=True)
    ressource_id = serializers.IntegerField(read_only=True)
    ressource_nom = serializers.CharField(source='ressource.nom', read_only=True)

    class Meta:
        model = fiche_synthese
        fields = ('id', 'reference', 'nom_court', 'sequence_id', 'sequence_numero',
                  'ressource_id', 'ressource_nom')


def serialiser_item(item, reponse_eleve=None, inclure_modele=False):
    data = {
        'id': item.id,
        'numero': item.numero,
        'question': item.question,
        'couleur': item.couleur,
        'image': media_url(item.image),
        'reponse': reponse_eleve or '',
    }
    if inclure_modele:  # corrigé : jamais envoyé aux élèves
        data['reponse_modele'] = item.reponse
    return data


class ReponsesSerializer(serializers.Serializer):
    """Corps de PUT /fiches/{id}/reponses/ : {"reponses": {"<id_item>": "texte", ...}}"""
    reponses = serializers.DictField(child=serializers.CharField(max_length=1000, allow_blank=True))
