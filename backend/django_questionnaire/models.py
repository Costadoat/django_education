# Application retirée : les questionnaires de TP sont remplacés par le dépôt de comptes rendus
# (django_education.CompteRendu). Ce paquet ne subsiste que pour sa migration 0002, qui supprime
# les anciennes tables. Il pourra être supprimé du dépôt une fois cette migration appliquée partout.


def work_picture_url(instance, filename):
    """Conservée uniquement parce que la migration 0001 y fait référence."""
    raise NotImplementedError("Les questionnaires de TP ont été retirés.")
