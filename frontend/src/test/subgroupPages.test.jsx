import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import MapSelector, { choropleth } from '../components/MapSelector.jsx';
import SubgroupArticle from '../components/SubgroupArticle.jsx';
import { stateKey } from '../components/IndiaMap.jsx';
import { mockApi, page, renderApp, summary } from './helpers.jsx';

vi.mock('../components/LazyChart.jsx', () => ({
  default: ({ title }) => <div role="img" aria-label={`Chart: ${title}`} />,
}));

const NAMES = ['Kerala', 'Goa', 'Punjab', 'Bihar', 'Assam', 'Gujarat', 'Odisha', 'Haryana', 'Sikkim', 'Tripura'];
const geometry = { viewBox: '0 0 100 100', states: Object.fromEntries(NAMES.map((name, index) => [name, `M${index * 8} 0h6v6z`])) };

describe('SubgroupArticle extensions', () => {
  it('renders a callout lead, an inline pull quote, chip sources and the closing slot', () => {
    render(<MemoryRouter><SubgroupArticle
      headline="Guide"
      dek="Intro."
      kicker="Group · Subgroup"
      lead={<p>Lead callout</p>}
      sections={[{ title: 'One', text: 'a' }, { title: 'Two', text: 'b' }, { title: 'Three', text: 'c' }]}
      quote="A memorable fact."
      quoteAfterSection={1}
      verse={{ tradition: 'T', lang: 'en', text: 'Verse text', english: 'Verse text', source: 'Src' }}
      after={<p>All charts</p>}
      sources={[{ name: 'Publisher A', url: 'https://a.example' }]}
      chipSources
    /></MemoryRouter>);
    expect(screen.getByText('Group · Subgroup')).toBeInTheDocument();
    expect(screen.getByText('Lead callout')).toBeInTheDocument();
    expect(screen.getByText('A memorable fact.')).toBeInTheDocument();
    expect(screen.getByText('Publisher A')).toBeInTheDocument();
    expect(screen.getByText('All charts')).toBeInTheDocument();
    expect(screen.getByText('03')).toBeInTheDocument();
  });
  it('links publisher chips, shows how many series cite them and lists notes under Sources & notes', () => {
    render(<MemoryRouter><SubgroupArticle
      headline="Guide"
      sources={[
        { name: 'World Bank', url: 'https://data.worldbank.org/', series: 121 },
        { name: 'Unlinked Body', url: '', series: 1 },
        'Plain Name',
      ]}
      notes={['Labelled reporting periods run from 1960 to 2026 across all 3 series.', 'The latest year is provisional.']}
      chipSources
    /></MemoryRouter>);
    const footer = screen.getByRole('heading', { name: 'Sources & notes' }).closest('footer');
    expect(within(footer).getByRole('link', { name: /World Bank/ })).toHaveAttribute('href', 'https://data.worldbank.org/');
    expect(within(footer).getByTitle('Cited by 121 series')).toBeInTheDocument();
    expect(within(footer).getByText('Unlinked Body').closest('a')).toBeNull();
    expect(within(footer).getByText('Plain Name')).toBeInTheDocument();
    expect(within(footer).getByRole('heading', { name: 'Notes' })).toBeInTheDocument();
    expect(within(footer).getByText('The latest year is provisional.')).toBeInTheDocument();
  });
  it('shows a notes-only footer and collapses publishers beyond the first five', async () => {
    const many = Array.from({ length: 8 }, (_, index) => ({ name: `Publisher ${index + 1}`, url: '', series: 1 }));
    const { rerender } = render(<MemoryRouter><SubgroupArticle headline="Guide" notes={['Only a note, no sources.']} chipSources /></MemoryRouter>);
    expect(screen.getByText('Only a note, no sources.')).toBeInTheDocument();
    rerender(<MemoryRouter><SubgroupArticle headline="Guide" sources={many} chipSources /></MemoryRouter>);
    expect(screen.getByText('+3 more publishers')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Notes' })).not.toBeInTheDocument();
  });
  it('renders lead without empty section clutter when emptySections is true', () => {
    const { container } = render(<MemoryRouter><SubgroupArticle
      headline="Indus Civilisation"
      dek="Bronze Age Metropolis"
      kicker="Indus Valley Civilisation · Excavations"
      lead={<div data-testid="workbench">Interactive Workbench</div>}
      sections={[]}
      emptySections={true}
      keyNumbers={[{ label: 'Sites', value: '49' }]}
      verse={{ tradition: 'Hindu', lang: 'sa', text: 'सरस्वती', english: 'Sarasvati', source: 'Rigveda 7.95.2' }}
      sources={['ASI Reports']}
      chipSources
    /></MemoryRouter>);
    expect(screen.getByTestId('workbench')).toBeInTheDocument();
    expect(screen.getByText('Indus Civilisation')).toBeInTheDocument();
    expect(screen.getByText('Bronze Age Metropolis')).toBeInTheDocument();
    expect(screen.getByText('Sites')).toBeInTheDocument();
    expect(screen.getByText('49')).toBeInTheDocument();
    expect(screen.getByText('सरस्वती')).toBeInTheDocument();
    expect(container.querySelector('.subgroup-article-sections')).toBeNull();
    expect(container.querySelector('.subgroup-article-index')).toBeNull();
  });

});

describe('MapSelector', () => {
  const regions = new Map([
    [stateKey('Kerala'), { fill: 'red', summary: '94%', to: '/x/kerala' }],
    [stateKey('Goa'), { summary: 'No figure' }],
  ]);

  it('lists every region, links only those with a page and selects from the map', async () => {
    const onSelect = vi.fn();
    render(<MemoryRouter><MapSelector geometry={geometry} regions={regions} heading="Pick one" ariaLabel="Map" onSelect={onSelect} /></MemoryRouter>);
    const list = screen.getByRole('navigation', { name: /Choose a State/ });
    expect(within(list).getAllByText(/./, { selector: 'strong' })).toHaveLength(NAMES.length);
    expect(within(list).getByRole('link', { name: /Kerala/ })).toHaveAttribute('href', '/x/kerala');
    expect(within(list).queryByRole('link', { name: /Goa/ })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /^Kerala\./ }));
    expect(onSelect).toHaveBeenCalledWith('/x/kerala', 'Kerala');
    await userEvent.click(screen.getByRole('button', { name: /^Goa\./ }));
    expect(onSelect).toHaveBeenCalledTimes(1);
  });

  it('builds quintile fills from a point map', () => {
    const { edges, fillOf } = choropleth(new Map(NAMES.map((name, index) => [name, index])));
    expect(edges.length).toBeGreaterThan(0);
    expect(fillOf(0)).not.toEqual(fillOf(9));
    expect(fillOf(undefined)).toBeUndefined();
  });
});

