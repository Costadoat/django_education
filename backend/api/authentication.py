from rest_framework.authentication import SessionAuthentication


class SessionAuthentication401(SessionAuthentication):
    """Authentification par session Django (cookie + CSRF).

    Ajoute `authenticate_header` pour que DRF renvoie **401** (et non 403)
    aux requêtes non authentifiées : le front React s'en sert pour rediriger
    vers la page de connexion.
    """

    def authenticate_header(self, request):
        return 'Session'
