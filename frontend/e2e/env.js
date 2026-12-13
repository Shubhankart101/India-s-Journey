import { tmpdir } from 'node:os';
import { join } from 'node:path';

export const PORT = Number(process.env.E2E_PORT || 8010);
export const BASE_URL = process.env.E2E_BASE_URL || `http://127.0.0.1:${PORT}`;
export const PYTHON = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
export const AUTH_FILE = join(tmpdir(), 'indias-journey-e2e-auth.json');

// Production settings (DEBUG off) so the custom 404/500 pages and manifest static files are exercised.
// Shared by the web server and the sign-in setup so both use the same database.
export const DJANGO_ENV = {
  DJANGO_DEBUG: '0',
  DJANGO_SECRET_KEY: 'e2e-only-not-secret',
  DJANGO_SECURE_COOKIES: '0',
  DJANGO_SQLITE_PATH: join(tmpdir(), 'indias-journey-e2e.sqlite3'),
  GOOGLE_CLIENT_ID: 'e2e-google-client',
  GOOGLE_CLIENT_SECRET: 'e2e-google-secret',
  MICROSOFT_CLIENT_ID: 'e2e-microsoft-client',
  MICROSOFT_CLIENT_SECRET: 'e2e-microsoft-secret',
  PYTHONIOENCODING: 'utf-8',
};
