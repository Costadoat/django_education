"""Import des élèves ET de leurs groupes depuis le CSV de l'outil de gestion.

Colonnes (séparateur « ; », lues par leur NOM, accents et casse indifférents) :
    Id ; Nom ; Prénom ; Mail ; Groupe ; Classe ; IdGroupe

* `Id`        identifiant de l'élève dans l'outil de gestion (clé de rapprochement)
* `Mail`      identifiant de connexion ; sert aussi à retrouver un compte existant sans `Id`
* `Groupe`    lettre du groupe (peut changer en cours d'année)
* `Classe`    PTSI ou PT
* `IdGroupe`  identifiant stable d'une composition de groupe

Règles : un élève n'est jamais supprimé, son mot de passe n'est jamais modifié, ses anciens
groupes sont conservés (historique). Un nouveau groupe prend effet à `date_effet`.
"""
import csv
import io
import secrets
import unicodedata
from datetime import date

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from django_education.models import Etudiant, Groupe, Utilisateur, langue_vivante

COLONNES = ['id', 'nom', 'prenom', 'mail', 'groupe', 'classe', 'idgroupe']
CLASSES = {c for c, _ in Etudiant.ANNEE}
MAX_LIGNES = 2000


class ImportError_(ValueError):
    """Fichier inexploitable (et non simple erreur de ligne)."""


def _norm(texte):
    nfkd = unicodedata.normalize('NFKD', texte or '')
    return ''.join(c for c in nfkd if not unicodedata.combining(c)).strip().lower().replace(' ', '')


def _decoder(contenu):
    for encodage in ('utf-8-sig', 'cp1252'):
        try:
            return contenu.decode(encodage)
        except UnicodeDecodeError:
            continue
    raise ImportError_("Encodage du fichier non reconnu (UTF-8 ou Windows-1252 attendu).")


def lire_csv(contenu):
    """Retourne la liste des lignes sous forme de dicts aux clés normalisées."""
    texte = _decoder(contenu)
    lecteur = csv.reader(io.StringIO(texte), delimiter=';')
    try:
        entete = [_norm(c) for c in next(lecteur)]
    except StopIteration:
        raise ImportError_("Le fichier est vide.")
    manquantes = [c for c in COLONNES if c not in entete]
    if manquantes:
        raise ImportError_("Colonnes manquantes : %s. Attendu : Id;Nom;Prénom;Mail;Groupe;Classe;IdGroupe."
                           % ', '.join(manquantes))
    lignes = []
    for numero, cellules in enumerate(lecteur, start=2):
        if not any(c.strip() for c in cellules):
            continue
        ligne = {col: (cellules[entete.index(col)].strip() if entete.index(col) < len(cellules) else '')
                 for col in COLONNES}
        ligne['_ligne'] = numero
        lignes.append(ligne)
    if len(lignes) > MAX_LIGNES:
        raise ImportError_("Trop de lignes (%d, maximum %d)." % (len(lignes), MAX_LIGNES))
    return lignes


def _langue_par_defaut():
    return langue_vivante.objects.filter(langue='Anglais').first() or langue_vivante.objects.first() \
        or langue_vivante.objects.create(nom='Anglais', langue='Anglais')


