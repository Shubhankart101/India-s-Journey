import { useCallback, useEffect, useRef, useState } from 'react';
import { player } from '../audio/musicPlayer.js';
import { assetUrl } from '../config.js';
import { TRYST_AUDIO, TRYST_EVENT, TRYST_QUOTE, TRYST_REEL, TRYST_SLIDES, midnightWindowYear } from '../data/tryst.js';
import { WARS, WAR_EVENT, anniversaryToday } from '../data/wars.js';
import { REPUBLIC } from '../data/republic.js';
import './TrystMidnight.css';

const SLIDE_SECONDS = 9;
const media = src => (/^https?:/.test(src) ? src : assetUrl(src));
const ANNIVERSARIES = [...WARS, REPUBLIC];

const TRYST = {
  id: 'tryst',
  label: 'Tryst with Destiny, midnight of 14 to 15 August 1947',
  eyebrow: '14-15 August 1947 · 00:00 · Parliament House, New Delhi',
  title: 'A Tryst with Destiny',
  audio: TRYST_AUDIO,
  quote: TRYST_QUOTE,
  slides: TRYST_SLIDES,
  reel: TRYST_REEL,
  photosLabel: 'Photographs from 14-15 August 1947',
  photoCredit: 'Photo credit (public domain)',
};

// Plays the silent reels one after another, honouring each reel's start/end window and skipping any that fail to load.
function Reel({ reel }) {
  const [index, setIndex] = useState(0);
  const [failed, setFailed] = useState(() => new Set());
  const total = reel.length;
  const next = useCallback((step = 1) => setIndex(r => (r + step + total) % total), [total]);

  if (!total || failed.size >= total) return null;
  const item = reel[index];
  const onError = () => {
    setFailed(prev => new Set(prev).add(index));
    next();
  };
  return (
    <figure className="tryst-video">
      <video
        key={item.src}
        src={media(item.src)}
        muted
        autoPlay
        playsInline
        preload="metadata"
        onLoadedMetadata={e => { if (item.start) e.currentTarget.currentTime = item.start; }}
        onTimeUpdate={e => { if (item.end && e.currentTarget.currentTime >= item.end) next(); }}
        onEnded={() => next()}
        onError={onError}
        aria-label={`Silent film ${index + 1} of ${total}: ${item.caption}`}
      />
      <figcaption>
        <span className="tryst-reel-nav">
          <button type="button" onClick={() => next(-1)} aria-label="Previous film">‹</button>
          <b>Film {index + 1}/{total}</b>
          <button type="button" onClick={() => next(1)} aria-label="Next film">›</button>
        </span>
        <span className="tryst-reel-cap">{item.caption} <a href={item.page} target="_blank" rel="noopener noreferrer">{item.credit}</a></span>
      </figcaption>
    </figure>
  );
}

