import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class CompteRenduStorage(FileSystemStorage):
    """Stockage hors de MEDIA_ROOT : un PDF n'est jamais servi sans passer par l'API (contrôle d'accès).

    Le dossier est lu dans `settings.CR_ROOT` à chaque appel (utile pour les tests)."""

    @property
    def base_location(self):
        return str(settings.CR_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    @property
    def base_url(self):
        return None
