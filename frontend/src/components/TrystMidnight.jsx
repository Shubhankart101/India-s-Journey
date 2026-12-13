import { useCallback, useEffect, useRef, useState } from 'react';
import { player } from '../audio/musicPlayer.js';
import { assetUrl } from '../config.js';
import { TRYST_AUDIO, TRYST_EVENT, TRYST_QUOTE, TRYST_REEL, TRYST_SLIDES, midnightWindowYear } from '../data/tryst.js';
import './TrystMidnight.css';

const SLIDE_SECONDS = 9;

// Plays the silent reels one after another, honouring each reel's start/end window and skipping any that fail to load.
function TrystReel() {
  const [reel, setReel] = useState(0);
  const [failed, setFailed] = useState(() => new Set());
  const videoRef = useRef(null);
  const total = TRYST_REEL.length;
  const next = useCallback((step = 1) => setReel(r => (r + step + total) % total), [total]);

  if (failed.size >= total) return null;
  const item = TRYST_REEL[reel];
  const onError = () => {
    setFailed(prev => new Set(prev).add(reel));
    next();
  };
  return (
    <figure className="tryst-video">
      <video
        key={item.src}
        ref={videoRef}
        src={/^https?:/.test(item.src) ? item.src : assetUrl(item.src)}
        muted
        autoPlay
        playsInline
        preload="metadata"
        onLoadedMetadata={e => { if (item.start) e.currentTarget.currentTime = item.start; }}
        onTimeUpdate={e => { if (item.end && e.currentTarget.currentTime >= item.end) next(); }}
        onEnded={() => next()}
        onError={onError}
        aria-label={`Silent film ${reel + 1} of ${total}: ${item.caption}`}
      />
      <figcaption>
        <span className="tryst-reel-nav">
          <button type="button" onClick={() => next(-1)} aria-label="Previous film">‹</button>
          <b>Film {reel + 1}/{total}</b>
          <button type="button" onClick={() => next(1)} aria-label="Next film">›</button>
        </span>
        <span className="tryst-reel-cap">{item.caption} <a href={item.page} target="_blank" rel="noopener noreferrer">{item.credit}</a></span>
      </figcaption>
    </figure>
  );
}

