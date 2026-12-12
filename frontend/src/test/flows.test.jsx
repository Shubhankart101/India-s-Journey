import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { mockApi, page, renderApp, summary } from './helpers.jsx';

const comparePayload = {
  labels: ['2022', '2023', '2024'],
  series: [
    { key: 'gdp_growth', title: 'Real GDP growth', suffix: '%', color: '#ff9933', category: 'Economic', subgroup: 'Macro', chart_type: 'line', values: [7, 8, 6] },
    { key: 'exports_usd', title: 'Exports', suffix: ' USD', color: '#3fb950', category: 'Economic', subgroup: 'Trade', chart_type: 'line', values: [null, 400e9, 500e9] },
  ],
  missing: [],
};

describe('Compare', () => {
  it('loads indicators from the URL and shows latest values', async () => {
    const { calls } = mockApi({ '/api/compare/': comparePayload });
    renderApp('/compare?keys=gdp_growth,exports_usd');
    expect(await screen.findByTestId('chart')).toHaveAttribute('data-datasets', '2');
    expect(calls.find(call => call.path === '/api/compare/').params.get('keys')).toBe('gdp_growth,exports_usd');
    const table = screen.getByRole('table');
    expect(within(table).getByText('500 billion USD (2024)')).toBeInTheDocument();
    expect(screen.getByText(/Units differ/)).toBeInTheDocument();
  });

  it('rebases to 100 and stores the choice in the URL', async () => {
    mockApi({ '/api/compare/': comparePayload });
    renderApp('/compare?keys=gdp_growth,exports_usd');
    await screen.findByTestId('chart');
    await userEvent.click(screen.getByRole('checkbox', { name: 'Rebase to 100' }));
    const values = JSON.parse(screen.getByTestId('chart').getAttribute('data-values'));
    expect(values[0][0]).toBe(100);
    expect(values[1][2]).toBe(125);
    expect(screen.getByTestId('location')).toHaveTextContent('normalise=1');
  });

  it('removes a series and adds one through search', async () => {
    mockApi({
      '/api/compare/': url => ({ ...comparePayload, series: comparePayload.series.filter(item => url.searchParams.get('keys').split(',').includes(item.key)) }),
      '/api/indicators/': page([summary({ key: 'exports_usd', title: 'Exports' })]),
    });
    renderApp('/compare?keys=gdp_growth,exports_usd');
    await userEvent.click(await screen.findByRole('button', { name: 'Remove Exports' }));
    await waitFor(() => expect(screen.getByTestId('location')).toHaveTextContent('/compare?keys=gdp_growth'));
    await userEvent.type(screen.getByRole('searchbox', { name: 'Add an indicator to compare' }), 'exp');
    await userEvent.click(await screen.findByRole('button', { name: /Exports/ }));
    await waitFor(() => expect(decodeURIComponent(screen.getByTestId('location').textContent)).toBe('/compare?keys=gdp_growth,exports_usd'));
  });

  it('explains how to start when nothing is selected', async () => {
    mockApi();
    renderApp('/compare');
    expect(await screen.findByText(/Nothing to compare yet/)).toBeInTheDocument();
  });

  it('uses the compare tray when the URL has no keys', async () => {
    localStorage.setItem('ij-compare', JSON.stringify([{ key: 'gdp_growth', title: 'Real GDP growth' }]));
    mockApi({ '/api/compare/': { ...comparePayload, series: comparePayload.series.slice(0, 1) } });
    renderApp('/compare');
    await waitFor(() => expect(screen.getByTestId('location')).toHaveTextContent('/compare?keys=gdp_growth'));
    expect(await screen.findByTestId('chart')).toBeInTheDocument();
  });

  it('asks the AI agent only on demand and shows a cited answer', async () => {
    const { calls } = mockApi({
      '/api/compare/': comparePayload,
      'POST /api/ai/ask/': {
        answer: 'They move together [gdp_growth].',
        citations: [{ key: 'gdp_growth', title: 'Real GDP growth', source: 'World Bank', source_url: 'https://example.com/gdp' }],
        steps: [{ tool: 'correlate', args: { key_a: 'gdp_growth', key_b: 'exports_usd' } }],
        cached: false,
        remaining_today: 14,
        unverified_figures: ['42.5'],
        related: [{ key: 'exports_usd', title: 'Exports' }],
      },
      'POST /api/ai/feedback/': { detail: 'Thanks for the feedback.' },
    });
    renderApp('/compare?keys=gdp_growth,exports_usd');
    await screen.findByTestId('chart');
    expect(calls.some(call => call.path === '/api/ai/ask/')).toBe(false);
    await userEvent.click(screen.getByRole('button', { name: /Analyse with AI/ }));
    expect(await screen.findByText(/They move together/)).toBeInTheDocument();
    const request = calls.find(call => call.path === '/api/ai/ask/');
    expect(JSON.parse(request.init.body)).toMatchObject({ keys: ['gdp_growth', 'exports_usd'] });
    expect(screen.getByText(/14 questions left today/)).toBeInTheDocument();
    expect(screen.getByText('How this answer was produced')).toBeInTheDocument();
    expect(screen.getByRole('note')).toHaveTextContent('Could not verify against the data: 42.5');
    expect(screen.getByText(/Related:/)).toHaveTextContent('Exports');
    await userEvent.click(screen.getByRole('button', { name: 'Not helpful' }));
    expect(await screen.findByText('Thanks for the feedback.')).toBeInTheDocument();
    const feedback = calls.find(call => call.path === '/api/ai/feedback/');
    expect(JSON.parse(feedback.init.body)).toMatchObject({ helpful: false });
  });
});

