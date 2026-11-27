"""Sérialiseurs du catalogue pédagogique (lecture seule, publics)."""
import unicodedata

from rest_framework import serializers

from django_education.models import (
    DS, application, famille_competence, competence, ilot, ressource, ressource_info,
    sequence, systeme, type_de_fichier, video, videoyoutube,
)


def media_url(field_file):
    return field_file.url if field_file else None


def slugify_nom(nom):
    """« Expérimenter » -> « experimenter » (nom du fichier d'illustration)."""
    nfkd = unicodedata.normalize('NFKD', nom)
    return ''.join(c for c in nfkd if not unicodedata.combining(c)).lower().replace(' ', '-')


# ── Séquences et ressources ────────────────────────────────────────────────
class SequenceSerializer(serializers.ModelSerializer):
    str_numero = serializers.CharField(read_only=True)

    class Meta:
        model = sequence
        fields = ('id', 'numero', 'str_numero', 'nom', 'description')


class RessourceSerializer(serializers.ModelSerializer):
    """Cours, TD, TP ou khôlle (instances des sous-classes de `ressource`)."""
    type = serializers.SerializerMethodField()
    code = serializers.SerializerMethodField()
    str_numero = serializers.CharField(read_only=True)
    sequence_numero = serializers.IntegerField(source='sequence.numero', read_only=True)
    url_pdf = serializers.CharField(read_only=True)
    url_prive = serializers.CharField(read_only=True)
    url_git = serializers.CharField(read_only=True)
    has_videos = serializers.SerializerMethodField()
    fiche_id = serializers.SerializerMethodField()

    class Meta:
        model = ressource
        fields = ('id', 'numero', 'str_numero', 'nom', 'description', 'type', 'code',
                  'sequence', 'sequence_numero', 'url_pdf', 'url_prive', 'url_git',
                  'has_videos', 'fiche_id')

    def get_type(self, obj):
        return obj.type_de_ressource()[0]

    def get_code(self, obj):
        return obj.type_de_ressource()[1]

    def get_has_videos(self, obj):
        return obj.pk in self.context.get('video_ressource_ids', ())

    def get_fiche_id(self, obj):
        return self.context.get('fiche_ids', {}).get(obj.pk)


class IlotSerializer(serializers.ModelSerializer):
    nom = serializers.CharField(read_only=True)
    nom_tp = serializers.CharField(read_only=True)
    systeme_nom = serializers.CharField(source='systeme.nom', read_only=True)
    url_pdf = serializers.CharField(read_only=True)
    url_prive = serializers.CharField(read_only=True)
    url_git = serializers.CharField(read_only=True)

    class Meta:
        model = ilot
        fields = ('id', 'numero', 'nom', 'nom_tp', 'systeme', 'systeme_nom',
                  'url_pdf', 'url_prive', 'url_git')


class TpSerializer(RessourceSerializer):
    ilots = serializers.SerializerMethodField()

    class Meta(RessourceSerializer.Meta):
        fields = RessourceSerializer.Meta.fields + ('ilots',)

    def get_ilots(self, obj):
        # `ilots_by_tp` est fourni par la vue (une seule requête pour tous les TP)
        return IlotSerializer(self.context.get('ilots_by_tp', {}).get(obj.pk, []), many=True).data


class RessourceInfoSerializer(serializers.ModelSerializer):
    """Ressources d'informatique (cours_info, td_info, tp_info)."""
    type = serializers.SerializerMethodField()
    str_numero = serializers.CharField(read_only=True)
    url_pdf = serializers.CharField(read_only=True)
    url_prive = serializers.CharField(read_only=True)
    url_git = serializers.CharField(read_only=True)
    url_python = serializers.CharField(read_only=True)

    class Meta:
        model = ressource_info
        fields = ('id', 'numero', 'str_numero', 'nom', 'description', 'basthon', 'type',
                  'url_pdf', 'url_prive', 'url_git', 'url_python')

    def get_type(self, obj):
        return {'cours_info': 'cours', 'td_info': 'td', 'tp_info': 'tp'}.get(type(obj).__name__.lower())


class VideoSerializer(serializers.ModelSerializer):
    url = serializers.CharField(read_only=True)
    label = serializers.CharField(source='__str__', read_only=True)

    class Meta:
        model = video
        fields = ('id', 'numero', 'nom', 'description', 'url', 'label')


class VideoYoutubeSerializer(serializers.ModelSerializer):
    class Meta:
        model = videoyoutube
        fields = ('id', 'numero', 'nom', 'description', 'url')


class ApplicationSerializer(serializers.ModelSerializer):
    str_numero = serializers.CharField(read_only=True)

    class Meta:
        model = application
        fields = ('id', 'numero', 'str_numero', 'nom')


class QuizResumeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()
    url = serializers.CharField()
    description = serializers.CharField()


# ── Compétences ────────────────────────────────────────────────────────────
class FamilleCompetenceSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = famille_competence
        fields = ('id', 'reference', 'nom', 'description', 'image')

    def get_image(self, obj):
        return slugify_nom(obj.nom)


class CompetenceSerializer(serializers.ModelSerializer):
    famille_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = competence
        fields = ('id', 'famille_id', 'reference', 'nom', 'description', 'semestre', 'active')


# ── Systèmes ───────────────────────────────────────────────────────────────
class TypeFichierSerializer(serializers.ModelSerializer):
    class Meta:
        model = type_de_fichier
        fields = ('id', 'nom', 'icone', 'extension')


class SystemeSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    uses = serializers.SerializerMethodField()

    class Meta:
        model = systeme
        fields = ('id', 'nom', 'description', 'image', 'sysml', 'uses')

    def get_image(self, obj):
        return media_url(obj.image)

    def get_uses(self, obj):
        # annotée par la vue (évite une requête par système)
        return getattr(obj, 'uses_count', None)


# ── DS ─────────────────────────────────────────────────────────────────────
class DSSerializer(serializers.ModelSerializer):
    annee = serializers.CharField(read_only=True)
    label = serializers.CharField(source='__str__', read_only=True)
    support = serializers.SerializerMethodField()
    url_pdf = serializers.CharField(source='url_ds_pdf', read_only=True)
    url_prive = serializers.CharField(source='url_ds_prive', read_only=True)
    url_git = serializers.CharField(source='url_ds_git', read_only=True)

    class Meta:
        model = DS
        fields = ('id', 'type_de_ds', 'numero', 'date', 'annee', 'label', 'support',
                  'url_pdf', 'url_prive', 'url_git')

    def get_support(self, obj):
        return str(obj.support()) if obj.support() else ''
