"""Fabriques minimales pour les tests de l'API."""
from datetime import date

from django_education.models import (
    DS, Etudiant, Note, Professeur, Utilisateur, competence, cours, famille_competence, langue_vivante,
    matiere, sequence,
)

PWD = 'motdepasse-solide-42'


def creer_eleve(username='eleve1', nom='Dupont', prenom='Léa', annee='PTSI'):
    lv, _ = langue_vivante.objects.get_or_create(nom='Anglais', langue='Anglais')
    user = Utilisateur.objects.create_user(username=username, password=PWD, last_name=nom,
                                           first_name=prenom, is_student=True)
    Etudiant.objects.create(user=user, annee=annee, promotion=2025, lv1=lv)
    return user


def creer_prof(username='prof'):
    mat, _ = matiere.objects.get_or_create(nom='SI')
    user = Utilisateur.objects.create_user(username=username, password=PWD, is_teacher=True)
    Professeur.objects.create(user=user, matiere=mat)
    return user


def creer_catalogue():
    seq = sequence.objects.create(numero=1, nom='Analyse', description='desc')
    c = cours.objects.create(sequence=seq, numero=1, nom='Cours un', description='d')
    fam = famille_competence.objects.create(reference='A', nom='Analyser', description='d')
    comp = competence.objects.create(famille=fam, reference='A1', nom='Analyser un système',
                                     description='d', semestre=1, active=True)
    c.competence.add(comp) if hasattr(c, 'competence') else None
    return seq, c, fam, comp


def creer_notes(eleve, comp, valeurs):
    ds = DS.objects.create(numero=1, date=date(2025, 1, 10))
    for i, v in enumerate(valeurs, start=1):
        Note.objects.create(etudiant=eleve.etudiant, numero=i, competence=comp, ds=ds, value=v)
    return ds


def creer_ilot(numero=1):
    from django_education.models import ilot, sequence, systeme, tp
    seq, _ = sequence.objects.get_or_create(numero=1, defaults={'nom': 'Analyse', 'description': 'd'})
    t, _ = tp.objects.get_or_create(sequence=seq, numero=1, defaults={'nom': 'Asservissement', 'description': 'd'})
    sys_, _ = systeme.objects.get_or_create(nom='Drone', defaults={'description': 'd', 'image': 'systemes/drone.png'})
    return ilot.objects.create(tp=t, numero=numero, systeme=sys_)


def creer_groupe(id_groupe, lettre, membres, jour=None, annee='PTSI'):
    from datetime import date
    from django_education.models import Groupe
    g = Groupe.objects.create(id_groupe=id_groupe, lettre=lettre, annee=annee, date=jour or date(2025, 9, 1))
    g.etudiants.add(*[m.etudiant for m in membres])
    return g


PDF = b'%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n'
