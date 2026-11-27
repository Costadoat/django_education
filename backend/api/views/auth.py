from django.contrib.auth import authenticate, login, logout, password_validation, update_session_auth_hash
from django.core.exceptions import ValidationError as DjangoValidationError
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from api.serializers.auth import (
    LoginSerializer, PasswordChangeSerializer, PasswordResetConfirmSerializer, PasswordResetRequestSerializer, UserSerializer,
)
from api.services import mot_de_passe


@method_decorator(ensure_csrf_cookie, name='dispatch')
class CsrfView(APIView):
    """GET /auth/csrf/ — dépose le cookie CSRF et renvoie le jeton."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'csrf_token': get_token(request)})


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = authenticate(request, **data.validated_data)
        if user is None or not user.is_active:
            return Response(
                {'error': {'code': 'invalid_credentials',
                           'message': "Identifiant ou mot de passe incorrect.",
                           'details': None}},
                status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        return Response({'user': UserSerializer(user).data, 'csrf_token': get_token(request)})


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """GET /auth/me/ — l'utilisateur connecté, ou `null` s'il est anonyme."""
    permission_classes = [AllowAny]

    def get(self, request):
        if not request.user.is_authenticated:
            return Response({'user': None})
        return Response({'user': UserSerializer(request.user).data})


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = PasswordChangeSerializer(data=request.data, context={'request': request})
        data.is_valid(raise_exception=True)
        request.user.set_password(data.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        update_session_auth_hash(request, request.user)  # reste connecté
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetView(APIView):
    """POST /auth/password-reset/ {email} — envoie un lien par e-mail.

    Répond TOUJOURS 204 pour une adresse bien formée, qu'un compte existe ou non (pas de fuite)."""
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'password_reset'

    def post(self, request):
        data = PasswordResetRequestSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        mot_de_passe.envoyer_liens(data.validated_data['email'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetConfirmView(APIView):
    """POST /auth/password-reset/confirm/ {uid, token, new_password}"""
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'password_reset_confirm'

    def post(self, request):
        data = PasswordResetConfirmSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = mot_de_passe.utilisateur_depuis_lien(data.validated_data['uid'], data.validated_data['token'])
        if user is None:
            return Response({'error': {'code': 'invalid_token', 'message': 'Ce lien est invalide ou a expiré.',
                                       'details': None}}, status=status.HTTP_400_BAD_REQUEST)
        try:
            password_validation.validate_password(data.validated_data['new_password'], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'new_password': list(exc.messages)})
        user.set_password(data.validated_data['new_password'])
        user.save(update_fields=['password'])  # invalide aussi le lien (le jeton dépend du hash du mot de passe)
        return Response(status=status.HTTP_204_NO_CONTENT)
