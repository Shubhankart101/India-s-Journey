import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { MILESTONES, PILLARS, TRADITIONS } from '../data/heritage.js';
import { VERSES } from '../scripture.js';
import { FaithBackdrop, FaithEmblem } from './CultureArt.jsx';
import ScriptureVerse from './ScriptureVerse.jsx';
import './Heritage.css';

function FaithVerses({ tradition }) {
  const verses = VERSES.filter(verse => verse.tradition === tradition);
  const [index, setIndex] = useState(0);
  if (!verses.length) return null;
  const step = delta => setIndex((index + delta + verses.length) % verses.length);
  return (
    <div className="faith-verses">
      <div className="faith-verses-head">
        <h4>Verses in the original <span className="muted small">{index + 1} of {verses.length}</span></h4>
        <span className="faith-verse-nav">
          <button type="button" className="btn btn-ghost" onClick={() => step(-1)} aria-label="Previous verse">‹</button>
          <button type="button" className="btn btn-ghost" onClick={() => setIndex(Math.floor(Math.random() * verses.length))}>Surprise me</button>
          <button type="button" className="btn btn-ghost" onClick={() => step(1)} aria-label="Next verse">›</button>
        </span>
      </div>
      <ScriptureVerse key={verses[index].id} verse={verses[index]} className="faith-verse" />
    </div>
  );
}

export function FaithsShowcase() {
  const [active, setActive] = useState(0);
  const [open, setOpen] = useState(0);
  const tabs = useRef([]);
  const tradition = TRADITIONS[active];

  const select = index => {
    const next = (index + TRADITIONS.length) % TRADITIONS.length;
    setActive(next);
    setOpen(0);
    tabs.current[next]?.focus();
  };
  const onKeyDown = event => {
    if (event.key === 'ArrowRight') { event.preventDefault(); select(active + 1); }
    if (event.key === 'ArrowLeft') { event.preventDefault(); select(active - 1); }
  };

  return (
    <section className="section faiths" aria-labelledby="faiths-title" style={{ '--faith': tradition.accent }}>
      <FaithEmblem id={tradition.id} className="faith-float" />
      <div className="section-head">
        <h2 id="faiths-title">Four faiths, one civilisation</h2>
        <Link to="/explore/epics-faiths-journeys">Epics, faiths & journeys →</Link>
      </div>
      <p className="lead faiths-lead">
        Hindu, Buddhist, Jain and Sikh traditions all took root on Indian soil. Choose one to see its ideas, sacred places and festivals.
      </p>
      <div className="faith-tabs" role="tablist" aria-label="Indian faith traditions" onKeyDown={onKeyDown}>
        {TRADITIONS.map((item, index) => (
          <button
            key={item.id}
            ref={node => { tabs.current[index] = node; }}
            type="button"
            role="tab"
            id={`faith-tab-${item.id}`}
            aria-selected={index === active}
            aria-controls="faith-panel"
            tabIndex={index === active ? 0 : -1}
            className={`faith-tab${index === active ? ' active' : ''}`}
            style={{ '--faith': item.accent }}
            onClick={() => select(index)}
          >
            <span className="faith-glyph" lang="sa" aria-hidden="true">{item.symbol}</span>
            <span>{item.name}</span>
          </button>
        ))}
      </div>

      <div className="faith-panel" id="faith-panel" role="tabpanel" aria-labelledby={`faith-tab-${tradition.id}`} key={tradition.id}>
        <FaithBackdrop id={tradition.id} />
        <div className="faith-hero">
          <div className="faith-mandala" aria-hidden="true">
            <FaithEmblem id={tradition.id} />
          </div>
          <div>
            <h3>{tradition.name} <small lang="hi">{tradition.native}</small></h3>
            <p>{tradition.tagline}</p>
            <p className="muted small">Key texts: {tradition.texts}</p>
          </div>
        </div>

        <div className="faith-grid">
          <div>
            <h4>Core ideas <span className="muted small">(tap to read)</span></h4>
            <ul className="faith-principles">
              {tradition.principles.map((item, index) => (
                <li key={item.name}>
                  <button type="button" aria-expanded={open === index} onClick={() => setOpen(open === index ? -1 : index)}>
                    {item.name}<span aria-hidden="true">{open === index ? '−' : '+'}</span>
                  </button>
                  {open === index && <p>{item.text}</p>}
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h4>Sacred places</h4>
            <ul className="faith-list">
              {tradition.places.map(item => <li key={item.name}><strong>{item.name}</strong><span>{item.note}</span></li>)}
            </ul>
          </div>
          <div>
            <h4>Festivals</h4>
            <ul className="faith-list">
              {tradition.festivals.map(item => <li key={item.name}><strong>{item.name}</strong><span>{item.note}</span></li>)}
            </ul>
          </div>
        </div>
        <FaithVerses tradition={tradition.name} />
        <p className="faith-links">
          {tradition.links.map(link => <Link key={link.to} className="btn btn-ghost" to={link.to}>{link.label} ›</Link>)}
        </p>
      </div>
    </section>
  );
}

export function ViksitJourney() {
  const [index, setIndex] = useState(MILESTONES.length - 1);
  const milestone = MILESTONES[index];
  const progress = (index / (MILESTONES.length - 1)) * 100;

  return (
    <section className="section viksit" aria-labelledby="viksit-title">
      <div className="section-head">
        <h2 id="viksit-title">The road to Viksit Bharat 2047</h2>
        <Link to="/explore">Explore the data →</Link>
      </div>
      <p className="lead faiths-lead">From independence to the centenary: pick a milestone, then follow the numbers behind it.</p>

      <div className="viksit-track" style={{ '--progress': `${progress}%` }}>
        <div className="viksit-rail" aria-hidden="true"><span /></div>
        <ol className="viksit-stops">
          {MILESTONES.map((item, i) => (
            <li key={item.year}>
              <button
                type="button"
                className={`viksit-stop${i === index ? ' active' : ''}${i < index ? ' passed' : ''}`}
                aria-pressed={i === index}
                aria-label={`${item.year}: ${item.title}`}
                onClick={() => setIndex(i)}
              >
                <span className="dot" aria-hidden="true" />
                <span className="year">{item.year}</span>
              </button>
            </li>
          ))}
        </ol>
      </div>

      <article className="viksit-card" aria-live="polite" key={milestone.year}>
        <p className="eyebrow">{milestone.year}</p>
        <h3>{milestone.title}</h3>
        <p>{milestone.text}</p>
        <Link className="btn btn-primary" to={milestone.link.to}>{milestone.link.label} →</Link>
      </article>

      <h3 className="viksit-sub">Six pillars of a developed India</h3>
      <div className="pillar-grid">
        {PILLARS.map(pillar => (
          <Link key={pillar.name} to={pillar.to} className="pillar">
            <span className="pillar-icon" aria-hidden="true">{pillar.icon}</span>
            <strong>{pillar.name}</strong>
            <span>{pillar.text}</span>
            <em>{pillar.cta} →</em>
          </Link>
        ))}
      </div>
    </section>
  );
}