describe('map subgroup and region page', () => {
  const categories = [{
    name: 'India in Maps', slug: 'india-in-maps', order: 0, title: 'India in maps', description: '', badges: [], art: 'parliament.svg', indicator_count: 3, live_count: 3,
    subgroups: [{ name: 'Payments & Banking Maps', slug: 'payments-banking-maps', order: 0, title: 'Payments & Banking Maps', description: 'Health by State.', art: 'parliament.svg', indicator_count: 3, live_count: 3 }],
  }];
  const mapIndicator = (key, title, offset) => summary({
    key, title, category: 'India in Maps', category_slug: 'india-in-maps', subgroup: 'Payments & Banking Maps', subgroup_slug: 'payments-banking-maps', chart_type: 'map', suffix: '%',
    latest_value: 50, preview: { labels: NAMES, datasets: [{ label: title, values: NAMES.map((_, index) => index * 3 + offset) }] },
  });
  const items = [
    mapIndicator('literacy_2011', 'Literacy by State/UT (2011) — map', 1),
    mapIndicator('literacy_2021', 'Literacy by State/UT (2021) — map', 5),
    mapIndicator('births_2023', 'Birth rate by State/UT (2023) — map', 2),
  ];
  const routes = () => mockApi({
    '/api/categories/': categories,
    '/api/indicators/': page(items),
    '/maps/india-states.json': geometry,
  });

  it('shows the map selector with measure and period switches', async () => {
    routes();
    renderApp('/explore/india-in-maps/payments-banking-maps');
    expect(await screen.findByRole('heading', { level: 1, name: /Payments/ })).toBeInTheDocument();
    expect(await screen.findByRole('combobox', { name: 'Measure shown on the map' })).toBeInTheDocument();
    expect(screen.getByRole('group', { name: 'Period' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('link', { name: /^Kerala/ }));
    await waitFor(() => expect(screen.getByTestId('location')).toHaveTextContent('/explore/india-in-maps/payments-banking-maps/kerala'));
  });

  it('opens a per-state article with ranks and a back link', async () => {
    routes();
    renderApp('/explore/india-in-maps/payments-banking-maps/kerala');
    expect(await screen.findByRole('heading', { level: 1, name: /Kerala/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Payments/ })).toBeInTheDocument();
    expect(await screen.findByText(/Where Kerala stands/)).toBeInTheDocument();
    expect(screen.getAllByRole('table')[0]).toHaveTextContent('Literacy by State/UT');
  });

  it('keeps distinct charts per article section', async () => {
    mockApi({
      '/api/categories/': [{ ...categories[0], name: 'Economic', slug: 'economic', subgroups: [{ ...categories[0].subgroups[0], name: 'Trade', slug: 'trade', title: 'Trade' }] }],
      '/api/indicators/': page([summary({ key: 'a', title: 'Exports' }), summary({ key: 'b', title: 'Imports' })]),
    });
    renderApp('/explore/economic/trade');
    expect(await screen.findByRole('heading', { level: 1, name: 'Trade' })).toBeInTheDocument();
    const figures = await screen.findAllByRole('img', { name: 'Chart: Exports' });
    expect(figures).toHaveLength(1);
  });

  it('follows a legacy alias whose old subgroup name contains an ampersand', async () => {
    const sub = (name, slug, order) => ({ name, slug, order, title: name, description: '', art: 'parliament.svg', indicator_count: 1, live_count: 1 });
    mockApi({
      '/api/categories/': [{
        name: 'Economy & Markets', slug: 'economy-markets', order: 0, title: 'Economy', description: '', badges: [], art: 'parliament.svg', indicator_count: 2, live_count: 2,
        subgroups: [sub('Household Income Surveys', 'household-income-surveys', 0), sub('Growth, Income & Monetary Policy', 'growth-income-monetary-policy', 1)],
      }],
      '/api/indicators/': page([summary({ key: 'gdp', title: 'GDP growth', category: 'Economy & Markets', subgroup: 'Growth, Income & Monetary Policy', subgroup_slug: 'growth-income-monetary-policy' })]),
    });
    renderApp('/explore/economic/per-capita-income-wealth');
    expect(await screen.findByText('Economy & Markets · Growth, Income & Monetary Policy')).toBeInTheDocument();
  });

  it('renders Metro in Maps workbench when navigating to /explore/india-in-maps/metro-in-maps', async () => {
    mockApi({
      '/api/categories/': [{
        name: 'India in Maps', slug: 'india-in-maps', order: 0, title: 'India in maps', description: '', badges: [], art: 'parliament.svg', indicator_count: 3, live_count: 3,
        subgroups: [{ name: 'Metro in Maps', slug: 'metro-in-maps', order: 0, title: 'Metro in Maps', description: 'Metro by City.', art: 'parliament.svg', indicator_count: 3, live_count: 3 }],
      }],
      '/api/indicators/': page([summary({ key: 'metro_network_length_by_city_km', title: 'Metro length' })]),
    });
    renderApp('/explore/india-in-maps/metro-in-maps');
    expect(await screen.findByText(/All 17 Indian Metro Cities/i)).toBeInTheDocument();
  });
});
