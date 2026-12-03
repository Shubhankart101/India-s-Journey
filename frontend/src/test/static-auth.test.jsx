import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { MS_CLIENT_ID } from '../config.js';
import { completeLoginFromUrl, getStaticIdToken, getStaticUser, signOutStatic } from '../staticAuth.js';

const b64 = value => btoa(JSON.stringify(value)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const idToken = claims => `header.${b64(claims)}.signature`;
const PENDING = { verifier: 'verifier-1', state: 'state-1', nonce: 'nonce-1', next: '/explore/economic' };

function arriveWith(search) {
  window.history.replaceState(null, '', `/${search}`);
}

function tokenEndpoint(body, ok = true) {
  const fetchMock = vi.fn(async () => ({ ok, json: async () => body }));
  globalThis.fetch = fetchMock;
  return fetchMock;
}

describe('static Microsoft sign-in', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    sessionStorage.setItem('ij_ms_pending', JSON.stringify(PENDING));
  });

  afterEach(() => {
    window.history.replaceState(null, '', '/');
  });

  it('ignores page loads that are not a Microsoft redirect', async () => {
    arriveWith('');
    const fetchMock = tokenEndpoint({});
    expect(await completeLoginFromUrl()).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('trades the code for the user, verifies the nonce and returns to the requested page', async () => {
    arriveWith('?code=abc&state=state-1');
    const fetchMock = tokenEndpoint({ id_token: idToken({ aud: MS_CLIENT_ID, nonce: 'nonce-1', name: 'Ravi Kumar', email: 'ravi@outlook.com', exp: Math.floor(Date.now() / 1000) + 3600 }) });
    const user = await completeLoginFromUrl();
    expect(user).toMatchObject({ first_name: 'Ravi Kumar', email: 'ravi@outlook.com', provider: 'microsoft', username: 'ravi' });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('https://login.microsoftonline.com/common/oauth2/v2.0/token');
    const body = init.body;
    expect(body.get('code_verifier')).toBe('verifier-1');
    expect(body.get('client_id')).toBe(MS_CLIENT_ID);
    expect(body.get('grant_type')).toBe('authorization_code');
    expect(getStaticUser()).toMatchObject({ email: 'ravi@outlook.com' });
    expect(getStaticIdToken()).toMatch(/^header\..+\.signature$/);
    expect(window.location.search).toBe('');
    expect(window.location.hash).toBe('#/explore/economic');
    expect(sessionStorage.getItem('ij_ms_pending')).toBeNull();
  });

  it('rejects a forged state without calling Microsoft', async () => {
    arriveWith('?code=abc&state=forged');
    const fetchMock = tokenEndpoint({});
    expect(await completeLoginFromUrl()).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
    expect(getStaticUser()).toBeNull();
    expect(window.location.hash).toBe('#/login?error=failed');
  });

  it('rejects a token for another app or a replayed nonce', async () => {
    arriveWith('?code=abc&state=state-1');
    tokenEndpoint({ id_token: idToken({ aud: 'someone-else', nonce: 'nonce-1', name: 'X' }) });
    expect(await completeLoginFromUrl()).toBeNull();
    expect(getStaticUser()).toBeNull();

    sessionStorage.setItem('ij_ms_pending', JSON.stringify(PENDING));
    arriveWith('?code=abc&state=state-1');
    tokenEndpoint({ id_token: idToken({ aud: MS_CLIENT_ID, nonce: 'old-nonce', name: 'X' }) });
    expect(await completeLoginFromUrl()).toBeNull();
    expect(getStaticUser()).toBeNull();
  });

  it('treats a cancelled or failed sign-in as not signed in', async () => {
    arriveWith('?error=access_denied&state=state-1');
    expect(await completeLoginFromUrl()).toBeNull();
    expect(window.location.hash).toBe('#/login?error=failed');

    sessionStorage.setItem('ij_ms_pending', JSON.stringify(PENDING));
    arriveWith('?code=abc&state=state-1');
    tokenEndpoint({ error: 'invalid_grant' }, false);
    expect(await completeLoginFromUrl()).toBeNull();
    expect(getStaticUser()).toBeNull();
  });

  it('expires the browser session and signs out', () => {
    localStorage.setItem('ij_ms_session', JSON.stringify({ user: { email: 'a@b.c' }, expires: Date.now() - 1 }));
    expect(getStaticUser()).toBeNull();
    localStorage.setItem('ij_ms_session', JSON.stringify({ user: { email: 'a@b.c' }, expires: Date.now() + 60000 }));
    expect(getStaticUser()).toMatchObject({ email: 'a@b.c' });
    expect(signOutStatic()).toEqual({ authenticated: false, user: null });
    expect(getStaticUser()).toBeNull();
    expect(getStaticIdToken()).toBeNull();
  });
});
