from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailOrUsernameBackend(ModelBackend):
    """Connexion par e-mail (identifiant principal) ou par l'ancien identifiant."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        if username is None or password is None:
            return None
        username = username.strip()
        user = User.objects.filter(username__iexact=username).first()
        if user is None:  # e-mail : accepté seulement s'il désigne un compte sans ambiguïté
            candidats = list(User.objects.filter(email__iexact=username)[:2])
            user = candidats[0] if len(candidats) == 1 else None
        if user is None:
            User().set_password(password)  # temps de réponse constant
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
