import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TrystMidnight from '../components/TrystMidnight.jsx';
import { TRYST_EVENT, TRYST_REEL, TRYST_SLIDES, midnightWindowYear } from '../data/tryst.js';

const PUBLIC = resolve(__dirname, '../../public');

describe('Tryst with Destiny presentation', () => {
  beforeEach(() => {
    window.HTMLMediaElement.prototype.play = vi.fn(() => Promise.reject(new Error('autoplay blocked')));
    window.HTMLMediaElement.prototype.pause = vi.fn();
  });
  afterEach(() => vi.useRealTimers());

  it('ships every photograph and local film it references', () => {
    const local = [...TRYST_SLIDES.map(s => s.file), ...TRYST_REEL.map(r => r.src).filter(src => !/^https?:/.test(src))];
    expect(local.filter(file => !existsSync(resolve(PUBLIC, file)))).toEqual([]);
  });

  it('opens only in the first ten minutes of 15 August IST', () => {
    expect(midnightWindowYear(new Date('2026-08-14T18:35:00Z'))).toBe('2026');
    expect(midnightWindowYear(new Date('2026-08-14T18:45:00Z'))).toBeNull();
    expect(midnightWindowYear(new Date('2026-08-14T18:25:00Z'))).toBeNull();
  });

  it('keeps the photographs moving when the speech cannot autoplay, and lets visitors pick a photo or film', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    render(<TrystMidnight />);
    act(() => { window.dispatchEvent(new Event(TRYST_EVENT)); });
    expect(await screen.findByRole('button', { name: /Play the speech/ })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(`1/${TRYST_SLIDES.length}`);

    act(() => { vi.advanceTimersByTime(9500); });
    expect(screen.getByRole('status')).toHaveTextContent(`2/${TRYST_SLIDES.length}`);

    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    await user.click(screen.getByRole('button', { name: /^Photo 5:/ }));
    expect(screen.getByRole('status')).toHaveTextContent(TRYST_SLIDES[4].caption);

    await user.click(screen.getByRole('button', { name: 'Next film' }));
    expect(screen.getByText(`Film 2/${TRYST_REEL.length}`)).toBeInTheDocument();
  });
});
