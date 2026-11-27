"""Règles métier des comptes rendus (CR) de TP.

* Un CR est déposé par le GROUPE ACTUEL d'un élève, pour un ilot ; un seul CR par (groupe, ilot).
* Les CR des autres groupes ne sont visibles qu'à partir du lundi suivant leur dépôt
  (la semaine calendaire courante est masquée) ; seule la date de CRÉATION compte.
* Les membres du groupe voient toujours leur CR ; les enseignants voient tout.
* Une note ou un commentaire verrouille le CR ; seul un enseignant peut le déverrouiller.
"""
from datetime import timedelta

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from api.permissions import is_student, is_teacher
from django_education.models import CompteRendu

ENTETE_PDF = b'%PDF-'


class CRError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def lundi_courant(maintenant=None):
    """Début (00h00, heure de Paris) de la semaine calendaire en cours."""
    maintenant = timezone.localtime(maintenant or timezone.now())
    debut_jour = maintenant.replace(hour=0, minute=0, second=0, microsecond=0)
    return debut_jour - timedelta(days=debut_jour.weekday())


def est_membre(user, cr):
    return is_student(user) and cr.groupe.etudiants.filter(pk=user.pk).exists()


def peut_voir(user, cr):
    """Fichier (et existence) du CR : prof, membre du groupe, ou CR antérieur à la semaine courante."""
    if is_teacher(user):
        return True
    if not is_student(user):
        return False
    return est_membre(user, cr) or cr.cree_le < lundi_courant()


def visibles_par(user, queryset):
    """Restreint un queryset de CR à ceux que `user` a le droit de voir."""
    if is_teacher(user):
        return queryset
    if not is_student(user):
        return queryset.none()
    return queryset.filter(Q(groupe__etudiants=user.pk) | Q(cree_le__lt=lundi_courant())).distinct()


def max_bytes_annote():
    """Taille maximale d'un PDF annoté par un enseignant (les annotations alourdissent le fichier)."""
    return getattr(settings, 'CR_MAX_ANNOTE_BYTES', 2 * settings.CR_MAX_BYTES)


def valider_pdf(fichier, max_bytes=None):
    """Vérifie taille, extension et signature (« %PDF- ») du fichier téléversé."""
    max_bytes = max_bytes or settings.CR_MAX_BYTES
    if fichier is None:
        raise CRError('validation_error', "Aucun fichier envoyé.")
    if fichier.size > max_bytes:
        raise CRError('file_too_large', "Fichier trop volumineux (maximum %d Mo)." % (max_bytes // 1048576))
    if fichier.size == 0:
        raise CRError('validation_error', "Le fichier est vide.")
    if not (fichier.name or '').lower().endswith('.pdf'):
        raise CRError('invalid_file', "Seuls les fichiers PDF sont acceptés.")
    debut = fichier.read(len(ENTETE_PDF))
    fichier.seek(0)
    if debut != ENTETE_PDF:
        raise CRError('invalid_file', "Ce fichier n'est pas un PDF valide.")


def libelle_tp(tp):
    """Ex. : « S03-TP02 Asservissement » (sans l'ilot)."""
    return 'S%02d-TP%02d %s' % (tp.sequence.numero, tp.numero, tp.nom)


def ilot_en_dict(i):
    """Ilot avec son TP : sert au regroupement par TP (correction) et aux menus TP → ilot (dépôt)."""
    return {'id': i.id, 'numero': i.numero, 'nom_tp': i.nom_tp(),
            'systeme_id': i.systeme_id, 'systeme_nom': i.systeme.nom,
            'sequence_numero': i.tp.sequence.numero,
            'tp_id': i.tp_id, 'tp_numero': i.tp.numero, 'tp_nom': libelle_tp(i.tp)}


def nom_complet(user):
    return ('%s %s' % (user.first_name, user.last_name)).strip() or user.username if user else None


def en_dict(cr, user):
    """Représentation JSON d'un CR, adaptée à ce que `user` a le droit de voir."""
    membre, prof = est_membre(user, cr), is_teacher(user)
    d = {
        'id': cr.id,
        'ilot': ilot_en_dict(cr.ilot),
        'groupe': {'id': cr.groupe_id, 'lettre': cr.groupe.lettre, 'annee': cr.groupe.annee},
        'cree_le': cr.cree_le, 'modifie_le': cr.modifie_le,
        'nom_original': cr.nom_original, 'taille': cr.taille,
        'verrouille': cr.verrouille,
        'mine': membre,
        'peut_modifier': membre and not cr.verrouille,
        'peut_supprimer': prof or (membre and not cr.verrouille),
    }
    if membre or prof:  # note et commentaires : uniquement le groupe concerné et les enseignants
        d.update({
            'note': float(cr.note) if cr.note is not None else None,
            'commentaire': cr.commentaire,
            'corrige_par': nom_complet(cr.corrige_par),
            'corrige_le': cr.corrige_le,
            'annote_par': nom_complet(cr.annote_par),
            'annote_le': cr.annote_le,
        })
    if prof:
        d['groupe']['membres'] = [str(e) for e in cr.groupe.etudiants.all()]
        d['depose_par'] = nom_complet(cr.depose_par)
    return d


def requete_base():
    return CompteRendu.objects.select_related(
        'groupe', 'ilot__tp__sequence', 'ilot__systeme', 'corrige_par', 'depose_par', 'annote_par'
    ).prefetch_related('groupe__etudiants__user')
