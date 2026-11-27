from django import forms
from django.conf import settings
from django.core.mail import EmailMessage
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from api.permissions import IsTeacher
from datetime import date

from api.services.import_groupes import ImportError_, importer


class ConfigView(APIView):
    """GET /config/ — réglages publics nécessaires au front."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'recaptcha_site_key': settings.RECAPTCHA_PUBLIC_KEY if settings.CONTACT_USE_RECAPTCHA else None})


class ContactForm(forms.Form):
    sender = forms.EmailField()
    subject = forms.CharField(max_length=100)
    message = forms.CharField(max_length=5000)
    cc_myself = forms.BooleanField(required=False)
    website = forms.CharField(required=False)  # pot de miel : doit rester vide

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if settings.CONTACT_USE_RECAPTCHA:
            from django_recaptcha.fields import ReCaptchaField
            from django_recaptcha.widgets import ReCaptchaV3
            self.fields['captcha'] = ReCaptchaField(widget=ReCaptchaV3)


class ContactView(APIView):
    """POST /contact/"""
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'contact'

    def post(self, request):
        data = request.data.copy() if hasattr(request.data, 'copy') else dict(request.data)
        if 'captcha' in data:  # le front envoie le jeton sous la clé attendue par django-recaptcha
            data['g-recaptcha-response'] = data['captcha']
        form = ContactForm(data)
        if not form.is_valid():
            return Response({'error': {'code': 'validation_error', 'message': 'Formulaire invalide.',
                                       'details': form.errors.get_json_data()}}, status=status.HTTP_400_BAD_REQUEST)
        cd = form.cleaned_data
        if cd['website']:  # robot : on fait semblant que tout va bien
            return Response(status=status.HTTP_204_NO_CONTENT)
        # L'expéditeur n'est jamais utilisé comme « From » (SPF/DKIM) : on le met en Reply-To.
        corps = 'De : %s\n\n%s' % (cd['sender'], cd['message'])
        EmailMessage(cd['subject'], corps, settings.DEFAULT_FROM_EMAIL, [settings.CONTACT_RECIPIENT],
                     reply_to=[cd['sender']],
                     cc=[cd['sender']] if cd['cc_myself'] else None).send()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ImportElevesView(APIView):
    """POST /admin-tools/import-eleves/ (multipart) — enseignants uniquement.

    Champs : `file` (CSV Id;Nom;Prénom;Mail;Groupe;Classe;IdGroupe), `date_effet` (AAAA-MM-JJ,
    défaut aujourd'hui, appliquée aux NOUVEAUX groupes), `apercu` (« 1 » : simule sans rien enregistrer)."""
    permission_classes = [IsTeacher]

    def post(self, request):
        def erreur(message):
            return Response({'error': {'code': 'validation_error', 'message': message, 'details': None}},
                            status=status.HTTP_400_BAD_REQUEST)
        fichier = request.FILES.get('file')
        if not fichier:
            return erreur('Aucun fichier envoyé.')
        try:
            effet = date.fromisoformat(request.data.get('date_effet') or date.today().isoformat())
        except ValueError:
            return erreur("Date d'effet invalide (format AAAA-MM-JJ).")
        apercu = str(request.data.get('apercu', '')).lower() in ('1', 'true', 'on')
        try:
            rapport = importer(fichier.read(), date_effet=effet, dry_run=apercu)
        except ImportError_ as exc:
            return erreur(str(exc))
        return Response(rapport, status=status.HTTP_200_OK if apercu else status.HTTP_201_CREATED)
