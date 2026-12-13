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
  changing: false,
  snapshot: null,
};
// Indices the user is browsing (a playlist tab); "next" stays within them.
let userPool = null;
const setMode = m => { state.mode = m; };

const SWAP_MS = 1700;
let audio = null;
const listeners = new Set();

function publish() {
  state.snapshot = { ...state, track: state.queue[state.index] };
  syncMediaSession();
  listeners.forEach(fn => fn());
}

const finite = n => (Number.isFinite(n) && n > 0 ? n : 0);

// Lock-screen, headset and keyboard media keys.
let sessionTrack = null;
function syncMediaSession() {
  const ms = typeof navigator !== 'undefined' ? navigator.mediaSession : null;
  if (!ms) return;
  const track = state.queue[state.index];
  if (track && track !== sessionTrack && typeof window.MediaMetadata === 'function') {
    sessionTrack = track;
    ms.metadata = new window.MediaMetadata({ title: track.title, artist: track.artist || '', album: "India's Music" });
  }
  ms.playbackState = state.playing ? 'playing' : 'paused';
}

function bindMediaKeys() {
  const ms = typeof navigator !== 'undefined' ? navigator.mediaSession : null;
  if (!ms?.setActionHandler) return;
  const on = (action, fn) => { try { ms.setActionHandler(action, fn); } catch { /* unsupported action */ } };
  on('play', () => player.play());
  on('pause', () => player.pause());
  on('nexttrack', () => player.next());
  on('previoustrack', () => player.prev());
  on('seekto', d => player.seek(d.seekTime));
}

const reduced = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
let swapTimer = null;
let retries = 0;
let stallTimer = null;

// Tracks with a `youtube` id stream through the YouTube IFrame player, shown in a small visible card.
let yt = null;
let ytReady = false;
let ytPending = null;
let ytApi = null;
let ytPoll = null;
let dock = null;
const isYt = () => Boolean(state.queue[state.index]?.youtube);

function loadYtApi() {
  if (ytApi) return ytApi;
  ytApi = new Promise(resolve => {
    if (window.YT?.Player) { resolve(window.YT); return; }
    const prev = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = () => { prev?.(); resolve(window.YT); };
    const s = document.createElement('script');
    s.src = 'https://www.youtube.com/iframe_api';
    s.async = true;
    document.head.appendChild(s);
  });
  return ytApi;
}

function ensureDock() {
  if (dock || typeof document === 'undefined') return dock;
  dock = document.createElement('aside');
  dock.className = 'yt-dock';
  dock.setAttribute('aria-label', 'YouTube player for the current track');
  dock.hidden = true;
  dock.innerHTML = '<p class="yt-dock-title"></p><div class="yt-dock-frame"><div id="ij-yt-frame"></div></div>';
  document.body.appendChild(dock);
  return dock;
}

function showDock(track) {
  const d = ensureDock();
  if (!d) return;
  d.hidden = !track;
  if (track) d.querySelector('.yt-dock-title').textContent = `▶ ${track.title} · via YouTube`;
}

function ytStop() {
  clearInterval(ytPoll);
  ytPending = null;
  try { yt?.pauseVideo?.(); } catch { /* player not ready */ }
  showDock(null);
}

function onYtState(e) {
  const S = window.YT?.PlayerState || {};
  if (e.data === S.PLAYING) {
    state.playing = true; state.started = true; state.changing = false;
    clearInterval(ytPoll);
    ytPoll = setInterval(() => { state.time = finite(yt.getCurrentTime?.()); state.duration = finite(yt.getDuration?.()); publish(); }, 500);
  } else if (e.data === S.PAUSED) {
    state.playing = false; clearInterval(ytPoll);
  } else if (e.data === S.ENDED) {
    clearInterval(ytPoll);
    if (state.repeat === 'one') { yt.seekTo(0); yt.playVideo(); return; }
    load(nextIndex(1), true);
    return;
  }
  publish();
}

function ytCue(track, autoplay) {
  if (!ytReady) { ytPending = { track, autoplay }; return; }
  ytPending = null;
  yt.setVolume(Math.round(state.volume * 100));
  if (autoplay) yt.loadVideoById(track.youtube);
  else yt.cueVideoById(track.youtube);
}

function ytLoad(track, autoplay) {
  showDock(track);
  loadYtApi().then(YT => {
    if (state.queue[state.index] !== track) return;
    if (!yt) {
      yt = new YT.Player('ij-yt-frame', {
        width: 320, height: 180,
        playerVars: { playsinline: 1, rel: 0 },
        events: {
          onReady: () => { ytReady = true; if (ytPending) ytCue(ytPending.track, ytPending.autoplay); },
          onStateChange: onYtState,
          onError: () => {
            const current = state.queue[state.index];
            if (!current?.youtube) return;
            state.error = `Could not play "${current.title}" on YouTube. Skipping to the next track.`;
            publish();
            setTimeout(() => { if (state.queue[state.index] === current) load(nextIndex(1), true); }, 1200);
          },
        },
      });
    }
    ytCue(track, autoplay);
  });
}

