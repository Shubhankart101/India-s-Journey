import { useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../auth.jsx';
import { api } from '../api.js';
import OAuthButtons from '../components/OAuthButtons.jsx';
import { BackupLinks } from '../components/Resilience.jsx';
import { useAsync, useDocumentTitle } from '../hooks.js';

// Cleanly decode and resolve safe relative redirects after sign-in.
export const safeNext = raw => {
  if (!raw || typeof raw !== 'string') return '/explore';
  try {
    const clean = decodeURIComponent(raw).trim();
    if (clean === '/login' || clean === '') return '/explore';
    if (clean.startsWith('/') && !clean.startsWith('//')) return clean;
  } catch {}
  return '/explore';
};

export default function AuthPage() {
  useDocumentTitle('Sign in');
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const hasNext = Boolean(params.get('next'));
  const next = safeNext(params.get('next'));
  const failed = params.get('error');
  const stats = useAsync(signal => api.stats(signal), []);

  // If already logged in and redirected with a target next, automatically forward to destination
  useEffect(() => {
    if (user && hasNext) {
      navigate(next, { replace: true });
    }
  }, [user, hasNext, next, navigate]);

  // When signed in: show profile info & quick access
  if (user) {
    const displayName = user.first_name || user.username || user.email?.split('@')[0] || 'User';
    const email = user.email || '';
    const initial = (displayName[0] || 'U').toUpperCase();

    return (
      <section className="auth-wrap">
        <div className="card auth-card" style={{ maxWidth: '440px', margin: '0 auto', textAlign: 'center', padding: '28px 24px' }}>
          <div
            style={{
              width: '64px',
              height: '64px',
              borderRadius: '50%',
              background: 'var(--accent, #2997ff)',
              color: '#fff',
              display: 'grid',
              placeItems: 'center',
              fontSize: '1.8rem',
              fontWeight: 700,
              margin: '0 auto 12px',
            }}
          >
            {initial}
          </div>
          <h1 style={{ marginBottom: '4px', fontSize: '1.5rem' }}>Signed in</h1>
          <p style={{ margin: '4px 0 2px', fontWeight: 600, fontSize: '1.15rem' }}>{displayName}</p>
          {email && <p className="muted" style={{ margin: '0 0 14px', fontSize: '0.9rem' }}>{email}</p>}
          {user.provider && (
            <span
              className="badge"
              style={{
                fontSize: '0.76rem',
                textTransform: 'capitalize',
                background: 'var(--fill)',
                padding: '4px 10px',
                borderRadius: '6px',
                marginBottom: '16px',
              }}
            >
              Verified via {user.provider}
            </span>
          )}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '12px', width: '100%' }}>
            <Link to={next || '/explore'} className="btn btn-primary" style={{ width: '100%', fontSize: '0.92rem' }}>
              Continue to Data &amp; Atlas →
            </Link>
            <Link to="/ai" className="btn btn-ghost" style={{ width: '100%', fontSize: '0.92rem' }}>
              Open AI Intelligence Hub ✨
            </Link>
            <button type="button" className="btn btn-ghost" onClick={logout} style={{ width: '100%', marginTop: '6px', fontSize: '0.9rem' }}>
              Sign out
            </button>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="auth-wrap">
      <div className="card auth-card" style={{ maxWidth: '440px', margin: '0 auto', padding: '28px 24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
          <span className="brand-emblem" style={{ width: '32px', height: '32px', fontSize: '0.85rem' }}>IJ</span>
          <h1 style={{ margin: 0, fontSize: '1.5rem' }}>Sign in</h1>
        </div>
        <p className="muted" style={{ fontSize: '0.93rem', lineHeight: '1.45', margin: '0 0 20px' }}>
          Sign in with your <strong>Microsoft</strong> account (Outlook, Hotmail, Live or Microsoft 365) to access {stats.data?.indicators ? stats.data.indicators.toLocaleString('en-IN') : 'thousands of'} verified public indicators, AI correlation engine, and state atlases.
        </p>

        {failed && <p role="alert" className="ai-error" style={{ margin: '0 0 12px' }}>Sign-in did not complete. Please try again.</p>}
        <OAuthButtons next={next} />

        <div style={{ borderTop: '1px solid var(--line, rgba(255,255,255,0.1))', paddingTop: '16px', marginTop: '18px' }}>
          <p className="muted small" style={{ margin: 0, textAlign: 'center', lineHeight: '1.4' }}>
            🔒 Privacy-first: No separate password or profile is required. Only your name and email are used for session verification.
          </p>
        </div>

        <BackupLinks compact />
      </div>
    </section>
  );
}
