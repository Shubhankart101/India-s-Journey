import { useMemo, useState } from 'react';
import ArtBackdrop from '../components/ArtBackdrop.jsx';
import Thanks from '../components/Thanks.jsx';
import { MUSIC_ERAS, MUSIC_GROUPS, MUSIC_TRACKS, groupLabel } from '../data/music.js';
import VinylPlayer from '../components/VinylPlayer.jsx';
import { player, usePlayer } from '../audio/musicPlayer.js';
import { backgroundEnabled, setBackgroundEnabled } from '../audio/backgroundMusic.js';
import { assetUrl } from '../config.js';
import { useDocumentTitle } from '../hooks.js';
import './Music.css';

export function fmtTime(s) {
  if (!Number.isFinite(s) || s <= 0) return '0:00';
  return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
}

export default function Music() {
  useDocumentTitle("India's Music");
  const p = usePlayer();
  const [group, setGroup] = useState('All');
  const [era, setEra] = useState('Any era');
  const [bg, setBg] = useState(backgroundEnabled());
  const visible = useMemo(
    () => MUSIC_TRACKS.map((t, i) => ({ t, i })).filter(({ t }) => (group === 'All' || t.group === group) && (era === 'Any era' || t.era === era)),
    [group, era],
  );
  const { track } = p;
  const on = p.playing || p.changing;
  const pool = useMemo(() => visible.map(v => v.i), [visible]);

  return (
    <>
      <ArtBackdrop />
      <section className="music-hero">
        <div className="music-hero-text">
          <p className="eyebrow">India's Music · सङ्गीतम्</p>
          <h1>Songs of the nation</h1>
          <p className="muted">
            National songs, patriotic classics, the marches of the Indian National Army, the bands of the Indian Armed Forces and the sung songs of the Navy and Air Force, played as a looping playlist. Press play and keep browsing; the music continues in the corner of every page. Tracks marked "via YouTube" stream from the official uploads in a small player card.
          </p>
          <div className="music-hero-actions">
            <button type="button" className="btn btn-primary" onClick={() => player.play(p.started || on ? undefined : pool[0], pool)}>{on ? 'Playing' : '▶ Play the playlist'}</button>
            <button type="button" className="btn btn-secondary" onClick={() => player.toggleShuffle()} aria-pressed={p.shuffle}>Shuffle {p.shuffle ? 'on' : 'off'}</button>
            <button type="button" className="btn btn-secondary" onClick={() => player.cycleRepeat()}>Repeat {p.repeat === 'one' ? 'one song' : 'whole playlist'}</button>
          </div>
          <label className="music-bg-toggle">
            <input type="checkbox" checked={bg} onChange={e => { setBg(e.target.checked); setBackgroundEnabled(e.target.checked); }} />
            Play armed forces band music (Army, Navy and Air Force bands) quietly in the background of the whole site after the opening anthem
          </label>
          {p.mode === 'bands' && p.started && <p className="music-bg-note muted">Now in background mode: only the Armed Forces Bands recordings play. Pick any song below to play the full playlist.</p>}
        </div>
        <div className="music-deck">
          <VinylPlayer track={track} index={p.index} playing={p.playing} changing={p.changing} />
          <img className="music-flag-gif" src={assetUrl('flag/india-flag.gif')} alt="The Indian national flag waving" width="96" height="69" decoding="async" />
        </div>
      </section>

      <section className="music-player" aria-label="Music player">
        <div className="music-now">
          <div className="music-now-meta">
            <strong>{track.title}</strong>
            {track.hindi && <span lang="hi">{track.hindi}</span>}
            <small>{track.artist}{track.year ? ` · ${track.year}` : ''}</small>
          </div>
        </div>
        <div className="music-controls">
          <button type="button" onClick={() => player.prev()} aria-label="Previous song">⏮</button>
          <button type="button" className="music-main" onClick={() => player.toggle()} aria-label={on ? 'Pause' : 'Play'}>{on ? '⏸' : '▶'}</button>
          <button type="button" onClick={() => player.next()} aria-label="Next song">⏭</button>
        </div>
        <div className="music-seek">
          <span>{fmtTime(p.time)}</span>
          <input type="range" min="0" max={Math.max(p.duration, 1)} step="1" value={Math.min(p.time, p.duration || 0)} disabled={!p.duration} onChange={e => player.seek(Number(e.target.value))} aria-label="Seek" />
          <span>{fmtTime(p.duration)}</span>
        </div>
        <label className="music-volume">Volume
          <input type="range" min="0" max="1" step="0.05" value={p.volume} onChange={e => player.setVolume(Number(e.target.value))} />
        </label>
        {p.error && <p className="music-error" role="status">{p.error}</p>}
      </section>

      <section className="music-list-wrap">
        <div className="music-tabs" role="tablist" aria-label="Playlist sections">
          {MUSIC_GROUPS.map(g => (
            <button key={g} type="button" role="tab" aria-selected={group === g} className={group === g ? 'active' : ''} onClick={() => setGroup(g)}>
              {groupLabel(g)}
            </button>
          ))}
        </div>
        <div className="music-tabs music-eras" role="tablist" aria-label="Era">
          {MUSIC_ERAS.map(e => (
            <button key={e} type="button" role="tab" aria-selected={era === e} className={era === e ? 'active' : ''} onClick={() => setEra(e)}>{e}</button>
          ))}
          <span className="music-count">{visible.length} of {MUSIC_TRACKS.length} songs</span>
        </div>
        <ol className="music-list">
          {visible.map(({ t, i }) => (
            <li key={t.id} className={i === p.index ? 'current' : ''}>
              <button type="button" className="music-row" onClick={() => (i === p.index && on ? player.pause() : player.play(i, pool))} aria-label={`${i === p.index && on ? 'Pause' : 'Play'} ${t.title}`}>
                <span className="music-row-icon" aria-hidden="true">{i === p.index && on ? '⏸' : '▶'}</span>
                <span className="music-row-text">
                  <strong>{t.title} {t.hindi && <em lang="hi">{t.hindi}</em>}</strong>
                  <small>{t.artist}{t.year ? ` · ${t.year}` : ''}{t.youtube ? ' · via YouTube' : ''}</small>
                </span>
              </button>
              <details className="music-credit">
                <summary>About &amp; copyright</summary>
                <p>{t.note}</p>
                <p><b>Source:</b> <a href={t.source[1]} target="_blank" rel="noopener noreferrer">{t.source[0]}</a></p>
                <p><b>Rights:</b> {t.rights}</p>
              </details>
            </li>
          ))}
        </ol>
        <p className="muted music-foot">
          Recordings are hosted from Wikimedia Commons and the Internet Archive, or streamed from official YouTube uploads (Indian Army, Navy, Air Force and Sansad TV) through YouTube's embedded player, and remain the property of their respective rights holders. They are played here for educational listening; if you hold the rights and want a track removed, please contact us. All sources are listed on the Sources page.
        </p>
      </section>
      <Thanks />
    </>
  );
}
