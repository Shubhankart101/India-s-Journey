import { useEffect, useState } from 'react';
import { playSound, SOUNDS, stopSound } from '../audio/sacredSounds.js';
import './SacredSounds.css';

const FILTERS = ['All', 'Hindu', 'Buddhist', 'Jain', 'Sikh'];

export function SacredSounds() {
  const [filter, setFilter] = useState('All');
  const [playing, setPlaying] = useState(null);
  const [unsupported, setUnsupported] = useState(false);
  const shown = SOUNDS.filter(sound => filter === 'All' || sound.traditions.includes(filter));

  useEffect(() => stopSound, []);

  const toggle = sound => {
    if (playing === sound.id) { stopSound(); setPlaying(null); return; }
    if (playSound(sound.id, () => setPlaying(null))) { setPlaying(sound.id); setUnsupported(false); } else setUnsupported(true);
  };

  return (
    <section className="section sounds" aria-labelledby="sounds-title">
      <p className="eyebrow">Listen</p>
      <h2 id="sounds-title">Sounds of devotion</h2>
      <p className="lead sounds-lead">
        Short instrument sketches inspired by temple, monastery and gurdwara. Nothing plays until you press a button.
      </p>
      <div className="sounds-filter" role="group" aria-label="Filter sounds by tradition">
        {FILTERS.map(item => (
          <button key={item} type="button" className={`pill${item === filter ? ' active' : ''}`} aria-pressed={item === filter} onClick={() => setFilter(item)}>{item}</button>
        ))}
      </div>
      <ul className="sounds-grid">
        {shown.map(sound => (
          <li key={sound.id} className={`sound-card${playing === sound.id ? ' playing' : ''}`}>
            <button type="button" className="sound-play" aria-pressed={playing === sound.id} aria-label={`${playing === sound.id ? 'Stop' : 'Play'} ${sound.name}`} onClick={() => toggle(sound)}>
              <span aria-hidden="true">{playing === sound.id ? '■' : '▶'}</span>
            </button>
            <div>
              <h3>{sound.name}{sound.native && <small lang="sa"> {sound.native}</small>}</h3>
              <p>{sound.note}</p>
              <p className="muted small">{sound.traditions.join(' · ')}</p>
              <span className="sound-bars" aria-hidden="true"><i /><i /><i /><i /><i /></span>
            </div>
          </li>
        ))}
      </ul>
      {unsupported && <p role="alert" className="muted small">Your browser could not play audio here.</p>}
      <p className="muted small">Sounds are synthesised in your browser as musical sketches, not recordings of any ceremony.</p>
    </section>
  );
}