// A full-screen photo presentation timed to a historic speech, with silent films alongside.
function Presentation({ show, onClose }) {
  const { slides } = show;
  const [slide, setSlide] = useState(0);
  const [blocked, setBlocked] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [progress, setProgress] = useState(0);
  const [textOpen, setTextOpen] = useState(true);
  const audioRef = useRef(null);
  const manualUntil = useRef(0);

  useEffect(() => {
    const onKey = e => {
      if (e.key === 'Escape') onClose();
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        manualUntil.current = Date.now() + SLIDE_SECONDS * 1000;
        const step = e.key === 'ArrowRight' ? 1 : -1;
        setSlide(s => (s + step + slides.length) % slides.length);
      }
    };
    document.addEventListener('keydown', onKey);
    if (!show.audio) return () => document.removeEventListener('keydown', onKey);
    // `audio` may be one recording or several played back to back; progress spans all of them.
    const tracks = [].concat(show.audio);
    let part = 0;
    const audio = new Audio(media(tracks[0]));
    audioRef.current = audio;
    audio.addEventListener('timeupdate', () => {
      if (!audio.duration) return;
      const ratio = (part + audio.currentTime / audio.duration) / tracks.length;
      setProgress(ratio);
      if (Date.now() > manualUntil.current) setSlide(Math.min(slides.length - 1, Math.floor(ratio * slides.length)));
    });
    audio.addEventListener('play', () => setSpeaking(true));
    audio.addEventListener('pause', () => setSpeaking(false));
    const advance = () => {
      if (part < tracks.length - 1) {
        part += 1;
        audio.src = media(tracks[part]);
        audio.play().catch(() => setBlocked(true));
        return;
      }
      setProgress(1);
      setSpeaking(false);
    };
    audio.addEventListener('ended', advance);
    // A recording that fails to load is skipped so the rest of the speeches still play.
    audio.addEventListener('error', () => { if (audio.getAttribute('src')) advance(); });
    audio.play().catch(() => setBlocked(true));
    return () => { document.removeEventListener('keydown', onKey); audio.pause(); setSpeaking(false); };
  }, [show, slides, onClose]);

  // Without the speech (autoplay blocked, paused or finished) the photographs keep moving on a timer.
  useEffect(() => {
    if (speaking) return undefined;
    const t = setInterval(() => {
      if (Date.now() > manualUntil.current) setSlide(s => (s + 1) % slides.length);
    }, SLIDE_SECONDS * 1000);
    return () => clearInterval(t);
  }, [speaking, slides]);

  const pick = i => { manualUntil.current = Date.now() + SLIDE_SECONDS * 1000; setSlide(i); };
  const current = slides[slide];
  return (
    <div className={`tryst tryst-${show.id}${show.youtube ? ' tryst-has-yt' : ''}`} role="dialog" aria-modal="true" aria-label={show.label}>
      {/* A blurred copy of the current photograph fills the screen; the sharp photograph, the films and the
          text each get their own band so that no caption is ever drawn over a picture or a video. */}
      <div className="tryst-stage" aria-hidden="true">
        <img key={current.file} src={media(current.file)} alt="" className="tryst-backdrop" />
        <div className="tryst-shade" />
      </div>
      <button type="button" className="tryst-close" onClick={onClose} aria-label="Close the presentation">✕</button>
      <header className="tryst-head">
        <p className="tryst-eyebrow">{show.eyebrow}</p>
        <h2>{show.title}{show.hindi && <span className="tryst-hindi" lang="hi">{show.hindi}</span>}</h2>
        {show.speaker && <p className="tryst-speaker">{show.speaker}</p>}
      </header>
      <div className="tryst-main">
        <div className="tryst-frame">
          {slides.map((s, i) => (
            <img key={s.file} src={media(s.file)} alt={i === slide ? s.caption : ''} className={`tryst-slide ${i === slide ? 'on' : ''}`} loading={Math.abs(i - slide) < 2 ? 'eager' : 'lazy'} />
          ))}
        </div>
        <div className="tryst-media">
          <Reel key={show.id} reel={show.reel} />
          {show.youtube && (
            <figure className="tryst-yt">
              <iframe
                src={`https://www.youtube-nocookie.com/embed/${show.youtube}?autoplay=1&rel=0&playsinline=1`}
                title={`Speech: ${show.speaker || show.title}`}
                allow="autoplay; encrypted-media; picture-in-picture"
                allowFullScreen
              />
              <figcaption>
                Speech plays from the official upload. <a href={`https://www.youtube.com/watch?v=${show.youtube}`} target="_blank" rel="noopener noreferrer">Open on YouTube</a>
              </figcaption>
            </figure>
          )}
        </div>
      </div>
      <footer className={`tryst-foot${textOpen ? '' : ' tryst-foot-min'}`}>
        <button type="button" className="tryst-text-toggle" onClick={() => setTextOpen(o => !o)} aria-expanded={textOpen}>
          {textOpen ? 'Hide text ▾' : 'Show text ▴'}
        </button>
        {textOpen && (
          <blockquote>
            {show.quote.map(line => <p key={line}>{line}</p>)}
          </blockquote>
        )}
        {textOpen && show.note && <p className="tryst-note">{show.note}</p>}
        <p className="tryst-caption" role="status">
          <b>{slide + 1}/{slides.length}</b> {current.caption} <a href={current.page} target="_blank" rel="noopener noreferrer">{current.creditLabel || show.photoCredit}</a>
        </p>
        <div className="tryst-thumbs" role="group" aria-label={show.photosLabel}>
          {slides.map((s, i) => (
            <button key={s.file} type="button" className={i === slide ? 'on' : ''} onClick={() => pick(i)} aria-label={`Photo ${i + 1}: ${s.caption}`} aria-current={i === slide ? 'true' : undefined}>
              <img src={media(s.file)} alt="" loading="lazy" />
            </button>
          ))}
        </div>
        {textOpen && show.audioCredit && (
          <p className="tryst-audio-credit">{show.youtube ? 'Speech' : 'Audio'}:{' '}
            {(Array.isArray(show.audioCredit[0]) ? show.audioCredit : [show.audioCredit]).map(([label, url], i) => (
              <span key={url}>{i > 0 && ' · '}<a href={url} target="_blank" rel="noopener noreferrer">{label}</a></span>
            ))}
          </p>
        )}
        {textOpen && show.links?.length > 0 && (
          <ul className="tryst-links">
            {show.links.map(([label, url]) => <li key={url}><a href={url} target="_blank" rel="noopener noreferrer">{label}</a></li>)}
          </ul>
        )}
        {blocked && <button type="button" className="tryst-play" onClick={() => { audioRef.current?.play().then(() => setBlocked(false)).catch(() => {}); }}>▶ Play the speech</button>}
        <div className="tryst-bar" aria-hidden="true"><i style={{ width: `${progress * 100}%` }} /></div>
      </footer>
    </div>
  );
}

