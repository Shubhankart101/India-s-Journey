import { useSyncExternalStore } from 'react';
import { BAND_INDICES, MUSIC_TRACKS } from '../data/music.js';
import { assetUrl } from '../config.js';

// One shared <audio> element so the playlist keeps playing while visitors move between pages.
const state = {
  index: 0,
  playing: false,
  shuffle: false,
  repeat: 'all',
  volume: 0.6,
  time: 0,
  duration: 0,
  started: false,
  error: '',
  queue: MUSIC_TRACKS,
  mode: 'all',
  snapshot: null,
};
const setMode = m => { state.mode = m; };

const SWAP_MS = 1700;
let audio = null;
const listeners = new Set();

function publish() {
  state.snapshot = { ...state, track: state.queue[state.index] };
  listeners.forEach(fn => fn());
}

const reduced = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
let swapTimer = null;
let retries = 0;
let stallTimer = null;

// A new record is lowered onto the turntable first; the music starts once it has settled.
function load(index, autoplay) {
  const track = state.queue[index];
  if (!track || !audio) return;
  state.index = index;
  state.error = '';
  retries = 0;
  audio.src = assetUrl(track.file);
  state.time = 0;
  state.duration = 0;
  clearTimeout(swapTimer);
  if (autoplay) {
    const begin = () => { state.changing = false; audio.play().catch(() => { state.playing = false; publish(); }); publish(); };
    if (reduced()) begin();
    else { state.changing = true; state.playing = false; swapTimer = setTimeout(begin, SWAP_MS); }
  } else state.changing = false;
  publish();
}
// In background mode the queue is limited to the armed forces band recordings.
function nextIndex(step) {
  const pool = state.mode === 'bands' && BAND_INDICES.length ? BAND_INDICES : null;
  const n = pool ? pool.length : state.queue.length;
  const at = pool ? Math.max(0, pool.indexOf(state.index)) : state.index;
  const map = i => (pool ? pool[i] : i);
  if (state.shuffle && n > 1) {
    let pick = at;
    while (pick === at) pick = Math.floor(Math.random() * n);
    return map(pick);
  }
  if (pool && !pool.includes(state.index)) return pool[0];
  return map((at + step + n) % n);
}

function ensure() {
  if (audio || typeof Audio === 'undefined') return;
  audio = new Audio();
  audio.preload = 'auto';
  audio.volume = state.volume;
  audio.addEventListener('play', () => { state.playing = true; state.started = true; publish(); });
  audio.addEventListener('pause', () => { state.playing = false; publish(); });
  audio.addEventListener('timeupdate', () => { state.time = audio.currentTime; publish(); });
  audio.addEventListener('loadedmetadata', () => { state.duration = audio.duration || 0; publish(); });
  audio.addEventListener('ended', () => {
    if (state.repeat === 'one') { audio.currentTime = 0; audio.play().catch(() => {}); return; }
    load(nextIndex(1), true);
  });
  // A network drop mid-song should resume from where it stopped instead of cutting the song short.
  const recover = () => {
    clearTimeout(stallTimer);
    stallTimer = setTimeout(() => {
      if (!state.playing || audio.ended || retries >= 3) return;
      retries += 1;
      const at = audio.currentTime;
      audio.load();
      audio.addEventListener('loadedmetadata', () => { audio.currentTime = at; audio.play().catch(() => {}); }, { once: true });
    }, 8000);
  };
  audio.addEventListener('stalled', recover);
  audio.addEventListener('waiting', recover);
  audio.addEventListener('playing', () => clearTimeout(stallTimer));
  audio.addEventListener('error', () => {
    if (retries < 2) {
      retries += 1;
      const at = audio.currentTime;
      setTimeout(() => {
        audio.load();
        audio.addEventListener('loadedmetadata', () => { audio.currentTime = at; if (state.playing || state.started) audio.play().catch(() => {}); }, { once: true });
      }, 1000);
      return;
    }
    state.error = `Could not play "${state.queue[state.index]?.title}". Skipping to the next track.`;
    publish();
    if (state.queue.length > 1) setTimeout(() => load(nextIndex(1), true), 1200);
  });
  state.snapshot = null;
  load(0, false);
}

export const player = {
  subscribe(fn) { listeners.add(fn); ensure(); return () => listeners.delete(fn); },
  getSnapshot() { if (!state.snapshot) publish(); return state.snapshot; },
  play(index) {
    ensure();
    if (state.changing && index === undefined) return;
    if (index !== undefined || !state.started) setMode('all');
    if (index !== undefined && index !== state.index) load(index, true);
    else if (!state.started) load(state.index, true);
    else audio.play().catch(() => {});
  },
  pause() { clearTimeout(swapTimer); state.changing = false; audio?.pause(); publish(); },
  startBackground() {
    ensure();
    if (!audio) return;
    state.volume = Math.min(state.volume, 0.5);
    audio.volume = state.volume;
    const onBand = BAND_INDICES.includes(state.index);
    if (!state.started) setMode('bands');
    if (state.mode === 'bands' && (!state.started || !onBand)) load(onBand ? state.index : BAND_INDICES[0], true);
    else audio.play().catch(() => {});
  },
  toggle() { if (state.playing) player.pause(); else player.play(); },
  next() { ensure(); load(nextIndex(1), true); },
  prev() {
    ensure();
    if (audio.currentTime > 4) { audio.currentTime = 0; return; }
    load(nextIndex(-1), true);
  },
  seek(seconds) { if (audio && Number.isFinite(seconds)) { audio.currentTime = seconds; } },
  setVolume(v) { state.volume = v; if (audio) audio.volume = v; publish(); },
  toggleShuffle() { state.shuffle = !state.shuffle; publish(); },
  cycleRepeat() { state.repeat = state.repeat === 'all' ? 'one' : 'all'; publish(); },
};

export function usePlayer() {
  return useSyncExternalStore(player.subscribe, player.getSnapshot, player.getSnapshot);
}
