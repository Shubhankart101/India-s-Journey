"""End-to-end Microsoft OAuth flow with the provider HTTP calls mocked."""
import json
from unittest import mock
from urllib.parse import parse_qs, urlparse

from allauth.socialaccount.models import SocialAccount, SocialApp
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.test import TestCase, override_settings

from indicators.models import SavedChart

from .fixtures import load_sample

MICROSOFT_USER = {
    'id': 'ms-42', 'mail': 'ravi@outlook.com', 'userPrincipalName': 'ravi@outlook.com',
    'displayName': 'Ravi Kumar', 'givenName': 'Ravi', 'surname': 'Kumar', 'mailNickname': 'ravi',
}


def providers_settings(microsoft=True, tenant='common'):
    apps = [{'client_id': 'microsoft-client', 'secret': 'microsoft-secret', 'key': '', 'settings': {'tenant': tenant}}]
    return {
        'microsoft': {'APPS': apps if microsoft else [], 'SCOPE': ['User.Read'],
                      'AUTH_PARAMS': {'prompt': 'select_account'}, 'OAUTH_PKCE_ENABLED': True},
    }


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.status_code = status_code
        self.ok = status_code < 400
        self.text = json.dumps(payload)
        self.content = self.text.encode()
        self.headers = {'content-type': 'application/json'}
        self._payload = payload

    def json(self):
        return self._payload


class FakeSession:
    """Stands in for requests.Session: answers the token endpoint and the profile endpoint."""

    def __init__(self, profile, token_status=200, profile_status=200):
        self.profile, self.token_status, self.profile_status = profile, token_status, profile_status
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return FakeResponse({'access_token': 'token-123', 'token_type': 'Bearer', 'expires_in': 3600}, self.token_status)

    def get(self, url, **kwargs):
        self.calls.append(('GET', url, kwargs))
        return FakeResponse(self.profile, self.profile_status)


@override_settings(SOCIALACCOUNT_PROVIDERS=providers_settings())
class OAuthTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        load_sample()

    def start(self, next_url='/saved'):
        self.client.get('/api/auth/csrf/')
        response = self.client.post('/accounts/microsoft/login/', {'next': next_url, 'process': 'login'})
        self.assertEqual(response.status_code, 302)
        return urlparse(response['Location'])

    def finish(self, profile, **session_kwargs):
        authorize = self.start(session_kwargs.pop('next_url', '/saved'))
        state = parse_qs(authorize.query)['state'][0]
        session = FakeSession(profile, **session_kwargs)
        with mock.patch('allauth.socialaccount.adapter.DefaultSocialAccountAdapter.get_requests_session', return_value=session):
            response = self.client.get('/accounts/microsoft/login/callback/', {'code': 'auth-code', 'state': state})
        return response, session


class ProviderDiscoveryTests(OAuthTestCase):
    def test_lists_only_microsoft(self):
        providers = self.client.get('/api/auth/providers/').json()
        self.assertEqual([p['id'] for p in providers], ['microsoft'])
        self.assertEqual(providers[0]['login_url'], '/accounts/microsoft/login/')
        self.assertIn('Outlook', providers[0]['name'])

    def test_google_is_not_offered(self):
        self.client.get('/api/auth/csrf/')
        self.assertEqual(self.client.post('/accounts/google/login/').status_code, 404)

    @override_settings(SOCIALACCOUNT_PROVIDERS=providers_settings(microsoft=False))
    def test_lists_nothing_when_unconfigured(self):
        self.assertEqual(self.client.get('/api/auth/providers/').json(), [])

    @override_settings(SOCIALACCOUNT_PROVIDERS=providers_settings(microsoft=False))
    def test_admin_configured_social_app_is_listed(self):
        app = SocialApp.objects.create(provider='microsoft', name='Outlook', client_id='db-id', secret='db-secret')
        app.sites.add(Site.objects.get_current())
        self.assertEqual([p['id'] for p in self.client.get('/api/auth/providers/').json()], ['microsoft'])

    @override_settings(SOCIALACCOUNT_PROVIDERS=providers_settings(microsoft=False))
    def test_unconfigured_provider_redirects_to_login_page(self):
        self.client.get('/api/auth/csrf/')
        response = self.client.post('/accounts/microsoft/login/')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/login?error=unavailable')


class RedirectTests(OAuthTestCase):
    def test_microsoft_authorize_url_uses_pkce_and_select_account(self):
        url = self.start()
        query = parse_qs(url.query)
        self.assertEqual(url.netloc, 'login.microsoftonline.com')
        self.assertTrue(url.path.startswith('/common/oauth2/v2.0/authorize'))
        self.assertEqual(query['client_id'], ['microsoft-client'])
        self.assertEqual(query['response_type'], ['code'])
        self.assertEqual(query['prompt'], ['select_account'])
        self.assertEqual(query['scope'], ['User.Read'])
        self.assertEqual(query['code_challenge_method'], ['S256'])
        self.assertTrue(query['redirect_uri'][0].endswith('/accounts/microsoft/login/callback/'))

    @override_settings(SOCIALACCOUNT_PROVIDERS=providers_settings(tenant='consumers'))
    def test_microsoft_tenant_is_configurable(self):
        self.assertTrue(self.start().path.startswith('/consumers/'))

    def test_get_does_not_start_oauth(self):
        response = self.client.get('/accounts/microsoft/login/')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('Location', response)
        self.assertContains(response, 'indiasjourney.netlify.app')

    def test_login_post_requires_csrf(self):
        from django.test import Client

        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/accounts/microsoft/login/').status_code, 403)

    def test_each_attempt_gets_a_fresh_state(self):
        first = parse_qs(self.start().query)['state'][0]
        second = parse_qs(self.start().query)['state'][0]
        self.assertNotEqual(first, second)


