"""Réinitialisation des mots de passe : par e-mail (élève) ou par un enseignant."""
import logging
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

logger = logging.getLogger(__name__)
MAX_DEMANDES_PAR_HEURE = 3  # par adresse e-mail, quel que soit le nombre de visiteurs


def generer_mot_de_passe():
    return secrets.token_urlsafe(9)


def lien_reinitialisation(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    return '%s/mot-de-passe/reinitialiser/%s/%s' % (settings.SITE_URL, uid, default_token_generator.make_token(user))


def envoyer_liens(email):
    """Envoie un lien à chaque compte actif portant cette adresse. Ne lève jamais et ne dit rien de
    l'existence du compte (la vue répond toujours pareil). Retourne le nombre de mails envoyés."""
    cle = 'pwreset:' + email.strip().lower()
    cache.add(cle, 0, timeout=3600)
    try:
        if cache.incr(cle) > MAX_DEMANDES_PAR_HEURE:
            logger.warning("Réinitialisation de mot de passe : quota atteint pour une adresse")
            return 0
    except ValueError:  # clé expirée entre-temps
        pass
    User = get_user_model()
    try:
        messages = []
        for user in User.objects.filter(email__iexact=email.strip(), is_active=True):
            corps = (
                "Bonjour,\n\n"
                "Une réinitialisation du mot de passe a été demandée pour votre compte (identifiant : %s).\n"
                "Pour choisir un nouveau mot de passe, ouvrez ce lien (valable une heure, utilisable une seule fois) :\n\n%s\n\n"
                "Si vous n'êtes pas à l'origine de cette demande, ignorez simplement ce message : votre mot de passe reste inchangé.\n"
                % (user.username, lien_reinitialisation(user)))
            messages.append(mail.EmailMessage('Réinitialisation de votre mot de passe', corps,
                                              settings.DEFAULT_FROM_EMAIL, [user.email], reply_to=['admin@costadoat.fr']))
        return (mail.get_connection().send_messages(messages) or 0) if messages else 0
    except Exception:  # noqa: BLE001 — SMTP en panne : la réponse à l'utilisateur ne doit pas changer
        logger.exception("Échec de l'envoi du lien de réinitialisation")
        return 0


def utilisateur_depuis_lien(uid, token):
    """Retourne l'utilisateur si (uid, token) est valide et non expiré, sinon None."""
    User = get_user_model()
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None
    return user if default_token_generator.check_token(user, token) else None
