import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import { MAX_COMPARE, useCompare } from '../compare.jsx';
import { PALETTE_COMPARE } from '../palette.js';
import { BACKUP_MIRROR_URL, BACKUP_URL, WEB_APP_URL, POLITYPOLICY_CONTACT_URL } from '../config.js';
import { ErrorBoundary, OfflineBanner } from './Resilience.jsx';
import ArtBackdrop from './ArtBackdrop.jsx';
import { AMBIENT_ART } from '../art.js';
import { ScrollProgress, ScrollTopButton, useAutoReveal, usePointerSpotlight, useScrolled } from './Motion.jsx';
import ThemeSelect, { ContactLinks, X_URL } from './ThemeSelect.jsx';
import VintageChrome from './VintageChrome.jsx';
import Breadcrumbs from './Breadcrumbs.jsx';
import MiniPlayer from './MiniPlayer.jsx';
import TrystMidnight, { TrystPreviewButton } from './TrystMidnight.jsx';
import { MOTTO } from '../sanskrit.js';
import { useAuth } from '../auth.jsx';


const NAV_LABELS = {
  Home: 'गृहम्',
  Explore: 'अन्वेषणम्',
  'AI Hub': 'कृत्रिमबुद्धिः',
  Sources: 'स्रोतांसि',
  Compare: 'तुलना',
  About: 'परिचयः',
  Articles: 'लेखाः',
  "India's Music": 'सङ्गीतम्',
  API: 'अन्तरापृष्ठम्',
};