// Opens by itself at midnight IST on 15 August (and on demand from the footer button).
export default function TrystMidnight() {
  const [open, setOpen] = useState(false);
  const [slide, setSlide] = useState(0);
  const [blocked, setBlocked] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [progress, setProgress] = useState(0);
  const audioRef = useRef(null);
  const resume = useRef(false);
  const manualUntil = useRef(0);

  useEffect(() => {
    const show = () => { setSlide(0); setProgress(0); setBlocked(false); setOpen(true); };
    window.addEventListener(TRYST_EVENT, show);
    let timer;
    if (!navigator.webdriver) {
      timer = setInterval(() => {
        const year = midnightWindowYear();
        if (!year) return;
        const key = `ij-tryst-${year}`;
        try { if (localStorage.getItem(key)) return; localStorage.setItem(key, '1'); } catch { /* storage blocked */ }
        show();
      }, 1000);
    }
    return () => { window.removeEventListener(TRYST_EVENT, show); clearInterval(timer); };
  }, []);

  const close = useCallback(() => {
    audioRef.current?.pause();
    setOpen(false);
    if (resume.current) { resume.current = false; player.startBackground(); }
  }, []);

  useEffect(() => {
    if (!open) return undefined;
    resume.current = player.getSnapshot().playing;
    player.pause();
    const audio = new Audio(assetUrl(TRYST_AUDIO));
    audioRef.current = audio;
    audio.addEventListener('timeupdate', () => {
      if (!audio.duration) return;
      const ratio = audio.currentTime / audio.duration;
      setProgress(ratio);
      if (Date.now() > manualUntil.current) setSlide(Math.min(TRYST_SLIDES.length - 1, Math.floor(ratio * TRYST_SLIDES.length)));
    });
    audio.addEventListener('play', () => setSpeaking(true));
    audio.addEventListener('pause', () => setSpeaking(false));
    audio.addEventListener('ended', () => { setProgress(1); setSpeaking(false); });
    audio.play().catch(() => setBlocked(true));
    const onKey = e => {
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        manualUntil.current = Date.now() + SLIDE_SECONDS * 1000;
        const step = e.key === 'ArrowRight' ? 1 : -1;
        setSlide(s => (s + step + TRYST_SLIDES.length) % TRYST_SLIDES.length);
      }
    };
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('keydown', onKey); audio.pause(); setSpeaking(false); };
  }, [open, close]);

  // Without the speech (autoplay blocked, paused or finished) the photographs keep moving on a timer.
  useEffect(() => {
    if (!open || speaking) return undefined;
    const t = setInterval(() => {
      if (Date.now() > manualUntil.current) setSlide(s => (s + 1) % TRYST_SLIDES.length);
    }, SLIDE_SECONDS * 1000);
    return () => clearInterval(t);
  }, [open, speaking]);

  const pick = i => { manualUntil.current = Date.now() + SLIDE_SECONDS * 1000; setSlide(i); };

  if (!open) return null;
  const current = TRYST_SLIDES[slide];
  return (
    <div className="tryst" role="dialog" aria-modal="true" aria-label="Tryst with Destiny, midnight of 14 to 15 August 1947">
      <div className="tryst-stage">
        {TRYST_SLIDES.map((s, i) => (
          <img key={s.file} src={assetUrl(s.file)} alt={i === slide ? s.caption : ''} className={`tryst-slide ${i === slide ? 'on' : ''}`} loading={Math.abs(i - slide) < 2 ? 'eager' : 'lazy'} />
        ))}
        <div className="tryst-shade" />
      </div>
      <button type="button" className="tryst-close" onClick={close} aria-label="Close the presentation">✕</button>
      <header className="tryst-head">
        <p className="tryst-eyebrow">14-15 August 1947 · 00:00 · Parliament House, New Delhi</p>
        <h2>A Tryst with Destiny</h2>
      </header>
      <TrystReel />
      <footer className="tryst-foot">
        <blockquote>
          {TRYST_QUOTE.map(line => <p key={line}>{line}</p>)}
        </blockquote>
        <p className="tryst-caption" role="status">
          <b>{slide + 1}/{TRYST_SLIDES.length}</b> {current.caption} <a href={current.page} target="_blank" rel="noopener noreferrer">Photo credit (public domain)</a>
        </p>
        <div className="tryst-thumbs" role="group" aria-label="Photographs from 14-15 August 1947">
          {TRYST_SLIDES.map((s, i) => (
            <button key={s.file} type="button" className={i === slide ? 'on' : ''} onClick={() => pick(i)} aria-label={`Photo ${i + 1}: ${s.caption}`} aria-current={i === slide ? 'true' : undefined}>
              <img src={assetUrl(s.file)} alt="" loading="lazy" />
            </button>
          ))}
        </div>
        {blocked && <button type="button" className="tryst-play" onClick={() => { audioRef.current?.play().then(() => setBlocked(false)).catch(() => {}); }}>▶ Play the speech</button>}
        <div className="tryst-bar" aria-hidden="true"><i style={{ width: `${progress * 100}%` }} /></div>
      </footer>
    </div>
  );
}
export function TrystPreviewButton() {
  const replayAnthem = () => { try { localStorage.removeItem('ij-anthem-played'); } catch { /* ignore */ } window.location.reload(); };
  return (
    <div className="tryst-tests">
    <button type="button" className="tryst-test" onClick={() => window.dispatchEvent(new Event(TRYST_EVENT))}>
      ▶ Preview the 15 August midnight presentation
    </button>
    <button type="button" className="tryst-test" onClick={replayAnthem}>▶ Replay the opening national anthem</button>
    </div>
  );
}
