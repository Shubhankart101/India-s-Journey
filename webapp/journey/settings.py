import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent


def load_env_file(path):
    """Read KEY=value lines from a local, gitignored .env file. Real environment variables take precedence."""
    path = Path(path)
    if not path.is_file():
        return
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.removeprefix('export ').partition('=')
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        os.environ.setdefault(key, value)


# Tests must not depend on a developer's local credentials.
if sys.argv[1:2] != ['test']:
    load_env_file(os.environ.get('DJANGO_ENV_FILE', REPO_ROOT / '.env'))


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in {'1', 'true', 'yes', 'on'}


def env_list(name, default=''):
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]


DEBUG = env_bool('DJANGO_DEBUG', True)
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY') or ('insecure-local-development-key' if DEBUG else None)
if not SECRET_KEY:
    raise RuntimeError('DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is off.')

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,testserver,.azurewebsites.net,.azurecontainerapps.io')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173,https://*.azurewebsites.net,https://*.azurecontainerapps.io')

# Trust default public hostnames that Azure App Service and Container Apps inject.
AZURE_CONTAINER_HOST = ''
if os.environ.get('CONTAINER_APP_NAME') and os.environ.get('CONTAINER_APP_ENV_DNS_SUFFIX'):
    AZURE_CONTAINER_HOST = f"{os.environ['CONTAINER_APP_NAME'].strip()}.{os.environ['CONTAINER_APP_ENV_DNS_SUFFIX'].strip()}"

PLATFORM_HOSTS = [
    host for host in (
        os.environ.get('WEBSITE_HOSTNAME', '').strip(),  # Azure App Service default domain
        AZURE_CONTAINER_HOST,  # Azure Container Apps default domain
    ) if host
]
for _host in PLATFORM_HOSTS:
    if _host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_host)
    if f'https://{_host}' not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(f'https://{_host}')

# When running in Azure, automatically trust .azurewebsites.net and .azurecontainerapps.io subdomains
if os.environ.get('WEBSITE_SITE_NAME') or os.environ.get('WEBSITE_HOSTNAME') or os.environ.get('CONTAINER_APP_NAME'):
    if '.azurewebsites.net' not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append('.azurewebsites.net')
    if '.azurecontainerapps.io' not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append('.azurecontainerapps.io')
    for azure_origin in ('https://*.azurewebsites.net', 'https://*.azurecontainerapps.io'):
        if azure_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(azure_origin)

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'whitenoise.runserver_nostatic',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'rest_framework',
    'drf_spectacular',
    'drf_spectacular_sidecar',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.microsoft',
    'indicators',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'indicators.cors.AiCorsMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'indicators.auth.MissingProviderMiddleware',
]

ROOT_URLCONF = 'journey.urls'
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'indicators.context_processors.backup_links',
            ],
        },
    },
]
WSGI_APPLICATION = 'journey.wsgi.application'

import dj_database_url

DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()
if DATABASE_URL:
    is_postgres = DATABASE_URL.startswith(('postgres://', 'postgresql://'))
    ssl_require = (
        os.environ.get('DB_SSL_REQUIRE', 'true').strip().lower() in {'1', 'true', 'yes'}
        if is_postgres
        else False
    )
    DATABASES = {
        'default': dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=int(os.environ.get('DB_CONN_MAX_AGE', 600)),
            conn_health_checks=True,
            ssl_require=ssl_require,
        )
    }
else:
    sqlite_path = Path(os.environ.get('DJANGO_SQLITE_PATH', BASE_DIR / 'db.sqlite3'))
    try:
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': sqlite_path,
            'OPTIONS': {
                'timeout': 30,
            },
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
FRONTEND_DIST = Path(os.environ.get('FRONTEND_DIST', REPO_ROOT / 'frontend' / 'dist'))
# Serves the built React bundle (/assets/*, /art/*) from the site root; index.html is served by the SPA view.
WHITENOISE_ROOT = FRONTEND_DIST if FRONTEND_DIST.exists() else None
WHITENOISE_MAX_AGE = 3600
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage' if DEBUG
        else 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

CATALOG_PATH = Path(os.environ.get('CATALOG_PATH', REPO_ROOT / 'data' / 'catalog.json'))

REDIS_URL = os.environ.get('REDIS_URL', '').strip() or os.environ.get('CACHE_URL', '').strip()
if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'TIMEOUT': int(os.environ.get('API_CACHE_TIMEOUT', 900)),
            'KEY_PREFIX': os.environ.get('CACHE_KEY_PREFIX', 'ij'),
            'OPTIONS': {
                'socket_timeout': int(os.environ.get('REDIS_SOCKET_TIMEOUT', 5)),
                'socket_connect_timeout': int(os.environ.get('REDIS_CONNECT_TIMEOUT', 5)),
                'retry_on_timeout': True,
                'health_check_interval': 30,
            },
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'indias-journey-cache',
            'TIMEOUT': int(os.environ.get('API_CACHE_TIMEOUT', 900)),
            'OPTIONS': {
                'MAX_ENTRIES': 2000,
                'CULL_FREQUENCY': 3,
            },
        }
    }

