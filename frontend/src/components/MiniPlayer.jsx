import { Link, useLocation } from 'react-router-dom';
import { player, usePlayer } from '../audio/musicPlayer.js';

// Keeps the playlist controllable from every page once it has been started.
export default function MiniPlayer() {
  const p = usePlayer();
  const { pathname } = useLocation();
  if (!p.started || pathname.startsWith('/music')) return null;
  return (
    <div className="mini-player" role="region" aria-label="Music player">
      <button type="button" onClick={() => player.toggle()} aria-label={p.playing ? 'Pause music' : 'Play music'}>{p.playing ? '⏸' : '▶'}</button>
      <Link to="/music"><strong>India's Music</strong><span>{p.track.title}</span></Link>
      <button type="button" className="mini-next" onClick={() => player.next()} aria-label="Next song">⏭</button>
    </div>
  );
}
