import { useSyncExternalStore } from 'react';
import { MUSIC_TRACKS } from '../data/music.js';
import { assetUrl } from '../config.js';

// One shared <audio> element so the playlist keeps playing while visitors move between pages.
const state = {
  index: 0,
  playing: false,
  shuffle: false,
  repeat: 'all',
  volume: 0.8,
  time: 0,
  duration: 0,
  started: false,
  error: '',
  queue: MUSIC_TRACKS,
  snapshot: null,
};

let audio = null;
const listeners = new Set();

function publish() {
  state.snapshot = { ...state, track: state.queue[state.index] };
  listeners.forEach(fn => fn());
}

function load(index, autoplay) {
  const track = state.queue[index];
  if (!track || !audio) return;
  state.index = index;
  state.error = '';
  audio.src = assetUrl(track.file);
  state.time = 0;
  state.duration = 0;
  if (autoplay) audio.play().catch(() => { state.playing = false; publish(); });
  publish();
}

function nextIndex(step) {
  const n = state.queue.length;
  if (state.shuffle && n > 1) {
    let pick = state.index;
    while (pick === state.index) pick = Math.floor(Math.random() * n);
    return pick;
  }
  return (state.index + step + n) % n;
}

function ensure() {
  if (audio || typeof Audio === 'undefined') return;
  audio = new Audio();
  audio.preload = 'metadata';
  audio.volume = state.volume;
  audio.addEventListener('play', () => { state.playing = true; state.started = true; publish(); });
  audio.addEventListener('pause', () => { state.playing = false; publish(); });
  audio.addEventListener('timeupdate', () => { state.time = audio.currentTime; publish(); });
  audio.addEventListener('loadedmetadata', () => { state.duration = audio.duration || 0; publish(); });
  audio.addEventListener('ended', () => {
    if (state.repeat === 'one') { audio.currentTime = 0; audio.play().catch(() => {}); return; }
    load(nextIndex(1), true);
  });
  audio.addEventListener('error', () => {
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
    if (index !== undefined && index !== state.index) load(index, true);
    else audio.play().catch(() => {});
  },
  pause() { audio?.pause(); },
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
