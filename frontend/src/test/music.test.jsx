import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Music from '../pages/Music.jsx';
import { MUSIC_TRACKS } from '../data/music.js';

describe("India's Music", () => {
  beforeEach(() => {
    window.HTMLMediaElement.prototype.play = vi.fn(() => Promise.resolve());
    window.HTMLMediaElement.prototype.pause = vi.fn();
  });

  it('lists every track with source and rights, and filters to the Indian National Army', async () => {
    render(<MemoryRouter><Music /></MemoryRouter>);
    expect(screen.getAllByText(/Rights:/)).toHaveLength(MUSIC_TRACKS.length);
    await userEvent.click(screen.getByRole('tab', { name: 'Indian National Army' }));
    const ina = MUSIC_TRACKS.filter(t => t.group === 'INA');
    expect(screen.getAllByRole('button', { name: /^Play / })).toHaveLength(ina.length);
  });

  it('starts the playlist from the play button', async () => {
    render(<MemoryRouter><Music /></MemoryRouter>);
    await userEvent.click(screen.getByRole('button', { name: /Play the playlist/ }));
    await waitFor(() => expect(window.HTMLMediaElement.prototype.play).toHaveBeenCalled(), { timeout: 3000 });
  });
});
