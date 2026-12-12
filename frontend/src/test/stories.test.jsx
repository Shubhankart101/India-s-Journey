import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { StoriesShowcase } from '../components/Stories.jsx';
import { COLLECTIONS, STORY_JOURNEY } from '../data/stories.js';

describe('Jataka and Panchatantra showcase', () => {
  it('switches collection and filters the journey to its own route', async () => {
    render(<StoriesShowcase />);
    expect(screen.getByRole('button', { name: /Jataka Tales/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('The Monkey King (Mahakapi)')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Sri Lanka and Southeast Asia/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Baghdad/ })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /Panchatantra/ }));
    expect(screen.getByText('The Blue Jackal')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Sri Lanka and Southeast Asia/ })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Baghdad/ }));
    const step = screen.getByRole('listitem', { current: 'step' });
    expect(within(step).getByText(/Kalila wa Dimna/)).toBeInTheDocument();
  });

  it('keeps each journey step tied to a known collection', () => {
    const ids = new Set(COLLECTIONS.map(item => item.id));
    for (const step of STORY_JOURNEY) expect(step.side === 'both' || ids.has(step.side), step.place).toBe(true);
  });
});
