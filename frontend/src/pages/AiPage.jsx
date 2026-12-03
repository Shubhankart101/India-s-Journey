import { useState } from 'react';
import { api, STATIC_MODE } from '../api.js';
import { WEB_APP_URL } from '../config.js';
import { useAsync, useDocumentTitle } from '../hooks.js';
import { AiAnswer, aiErrorMessage } from '../components/AiAnswer.jsx';
import { Loading } from '../components/States.jsx';
import '../components/AiAnswer.css';

const MAX_CHARS = 400;
const EXAMPLES = [
  'How has India\'s GDP growth changed over the last two decades?',
  'Is inflation correlated with the repo rate?',
  'Which indicators track solar capacity, and how fast has it grown?',
  'How have court pendency figures changed?',
];

export default function AiPage() {
  useDocumentTitle('Ask the Atlas');
  const status = useAsync(signal => api.aiStatus(signal), []);
  const [question, setQuestion] = useState('');
  const [state, setState] = useState({ phase: 'idle' });
  const [remaining, setRemaining] = useState(null);

  const ask = async text => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setState({ phase: 'loading' });
    try {
      const result = await api.aiAsk(trimmed);
      setRemaining(result.remaining_today);
      setState({ phase: 'done', result });
    } catch (error) {
      setState({ phase: 'error', error });
    }
  };

  const enabled = status.data?.enabled;
  const available = status.data?.available !== false;
  const left = remaining ?? status.data?.remaining_today;
  const blocked = !enabled || !available || left === 0;

  return (
    <>
      <section className="page-hero">
        <p className="eyebrow">AI</p>
        <h1>Ask the Atlas</h1>
        <p className="lead">
          Ask about India&apos;s public data in plain language. An AI agent searches the catalogue, reads the series and
          computes the statistics, then answers with sources. It never answers from memory.
        </p>
      </section>

      <section className="section">
        {STATIC_MODE && <p className="ai-notice">Ask the Atlas runs on the <a href={WEB_APP_URL}>web app</a>, not the static mirror.</p>}
        {!STATIC_MODE && status.loading && <Loading label="Checking availability…" />}
        {!STATIC_MODE && status.data && !enabled && <p className="ai-notice">Ask the Atlas is not enabled on this deployment.</p>}
        {!STATIC_MODE && status.data && enabled && !available && (
          <p className="ai-notice">This month&apos;s AI budget has been used. Ask the Atlas returns next month.</p>
        )}

        {!STATIC_MODE && (
          <form className="ai-page-form" onSubmit={event => { event.preventDefault(); ask(question); }}>
            <label htmlFor="ai-question" className="sr-only">Your question</label>
            <textarea
              id="ai-question"
              value={question}
              maxLength={MAX_CHARS}
              placeholder="e.g. How did GDP growth change after 2019?"
              onChange={event => setQuestion(event.target.value)}
              disabled={blocked}
            />
            <div className="ai-page-actions">
              <button type="submit" className="btn btn-primary" disabled={blocked || state.phase === 'loading' || !question.trim()}>
                {state.phase === 'loading' ? 'Thinking…' : 'Ask'}
              </button>
              <span className="muted small">{question.length}/{MAX_CHARS}</span>
              {typeof left === 'number' && <span className="muted small ai-page-count">{left} question{left === 1 ? '' : 's'} left today</span>}
            </div>
          </form>
        )}

        {!STATIC_MODE && !blocked && state.phase === 'idle' && (
          <ul className="ai-prompts" aria-label="Example questions">
            {EXAMPLES.map(example => (
              <li key={example}>
                <button type="button" className="pill" onClick={() => { setQuestion(example); ask(example); }}>{example}</button>
              </li>
            ))}
          </ul>
        )}

        {state.phase === 'error' && <p role="alert" className="ai-error">{aiErrorMessage(state.error)}</p>}
        {state.phase === 'done' && <AiAnswer result={state.result} />}
      </section>
    </>
  );
}
