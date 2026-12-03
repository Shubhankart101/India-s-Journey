"""Bearer authentication for the static mirrors, which sign in with Microsoft in the browser and call the AI endpoints cross-origin."""
import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from jwt import PyJWKClient
from jwt.exceptions import PyJWTError
from rest_framework import authentication, exceptions

JWKS_URL = 'https://login.microsoftonline.com/common/discovery/v2.0/keys'
_jwks = PyJWKClient(JWKS_URL, cache_keys=True, lifespan=3600, timeout=5)


def _signing_key(token):
    return _jwks.get_signing_key_from_jwt(token).key


def user_for_token(token):
    """Validates a Microsoft ID token issued to this app and returns the matching user (created on first use)."""
    client_id = settings.MICROSOFT_CLIENT_ID
    if not client_id:
        raise exceptions.AuthenticationFailed('Microsoft sign-in is not configured.')
    try:
        claims = jwt.decode(
            token, _signing_key(token), algorithms=['RS256'], audience=client_id, leeway=30,
            options={'require': ['exp', 'iat', 'aud', 'iss', 'sub', 'tid']},
        )
    except PyJWTError as error:
        raise exceptions.AuthenticationFailed('Invalid or expired sign-in. Sign in again.') from error
    # One signing key set serves every tenant, so the issuer must name the tenant the token claims to come from.
    if claims['iss'] != f"https://login.microsoftonline.com/{claims['tid']}/v2.0":
        raise exceptions.AuthenticationFailed('Invalid sign-in issuer.')
    subject = claims.get('oid') or claims['sub']
    # Never link by email: it is not a verified claim, and linking would let one user take over another's account.
    user, created = get_user_model().objects.get_or_create(
        username=f"ms-{claims['tid']}-{subject}"[:150],
        defaults={'email': (claims.get('email') or claims.get('preferred_username') or '')[:254],
                  'first_name': (claims.get('name') or '')[:150]},
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=['password'])
    if not user.is_active:
        raise exceptions.AuthenticationFailed('This account is disabled.')
    return user


class MicrosoftBearerAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get('Authorization', '')
        if header[:7].lower() != 'bearer ':
            return None
        return user_for_token(header[7:].strip()), None


class MicrosoftBearerScheme(OpenApiAuthenticationExtension):
    target_class = 'indicators.ms_auth.MicrosoftBearerAuthentication'
    name = 'microsoftIdToken'

    def get_security_definition(self, auto_schema):
        return {
            'type': 'http', 'scheme': 'bearer', 'bearerFormat': 'JWT',
            'description': 'Microsoft ID token from the static dashboard sign-in. The web app uses its session cookie instead.',
        }