API_CACHE_TIMEOUT = int(os.environ.get('API_CACHE_TIMEOUT', 900))
API_CACHE_CONTROL = os.environ.get('API_CACHE_CONTROL', 'public, max-age=300, stale-while-revalidate=60')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_PAGINATION_CLASS': 'indicators.pagination.StandardPagination',
    'PAGE_SIZE': 24,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SPECTACULAR_SETTINGS = {
    'TITLE': "India's Journey API",
    'DESCRIPTION': (
        'Read-only indicator catalogue (groups, indicators, compare, downloads, articles) plus session-authenticated '
        'saved charts. Sign in with Microsoft from the web app; Swagger "Try it out" then reuses that session '
        'and sends the CSRF token automatically.'
    ),
    'VERSION': '2.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SWAGGER_UI_DIST': 'SIDECAR',
    'SWAGGER_UI_FAVICON_HREF': 'SIDECAR',
    'REDOC_DIST': 'SIDECAR',
    'SWAGGER_UI_SETTINGS': {'deepLinking': True, 'displayRequestDuration': True, 'tryItOutEnabled': True, 'filter': True},
    'COMPONENT_SPLIT_REQUEST': True,
}

# The static Netlify dashboard is the fallback whenever this app is unavailable; GitHub Pages mirrors it.
BACKUP_SITE_URL = os.environ.get('BACKUP_SITE_URL', 'https://indiasjourney.netlify.app/')
BACKUP_MIRROR_URL = os.environ.get('BACKUP_MIRROR_URL', 'https://shubhankart101.github.io/India-s-Journey/')

# Sign-in: Microsoft (Outlook.com / Live / Microsoft 365) only. No local passwords for site users;
# Django admin keeps its own staff login for superusers created with `createsuperuser`.
SITE_ID = 1
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]
LOGIN_URL = '/login'
LOGIN_REDIRECT_URL = '/'
ACCOUNT_LOGOUT_REDIRECT_URL = '/'
SOCIALACCOUNT_ONLY = True
ACCOUNT_LOGIN_METHODS = {'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*']
ACCOUNT_EMAIL_VERIFICATION = 'none'
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_ADAPTER = 'indicators.auth.AccountAdapter'
SOCIALACCOUNT_ADAPTER = 'indicators.auth.SocialAccountAdapter'
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_LOGIN_ON_GET = False
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_QUERY_EMAIL = True

# The static dashboards sign in with Microsoft in the browser and call the AI endpoints with that ID token.
MICROSOFT_CLIENT_ID = os.environ.get('MICROSOFT_CLIENT_ID', '').strip()
AI_CORS_ORIGINS = env_list('AI_CORS_ORIGINS', 'https://indiasjourney.netlify.app,https://shubhankart101.github.io,http://localhost:5173')


def _oauth_app(prefix, **extra):
    client_id = os.environ.get(f'{prefix}_CLIENT_ID', '').strip()
    secret = os.environ.get(f'{prefix}_CLIENT_SECRET', '').strip()
    return [{'client_id': client_id, 'secret': secret, 'key': '', **extra}] if client_id and secret else []


SOCIALACCOUNT_PROVIDERS = {
    'microsoft': {
        # "common" accepts personal Outlook.com/Hotmail/Live accounts and work/school accounts.
        'APPS': _oauth_app('MICROSOFT', settings={'tenant': os.environ.get('MICROSOFT_TENANT', 'common')}),
        'SCOPE': ['User.Read'],
        'AUTH_PARAMS': {'prompt': 'select_account'},
        'OAUTH_PKCE_ENABLED': True,
    },
}
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    # Only turn off for production-mode tests served over plain http (e.g. the Playwright e2e server).
    SESSION_COOKIE_SECURE = env_bool('DJANGO_SECURE_COOKIES', True)
    CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'same-origin'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': os.environ.get('DJANGO_LOG_LEVEL', 'INFO')},
}

# GenAI "Ask the Atlas" agent (Azure OpenAI chat). Disabled until the endpoint and key are set.
AZURE_OPENAI_ENDPOINT = os.environ.get('AZURE_OPENAI_ENDPOINT', '').strip()
AZURE_OPENAI_API_KEY = os.environ.get('AZURE_OPENAI_API_KEY', '').strip()
AZURE_OPENAI_CHAT_DEPLOYMENT = os.environ.get('AZURE_OPENAI_CHAT_DEPLOYMENT', 'gpt-4.1-mini').strip()
AZURE_OPENAI_API_VERSION = os.environ.get('AZURE_OPENAI_API_VERSION', '2024-06-01').strip()
# Spend guards, enforced server-side before every model call.
AI_MONTHLY_BUDGET_INR = float(os.environ.get('AI_MONTHLY_BUDGET_INR', 500))
AI_USER_DAILY_LIMIT = int(os.environ.get('AI_USER_DAILY_LIMIT', 15))
AI_MAX_STEPS = int(os.environ.get('AI_MAX_STEPS', 4))
AI_MAX_OUTPUT_TOKENS = int(os.environ.get('AI_MAX_OUTPUT_TOKENS', 600))
AI_QUESTION_MAX_CHARS = int(os.environ.get('AI_QUESTION_MAX_CHARS', 400))
AI_CACHE_SECONDS = int(os.environ.get('AI_CACHE_SECONDS', 86400))
# gpt-4.1-mini list price: $0.40 in / $1.60 out per 1M tokens at about Rs 90 per dollar.
AI_INPUT_INR_PER_1M = float(os.environ.get('AI_INPUT_INR_PER_1M', 36))
AI_OUTPUT_INR_PER_1M = float(os.environ.get('AI_OUTPUT_INR_PER_1M', 144))
