import { useCallback, useEffect, useRef, useState } from 'react';
import { player } from '../audio/musicPlayer.js';
import { assetUrl } from '../config.js';
import { TRYST_AUDIO, TRYST_EVENT, TRYST_QUOTE, TRYST_SLIDES, TRYST_VIDEO, TRYST_VIDEO_PAGE, midnightWindowYear } from '../data/tryst.js';
import './TrystMidnight.css';

// Opens by itself at midnight IST on 15 August (and on demand from the footer button).
export default function TrystMidnight() {
  const [open, setOpen] = useState(false);
  const [slide, setSlide] = useState(0);
  const [blocked, setBlocked] = useState(false);
  const [videoOk, setVideoOk] = useState(true);
  const [progress, setProgress] = useState(0);
  const audioRef = useRef(null);
  const resume = useRef(false);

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
      setSlide(Math.min(TRYST_SLIDES.length - 1, Math.floor(ratio * TRYST_SLIDES.length)));
    });
    audio.addEventListener('ended', () => setProgress(1));
    audio.play().catch(() => setBlocked(true));
    const onKey = e => { if (e.key === 'Escape') close(); };
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('keydown', onKey); audio.pause(); };
  }, [open, close]);

  if (!open) return null;
  const current = TRYST_SLIDES[slide];
  return (
    <div className="tryst" role="dialog" aria-modal="true" aria-label="Tryst with Destiny, midnight of 14 to 15 August 1947">
      <div className="tryst-stage">
        {TRYST_SLIDES.map((s, i) => (
          <img key={s.file} src={assetUrl(s.file)} alt={i === slide ? s.caption : ''} className={`tryst-slide ${i === slide ? 'on' : ''}`} loading={i < 2 ? 'eager' : 'lazy'} />
        ))}
        <div className="tryst-shade" />
      </div>
      <button type="button" className="tryst-close" onClick={close} aria-label="Close the presentation">✕</button>
      <header className="tryst-head">
        <p className="tryst-eyebrow">14-15 August 1947 · 00:00 · Parliament House, New Delhi</p>
        <h2>A Tryst with Destiny</h2>
      </header>
      {videoOk && (
        <figure className="tryst-video">
          <video src={TRYST_VIDEO} muted loop autoPlay playsInline preload="metadata" onError={() => setVideoOk(false)} aria-label="Silent footage of the speech" />
          <figcaption>Silent footage · <a href={TRYST_VIDEO_PAGE} target="_blank" rel="noopener noreferrer">Internet Archive</a></figcaption>
        </figure>
      )}
      <footer className="tryst-foot">
        <blockquote>
          {TRYST_QUOTE.map(line => <p key={line}>{line}</p>)}
        </blockquote>
        <p className="tryst-caption" role="status">{current.caption} <a href={current.page} target="_blank" rel="noopener noreferrer">Photo credit (public domain)</a></p>
        {blocked && <button type="button" className="tryst-play" onClick={() => { audioRef.current?.play().then(() => setBlocked(false)); }}>▶ Play the speech</button>}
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
