import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, STATIC_MODE } from '../api.js';
import { WEB_APP_URL } from '../config.js';
import './AiAnswer.css';

const CITATION = /\[([a-z0-9_]+)\]/g;
const BULLET = /^\s*[-*\u2022]\s+/;

// Turns [indicator_key] markers into links, but only for indicators the agent actually fetched.
function withCitations(text, titles) {
  const parts = [];
  let last = 0;
  for (const match of text.matchAll(CITATION)) {
    if (!titles.has(match[1])) continue;
    parts.push(text.slice(last, match.index));
    parts.push(<Link key={match.index} to={`/indicator/${match[1]}`}>{titles.get(match[1])}</Link>);
    last = match.index + match[0].length;
  }
  parts.push(text.slice(last));
  return parts;
}

function toBlocks(answer, titles) {
  const blocks = [];
  let bullets = [];
  const flush = () => {
    if (bullets.length) blocks.push(<ul key={`ul-${blocks.length}`}>{bullets}</ul>);
    bullets = [];
  };
  answer.split('\n').map(line => line.trimEnd()).filter(Boolean).forEach((line, index) => {
    if (BULLET.test(line)) {
      bullets.push(<li key={index}>{withCitations(line.replace(BULLET, ''), titles)}</li>);
    } else {
      flush();
      blocks.push(<p key={`p-${index}`}>{withCitations(line, titles)}</p>);
    }
  });
  flush();
  return blocks;
}

export function AiAnswer({ result }) {
  const titles = new Map(result.citations.map(item => [item.key, item.title]));
  return (
    <div className="ai-answer" aria-live="polite">
      {toBlocks(result.answer, titles)}
      {result.citations.length > 0 && (
        <div className="ai-sources">
          <h4>Sources</h4>
          <ul>
            {result.citations.map(item => (
              <li key={item.key}>
                <Link to={`/indicator/${item.key}`}>{item.title}</Link>
                {item.source_url && <> · <a href={item.source_url} target="_blank" rel="noopener noreferrer">publisher</a></>}
              </li>
            ))}
          </ul>
        </div>
      )}
      {result.steps.length > 0 && (
        <details className="ai-steps">
          <summary>How this answer was produced</summary>
          <ol>
            {result.steps.map((step, index) => (
              <li key={index}><code>{step.tool}</code> <span className="muted">{JSON.stringify(step.args)}</span></li>
            ))}
          </ol>
        </details>
      )}
      <p className="muted small">
        AI-generated from catalogue data only; check the cited sources.
        {result.cached ? ' Served from cache.' : ''} {result.remaining_today} question{result.remaining_today === 1 ? '' : 's'} left today.
      </p>
    </div>
  );
}

const PROVIDERS = [
  { id: 'google', name: 'Google' },
  { id: 'microsoft', name: 'Microsoft' },
];

// The site's own sign-in is browser-only, so AI calls need a real server session from Google or Microsoft.
export function AiError({ error }) {
  const needsSignIn = error?.status === 401 || error?.status === 403;
  const [token, setToken] = useState(() => api.csrfToken());
  useEffect(() => {
    if (needsSignIn && !token) api.csrf().then(() => setToken(api.csrfToken()));
  }, [needsSignIn, token]);
  if (!needsSignIn) {
    return <p role="alert" className="ai-error">{error?.message || 'Something went wrong. Try again.'}</p>;
  }
  const next = typeof window === 'undefined' ? '/ai' : window.location.pathname + window.location.search;
  return (
    <div role="alert" className="ai-error">
      <p>Ask the Atlas needs a verified sign-in so usage can be limited per person. Sign in with your Google or Microsoft account to continue.</p>
      <div className="ai-signin">
        {PROVIDERS.map(provider => (
          <form key={provider.id} method="post" action={`/accounts/${provider.id}/login/`}>
            <input type="hidden" name="csrfmiddlewaretoken" value={token} />
            <input type="hidden" name="next" value={next} />
            <button type="submit" className="btn btn-ghost">Continue with {provider.name}</button>
          </form>
        ))}
      </div>
    </div>
  );
}

export function AiAskButton({ question, keys, label = 'Explain with AI' }) {
  const [state, setState] = useState({ phase: 'idle' });
  if (STATIC_MODE) {
    return <p className="muted small">AI answers are available on the <a href={WEB_APP_URL}>web app</a>.</p>;
  }
  const run = async () => {
    setState({ phase: 'loading' });
    try {
      setState({ phase: 'done', result: await api.aiAsk(question, keys) });
    } catch (error) {
      setState({ phase: 'error', error });
    }
  };
  return (
    <div className="ai-panel">
      <button type="button" className="btn btn-ghost" onClick={run} disabled={state.phase === 'loading'}>
        <span aria-hidden="true">✨ </span>{state.phase === 'loading' ? 'Thinking…' : label}
      </button>
      {state.phase === 'error' && <AiError error={state.error} />}
      {state.phase === 'done' && <AiAnswer result={state.result} />}
    </div>
  );
}
