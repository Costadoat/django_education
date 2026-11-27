"""Format d'erreur unique pour toute l'API.

    {"error": {"code": "not_found", "message": "...", "details": {...}|null}}
"""
from rest_framework import exceptions
from rest_framework.views import exception_handler


def handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:  # erreur 500 : laissée à Django (logs, e-mails admins)
        return None

    details = None
    code = getattr(exc, 'default_code', 'error')
    if isinstance(exc, exceptions.ValidationError):
        message = 'Les données envoyées sont invalides.'
        details = response.data
    elif isinstance(exc, exceptions.APIException):
        message = str(exc.detail)
        code = exc.get_codes() if isinstance(exc.get_codes(), str) else code
    else:  # Http404, PermissionDenied de Django convertis par DRF
        message = str(response.data.get('detail', ''))

    response.data = {'error': {'code': code, 'message': message, 'details': details}}
    return response