// A new record is lowered onto the turntable first; the music starts once it has settled.
function load(index, autoplay) {
  const track = state.queue[index];
  if (!track || !audio) return;
  state.index = index;
  state.error = '';
  retries = 0;
  state.time = 0;
  state.duration = 0;
  clearTimeout(swapTimer);
  if (track.youtube) {
    audio.pause();
    audio.removeAttribute('src');
    state.changing = false;
    ytLoad(track, autoplay);
    publish();
    return;
  }
  ytStop();
  audio.src = assetUrl(track.file);
  if (autoplay) {
    const begin = () => { state.changing = false; audio.play().catch(() => { state.playing = false; publish(); }); publish(); };
    if (reduced()) begin();
    else { state.changing = true; state.playing = false; swapTimer = setTimeout(begin, SWAP_MS); }
  } else state.changing = false;
  publish();
}
// In background mode the queue is limited to the armed forces band recordings; otherwise to the tab being browsed.
function nextIndex(step) {
  const bands = state.mode === 'bands' && BAND_INDICES.length ? BAND_INDICES : null;
  const pool = bands || (userPool?.length ? userPool : null);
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
  audio.addEventListener('timeupdate', () => { state.time = finite(audio.currentTime); publish(); });
  audio.addEventListener('loadedmetadata', () => { state.duration = finite(audio.duration); publish(); });
  audio.addEventListener('durationchange', () => { state.duration = finite(audio.duration); publish(); });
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
    if (isYt()) return;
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
  bindMediaKeys();
  load(0, false);
}

export const player = {
  subscribe(fn) { listeners.add(fn); ensure(); return () => listeners.delete(fn); },
  getSnapshot() { if (!state.snapshot) publish(); return state.snapshot; },
  // `pool` is the list of track indices currently on screen, so next/previous stay inside that tab.
  play(index, pool) {
    ensure();
    if (pool !== undefined) userPool = pool && pool.length ? pool : null;
    if (state.changing && index === undefined) return;
    if (index !== undefined || !state.started) setMode('all');
    if (index !== undefined && index !== state.index) load(index, true);
    else if (!state.started) load(state.index, true);
    else if (isYt()) yt?.playVideo?.();
    else audio.play().catch(() => {});
  },
  pause() { clearTimeout(swapTimer); state.changing = false; if (ytPending) ytPending.autoplay = false; if (isYt()) { try { yt?.pauseVideo?.(); } catch { /* not ready */ } state.playing = false; } audio?.pause(); publish(); },
  // True while music is playing or a record is being lowered and about to play.
  isActive() { return state.playing || state.changing; },
  startBackground() {
    ensure();
    if (!audio) return;
    state.volume = Math.min(state.volume, 0.5);
    audio.volume = state.volume;
    try { yt?.setVolume?.(Math.round(state.volume * 100)); } catch { /* not ready */ }
    publish();
    const onBand = BAND_INDICES.includes(state.index);
    if (!state.started) setMode('bands');
    if (state.mode === 'bands' && (!state.started || !onBand)) load(onBand ? state.index : BAND_INDICES[0], true);
    else if (isYt()) yt?.playVideo?.();
    else audio.play().catch(() => {});
  },
  toggle() { if (state.playing || state.changing) player.pause(); else player.play(); },
  next() { ensure(); load(nextIndex(1), true); },
  prev() {
    ensure();
    const at = isYt() ? state.time : audio.currentTime;
    if (at > 4) { player.seek(0); return; }
    load(nextIndex(-1), true);
  },
  seek(seconds) {
    if (!Number.isFinite(seconds)) return;
    const t = Math.max(0, state.duration ? Math.min(seconds, state.duration - 0.5) : seconds);
    if (isYt()) { try { yt?.seekTo?.(t, true); } catch { /* not ready */ } return; }
    if (audio) { audio.currentTime = t; state.time = t; publish(); }
  },
  setVolume(v) { state.volume = v; if (audio) audio.volume = v; try { yt?.setVolume?.(Math.round(v * 100)); } catch { /* not ready */ } publish(); },
  toggleShuffle() { state.shuffle = !state.shuffle; publish(); },
  cycleRepeat() { state.repeat = state.repeat === 'all' ? 'one' : 'all'; publish(); },
};

export function usePlayer() {
  return useSyncExternalStore(player.subscribe, player.getSnapshot, player.getSnapshot);
}
