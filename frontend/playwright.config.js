import { defineConfig, devices } from '@playwright/test';
import { AUTH_FILE, BASE_URL as baseURL, DJANGO_ENV, PORT, PYTHON as python } from './e2e/env.js';

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  expect: { timeout: 10_000 },
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: { baseURL, trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  projects: [
    { name: 'setup', testMatch: /.*\.setup\.js/ },
    { name: 'desktop', dependencies: ['setup'], use: { ...devices['Desktop Chrome'], storageState: AUTH_FILE } },
    { name: 'mobile', dependencies: ['setup'], use: { ...devices['Pixel 7'], storageState: AUTH_FILE } },
  ],
  // Boots the real Django app serving the built SPA (run `npm run build` first). Set E2E_BASE_URL to test a deployed site instead.
  webServer: process.env.E2E_BASE_URL ? undefined : {
    command: `${python} manage.py migrate --noinput && ${python} manage.py collectstatic --noinput -v 0 && ${python} manage.py import_catalog && ${python} manage.py runserver 127.0.0.1:${PORT} --noreload --insecure`,
    cwd: '../webapp',
    url: `${baseURL}/api/health/`,
    timeout: 180_000,
    reuseExistingServer: !process.env.CI,
    env: DJANGO_ENV,
  },
});