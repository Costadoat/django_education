"""
Réglages Django du site costadoat.fr (API REST + SPA React).

Toute la configuration sensible vient de variables d'environnement
(voir `.env.example`). Aucun secret ne doit être écrit dans ce fichier.
"""
import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent


# --------------------------------------------------------------------------
# Helpers de lecture d'environnement
# --------------------------------------------------------------------------
def env(name, default=None):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


def env_list(name, default=''):
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]


# --------------------------------------------------------------------------
# Sécurité
# --------------------------------------------------------------------------
DEBUG = env_bool('DJANGO_DEBUG', False)

SECRET_KEY = env('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'dev-only-insecure-key-do-not-use-in-production'
    else:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY doit être défini (voir backend/.env.example).")

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS')

SESSION_COOKIE_SECURE = env_bool('DJANGO_SECURE_COOKIES', not DEBUG)
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'

if env_bool('DJANGO_BEHIND_PROXY', False):
    # Nginx/Apache doit envoyer « X-Forwarded-Proto: https »
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'same-origin'


# --------------------------------------------------------------------------
# Applications
# --------------------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'rest_framework',
    'django_tex',
    'django_recaptcha',
    # Applications métier
    'django_questionnaire',  # retirée : ne garde que la migration qui supprime ses tables
    'django_quiz.multichoice',
    'django_quiz.true_false',
    'django_quiz.essay',
    'django_quiz.quiz',
    'django_education',
    # API REST (aucun modèle)
    'api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

X_FRAME_OPTIONS = 'SAMEORIGIN'  # iframes SysML / PDF des comptes rendus (même origine uniquement)
ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
AUTH_USER_MODEL = 'django_education.Utilisateur'
AUTHENTICATION_BACKENDS = ['api.backends.EmailOrUsernameBackend']

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
    {
        # Génération des fiches de synthèse en PDF (nécessite pdflatex)
        'NAME': 'tex',
        'BACKEND': 'django_tex.engine.TeXEngine',
        'APP_DIRS': True,
    },
]
LATEX_GRAPHICSPATH = [
    str(BASE_DIR / 'django_education' / 'static' / 'img'),
    str(REPO_DIR / 'frontend' / 'public' / 'img'),
]
LATEX_INTERPRETER = env('LATEX_INTERPRETER', 'pdflatex')


# --------------------------------------------------------------------------
# Base de données : MySQL/MariaDB si DB_NAME est défini, sinon SQLite
# --------------------------------------------------------------------------
if env('DB_NAME'):
    DATABASES = {
        'default': {
            'ENGINE': env('DB_ENGINE', 'django.db.backends.mysql'),
            'NAME': env('DB_NAME'),
            'USER': env('DB_USER', ''),
            'PASSWORD': env('DB_PASSWORD', ''),
            'HOST': env('DB_HOST', 'localhost'),
            'PORT': env('DB_PORT', ''),
            'OPTIONS': {'sql_mode': 'traditional'} if 'mysql' in env('DB_ENGINE', 'mysql') else {},
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': env('SQLITE_PATH', str(BASE_DIR / 'db.sqlite3')),
        }
    }

# Les modèles de django_education utilisent AutoField ; django_questionnaire
# déclare BigAutoField dans son AppConfig. Ne pas changer : cela modifierait
# le schéma existant.
DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

# Tests : hachage rapide (jamais en exécution normale)
if 'test' in sys.argv:
    PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

# Lien de réinitialisation du mot de passe : valable 1 heure (et à usage unique)
PASSWORD_RESET_TIMEOUT = 3600

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# --------------------------------------------------------------------------
# Internationalisation
# --------------------------------------------------------------------------
LANGUAGE_CODE = 'fr-fr'
# Les regroupements par jour se font côté Python (pas de CONVERT_TZ MySQL).
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_TZ = True


