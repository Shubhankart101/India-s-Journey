import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { FaithsShowcase } from '../components/Heritage.jsx';
import { SacredSounds } from '../components/SacredSounds.jsx';
import { SOUNDS } from '../audio/sacredSounds.js';
import { VERSES } from '../scripture.js';

function fakeAudioContext() {
  const param = () => ({ value: 0, setValueAtTime: vi.fn(), exponentialRampToValueAtTime: vi.fn(), setTargetAtTime: vi.fn() });
  const node = () => ({ connect: vi.fn(function connect(next) { return next; }), start: vi.fn(), stop: vi.fn() });
  const created = { oscillators: 0 };
  class Ctx {
    constructor() { this.currentTime = 0; this.state = 'running'; this.destination = {}; }
    createOscillator() { created.oscillators += 1; return { ...node(), frequency: param(), detune: param() }; }
    createGain() { return { ...node(), gain: param() }; }
  }
  return { Ctx, created };
}

describe('Verses in each faith panel', () => {
  it('steps through that tradition\'s verses', async () => {
    render(<MemoryRouter><FaithsShowcase /></MemoryRouter>);
    const sikh = VERSES.filter(verse => verse.tradition === 'Sikh');
    await userEvent.click(screen.getByRole('tab', { name: /Sikh/ }));
    const panel = screen.getByRole('tabpanel');
    expect(within(panel).getByText(`1 of ${sikh.length}`)).toBeInTheDocument();
    expect(within(panel).getByText(sikh[0].source)).toBeInTheDocument();
    await userEvent.click(within(panel).getByRole('button', { name: 'Next verse' }));
    expect(within(panel).getByText(sikh[1].source)).toBeInTheDocument();
    await userEvent.click(within(panel).getByRole('button', { name: 'Previous verse' }));
    await userEvent.click(within(panel).getByRole('button', { name: 'Previous verse' }));
    expect(within(panel).getByText(`${sikh.length} of ${sikh.length}`)).toBeInTheDocument();
  });
});

describe('Sacred sounds', () => {
  let created;
  beforeEach(() => {
    const fake = fakeAudioContext();
    created = fake.created;
    window.AudioContext = fake.Ctx;
  });
  afterEach(() => { delete window.AudioContext; });

  it('plays only on request, toggles to stop, and filters by tradition', async () => {
    render(<SacredSounds />);
    expect(created.oscillators).toBe(0);
    await userEvent.click(screen.getByRole('button', { name: 'Play Temple bell' }));
    expect(created.oscillators).toBeGreaterThan(0);
    expect(screen.getByRole('button', { name: 'Stop Temple bell' })).toHaveAttribute('aria-pressed', 'true');
    await userEvent.click(screen.getByRole('button', { name: 'Stop Temple bell' }));
    expect(screen.getByRole('button', { name: 'Play Temple bell' })).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Sikh' }));
    expect(screen.getByRole('button', { name: 'Play Nagara drum' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Play Temple bell' })).not.toBeInTheDocument();
  });

  it('reports when the browser has no audio support', async () => {
    delete window.AudioContext;
    render(<SacredSounds />);
    await userEvent.click(screen.getByRole('button', { name: 'Play Singing bowl' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not play audio/);
  });

  it('covers every tradition', () => {
    for (const name of ['Hindu', 'Buddhist', 'Jain', 'Sikh']) expect(SOUNDS.some(sound => sound.traditions.includes(name)), name).toBe(true);
  });
});
