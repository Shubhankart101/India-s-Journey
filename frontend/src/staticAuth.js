// Microsoft sign-in for the static mirror, which has no server: OAuth authorization code flow with PKCE, run in the browser.
import { MS_CLIENT_ID } from './config.js';

const AUTHORITY = 'https://login.microsoftonline.com/common/oauth2/v2.0';
const PENDING_KEY = 'ij_ms_pending';
const SESSION_KEY = 'ij_ms_session';
const SESSION_MS = 7 * 24 * 60 * 60 * 1000;

const base64Url = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const randomToken = length => base64Url(crypto.getRandomValues(new Uint8Array(length)));

// Must equal a registered SPA redirect URI, so it carries no hash or query.
export const redirectUri = () => `${window.location.origin}${window.location.pathname}`;

export async function startLogin(next = '/explore') {
  const verifier = randomToken(48);
  const state = randomToken(16);
  const nonce = randomToken(16);
  const challenge = base64Url(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)));
  sessionStorage.setItem(PENDING_KEY, JSON.stringify({ verifier, state, nonce, next }));
  const params = new URLSearchParams({
    client_id: MS_CLIENT_ID,
    response_type: 'code',
    redirect_uri: redirectUri(),
    response_mode: 'query',
    scope: 'openid profile email',
    state,
    nonce,
    code_challenge: challenge,
    code_challenge_method: 'S256',
    prompt: 'select_account',
  });
  window.location.assign(`${AUTHORITY}/authorize?${params}`);
}

function decodeClaims(idToken) {
  const payload = idToken.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
  return JSON.parse(decodeURIComponent(escape(atob(payload))));
}

function leaveWith(hashPath) {
  window.history.replaceState(null, '', `${window.location.pathname}#${hashPath}`);
}

// Runs once at startup. If Microsoft just redirected back with ?code=, trades it for the user's identity.
export async function completeLoginFromUrl() {
  const params = new URLSearchParams(window.location.search);
  if (!params.has('code') && !params.has('error')) return null;
  let pending = null;
  try {
    pending = JSON.parse(sessionStorage.getItem(PENDING_KEY));
  } catch {}
  sessionStorage.removeItem(PENDING_KEY);
  const fail = () => {
    leaveWith('/login?error=failed');
    return null;
  };
  if (params.has('error') || !pending || params.get('state') !== pending.state) return fail();
  try {
    const response = await fetch(`${AUTHORITY}/token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        client_id: MS_CLIENT_ID,
        grant_type: 'authorization_code',
        code: params.get('code'),
        redirect_uri: redirectUri(),
        code_verifier: pending.verifier,
        scope: 'openid profile email',
      }),
    });
    const data = await response.json();
    if (!response.ok || !data.id_token) return fail();
    const claims = decodeClaims(data.id_token);
    if (claims.aud !== MS_CLIENT_ID || claims.nonce !== pending.nonce) return fail();
    const email = claims.email || claims.preferred_username || '';
    const user = {
      username: email.split('@')[0] || 'user',
      first_name: claims.name || email.split('@')[0] || 'User',
      email,
      provider: 'microsoft',
    };
    localStorage.setItem(SESSION_KEY, JSON.stringify({ user, expires: Date.now() + SESSION_MS, idToken: data.id_token, idExpires: claims.exp * 1000 }));
    leaveWith(pending.next || '/explore');
    return user;
  } catch {
    return fail();
  }
}

export function getStaticUser() {
  try {
    const session = JSON.parse(localStorage.getItem(SESSION_KEY));
    if (session?.user && session.expires > Date.now()) return session.user;
    localStorage.removeItem(SESSION_KEY);
  } catch {}
  return null;
}

// The ID token proves the identity to the web app's AI API. It is short-lived, so an expired one means sign in again.
export function getStaticIdToken() {
  try {
    const session = JSON.parse(localStorage.getItem(SESSION_KEY));
    if (session?.idToken && session.idExpires > Date.now() + 30000) return session.idToken;
  } catch {}
  return null;
}

export function signOutStatic() {
  try {
    localStorage.removeItem(SESSION_KEY);
  } catch {}
  return { authenticated: false, user: null };
}
