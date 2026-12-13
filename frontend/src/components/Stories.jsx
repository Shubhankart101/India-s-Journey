import { useState } from 'react';
import { Link } from 'react-router-dom';
import { COLLECTIONS, STORY_JOURNEY } from '../data/stories.js';
import './Stories.css';

export function StoriesShowcase() {
  const [active, setActive] = useState('jataka');
  const [step, setStep] = useState(0);
  const collection = COLLECTIONS.find(item => item.id === active);
  const visible = STORY_JOURNEY.filter(item => item.side === 'both' || item.side === active);
  const current = Math.min(step, visible.length - 1);

  const choose = id => { setActive(id); setStep(0); };

  return (
    <section className="section stories" aria-labelledby="stories-title">
      <p className="eyebrow">Tales that travelled</p>
      <h2 id="stories-title">Jataka tales and the Panchatantra</h2>
      <p className="lead stories-lead">
        India&apos;s oldest story collections taught through animals and kings. Follow how they crossed deserts and seas.
      </p>

      <div className="stories-switch" role="group" aria-label="Story collection">
        {COLLECTIONS.map(item => (
          <button
            key={item.id}
            type="button"
            className={`stories-pick${item.id === active ? ' active' : ''}`}
            style={{ '--story': item.accent }}
            aria-pressed={item.id === active}
            onClick={() => choose(item.id)}
          >
            <span lang="sa">{item.native}</span> {item.name}
          </button>
        ))}
      </div>

      <article className="stories-card" style={{ '--story': collection.accent }}>
        <header>
          <h3>{collection.name} <small>{collection.tradition}</small></h3>
          <p>{collection.summary}</p>
        </header>
        {collection.verse && (
          <figure className="stories-verse">
            <blockquote lang={collection.verse.lang}>{collection.verse.text}</blockquote>
            <p>{collection.verse.translation}</p>
            <figcaption><a href={collection.verse.url} target="_blank" rel="noopener noreferrer">{collection.verse.citation}</a></figcaption>
          </figure>
        )}
        <div className="stories-columns">
          <div>
            <h4>Well-loved tales</h4>
            <ul className="stories-tales">
              {collection.tales.map(tale => (
                <li key={tale.name}><strong>{tale.name}</strong><span>{tale.moral}</span></li>
              ))}
            </ul>
          </div>
          <div>
            <h4>Good to know</h4>
            <ul className="stories-facts">
              {collection.facts.map(fact => <li key={fact}>{fact}</li>)}
            </ul>
          </div>
        </div>
      </article>

      <div className="stories-journey">
        <h3>The journey of the {collection.name}</h3>
        <div className="stories-rail" aria-hidden="true">
          <span style={{ width: `${((current + 1) / visible.length) * 100}%` }} />
        </div>
        <ol>
          {visible.map((item, index) => (
            <li key={item.era} className={index <= current ? 'reached' : ''} aria-current={index === current ? 'step' : undefined}>
              <button type="button" onClick={() => setStep(index)} aria-label={`${item.place}, ${item.era}`}>
                <span className="stories-era">{item.era}</span>
                <strong>{item.place}</strong>
              </button>
              {index === current && <p>{item.text}</p>}
            </li>
          ))}
        </ol>
        {collection.map && (
          <p className="stories-links">
            <Link className="btn btn-primary btn-sm" to={`/indicator/${collection.map}`}>Open the {collection.name} journey map with its verses →</Link>
            {collection.stats && <Link className="btn btn-ghost btn-sm" to={`/indicator/${collection.stats}`}>The 547 tales by book →</Link>}
          </p>
        )}
      </div>
    </section>
  );
}
