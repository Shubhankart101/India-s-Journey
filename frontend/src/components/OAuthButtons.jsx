import { useEffect, useState } from 'react';
import { api } from '../api.js';

const NAMES = { google: 'Google', microsoft: 'Microsoft' };

function GoogleIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" style={{ flexShrink: 0 }}>
      <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
      <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
      <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
      <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
    </svg>
  );
}

function MicrosoftIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 21 21" aria-hidden="true" style={{ flexShrink: 0 }}>
      <rect x="1" y="1" width="9" height="9" fill="#f25022" />
      <rect x="11" y="1" width="9" height="9" fill="#7fba00" />
      <rect x="1" y="11" width="9" height="9" fill="#00a4ef" />
      <rect x="11" y="11" width="9" height="9" fill="#ffb900" />
    </svg>
  );
}

// Sign-in is the server's OAuth flow: a CSRF-protected form POST that leaves the site for Google or Microsoft.
export default function OAuthButtons({ next = '/explore', compact = false }) {
  const [providers, setProviders] = useState(null);
  const [token, setToken] = useState(() => api.csrfToken());

  useEffect(() => {
    const controller = new AbortController();
    api.providers(controller.signal).then(setProviders).catch(() => setProviders([]));
    if (!token) api.csrf().then(() => setToken(api.csrfToken()));
    return () => controller.abort();
  }, [token]);

  if (providers === null) return <p className="muted small">Loading sign-in options…</p>;
  if (providers.length === 0) {
    return <p role="alert" className="muted small">Sign-in is not available on this deployment yet. Google and Microsoft sign-in has not been configured.</p>;
  }

  return (
    <div className="provider-buttons" style={{ display: 'flex', flexDirection: compact ? 'row' : 'column', flexWrap: 'wrap', gap: '10px', margin: compact ? 0 : '14px 0' }}>
      {providers.map(provider => (
        <form key={provider.id} method="post" action={provider.login_url} style={{ margin: 0, flex: compact ? '0 1 auto' : '1 1 auto' }}>
          <input type="hidden" name="csrfmiddlewaretoken" value={token} />
          <input type="hidden" name="next" value={next} />
          <button
            type="submit"
            disabled={!token}
            className={`btn btn-block btn-provider btn-${provider.id}`}
            style={{
              width: '100%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '12px',
              padding: compact ? '9px 14px' : '13px 18px',
              borderRadius: '10px',
              fontSize: compact ? '0.9rem' : '0.98rem',
              fontWeight: 600,
              cursor: 'pointer',
              border: '1px solid var(--line, rgba(255,255,255,0.15))',
              background: provider.id === 'google' ? '#ffffff' : 'var(--surface-2, rgba(255,255,255,0.06))',
              color: provider.id === 'google' ? '#1f1f1f' : 'inherit',
            }}
          >
            {provider.id === 'google' ? <GoogleIcon /> : <MicrosoftIcon />}
            <span>Continue with {NAMES[provider.id] || provider.name}</span>
          </button>
        </form>
      ))}
    </div>
  );
}
