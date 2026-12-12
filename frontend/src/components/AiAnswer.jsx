import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, STATIC_MODE } from '../api.js';
import OAuthButtons from './OAuthButtons.jsx';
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

function Feedback({ question }) {
  const [sent, setSent] = useState(null);
  const send = async helpful => {
    setSent('sending');
    try { await api.aiFeedback(question, helpful); setSent('done'); } catch { setSent('error'); }
  };
  if (sent === 'done') return <p className="muted small" role="status">Thanks for the feedback.</p>;
  return (
    <p className="muted small">
      Was this helpful?{' '}
      <button type="button" className="btn btn-ghost" disabled={sent === 'sending'} onClick={() => send(true)} aria-label="Helpful">👍</button>{' '}
      <button type="button" className="btn btn-ghost" disabled={sent === 'sending'} onClick={() => send(false)} aria-label="Not helpful">👎</button>
      {sent === 'error' && <span role="alert"> Could not send feedback.</span>}
    </p>
  );
}

export function AiAnswer({ result, question }) {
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
      {result.unverified_figures?.length > 0 && (
        <p className="muted small" role="note">
          Could not verify against the data: {result.unverified_figures.join(', ')}. Check these figures in the cited sources.
        </p>
      )}
      {result.related?.length > 0 && (
        <p className="muted small">
          Related:{' '}
          {result.related.map((item, index) => (
            <span key={item.key}>{index > 0 && ' · '}<Link to={`/indicator/${item.key}`}>{item.title}</Link></span>
          ))}
        </p>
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
      {question && <Feedback question={question} />}
      <p className="muted small">
        AI-generated from catalogue data only; check the cited sources.
        {result.cached ? ' Served from cache.' : ''} {result.remaining_today} question{result.remaining_today === 1 ? '' : 's'} left today.
      </p>
    </div>
  );
}

// The server session comes only from real Microsoft sign-in, so a rejected request sends the user there.
export function AiError({ error }) {
  if (error?.status !== 401 && error?.status !== 403) {
    return <p role="alert" className="ai-error">{error?.message || 'Something went wrong. Try again.'}</p>;
  }
  const next = typeof window === 'undefined' ? '/ai' : STATIC_MODE ? window.location.hash.slice(1) || '/ai' : window.location.pathname + window.location.search;
  return (
    <div role="alert" className="ai-error">
      <p>Ask the Atlas needs a verified sign-in so usage can be limited per person. Sign in with your Microsoft account to continue.</p>
      <OAuthButtons next={next} compact />
    </div>
  );
}

export function AiAskButton({ question, keys, label = 'Explain with AI' }) {
  const [state, setState] = useState({ phase: 'idle' });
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
      {state.phase === 'done' && <AiAnswer result={state.result} question={question} />}
    </div>
  );
}
