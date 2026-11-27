"""E-mails : correction d'un CR (aux élèves du groupe) et récapitulatif hebdomadaire (aux enseignants)."""
import logging
from datetime import timedelta

from django.conf import settings
from django.core import mail
from django.db.models import Q
from django.utils import timezone

from django_education.models import CompteRendu, Professeur, RecapCR

logger = logging.getLogger(__name__)


def notifier_correction(cr):
    """Prévient chaque membre du groupe par un message individuel. Ne lève jamais : un SMTP en
    panne ne doit pas empêcher d'enregistrer une note. Retourne le nombre de mails envoyés."""
    destinataires = [e.user.email for e in cr.groupe.etudiants.select_related('user') if e.user.email]
    if not destinataires:
        return 0
    corps = (
        "Bonjour,\n\n"
        "Votre compte rendu « %s » vient d'être corrigé ou commenté.\n"
        "Connectez-vous pour consulter la note et les commentaires :\n%s/comptes-rendus\n\n"
        "Ce message est automatique." % (cr.ilot.nom_tp(), settings.SITE_URL))
    try:
        messages = [mail.EmailMessage("Compte rendu corrigé – %s" % cr.ilot.nom_tp(), corps,
                                      settings.DEFAULT_FROM_EMAIL, [d], reply_to=['admin@costadoat.fr']) for d in destinataires]
        return mail.get_connection().send_messages(messages) or 0
    except Exception:  # noqa: BLE001 — SMTP, réseau, DNS… tout doit rester sans effet sur la correction
        logger.exception("Échec de l'envoi de la notification de correction (CR %s)", cr.pk)
        return 0


def periode_recap(since=None):
    """Début de la période couverte : date du dernier récapitulatif envoyé, sinon 7 jours."""
    if since:
        return since
    dernier = RecapCR.objects.first()
    return dernier.envoye_le if dernier else timezone.now() - timedelta(days=7)


def comptes_rendus_a_signaler(since):
    return list(CompteRendu.objects.filter(Q(cree_le__gt=since) | Q(modifie_le__gt=since))
                .select_related('groupe', 'ilot__tp__sequence', 'ilot__systeme').order_by('cree_le'))


def corps_recap(crs, since):
    lignes = []
    for cr in crs:
        etat = 'Nouveau' if cr.cree_le > since else 'Modifié'
        quand = timezone.localtime(cr.modifie_le if etat == 'Modifié' else cr.cree_le).strftime('%a %d/%m %H:%M')
        lignes.append("• [%s] Groupe %s (%s) – %s – %s\n  %s/corrections/%d"
                      % (etat, cr.groupe.lettre, cr.groupe.annee, cr.ilot.nom_tp(), quand, settings.SITE_URL, cr.pk))
    return ("Bonjour,\n\n%d compte(s) rendu(s) de TP déposé(s) ou modifié(s) depuis le %s :\n\n%s\n\n"
            "Ce message est automatique." % (len(crs), timezone.localtime(since).strftime('%d/%m à %H:%M'),
                                              '\n'.join(lignes)))


def recap_hebdomadaire(since=None, dry_run=False, maintenant=None):
    """Envoie le récapitulatif aux enseignants. Retourne (nb_cr, nb_mails, corps).

    Rien n'est envoyé (ni enregistré) s'il n'y a aucun dépôt. L'envoi n'est enregistré qu'après
    succès : un vendredi manqué est donc rattrapé à la prochaine exécution. Lève en cas d'échec SMTP."""
    maintenant = maintenant or timezone.now()
    since = periode_recap(since)
    crs = comptes_rendus_a_signaler(since)
    if not crs:
        return 0, 0, ''
    corps = corps_recap(crs, since)
    if dry_run:
        return len(crs), 0, corps
    destinataires = [p.user.email for p in Professeur.objects.select_related('user')
                     if p.user.email and p.user.is_active]
    if not destinataires:
        return len(crs), 0, corps
    sujet = "Comptes rendus de TP de la semaine (%d)" % len(crs)
    messages = [mail.EmailMessage(sujet, corps, settings.DEFAULT_FROM_EMAIL, [d], reply_to=['admin@costadoat.fr']) for d in destinataires]
    envoyes = mail.get_connection().send_messages(messages) or 0
    if envoyes:
        RecapCR.objects.create(envoye_le=maintenant, nb_comptes_rendus=len(crs))
    return len(crs), envoyes, corps
