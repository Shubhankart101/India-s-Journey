// Instruments synthesised in the browser with the Web Audio API. They are short, play only when the visitor asks,
// and are inspired by Indian temple and devotional sound; they are not recordings.

let context;

function audio() {
  if (typeof window === 'undefined') return null;
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return null;
  if (!context) context = new Ctx();
  if (context.state === 'suspended') context.resume?.();
  return context;
}

function tone(ctx, out, { freq, start = 0, length, gain = 0.2, type = 'sine', attack = 0.01, detune = 0 }) {
  const osc = ctx.createOscillator();
  const amp = ctx.createGain();
  const t0 = ctx.currentTime + start;
  osc.type = type;
  osc.frequency.value = freq;
  osc.detune.value = detune;
  amp.gain.setValueAtTime(0.0001, t0);
  amp.gain.exponentialRampToValueAtTime(gain, t0 + attack);
  amp.gain.exponentialRampToValueAtTime(0.0001, t0 + length);
  osc.connect(amp).connect(out);
  osc.start(t0);
  osc.stop(t0 + length + 0.05);
}

// Inharmonic partials give the metallic ring of a bell or bowl.
const BELL = [1, 2.76, 5.4, 8.93];
const BOWL = [1, 2.71, 5.15];

function ringing(ctx, out, base, partials, length, gain) {
  partials.forEach((ratio, i) => tone(ctx, out, { freq: base * ratio, length: length / (1 + i * 0.6), gain: gain / (1 + i * 0.8), attack: 0.004 }));
}

function drum(ctx, out, start, base, gain) {
  const osc = ctx.createOscillator();
  const amp = ctx.createGain();
  const t0 = ctx.currentTime + start;
  osc.type = 'sine';
  osc.frequency.setValueAtTime(base * 2, t0);
  osc.frequency.exponentialRampToValueAtTime(base, t0 + 0.12);
  amp.gain.setValueAtTime(gain, t0);
  amp.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.5);
  osc.connect(amp).connect(out);
  osc.start(t0);
  osc.stop(t0 + 0.55);
}

export const SOUNDS = [
  {
    id: 'ghanta',
    name: 'Temple bell',
    native: 'घण्टा',
    traditions: ['Hindu', 'Jain'],
    note: 'Rung on entering a mandir to greet the deity and focus the mind.',
    length: 4.2,
    play: (ctx, out) => ringing(ctx, out, 520, BELL, 4, 0.26),
  },
  {
    id: 'shankh',
    name: 'Conch call',
    native: 'शङ्ख',
    traditions: ['Hindu'],
    note: 'Blown to open worship and, in the Mahabharata, to begin the battle of Kurukshetra.',
    length: 3.2,
    play: (ctx, out) => {
      tone(ctx, out, { freq: 233, length: 3, gain: 0.2, type: 'sawtooth', attack: 0.4 });
      tone(ctx, out, { freq: 466, length: 3, gain: 0.07, type: 'triangle', attack: 0.5 });
    },
  },
  {
    id: 'bowl',
    name: 'Singing bowl',
    native: '',
    traditions: ['Buddhist'],
    note: 'Struck and circled to mark the start and end of meditation in Himalayan Buddhist practice.',
    length: 7,
    play: (ctx, out) => ringing(ctx, out, 294, BOWL, 7, 0.3),
  },
  {
    id: 'nagara',
    name: 'Nagara drum',
    native: 'ਨਗਾਰਾ',
    traditions: ['Sikh'],
    note: 'The war drum of the Khalsa, a call to courage and a reminder of the duty to protect the weak.',
    length: 2.4,
    play: (ctx, out) => [0, 0.34, 0.68, 0.9, 1.12, 1.5].forEach((at, i) => drum(ctx, out, at, 92, i === 0 || i === 5 ? 0.9 : 0.6)),
  },
  {
    id: 'tanpura',
    name: 'Tanpura drone',
    native: 'तानपुरा',
    traditions: ['Hindu', 'Buddhist', 'Jain', 'Sikh'],
    note: 'The sustained tonic that anchors raga, bhajan, stavan and gurbani kirtan alike.',
    length: 9,
    play: (ctx, out) => [[130.8, 0], [196, 1.1], [196, 2.2], [65.4, 3.3]].forEach(([freq, at]) => {
      tone(ctx, out, { freq, start: at, length: 4.2, gain: 0.11, type: 'triangle', attack: 0.03 });
      tone(ctx, out, { freq: freq * 2, start: at, length: 3, gain: 0.05, type: 'sine', attack: 0.03, detune: 4 });
    }),
  },
];

let active = null;

export function stopSound() {
  if (!active) return;
  try { active.master.gain.setTargetAtTime(0.0001, active.ctx.currentTime, 0.05); } catch { /* context already closed */ }
  clearTimeout(active.timer);
  active = null;
}

// Returns false when the browser cannot play audio; onEnd runs when the sound finishes on its own.
export function playSound(id, onEnd) {
  const sound = SOUNDS.find(item => item.id === id);
  const ctx = audio();
  if (!sound || !ctx) return false;
  stopSound();
  const master = ctx.createGain();
  master.gain.value = 0.9;
  master.connect(ctx.destination);
  sound.play(ctx, master);
  const timer = setTimeout(() => { if (active?.master === master) active = null; onEnd?.(); }, sound.length * 1000);
  active = { ctx, master, timer };
  return true;
}
