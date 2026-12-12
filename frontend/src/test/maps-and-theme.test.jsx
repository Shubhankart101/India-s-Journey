import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import IndiaMap, { loadGeometry, mapPoints, stateKey } from '../components/IndiaMap.jsx';
import ThemeSelect, { ContactLinks, GITHUB_URL, LINKEDIN_URL } from '../components/ThemeSelect.jsx';
import { chartModes } from '../format.js';
import { getTheme, setTheme } from '../theme.js';

const geometry = {
  viewBox: '0 0 100 100',
  sourceUrl: 'https://github.com/datameet/maps',
  license: 'CC BY 2.5 IN',
  states: { Kerala: 'M0,0L10,0L10,10Z', Goa: 'M20,0L30,0L30,10Z', 'Jammu & Kashmir': 'M40,0L50,0L50,10Z', Bihar: 'M60,0L70,0L70,10Z' },
};

describe('India in Maps', () => {
  it('caches map outlines independently for each requested URL', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue({ ok: true, json: async () => geometry });

    await expect(loadGeometry('/maps/first.json')).resolves.toEqual(geometry);
    await expect(loadGeometry('/maps/second.json')).resolves.toEqual(geometry);
    await expect(loadGeometry('/maps/first.json')).resolves.toEqual(geometry);

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock).toHaveBeenNthCalledWith(1, '/maps/first.json');
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/maps/second.json');
  });

  it('matches State/UT spellings to the outline names', () => {
    expect(stateKey('1. Orissa (P)')).toBe('orissa');
    const points = mapPoints(['Kerala', 'Orissa', 'Jammu and Kashmir', 'Goa', 'All India'], [3, 1, 2, null, 9], Object.keys(geometry.states));
    expect([...points.entries()]).toEqual([['Kerala', 3], ['Odisha', 1], ['Jammu & Kashmir', 2]]);
  });

  it('shades reported States/UTs and describes the extremes', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({ ok: true, json: async () => geometry });
    const { container } = render(<IndiaMap title="Bank offices" labels={['Kerala', 'Goa', 'Bihar']} values={[10, 30, 20]} suffix=" offices" />);
    await screen.findByRole('button', { name: /^Kerala: 10/ });
    expect(container.querySelectorAll('path.has-value')).toHaveLength(3);
    expect(container.querySelector('path.no-value').getAttribute('aria-label')).toBe('Jammu & Kashmir: not reported');
    expect(container.querySelector('.india-map-readout').textContent).toMatch(/^Highest: Goa/);
  });

  it('pins a State/UT with rank and median, filters by legend band and search', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({ ok: true, json: async () => geometry });
    const { container } = render(<IndiaMap title="Pin test" labels={['Kerala', 'Goa', 'Bihar']} values={[10, 30, 20]} />);
    const goa = await screen.findByRole('button', { name: /^Goa: 30/ });
    await userEvent.click(goa);
    expect(goa).toHaveAttribute('aria-pressed', 'true');
    const detail = container.querySelector('.india-map-detail');
    expect(detail.textContent).toMatch(/Rank1 of 3/);
    expect(detail.textContent).toMatch(/Median/);
    await userEvent.keyboard('{Escape}');
    expect(container.querySelector('.india-map-detail').textContent).toMatch(/Click a State/);
    await userEvent.click(container.querySelector('.india-map-bins button'));
    expect(container.querySelectorAll('path.is-dim').length).toBeGreaterThan(0);
    await userEvent.type(screen.getByPlaceholderText(/Find a State/), 'bih');
    expect(container.querySelectorAll('.india-map-list li button')).toHaveLength(1);
  });

  it('plays through periods when the data has a time series', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({ ok: true, json: async () => geometry });
    const datasets = [{ label: '2021', values: [1, 2, 3] }, { label: '2022', values: [2, 3, 4] }];
    const { container } = render(<IndiaMap title="Years" labels={['Kerala', 'Goa', 'Bihar']} values={datasets[0].values} datasets={datasets} />);
    await screen.findByRole('slider', { name: 'Period' });
    expect(container.querySelector('.india-map-timebar output').textContent).toBe('2022');
    await userEvent.click(screen.getByRole('button', { name: /Play/ }));
    expect(container.querySelector('.india-map-timebar output').textContent).toBe('2021');
  });

  it('offers map and bar views for map indicators', () => {
    expect(chartModes({ chart_type: 'map', labels: ['Kerala'], datasets: [{ values: [1] }] })).toEqual({ modes: ['map', 'bar'], initial: 'map' });
  });
});

describe('Header controls', () => {
  it('shifts between modes with the single mode button and arrow keys', async () => {
    setTheme('light');
    render(<ThemeSelect />);
    const btn = screen.getByRole('button', { name: /Display mode/i });
    expect(btn).toBeInTheDocument();
    expect(btn).toHaveTextContent('Light Mode');

    // Click shifts from light to dark
    await userEvent.click(btn);
    expect(getTheme()).toBe('dark');
    expect(document.documentElement.dataset.theme).toBe('dark');
    expect(btn).toHaveTextContent('Dark Mode');

    // Click shifts to newspaper
    await userEvent.click(btn);
    expect(getTheme()).toBe('newspaper');
    expect(document.documentElement.dataset.theme).toBe('newspaper');
    expect(btn).toHaveTextContent('Newspaper Mode');

    // Keyboard navigation
    btn.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(getTheme()).toBe('pamphlet');
    await userEvent.keyboard('{End}');
    expect(getTheme()).toBe('police');
    await userEvent.keyboard('{Home}');
    expect(getTheme()).toBe('light');
  });

  it('links to LinkedIn and GitHub in a new tab', () => {
    render(<ContactLinks />);
    expect(screen.getByRole('link', { name: /LinkedIn/ })).toHaveAttribute('href', LINKEDIN_URL);
    expect(screen.getByRole('link', { name: /GitHub/ })).toHaveAttribute('href', GITHUB_URL);
    expect(screen.getByRole('link', { name: /GitHub/ })).toHaveAttribute('rel', 'noopener noreferrer');
  });
});
