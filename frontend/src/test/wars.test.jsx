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
    // Every war speech is a real recording served locally, so it always plays.
    for (const war of WARS) expect([].concat(war.audio).length).toBeGreaterThanOrEqual(2);
    expect(WARS[0].audio[0]).toMatch(/cariappa\.mp3$/);
    // 1962 is Nehru's broadcast of 22 October 1962 announcing the Chinese attack, not the later Assam broadcast.
    expect(WARS[1].audio[0]).toMatch(/nehru-oct-1962\.mp3$/);
    expect(WARS[1].audioCredit[0][1]).toContain('KrjBxbaUXk0');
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

  it('keeps the text in its own panel, away from the photograph and the films, and lets it be hidden', async () => {
    render(<TrystMidnight />);
    act(() => { window.dispatchEvent(new CustomEvent(WAR_EVENT, { detail: 'china-1962' })); });
    const dialog = screen.getByRole('dialog', { name: WARS[1].label });
    const foot = dialog.querySelector('.tryst-foot');
    expect(foot.contains(dialog.querySelector('.tryst-slide.on'))).toBe(false);
    expect(dialog.querySelector('.tryst-main .tryst-frame .tryst-slide.on')).not.toBeNull();
    expect(dialog.querySelector('.tryst-main .tryst-media .tryst-video video')).not.toBeNull();
    expect(foot.querySelector('blockquote')).not.toBeNull();

    await userEvent.click(within(dialog).getByRole('button', { name: /Hide text/ }));
    expect(foot.querySelector('blockquote')).toBeNull();
    expect(within(dialog).getByRole('status')).toHaveTextContent(`1/${WARS[1].slides.length}`);
    await userEvent.click(within(dialog).getByRole('button', { name: /Show text/ }));
    expect(foot.querySelector('blockquote')).not.toBeNull();
  });

  it('opens a war from its preview button, plays the local speeches and keeps the photos moving', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    render(<><TrystMidnight /><TrystPreviewButton /></>);
    const kargil = WARS.find(w => w.id === 'kargil-1999');
    await user.click(screen.getByRole('button', { name: /Kargil war/ }));

    const dialog = await screen.findByRole('dialog', { name: kargil.label });
    expect(within(dialog).queryByTitle(/^Speech:/)).toBeNull();
    expect(window.HTMLMediaElement.prototype.play).toHaveBeenCalled();
    expect(within(dialog).getByRole('link', { name: /Vikram Batra/ })).toHaveAttribute('href', expect.stringContaining('O4DQa2MXUBo'));
    expect(screen.getByRole('status')).toHaveTextContent(`1/${kargil.slides.length}`);

    act(() => { vi.advanceTimersByTime(9500); });
    expect(screen.getByRole('status')).toHaveTextContent(`2/${kargil.slides.length}`);

    await user.click(within(dialog).getByRole('button', { name: 'Close the presentation' }));
    expect(screen.queryByRole('dialog')).toBeNull();
    act(() => { window.dispatchEvent(new CustomEvent(WAR_EVENT, { detail: 'zojila-1948' })); });
    expect(screen.getByRole('dialog', { name: WARS[0].label })).toHaveTextContent(/No recording of Cariappa/);
  });
});
