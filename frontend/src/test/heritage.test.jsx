import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { FaithsShowcase, ViksitJourney } from '../components/Heritage.jsx';
import { MILESTONES, PILLARS, TRADITIONS } from '../data/heritage.js';
import categories from '../../../data/catalog.json';

const wrap = ui => render(<MemoryRouter>{ui}</MemoryRouter>);

describe('Faiths showcase', () => {
  it('switches tradition with a click and with arrow keys, and expands core ideas', async () => {
    wrap(<FaithsShowcase />);
    expect(screen.getByRole('tab', { name: /Hindu/ })).toHaveAttribute('aria-selected', 'true');
    await userEvent.click(screen.getByRole('tab', { name: /Jain/ }));
    const panel = screen.getByRole('tabpanel');
    expect(within(panel).getByText('Palitana')).toBeInTheDocument();
    await userEvent.click(within(panel).getByRole('button', { name: /Anekantavada/ }));
    expect(within(panel).getByText(/many-sided/)).toBeInTheDocument();
    screen.getByRole('tab', { name: /Jain/ }).focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: /Sikh/ })).toHaveAttribute('aria-selected', 'true');
    expect(within(screen.getByRole('tabpanel')).getByText('Harmandir Sahib')).toBeInTheDocument();
  });

  it('links each tradition to an existing catalogue subgroup', () => {
    const slugs = new Set(categories.categories.flatMap(c => c.subgroups.map(s => `/explore/${c.slug}/${s.slug}`)));
    for (const tradition of TRADITIONS) {
      for (const link of tradition.links) expect(slugs.has(link.to), link.to).toBe(true);
    }
  });
});

describe('Viksit Bharat journey', () => {
  it('shows the selected milestone with a link to its data', async () => {
    wrap(<ViksitJourney />);
    expect(screen.getByRole('heading', { name: 'Viksit Bharat' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /1991: Economic opening/ }));
    expect(screen.getByRole('heading', { name: 'Economic opening' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Real GDP growth/ })).toHaveAttribute('href', '/indicator/gdp_growth');
  });

  it('only links to indicators and groups that exist in the catalogue', () => {
    const keys = new Set(categories.indicators.map(i => i.key));
    const groups = new Set(categories.categories.map(c => `/explore/${c.slug}`));
    const targets = [...MILESTONES.map(m => m.link.to), ...PILLARS.map(p => p.to)];
    for (const to of targets) {
      if (to.startsWith('/indicator/')) expect(keys.has(to.slice(11)), to).toBe(true);
      else if (to !== '/explore') expect(groups.has(to), to).toBe(true);
    }
  });
});