def _traiter_ligne(row, date_effet, dry_run, stats):
    """Traite une ligne ; renvoie (action, details, mot_de_passe|None). Lève ValueError si invalide."""
    id_ext, nom, prenom = row['id'], row['nom'], row['prenom']
    email, classe, lettre, id_groupe = row['mail'].lower(), row['classe'].upper(), row['groupe'], row['idgroupe']
    if not (id_ext and nom and prenom):
        raise ValueError("Id, Nom et Prénom sont obligatoires.")
    try:
        validate_email(email)
    except ValidationError:
        raise ValueError("e-mail invalide : %r" % row['mail'])
    if classe not in CLASSES:
        raise ValueError("classe inconnue : %r (attendu %s)" % (row['classe'], ' ou '.join(sorted(CLASSES))))

    par_id = Etudiant.objects.select_related('user').filter(id_externe=id_ext).first()
    comptes = list(Utilisateur.objects.filter(email__iexact=email)[:2])
    if len(comptes) > 1:
        raise ValueError("e-mail porté par plusieurs comptes : %s" % email)
    par_mail = comptes[0] if comptes else None
    if par_id and par_mail and par_id.user_id != par_mail.pk:
        raise ValueError("conflit : l'Id %s et l'e-mail %s correspondent à deux élèves différents" % (id_ext, email))
    if par_mail and not par_id and not Etudiant.objects.filter(pk=par_mail.pk).exists():
        raise ValueError("l'e-mail %s appartient à un compte qui n'est pas un élève" % email)

    mot_de_passe, details = None, []
    etu = par_id or (Etudiant.objects.select_related('user').get(pk=par_mail.pk) if par_mail else None)
    if etu:
        user, modifie = etu.user, []
        for champ, valeur in (('first_name', prenom.title()), ('last_name', nom.upper()), ('email', email)):
            if getattr(user, champ) != valeur:
                setattr(user, champ, valeur)
                modifie.append(champ)
        if modifie:
            user.save(update_fields=modifie)
        champs_etu = []
        if etu.id_externe != id_ext:
            etu.id_externe = id_ext
            champs_etu.append('id_externe')
        if etu.annee != classe:
            etu.annee = classe
            champs_etu.append('annee')
        if champs_etu:
            etu.save(update_fields=champs_etu)
        action = 'maj' if (modifie or champs_etu) else 'inchange'
    else:
        if Utilisateur.objects.filter(username__iexact=email).exists():
            raise ValueError("l'identifiant %s est déjà pris" % email)
        user = Utilisateur(username=email, email=email, first_name=prenom.title(),
                           last_name=nom.upper(), is_student=True)
        if dry_run:  # inutile (et lent) de hacher un mot de passe qui ne sera pas conservé
            user.set_unusable_password()
        else:
            mot_de_passe = secrets.token_urlsafe(9)
            user.set_password(mot_de_passe)
        user.save()
        etu = Etudiant.objects.create(user=user, annee=classe, promotion=date.today().year,
                                      lv1=_langue_par_defaut(), id_externe=id_ext)
        action = 'cree'

    if id_groupe:
        groupe, cree = Groupe.objects.get_or_create(
            id_groupe=id_groupe, defaults={'lettre': lettre, 'annee': classe, 'date': date_effet})
        if cree:
            stats['groupes_crees'].add(id_groupe)
            details.append("groupe %s créé" % (lettre or id_groupe))
        elif lettre and groupe.lettre != lettre:
            details.append("lettre du groupe %s : %s → %s" % (id_groupe, groupe.lettre, lettre))
            groupe.lettre = lettre
            groupe.save(update_fields=['lettre'])
            stats['groupes_renommes'].add(id_groupe)
        if not groupe.etudiants.filter(pk=etu.pk).exists():
            groupe.etudiants.add(etu)
            details.append("ajouté au groupe %s" % (groupe.lettre or id_groupe))
            if action == 'inchange':
                action = 'maj'
    return action, details, mot_de_passe


def importer(contenu, date_effet=None, dry_run=False):
    """Importe le CSV. Avec `dry_run`, tout est annulé à la fin (aperçu)."""
    lignes = lire_csv(contenu)
    date_effet = date_effet or date.today()
    stats = {'groupes_crees': set(), 'groupes_renommes': set()}
    resultat, identifiants = [], []
    with transaction.atomic():
        for row in lignes:
            try:
                with transaction.atomic():  # une ligne invalide n'invalide pas les autres
                    action, details, mdp = _traiter_ligne(row, date_effet, dry_run, stats)
            except ValueError as exc:
                resultat.append({'ligne': row['_ligne'], 'email': row['mail'], 'action': 'erreur', 'details': [str(exc)]})
                continue
            resultat.append({'ligne': row['_ligne'], 'email': row['mail'], 'action': action, 'details': details})
            if mdp:
                identifiants.append({'email': row['mail'].lower(), 'mot_de_passe': mdp,
                                     'nom': row['nom'].upper(), 'prenom': row['prenom'].title()})
        if dry_run:
            transaction.set_rollback(True)
    compte = lambda a: sum(1 for r in resultat if r['action'] == a)  # noqa: E731
    return {
        'apercu': dry_run,
        'resume': {'crees': compte('cree'), 'mis_a_jour': compte('maj'), 'inchanges': compte('inchange'),
                   'erreurs': compte('erreur'), 'groupes_crees': len(stats['groupes_crees']),
                   'groupes_renommes': len(stats['groupes_renommes'])},
        'lignes': resultat,
        'identifiants': identifiants,
    }
