"""Récapitulatif hebdomadaire des comptes rendus de TP, à lancer par cron le vendredi à 14h.

    CRON_TZ=Europe/Paris
    0 14 * * 5  cd /srv/costadoat/backend && .venv/bin/python manage.py envoyer_recap_cr

Couvre tout ce qui a été créé ou modifié depuis le dernier envoi réussi (rattrapage automatique si
la machine était éteinte). N'envoie rien s'il n'y a aucun dépôt.
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils.dateparse import parse_datetime

from api.services.notifications import recap_hebdomadaire


class Command(BaseCommand):
    help = "Envoie aux enseignants le récapitulatif des comptes rendus déposés ou modifiés."

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help="Affiche le message sans l'envoyer.")
        parser.add_argument('--since', help="Date ISO (2025-01-31T14:00:00+01:00) remplaçant le dernier envoi.")

    def handle(self, *args, **options):
        since = None
        if options['since']:
            since = parse_datetime(options['since'])
            if since is None or since.tzinfo is None:
                raise CommandError("--since doit être une date ISO avec fuseau horaire.")
        try:
            nb_cr, nb_mails, corps = recap_hebdomadaire(since=since, dry_run=options['dry_run'])
        except Exception as exc:  # noqa: BLE001 — code de sortie non nul : cron prévient l'administrateur
            raise CommandError("Échec de l'envoi : %s" % exc)
        if nb_cr == 0:
            self.stdout.write("Aucun compte rendu à signaler : rien envoyé.")
        elif options['dry_run']:
            self.stdout.write(corps)
        else:
            self.stdout.write("%d compte(s) rendu(s) signalé(s), %d mail(s) envoyé(s)." % (nb_cr, nb_mails))
