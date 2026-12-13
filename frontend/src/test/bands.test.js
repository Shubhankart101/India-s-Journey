import { describe, expect, it, vi } from 'vitest';
import { player } from '../audio/musicPlayer.js';
import { BAND_INDICES, MUSIC_TRACKS } from '../data/music.js';

describe('background music', () => {
  window.HTMLMediaElement.prototype.play = vi.fn(() => Promise.resolve());
  window.HTMLMediaElement.prototype.pause = vi.fn();
  const current = () => player.getSnapshot().track;

  it('plays only armed forces band recordings in the background', () => {
    player.startBackground();
    expect(player.getSnapshot().mode).toBe('bands');
    const seen = new Set();
    for (let i = 0; i < BAND_INDICES.length + 2; i++) {
      expect(current().group).toBe('Bands');
      seen.add(current().id);
      player.next();
    }
    expect(seen.size).toBe(BAND_INDICES.length);
  });

  it('switches to the full playlist when a song is picked', () => {
    const other = MUSIC_TRACKS.findIndex(t => t.group !== 'Bands');
    player.play(other);
    expect(player.getSnapshot().mode).toBe('all');
    expect(current().group).not.toBe('Bands');
  });

  it('streams YouTube tracks in a visible player card instead of the audio element', () => {
    const sung = MUSIC_TRACKS.findIndex(t => t.id === 'yt-jai-bharati-sung');
    player.play(sung);
    expect(current().youtube).toBe('7IrYZUCW5V4');
    const dock = document.querySelector('.yt-dock');
    expect(dock.hidden).toBe(false);
    expect(dock).toHaveTextContent('Jai Bharati (sung)');
    expect(document.querySelector('script[src="https://www.youtube.com/iframe_api"]')).not.toBeNull();

    player.play(MUSIC_TRACKS.findIndex(t => t.file));
    expect(dock.hidden).toBe(true);
  });

  it('keeps next and previous inside the tab being browsed', () => {
    const pool = MUSIC_TRACKS.flatMap((t, i) => (t.group === 'INA' ? [i] : [])).slice(0, 3);
    player.play(pool[0], pool);
    player.next();
    expect(player.getSnapshot().index).toBe(pool[1]);
    player.next(); player.next();
    expect(player.getSnapshot().index).toBe(pool[0]);
  });

  it('can be paused while a record is still being lowered onto the turntable', () => {
    vi.useFakeTimers();
    const target = MUSIC_TRACKS.findIndex((t, i) => t.file && i !== player.getSnapshot().index);
    player.play(target, null);
    expect(player.getSnapshot().changing).toBe(true);
    expect(player.isActive()).toBe(true);
    player.toggle();
    expect(player.isActive()).toBe(false);
    window.HTMLMediaElement.prototype.play.mockClear();
    vi.advanceTimersByTime(3000);
    expect(window.HTMLMediaElement.prototype.play).not.toHaveBeenCalled();
    vi.useRealTimers();
  });

  it('ignores a missing or infinite duration when seeking', () => {
    expect(() => player.seek(Number.NaN)).not.toThrow();
    player.seek(-5);
    expect(player.getSnapshot().time).toBe(0);
  });
});
