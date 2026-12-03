import { useEffect, useState } from 'react';
import { api, STATIC_MODE } from '../api.js';
import { startLogin } from '../staticAuth.js';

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

const buttonStyle = compact => ({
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
  background: 'var(--surface-2, rgba(255,255,255,0.06))',
  color: 'inherit',
});

// Microsoft is the only sign-in. The web app uses the server's CSRF-protected OAuth form; the static mirror runs the flow in the browser.
export default function OAuthButtons({ next = '/explore', compact = false }) {
  const [providers, setProviders] = useState(null);
  const [token, setToken] = useState(() => (STATIC_MODE ? 'static' : api.csrfToken()));

  useEffect(() => {
    const controller = new AbortController();
    api.providers(controller.signal).then(list => setProviders(list.filter(provider => provider.id === 'microsoft'))).catch(() => setProviders([]));
    if (!token) api.csrf().then(() => setToken(api.csrfToken()));
    return () => controller.abort();
  }, [token]);

  if (providers === null) return <p className="muted small">Loading sign-in options…</p>;
  if (providers.length === 0) {
    return <p role="alert" className="muted small">Sign-in is not available on this deployment yet. Microsoft sign-in has not been configured.</p>;
  }

  const wrapper = { display: 'flex', flexDirection: 'column', gap: '10px', margin: compact ? 0 : '14px 0' };
  const label = <><MicrosoftIcon /><span>Continue with Microsoft</span></>;

  if (STATIC_MODE) {
    return (
      <div className="provider-buttons" style={wrapper}>
        <button type="button" className="btn btn-block btn-provider btn-microsoft" style={buttonStyle(compact)} onClick={() => startLogin(next)}>
          {label}
        </button>
      </div>
    );
  }

  return (
    <div className="provider-buttons" style={wrapper}>
      <form method="post" action={providers[0].login_url} style={{ margin: 0 }}>
        <input type="hidden" name="csrfmiddlewaretoken" value={token} />
        <input type="hidden" name="next" value={next} />
        <button type="submit" disabled={!token} className="btn btn-block btn-provider btn-microsoft" style={buttonStyle(compact)}>
          {label}
        </button>
      </form>
    </div>
  );
}