// Opens by itself at midnight IST on 15 August, at 08:00 IST on 26 January and at midnight on each war anniversary
// (and on demand from the footer buttons).
export default function TrystMidnight() {
  const [show, setShow] = useState(null);
  const resume = useRef(false);

  useEffect(() => {
    const open = next => {
      if (!next) return;
      setShow(current => {
        if (!current) { resume.current = player.isActive(); player.pause(); }
        return next;
      });
    };
    const openTryst = () => open(TRYST);
    const openWar = e => open(ANNIVERSARIES.find(w => w.id === e.detail));
    window.addEventListener(TRYST_EVENT, openTryst);
    window.addEventListener(WAR_EVENT, openWar);
    const once = (key, fn) => {
      try { if (localStorage.getItem(key)) return; localStorage.setItem(key, '1'); } catch { /* storage blocked */ }
      fn();
    };
    let timer;
    if (!navigator.webdriver) {
      timer = setInterval(() => {
        const year = midnightWindowYear();
        if (year) once(`ij-tryst-${year}`, openTryst);
        const due = anniversaryToday(new Date(), ANNIVERSARIES);
        if (due) once(`ij-war-${due.war.id}-${due.year}`, () => open(due.war));
      }, 1000);
    }
    return () => { window.removeEventListener(TRYST_EVENT, openTryst); window.removeEventListener(WAR_EVENT, openWar); clearInterval(timer); };
  }, []);

  const close = useCallback(() => {
    setShow(null);
    if (resume.current) { resume.current = false; player.startBackground(); }
  }, []);

  return show ? <Presentation key={show.id} show={show} onClose={close} /> : null;
}
export function TrystPreviewButton() {
  const replayAnthem = () => { try { localStorage.removeItem('ij-anthem-played'); } catch { /* ignore */ } window.location.reload(); };
  return (
    <div className="tryst-tests">
    <button type="button" className="tryst-test" onClick={() => window.dispatchEvent(new Event(TRYST_EVENT))}>
      ▶ Preview the 15 August midnight presentation
    </button>
    <button type="button" className="tryst-test" onClick={replayAnthem}>▶ Replay the opening national anthem</button>
    <button type="button" className="tryst-test" onClick={() => window.dispatchEvent(new CustomEvent(WAR_EVENT, { detail: REPUBLIC.id }))}>
      ▶ Preview the 26 January Republic Day presentation
    </button>
    <div className="tryst-war-tests" role="group" aria-label="Preview the war anniversary presentations">
      {WARS.map(w => (
        <button key={w.id} type="button" className="tryst-test" onClick={() => window.dispatchEvent(new CustomEvent(WAR_EVENT, { detail: w.id }))}>
          ▶ {w.short} ({w.dateLabel})
        </button>
      ))}
    </div>
    </div>
  );
}