describe('Account features', () => {
  it('renders sign-in page with only the Microsoft OAuth option', async () => {
    localStorage.clear();
    mockApi({
      '/api/auth/me/': { authenticated: false, user: null },
      '/api/auth/providers/': [
        { id: 'microsoft', name: 'Microsoft (Outlook)', login_url: '/accounts/microsoft/login/' },
      ],
    });
    renderApp('/login', { unauthenticated: true });
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    expect(await screen.findByRole('button', { name: /Continue with Microsoft/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Google/i })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Continue with Microsoft/i })).toBeInTheDocument();
  });

  it('displays user profile and sign out button when authenticated', async () => {
    mockApi({
      '/api/auth/me/': { authenticated: true, user: { username: 'asha', first_name: 'Asha', email: 'asha@example.com' } },
    });
    renderApp('/login');
    expect(await screen.findByRole('heading', { name: 'Signed in' })).toBeInTheDocument();
    expect(screen.getAllByText('Asha').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('asha@example.com')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Sign out' }).length).toBeGreaterThanOrEqual(1);
  });

  it('enforces route protection and redirects unauthenticated users to /login', async () => {
    localStorage.clear();
    mockApi({
      '/api/auth/me/': { authenticated: false, user: null },
      '/api/auth/providers/': [
        { id: 'microsoft', name: 'Microsoft (Outlook)', login_url: '/accounts/microsoft/login/' },
      ],
    });
    renderApp('/explore', { unauthenticated: true });
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    expect(screen.getByText(/Sign in with your/i)).toBeInTheDocument();
  });

  it('does not lock visitors out when no sign-in provider is configured', async () => {
    localStorage.clear();
    mockApi({
      '/api/auth/me/': { authenticated: false, user: null },
      '/api/auth/providers/': [],
      '/api/categories/': [],
      '/api/stats/': { indicators: 1, subgroups: 1, last_refresh: '2026-05-01T00:00:00Z' },
    });
    renderApp('/explore', { unauthenticated: true });
    await waitFor(() => expect(screen.getByTestId('location')).toHaveTextContent('/explore'));
    expect(screen.queryByRole('heading', { name: 'Sign in' })).not.toBeInTheDocument();
  });

  it('Ask the Atlas answers a question with sources and shows the remaining quota', async () => {
    const { calls } = mockApi({
      '/api/ai/status/': { enabled: true, available: true, daily_limit: 15, remaining_today: 15 },
      'POST /api/ai/ask/': {
        answer: 'GDP growth averaged 6.8% [gdp_growth].\n- Peak: 9.1% in 2021',
        citations: [{ key: 'gdp_growth', title: 'Real GDP growth', source: 'World Bank', source_url: '' }],
        steps: [{ tool: 'series_stats', args: { key: 'gdp_growth' } }],
        cached: false,
        remaining_today: 14,
      },
    });
    renderApp('/ai');
    expect(await screen.findByRole('heading', { name: 'Ask the Atlas' })).toBeInTheDocument();
    expect(await screen.findByText(/15 questions left today/)).toBeInTheDocument();
    await userEvent.type(screen.getByRole('textbox', { name: 'Your question' }), 'How did GDP change?');
    await userEvent.click(screen.getByRole('button', { name: 'Ask' }));
    expect(await screen.findByText(/GDP growth averaged 6.8%/)).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: 'Real GDP growth' })[0]).toHaveAttribute('href', '/indicator/gdp_growth');
    expect(screen.getByText('Peak: 9.1% in 2021').tagName).toBe('LI');
    expect(screen.getAllByText(/14 questions left today/).length).toBeGreaterThan(0);
    expect(JSON.parse(calls.find(call => call.path === '/api/ai/ask/').init.body).question).toBe('How did GDP change?');
  });

  it('Ask the Atlas explains when AI is disabled or the monthly budget is used', async () => {
    mockApi({ '/api/ai/status/': { enabled: false, available: true, daily_limit: 15, remaining_today: 15 } });
    const { unmount } = renderApp('/ai');
    expect(await screen.findByText(/not enabled on this deployment/)).toBeInTheDocument();
    expect(screen.getByRole('textbox', { name: 'Your question' })).toBeDisabled();
    unmount();

    mockApi({ '/api/ai/status/': { enabled: true, available: false, daily_limit: 15, remaining_today: 15 } });
    renderApp('/ai');
    expect(await screen.findByText(/monthly AI budget|month's AI budget/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ask' })).toBeDisabled();
  });

  it('Ask the Atlas surfaces server limit errors', async () => {
    mockApi({
      '/api/ai/status/': { enabled: true, available: true, daily_limit: 15, remaining_today: 1 },
      'POST /api/ai/ask/': () => ({ ok: false, status: 429, json: async () => ({ detail: 'Daily limit of 15 questions reached. Try again tomorrow.' }) }),
    });
    renderApp('/ai');
    await userEvent.type(await screen.findByRole('textbox', { name: 'Your question' }), 'One more');
    await userEvent.click(screen.getByRole('button', { name: 'Ask' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Daily limit of 15 questions reached');
  });
});

describe('Articles', () => {
  it('filters articles by publisher and paginates', async () => {
    const { calls } = mockApi({
      '/api/stats/': { indicators: 691, subgroups: 58, last_refresh: '2026-05-01T00:00:00Z' },
      '/api/articles/': url => {
        const pageNumber = url.searchParams.get('page');
        const kind = url.searchParams.get('kind') || 'all';
        return page([{ title: `${kind} article page ${pageNumber}`, url: `https://example.com/${kind}/${pageNumber}`, published_at: null, published: '', publisher: 'X', kind }], {
          next: pageNumber === '1' ? 'more' : null,
        });
      },
    });
    renderApp('/articles');
    expect(await screen.findByText('all article page 1')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Load more' }));
    expect(await screen.findByText('all article page 2')).toBeInTheDocument();
    expect(screen.getByText('all article page 1')).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Publisher' }), 'pew');
    expect(await screen.findByText('pew article page 1')).toBeInTheDocument();
    expect(screen.queryByText('all article page 2')).not.toBeInTheDocument();
    // The Sources acknowledgement asks for three articles per publisher; the About list pages by 20.
    const aboutCalls = calls.filter(call => call.path === '/api/articles/' && call.params.get('page_size') !== '3');
    expect(aboutCalls.length).toBeGreaterThan(0);
    expect(aboutCalls.every(call => call.params.get('page_size') === '20')).toBe(true);
  });

  it('rejects podcast audio or pewresearch URLs as cover images and uses valid SVG fallbacks', async () => {
    mockApi({
      '/api/stats/': { indicators: 691, subgroups: 58, last_refresh: '2026-05-01T00:00:00Z' },
      '/api/articles/': page([
        {
          title: 'Podcast audio item',
          url: 'https://example.com/pod',
          published_at: '2026-10-01T00:00:00Z',
          publisher: 'Polity and Policy',
          kind: 'polity_policy',
          image_url: 'https://api.substack.com/feed/podcast/123/audio.mp3',
        },
        {
          title: 'How Do Americans Feel About G20 Countries?',
          url: 'https://www.pewresearch.org/global/2026/10/16/g20/',
          published_at: '2026-10-16T00:00:00Z',
          publisher: 'Pew Research Center',
          kind: 'pew',
          image_url: 'https://www.pewresearch.org/wp-content/uploads/2026/10/g20.png',
        },
        {
          title: 'India and China at the border',
          url: 'https://example.com/china',
          published_at: '2026-10-12T00:00:00Z',
          publisher: 'Indian Matrix',
          kind: 'indian_matrix',
          image_url: null,
        },
      ]),
    });
    const { container } = renderApp('/articles');
    expect(await screen.findByText('Podcast audio item')).toBeInTheDocument();
    const srcs = [...container.querySelectorAll('.substack-card-img')].map(img => img.getAttribute('src'));
    expect(srcs.some(s => s.includes('.mp3') || s.includes('pewresearch.org') || s.includes('defence-strategic'))).toBe(false);
    expect(srcs).toEqual(['/art/parliament.svg', '/art/public-opinion.svg', '/art/defence.svg']);
  });
});
