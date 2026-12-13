import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { backgroundEnabled } from '../audio/backgroundMusic.js';
import { player, usePlayer } from '../audio/musicPlayer.js';

// Keeps the playlist controllable from every page once it has been started.
export default function MiniPlayer() {
  const p = usePlayer();
  const { pathname } = useLocation();

  // Background music begins once the opening anthem has finished (the browser may still block it until a tap).
  useEffect(() => {
    const begin = () => { if (backgroundEnabled()) player.startBackground(); };
    if (window.__ijAnthemDone) begin();
    window.addEventListener('ij-anthem-done', begin);
    return () => window.removeEventListener('ij-anthem-done', begin);
  }, []);

  if (!p.started || pathname.startsWith('/music')) return null;
  return (
    <div className="mini-player" role="region" aria-label="Music player">
      <button type="button" onClick={() => player.toggle()} aria-label={p.playing || p.changing ? 'Pause music' : 'Play music'}>{p.playing || p.changing ? '⏸' : '▶'}</button>
      <Link to="/music"><strong>{p.mode === 'bands' ? 'Armed Forces Bands' : "India's Music"}</strong><span>{p.track.title}</span></Link>
      <button type="button" className="mini-next" onClick={() => player.next()} aria-label="Next song">⏭</button>
    </div>
  );
}
