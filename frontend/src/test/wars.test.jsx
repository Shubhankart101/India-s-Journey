import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TrystMidnight, { TrystPreviewButton } from '../components/TrystMidnight.jsx';
import { WARS, WAR_EVENT, anniversaryToday } from '../data/wars.js';
import { REPUBLIC } from '../data/republic.js';

const PUBLIC = resolve(__dirname, '../../public');

describe('war anniversary presentations', () => {
  beforeEach(() => {
    window.HTMLMediaElement.prototype.play = vi.fn(() => Promise.resolve());
    window.HTMLMediaElement.prototype.pause = vi.fn();
  });
  afterEach(() => vi.useRealTimers());

  it('covers the five wars, each with its photographs on disk and a speech', () => {
    expect(WARS.map(w => w.id)).toEqual(['zojila-1948', 'china-1962', 'pakistan-1965', 'vijay-diwas-1971', 'kargil-1999']);
    for (const war of [...WARS, REPUBLIC]) {
      expect(war.slides.length).toBeGreaterThanOrEqual(5);
      expect(war.slides.filter(s => !existsSync(resolve(PUBLIC, s.file)))).toEqual([]);
      const local = [].concat(war.audio || []).concat(war.reel.map(r => r.src)).filter(f => !/^https?:/.test(f));
      expect(local.filter(f => !existsSync(resolve(PUBLIC, f)))).toEqual([]);
      expect(war.audio || war.youtube).toBeTruthy();
    }
    // The 1948 and 1962 speeches are the real recordings, served locally so they always play.
    expect(WARS[0].audio).toMatch(/cariappa\.mp3$/);
    expect(WARS[1].audio).toMatch(/nehru-1962\.mp3$/);
  });

  it('opens in the first ten minutes IST of each anniversary only, Republic Day at 08:00', () => {
    expect(anniversaryToday(new Date('2026-07-25T18:35:00Z'))).toMatchObject({ war: { id: 'kargil-1999' }, year: '2026' });
    expect(anniversaryToday(new Date('2026-12-15T18:31:00Z')).war.id).toBe('vijay-diwas-1971');
    expect(anniversaryToday(new Date('2026-07-25T18:45:00Z'))).toBeNull();
    expect(anniversaryToday(new Date('2026-07-24T18:35:00Z'))).toBeNull();
    const all = [...WARS, REPUBLIC];
    expect(anniversaryToday(new Date('2027-01-26T02:32:00Z'), all)).toMatchObject({ war: { id: 'republic-1950' }, year: '2027' });
    expect(anniversaryToday(new Date('2027-01-25T18:32:00Z'), all)).toBeNull();
    expect(anniversaryToday(new Date('2027-01-26T02:45:00Z'), all)).toBeNull();
  });

  it('plays the Republic Day recordings back to back from its preview button', async () => {
    render(<><TrystMidnight /><TrystPreviewButton /></>);
    await userEvent.click(screen.getByRole('button', { name: /26 January Republic Day/ }));
    const dialog = await screen.findByRole('dialog', { name: REPUBLIC.label });
    expect(within(dialog).queryByTitle(/^Speech:/)).toBeNull();
    expect(dialog.querySelector('.tryst-video video').getAttribute('src')).toContain('republic/film-');
    expect(within(dialog).getByRole('link', { name: /sworn in as President 1950/ })).toBeInTheDocument();
    expect(window.HTMLMediaElement.prototype.play).toHaveBeenCalled();
  });

  it('opens a war from its preview button with the embedded speech and keeps the photos moving', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    render(<><TrystMidnight /><TrystPreviewButton /></>);
    const kargil = WARS.find(w => w.id === 'kargil-1999');
    await user.click(screen.getByRole('button', { name: /Kargil war/ }));

    const dialog = await screen.findByRole('dialog', { name: kargil.label });
    expect(within(dialog).getByTitle(/^Speech:/).getAttribute('src')).toContain(`/embed/${kargil.youtube}`);
    expect(within(dialog).getByRole('link', { name: 'Open on YouTube' })).toHaveAttribute('href', expect.stringContaining(kargil.youtube));
    expect(within(dialog).queryByRole('button', { name: /Play the speech/ })).toBeNull();
    expect(screen.getByRole('status')).toHaveTextContent(`1/${kargil.slides.length}`);

    act(() => { vi.advanceTimersByTime(9500); });
    expect(screen.getByRole('status')).toHaveTextContent(`2/${kargil.slides.length}`);

    await user.click(within(dialog).getByRole('button', { name: 'Close the presentation' }));
    expect(screen.queryByRole('dialog')).toBeNull();
    act(() => { window.dispatchEvent(new CustomEvent(WAR_EVENT, { detail: 'zojila-1948' })); });
    expect(screen.getByRole('dialog', { name: WARS[0].label })).toHaveTextContent(/No recording of Cariappa/);
  });
});