const NAV = [
  { to: '/', label: 'Home', icon: '⌂', end: true },
  { to: '/explore', label: 'Explore', icon: '◎' },
  { to: '/ai', label: 'AI Hub', icon: '✨' },
  { to: '/sources', label: 'Sources', icon: '❡' },
  { to: '/compare', label: 'Compare', icon: '⇄' },
  { to: '/about', label: 'About', icon: 'ℹ' },
  { to: '/articles', label: 'Articles', icon: '▤' },
  { to: '/music', label: "India's Music", icon: '♪' },
  { to: '/api', label: 'API', icon: '{ }' },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const compare = useCompare();
  const location = useLocation();
  const scrolled = useScrolled();
  const hasPageArtwork = ['/', '/explore', '/about', '/sources'].includes(location.pathname)
    || location.pathname.startsWith('/indicator/')
    || location.pathname.startsWith('/explore/');
  const searchParams = new URLSearchParams(location.search);
  const navScope = `${location.pathname}|${searchParams.get('category') || ''}|${searchParams.get('subgroup') || ''}`;
  useEffect(() => {
    window.scrollTo?.({ top: 0, left: 0, behavior: 'auto' });
  }, [navScope]);
  useAutoReveal();
  usePointerSpotlight();
  const compareHref = `/compare?keys=${compare.items.map(item => item.key).join(',')}`;

  return (
    <div className="app">
      {!hasPageArtwork && <ArtBackdrop art={AMBIENT_ART} className="app-default-backdrop" />}
      <a className="skip-link" href="#main">Skip to content</a>
      <ScrollProgress />
      <header className={`site-header${scrolled ? ' scrolled' : ''}`}>
        <div className="header-inner">
          <Link to="/" className="brand" aria-label="India's Journey home">
            <span className="brand-emblem" aria-hidden="true">IJ</span>
            <span className="brand-stack">
              <span className="brand-text">India's Journey<span className="brand-dot" aria-hidden="true">.</span></span>
              <span className="vintage-brand-tagline" aria-hidden="true" />
            </span>
          </Link>
          <nav className="desktop-nav" aria-label="Primary">
            {NAV.map(item => (
              <NavLink key={item.to} to={item.to} end={item.end}>
                {item.label}<span className="vintage-nav-sublabel" aria-hidden="true">{NAV_LABELS[item.label]}</span>
                {item.to === '/compare' && compare.items.length > 0 && <span className="badge">{compare.items.length}</span>}
              </NavLink>
            ))}
          </nav>
          <Link to="/explore" className="btn btn-primary header-cta">Explore data</Link>
          {user ? (
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
              <span
                className="header-auth-badge"
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                  fontSize: '0.84rem',
                  padding: '6px 12px',
                  borderRadius: '6px',
                  background: 'var(--fill)',
                }}
              >
                <span aria-hidden="true">👤</span>
                <span>{user.first_name || 'User'}</span>
              </span>
              <button
                type="button"
                className="btn btn-ghost header-logout-btn"
                onClick={logout}
                style={{ fontSize: '0.78rem', padding: '5px 10px', opacity: 0.85 }}
                title="Sign out"
              >
                Sign out
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              className="btn btn-ghost header-auth-btn"
              aria-label="Sign in with Microsoft"
              style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '0.84rem', padding: '6px 12px' }}
            >
              <span aria-hidden="true">🔑</span>
              <span>Sign in</span>
            </Link>
          )}
          <ContactLinks />
          <ThemeSelect />
        </div>
      </header>
      <VintageChrome />

      <OfflineBanner />
      <Breadcrumbs />
      <main id="main" className="main">
        <ErrorBoundary key={location.pathname}>
          <Outlet />
        </ErrorBoundary>
      </main>

      {compare.items.length > 0 && location.pathname !== '/compare' && (
        <aside className="compare-tray" aria-label="Compare tray" aria-live="polite">
          <span className="tray-count"><span aria-hidden="true">⇄ </span>{compare.items.length} selected<small> / {MAX_COMPARE}</small></span>
          <ul className="tray-chips" aria-label="Selected for comparison">
            {compare.items.map((item, index) => (
              <li key={item.key} className="tray-chip" style={{ '--slot': PALETTE_COMPARE[index % PALETTE_COMPARE.length] }}>
                <span className="tray-chip-title" title={item.title}>{item.title}</span>
                <button type="button" aria-label={`Remove ${item.title} from compare`} onClick={() => compare.toggle(item)}>×</button>
              </li>
            ))}
          </ul>
          <Link className="btn btn-primary" to={compareHref}>Compare<span aria-hidden="true"> →</span></Link>
          <button type="button" className="btn btn-ghost" onClick={compare.clear}>Clear</button>
        </aside>
      )}

      <ScrollTopButton />

      <footer className="site-footer">
        <p>Official public data from MOSPI, RBI, World Bank, ECI, FEC, NCRB and more. Every chart links to its source.</p>
        <p>
          <Link to="/api">API</Link> · <Link to="/sources">Sources</Link>
          {' · '}<a href={BACKUP_URL} rel="noopener">Backup site</a> · <a href={BACKUP_MIRROR_URL} rel="noopener">Mirror</a>
          {' · '}<a href="https://github.com/Shubhankart101/India-s-Journey">GitHub</a>
          {' · '}<a href={X_URL} target="_blank" rel="noopener noreferrer" aria-label="Shubhankar Thapliyal on X">X</a>
          {' · '}<a href={WEB_APP_URL} rel="noopener">Web app (Azure)</a>
        </p>
        <p className="footer-thanks">
          With thanks to <a href="https://politypolicy.com/" target="_blank" rel="noopener noreferrer">Tushar Gupta of PolityPolicy</a>{' '}
          for clear, visual explanations of policy and public data.
          <a className="footer-btn" href={POLITYPOLICY_CONTACT_URL} target="_blank" rel="noopener noreferrer" aria-label="Contact Tushar Gupta on PolityPolicy (opens in a new tab)">Contact Tushar on PolityPolicy →</a>
        </p>
        <p className="footer-motto" lang="sa">{MOTTO}</p>
        <TrystPreviewButton />
      </footer>

      <TrystMidnight />
      <MiniPlayer />
      <nav className="tab-bar" aria-label="Mobile">
        {NAV.filter(item => item.to !== '/api').map(item => (
          <NavLink key={item.to} to={item.to} end={item.end}>
            <span aria-hidden="true">{item.icon}</span>
            <small>{item.label}<span className="vintage-nav-sublabel" aria-hidden="true">{NAV_LABELS[item.label]}</span></small>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