# --------------------------------------------------------------------------
# Fichiers statiques et médias
# --------------------------------------------------------------------------
STATIC_URL = '/static/'
STATIC_ROOT = Path(env('DJANGO_STATIC_ROOT', str(BASE_DIR / 'staticfiles')))

# WhiteNoise : les fichiers compilés par Vite (assets/nom-HASH.ext) ne changent jamais -> cache d'un an
import re as _re  # noqa: E402


def _fichier_immuable(chemin, url):
    return bool(_re.search(r'/assets/.+-[\w-]{8}\.\w+$', url))


WHITENOISE_IMMUTABLE_FILE_TEST = _fichier_immuable

# Comptes rendus de TP (PDF privés, jamais servis directement)
CR_ROOT = Path(env('DJANGO_PRIVATE_ROOT', str(BASE_DIR / 'private'))) / 'comptes_rendus'
# Avec nginx : Django vérifie les droits puis délègue l'envoi du fichier (X-Accel-Redirect)
CR_XACCEL = env_bool('CR_XACCEL', False)
CR_XACCEL_PREFIX = env('CR_XACCEL_PREFIX', '/protected-cr/')
CR_MAX_BYTES = int(env('CR_MAX_MEGABYTES', '20')) * 1024 * 1024
SITE_URL = env('SITE_URL', 'http://localhost:5173').rstrip('/')

MEDIA_URL = '/media/'
MEDIA_ROOT = Path(env('DJANGO_MEDIA_ROOT', str(BASE_DIR / 'media')))

# Build de l'application React (npm run build => frontend/dist)
FRONTEND_DIST = Path(env('FRONTEND_DIST', str(REPO_DIR / 'frontend' / 'dist')))
STATICFILES_DIRS = [FRONTEND_DIST] if FRONTEND_DIST.exists() else []


# --------------------------------------------------------------------------
# E-mail & contact
# --------------------------------------------------------------------------
EMAIL_BACKEND = env(
    'EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend' if DEBUG
    else 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = env('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(env('EMAIL_PORT', '587'))
EMAIL_HOST_USER = env('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', True)
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', 'admin@costadoat.fr')
CONTACT_RECIPIENT = env('CONTACT_RECIPIENT', 'costadoat@crans.org')

# reCAPTCHA v3 : si les clés ne sont pas définies, le captcha est désactivé.
RECAPTCHA_PUBLIC_KEY = env('RECAPTCHA_PUBLIC_KEY', '')
RECAPTCHA_PRIVATE_KEY = env('RECAPTCHA_PRIVATE_KEY', '')
RECAPTCHA_REQUIRED_SCORE = float(env('RECAPTCHA_REQUIRED_SCORE', '0.5'))
CONTACT_USE_RECAPTCHA = bool(RECAPTCHA_PUBLIC_KEY and RECAPTCHA_PRIVATE_KEY)
SILENCED_SYSTEM_CHECKS = ['django_recaptcha.recaptcha_test_key_error']


# --------------------------------------------------------------------------
# Django REST framework
# --------------------------------------------------------------------------
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['api.authentication.SessionAuthentication401'],
    # Sécurisé par défaut : les vues publiques déclarent explicitement AllowAny.
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_RENDERER_CLASSES': (
        ['rest_framework.renderers.JSONRenderer', 'rest_framework.renderers.BrowsableAPIRenderer']
        if DEBUG else ['rest_framework.renderers.JSONRenderer']),
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.MultiPartParser',
        'rest_framework.parsers.FormParser',
    ],
    'DEFAULT_PAGINATION_CLASS': None,
    'EXCEPTION_HANDLER': 'api.exceptions.handler',
    'DEFAULT_THROTTLE_RATES': {
        'login': '10/min',
        'contact': '5/min',
        'quiz': '120/min',
        'password_reset': '5/hour',
        'password_reset_confirm': '20/hour',
    },
    'TEST_REQUEST_DEFAULT_FORMAT': 'json',
}

LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': env('LOG_LEVEL', 'INFO')},
}
