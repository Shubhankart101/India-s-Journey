import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { test as setup } from '@playwright/test';
import { AUTH_FILE, BASE_URL, DJANGO_ENV, PYTHON } from './env.js';

// Sign-in is Microsoft-only, so the suite mints a real Django session for a test user
// instead of going through the OAuth redirect. Protected routes then render normally.
const SCRIPT = `
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
from django.contrib.sessions.backends.db import SessionStore
user, _ = get_user_model().objects.get_or_create(username='e2e', defaults={'email': 'e2e@example.com', 'first_name': 'E2E'})
s = SessionStore()
s[SESSION_KEY] = str(user.pk)
s[BACKEND_SESSION_KEY] = 'django.contrib.auth.backends.ModelBackend'
s[HASH_SESSION_KEY] = user.get_session_auth_hash()
s.create()
print('SESSION=' + s.session_key)
`;

setup('sign in a test user', async () => {
  if (process.env.E2E_BASE_URL) {
    writeFileSync(AUTH_FILE, JSON.stringify({ cookies: [], origins: [] }));
    return;
  }
  const out = execFileSync(PYTHON, ['manage.py', 'shell', '-c', SCRIPT], {
    cwd: new URL('../../webapp/', import.meta.url),
    env: { ...process.env, ...DJANGO_ENV },
    encoding: 'utf8',
  });
  const key = /SESSION=(\w+)/.exec(out)?.[1];
  if (!key) throw new Error(`Could not create an e2e session:\n${out}`);
  const { hostname, origin } = new URL(BASE_URL);
  writeFileSync(AUTH_FILE, JSON.stringify({
    cookies: [{ name: 'sessionid', value: key, domain: hostname, path: '/', expires: -1, httpOnly: true, secure: false, sameSite: 'Lax' }],
    // Skip the national-anthem opening screen so tests start on the page itself.
    origins: [{ origin, localStorage: [{ name: 'ij-anthem-played', value: String(Date.now() + 365 * 864e5) }] }],
  }));
});
