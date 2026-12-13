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
});
