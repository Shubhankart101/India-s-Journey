"""The static dashboards call the AI endpoints cross-origin with a Microsoft ID token."""
import time
from unittest import mock

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from indicators import ms_auth

from .fixtures import load_sample

CLIENT = 'test-client-id'
TENANT = '9188040d-6c67-4c5b-b112-36a304b66dad'
ORIGIN = 'https://indiasjourney.netlify.app'
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def make_token(key=KEY, **overrides):
    now = int(time.time())
    claims = {
        'aud': CLIENT, 'iss': f'https://login.microsoftonline.com/{TENANT}/v2.0', 'iat': now, 'exp': now + 3600,
        'sub': 'pairwise-sub', 'oid': 'object-1', 'tid': TENANT, 'name': 'Ravi Kumar', 'email': 'ravi@outlook.com',
    }
    claims.update(overrides)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, key, algorithm='RS256')


def bearer(token):
    return {'HTTP_AUTHORIZATION': f'Bearer {token}'}


@override_settings(MICROSOFT_CLIENT_ID=CLIENT)
class MicrosoftBearerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        load_sample()

    def setUp(self):
        patcher = mock.patch.object(ms_auth, '_signing_key', lambda token: KEY.public_key())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_valid_token_identifies_a_per_person_user(self):
        response = self.client.get('/api/ai/status/', **bearer(make_token()))
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json()['remaining_today'], int)
        user = get_user_model().objects.get(username=f'ms-{TENANT}-object-1')
        self.assertEqual((user.first_name, user.email), ('Ravi Kumar', 'ravi@outlook.com'))
        self.assertFalse(user.has_usable_password())
        self.client.get('/api/ai/status/', **bearer(make_token()))
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_ask_uses_the_token_user(self):
        with mock.patch('indicators.ai.agent.ask', return_value={
            'answer': 'ok', 'citations': [], 'steps': [], 'cached': False, 'remaining_today': 14,
        }) as ask:
            response = self.client.post('/api/ai/ask/', {'question': 'GDP?'}, content_type='application/json', **bearer(make_token()))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ask.call_args.args[0].username, f'ms-{TENANT}-object-1')

    def test_does_not_link_to_an_existing_account_by_email(self):
        victim = get_user_model().objects.create_user('asha', 'ravi@outlook.com')
        self.client.get('/api/ai/status/', **bearer(make_token()))
        self.assertEqual(get_user_model().objects.count(), 2)
        self.assertEqual(get_user_model().objects.get(username='asha'), victim)

    def test_rejects_bad_tokens(self):
        for token in (
            make_token(aud='another-app'),
            make_token(exp=int(time.time()) - 3600),
            make_token(iss='https://login.microsoftonline.com/other-tenant/v2.0'),
            make_token(tid=None),
            make_token(key=OTHER_KEY),
            'not-a-jwt',
        ):
            with self.subTest(token=token[:20]):
                with mock.patch.object(ms_auth, '_signing_key', lambda t: KEY.public_key()):
                    response = self.client.post('/api/ai/ask/', {'question': 'x'}, content_type='application/json', **bearer(token))
                self.assertIn(response.status_code, (401, 403))
        self.assertEqual(get_user_model().objects.count(), 0)

    @override_settings(MICROSOFT_CLIENT_ID='')
    def test_rejects_tokens_when_sign_in_is_not_configured(self):
        response = self.client.get('/api/ai/status/', **bearer(make_token()))
        self.assertIn(response.status_code, (401, 403))

    def test_disabled_user_is_rejected(self):
        self.client.get('/api/ai/status/', **bearer(make_token()))
        get_user_model().objects.update(is_active=False)
        response = self.client.get('/api/ai/status/', **bearer(make_token()))
        self.assertIn(response.status_code, (401, 403))

    def test_no_token_is_still_forbidden_for_ask(self):
        response = self.client.post('/api/ai/ask/', {'question': 'x'}, content_type='application/json')
        self.assertEqual(response.status_code, 403)


class AiCorsTests(TestCase):
    def test_preflight_from_a_static_dashboard_is_allowed(self):
        response = self.client.options('/api/ai/ask/', HTTP_ORIGIN=ORIGIN, HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['Access-Control-Allow-Origin'], ORIGIN)
        self.assertIn('Authorization', response['Access-Control-Allow-Headers'])
        self.assertNotIn('Access-Control-Allow-Credentials', response)

    def test_github_pages_origin_is_allowed(self):
        response = self.client.get('/api/ai/status/', HTTP_ORIGIN='https://shubhankart101.github.io')
        self.assertEqual(response['Access-Control-Allow-Origin'], 'https://shubhankart101.github.io')

    def test_other_origins_get_no_cors_headers(self):
        response = self.client.get('/api/ai/status/', HTTP_ORIGIN='https://evil.example')
        self.assertNotIn('Access-Control-Allow-Origin', response)
        preflight = self.client.options('/api/ai/ask/', HTTP_ORIGIN='https://evil.example')
        self.assertNotIn('Access-Control-Allow-Origin', preflight)

    def test_only_ai_endpoints_are_opened(self):
        response = self.client.get('/api/health/', HTTP_ORIGIN=ORIGIN)
        self.assertNotIn('Access-Control-Allow-Methods', response)
