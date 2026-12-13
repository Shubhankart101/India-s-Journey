import { expect, test } from '@playwright/test';

const BACKUP = 'https://indiasjourney.netlify.app/';

test.describe('site', () => {
  test('home loads stats, groups and navigation', async ({ page }) => {
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('/');
    await expect(page.getByRole('link', { name: "India's Journey" })).toBeVisible();
    await expect(page.locator('main')).toContainText(/indicators/i);
    expect(errors).toEqual([]);
  });

  test('explore filters by search and survives a reload', async ({ page }) => {
    await page.goto('/explore');
    await page.getByRole('searchbox', { name: 'Search indicators' }).fill('GDP');
    await expect(page).toHaveURL(/q=GDP/);
    await expect(page.locator('main h3, main h2').first()).toBeVisible();
    await page.reload();
    await expect(page.getByRole('searchbox', { name: 'Search indicators' })).toHaveValue('GDP');
  });

  test('indicator page renders a chart and downloads CSV', async ({ page, request }) => {
    const list = await (await request.get('/api/indicators/?live=true&page_size=1')).json();
    const key = list.results[0].key;
    await page.goto(`/indicator/${key}`);
    await expect(page.locator('canvas').first()).toBeVisible();
    const csv = await request.get(`/api/indicators/${key}/download/?format=csv`);
    expect(csv.status()).toBe(200);
    expect(csv.headers()['content-type']).toContain('text/csv');
  });

  test('compare draws several series', async ({ page, request }) => {
    const list = await (await request.get('/api/indicators/?live=true&chart=line&page_size=2')).json();
    const keys = list.results.map(item => item.key).join(',');
    await page.goto(`/compare?keys=${keys}`);
    await expect(page.locator('canvas').first()).toBeVisible();
    await expect(page.getByRole('table')).toBeVisible();
  });

  test('music tab lists the patriotic playlist', async ({ page }) => {
    await page.goto('/music');
    await expect(page.locator('main')).toContainText(/Vande Mataram/i);
  });

  test('15 August presentation shows 1947 photographs and plays the silent films', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('button', { name: /Preview the 15 August midnight presentation/ }).click();
    const dialog = page.getByRole('dialog', { name: /Tryst with Destiny/ });
    await expect(dialog).toBeVisible();
    await expect(dialog.locator('img.tryst-slide.on')).toHaveJSProperty('complete', true);
    await expect.poll(() => dialog.locator('.tryst-video video').evaluate(v => v.readyState), { timeout: 15000 }).toBeGreaterThan(0);
    await dialog.getByRole('button', { name: /^Photo 3:/ }).click();
    await expect(dialog.getByRole('status')).toContainText('3/');
    await dialog.getByRole('button', { name: 'Close the presentation' }).click();
    await expect(dialog).toBeHidden();
  });

  test('war anniversary preview shows the photographs and the embedded speech', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('button', { name: /Kargil war/ }).click();
    const dialog = page.getByRole('dialog', { name: /Kargil war of 1999/ });
    await expect(dialog).toBeVisible();
    await expect(dialog.locator('img.tryst-slide.on')).toHaveJSProperty('complete', true);
    await expect(dialog.locator('img.tryst-slide.on')).not.toHaveJSProperty('naturalWidth', 0);
    await expect(dialog.locator('.tryst-yt iframe')).toHaveAttribute('src', /youtube-nocookie\.com\/embed\/6DQJdCenisw/);
    await dialog.getByRole('button', { name: 'Close the presentation' }).click();
    await expect(dialog).toBeHidden();
  });

  test('Republic Day and 1962 previews serve their real recordings and films', async ({ page, request }) => {
    await page.goto('/');
    await page.getByRole('button', { name: /26 January Republic Day/ }).click();
    const dialog = page.getByRole('dialog', { name: /first Republic Day/ });
    await expect(dialog).toBeVisible();
    await expect(dialog.locator('img.tryst-slide.on')).not.toHaveJSProperty('naturalWidth', 0);
    await expect(dialog.locator('.tryst-video video')).toHaveAttribute('src', /republic\/film-/);
    await dialog.getByRole('button', { name: 'Close the presentation' }).click();
    for (const file of ['republic/speech-1950-swearing-in.mp3', 'wars/china-1962/speech-nehru-1962.mp3', 'wars/zojila-1948/speech-cariappa.mp3']) {
      const res = await request.get(`/${file}`);
      expect(res.ok(), file).toBeTruthy();
    }
    await page.getByRole('button', { name: /1962 war/ }).click();
    const war = page.getByRole('dialog', { name: /1962 war with China/ });
    await expect(war.locator('.tryst-yt')).toHaveCount(0);
    await expect(war.locator('.tryst-video video')).toHaveAttribute('src', /film-1962\.mp4/);
  });

  test('API overview links to both published APIs', async ({ page }) => {
    await page.goto('/api');
    await expect(page.getByRole('heading', { name: 'API & endpoint explorer' })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Open Swagger UI' })).toHaveAttribute('href', '/api/docs/');
    await expect(page.getByRole('link', { name: 'Open static JSON API explorer' })).toHaveAttribute(
      'href',
      'https://indiasjourney.netlify.app/api.html',
    );
    await expect(page.getByRole('navigation', { name: 'Primary' })).toHaveCount(0);
  });

  test('deep links work on a hard refresh', async ({ page }) => {
    for (const path of ['/explore', '/compare', '/about', '/sources', '/api']) {
      const response = await page.goto(path);
      expect(response.status(), path).toBe(200);
    }
  });

  test('unknown pages show the 404 with the backup site', async ({ page }) => {
    await page.goto('/no/such/page');
    await expect(page.getByText('This page wandered off.')).toBeVisible();
    await expect(page.getByRole('link', { name: /backup dashboard/ })).toHaveAttribute('href', BACKUP);
  });
});

test.describe('server error pages', () => {
  test('API 404 returns JSON with the backup URL', async ({ request }) => {
    const response = await request.get('/api/definitely-missing/');
    expect(response.status()).toBe(404);
    expect((await response.json()).backup_url).toBe(BACKUP);
  });

  test('server-rendered pages link to the backup site', async ({ page }) => {
    const response = await page.goto('/accounts/definitely-missing/');
    expect(response.status()).toBe(404);
    await expect(page.getByRole('link', { name: /backup/i }).first()).toHaveAttribute('href', BACKUP);
  });

  test('health reports ok', async ({ request }) => {
    const body = await (await request.get('/api/health/')).json();
    expect(body.status).toBe('ok');
    expect(body.indicators).toBeGreaterThan(0);
  });
});