class CallbackTests(OAuthTestCase):
    def test_microsoft_sign_in_creates_user_and_returns_to_next(self):
        response, session = self.finish(MICROSOFT_USER)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/saved')
        user = get_user_model().objects.get(email='ravi@outlook.com')
        self.assertEqual((user.first_name, user.last_name), ('Ravi', 'Kumar'))
        self.assertFalse(user.has_usable_password())
        self.assertEqual(SocialAccount.objects.get(user=user).uid, 'ms-42')
        token_call = session.calls[0]
        self.assertEqual(token_call[0], 'POST')
        self.assertTrue(token_call[1].startswith('https://login.microsoftonline.com/common/oauth2/v2.0/token'))
        self.assertIn('code_verifier', token_call[2]['data'])
        self.assertTrue(session.calls[1][1].startswith('https://graph.microsoft.com/v1.0/me'))
        me = self.client.get('/api/auth/me/').json()
        self.assertTrue(me['authenticated'])
        self.assertEqual(me['user']['providers'], ['microsoft'])
        self.assertEqual(me['user']['name'], 'Ravi Kumar')

    def test_microsoft_falls_back_to_user_principal_name(self):
        profile = {**MICROSOFT_USER, 'mail': None, 'userPrincipalName': 'work@contoso.com'}
        self.finish(profile)
        self.assertTrue(get_user_model().objects.filter(email='work@contoso.com').exists())

    def test_returning_user_signs_into_same_account(self):
        self.finish(MICROSOFT_USER)
        user = get_user_model().objects.get(email='ravi@outlook.com')
        self.client.post('/api/saved/', {'key': 'gdp_growth'}, content_type='application/json')
        self.client.post('/api/auth/logout/')
        self.finish(MICROSOFT_USER)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertEqual(self.client.get('/api/auth/me/').json()['user']['id'], user.id)
        self.assertEqual(SavedChart.objects.filter(user=user).count(), 1)

    def test_unverified_microsoft_email_never_takes_over_existing_account(self):
        victim = get_user_model().objects.create_user('asha', 'asha@gmail.com')
        profile = {**MICROSOFT_USER, 'mail': 'asha@gmail.com'}
        self.finish(profile)
        self.assertFalse(SocialAccount.objects.filter(user=victim).exists())
        me = self.client.get('/api/auth/me/').json()
        self.assertFalse(me['authenticated'] and me['user']['id'] == victim.id)

    def test_offsite_next_is_ignored(self):
        response, _ = self.finish(MICROSOFT_USER, next_url='https://evil.example/steal')
        self.assertEqual(response.status_code, 302)
        self.assertFalse(response['Location'].startswith('https://evil.example'))

    def test_state_mismatch_is_rejected(self):
        self.start()
        with mock.patch('allauth.socialaccount.adapter.DefaultSocialAccountAdapter.get_requests_session') as session:
            response = self.client.get('/accounts/microsoft/login/callback/', {'code': 'x', 'state': 'forged'})
            session.assert_not_called()
        self.assertContains(response, "couldn't sign you in", status_code=401)
        self.assertContains(response, 'indiasjourney.netlify.app', status_code=401)
        self.assertFalse(self.client.get('/api/auth/me/').json()['authenticated'])

    def test_token_exchange_failure_shows_error_page(self):
        response, _ = self.finish(MICROSOFT_USER, token_status=400)
        self.assertContains(response, "couldn't sign you in", status_code=401)
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_profile_failure_shows_error_page(self):
        response, _ = self.finish({'error': {'message': 'denied'}}, profile_status=401)
        self.assertContains(response, "couldn't sign you in", status_code=401)
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_user_cancelling_at_provider(self):
        state = parse_qs(self.start().query)['state'][0]
        response = self.client.get('/accounts/microsoft/login/callback/', {'error': 'access_denied', 'state': state})
        if response.status_code == 302:
            response = self.client.get(response['Location'])
        self.assertContains(response, 'cancelled')
        self.assertEqual(get_user_model().objects.count(), 0)


class LocalAccountsDisabledTests(OAuthTestCase):
    def test_allauth_login_and_signup_pages_redirect_to_spa(self):
        self.assertEqual(self.client.get('/accounts/login/')['Location'], '/')
        self.assertEqual(self.client.get('/accounts/signup/?next=/saved')['Location'], '/?next=/saved')
