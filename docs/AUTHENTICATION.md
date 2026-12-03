# Authentication

Sign-in is **Microsoft only** (personal Outlook, Hotmail and Live accounts, and work or school Microsoft 365 accounts). There are no local usernames or passwords for site users. The only password login is the staff-only Django admin at `/admin/`.

Both deployments use the same Microsoft Entra app registration, each with its own OAuth flow:

| Deployment | Flow | Session |
| --- | --- | --- |
| Web app (Azure) | Server-side: django-allauth, authorization code with PKCE and a client secret | Django session cookie. Required by the AI endpoint and saved charts |
| Static mirror (Netlify, GitHub Pages) | Browser-side: authorization code with PKCE, no secret, in [`frontend/src/staticAuth.js`](../frontend/src/staticAuth.js) | Identity kept in `localStorage` for 7 days; the ID token is sent as a bearer token to the AI API |

| Piece | Where |
| --- | --- |
| Provider config | `SOCIALACCOUNT_PROVIDERS` in [`webapp/journey/settings.py`](../webapp/journey/settings.py) |
| Provider allow-list and adapters | [`webapp/indicators/auth.py`](../webapp/indicators/auth.py) |
| Sign-in UI | [`frontend/src/pages/AuthPage.jsx`](../frontend/src/pages/AuthPage.jsx), [`components/OAuthButtons.jsx`](../frontend/src/components/OAuthButtons.jsx) |
| Tests | [`webapp/indicators/tests/test_oauth.py`](../webapp/indicators/tests/test_oauth.py), [`frontend/src/test/static-auth.test.jsx`](../frontend/src/test/static-auth.test.jsx) |

## Web app flow

1. The React app calls `GET /api/auth/providers/`, which lists Microsoft only when a client ID is configured.
2. The button is a **POST** form (CSRF-protected) to `/accounts/microsoft/login/`. A plain GET does not start a login (`SOCIALACCOUNT_LOGIN_ON_GET = False`), so other sites cannot trigger one.
3. django-allauth redirects to Microsoft with PKCE, `prompt=select_account` and the `User.Read` scope.
4. Microsoft redirects back to `/accounts/microsoft/login/callback/`. allauth creates or updates the user, starts a session and redirects to `next`. `next` must be a same-site path.
5. The React app reads `GET /api/auth/me/`. `POST /api/auth/logout/` ends the session.

Errors on the way back render a page with HTTP 401 and links to try again or use the backup site. If Microsoft is not configured, the route redirects to `/login?error=unavailable` rather than returning a 500. While **no** provider is configured, the React route gate stays open so visitors are not locked out; as soon as credentials exist, sign-in is required.

### Account linking

`SOCIALACCOUNT_EMAIL_AUTHENTICATION` links a new social login to an existing user with the same email **only if the provider reports that email as verified**. allauth treats Microsoft email addresses as unverified, so a Microsoft sign-in never takes over an existing account. This protects against nOAuth-style account takeover. Provider access tokens are not stored (`SOCIALACCOUNT_STORE_TOKENS = False`).

## Static mirror flow

The static sites have no server, so the browser runs the flow itself:

1. The button generates a PKCE verifier, `state` and `nonce`, keeps them in `sessionStorage`, and redirects to Microsoft with scope `openid profile email`.
2. Microsoft redirects back to the site root with `?code=`. `completeLoginFromUrl()` runs before the first render, checks `state`, posts the code and verifier to Microsoft's token endpoint, and checks the returned ID token's audience and `nonce`.
3. The user's name and email are stored in `localStorage` for 7 days and the URL is returned to the requested hash route.

Limits worth knowing: the static sign-in itself is an identity gate for a read-only public dataset, not a security boundary, because anyone can edit their own `localStorage`. Saved charts stay in the browser on the static mirror.

### Ask the Atlas on the static mirror

The AI agent runs only on the web app, so the static pages call it cross-origin:

1. The browser sends the Microsoft **ID token** from the sign-in as `Authorization: Bearer <token>` to `/api/ai/ask/` and `/api/ai/status/` on the web app. No cookies are used.
2. [`indicators/ms_auth.py`](../webapp/indicators/ms_auth.py) verifies the token's RS256 signature against Microsoft's published keys, and checks its audience (`MICROSOFT_CLIENT_ID`), expiry and that the issuer matches the token's own tenant.
3. The identity maps to a server user named `ms-<tenant>-<object id>`, created on first use. It is never linked to another account by email, so email claims cannot be used to take over an account. The per-person daily limit and the monthly budget apply to it as they do for web app users.
4. [`indicators/cors.py`](../webapp/indicators/cors.py) allows only `AI_CORS_ORIGINS` (default: the Netlify site, GitHub Pages and `http://localhost:5173`), and only on `/api/ai/`.

ID tokens last about an hour. When it expires the page asks the user to sign in again, which is quick because Microsoft remembers the session. A person using both the web app and a static page has two separate daily quotas, but the monthly budget cap is shared.

## Configuration

| Variable | Notes |
| --- | --- |
| `MICROSOFT_CLIENT_ID` | Application (client) ID of the app registration |
| `MICROSOFT_CLIENT_SECRET` | Client secret **Value** (web app only) |
| `MICROSOFT_TENANT` | `common` (default: personal and work accounts), `consumers`, `organizations`, or a tenant ID |
| `AI_CORS_ORIGINS` | Comma-separated static origins allowed to call `/api/ai/` |
| `VITE_MS_CLIENT_ID` | Optional build override of the client ID the static mirror uses (it defaults to the public ID in `config.js`) |

You can instead add a *Social application* in the Django admin, attached to the current Site. With Terraform, set `microsoft_client_id`, `microsoft_client_secret` and `microsoft_tenant`.

### App registration

1. In the Entra admin center, go to **App registrations**, then **New registration**.
2. For *Supported account types*, choose **Accounts in any organizational directory and personal Microsoft accounts**.
3. Add a **Web** redirect URI for the web app: `https://<host>/accounts/microsoft/login/callback/`.
4. Add **Single-page application** redirect URIs for the static sites, each exactly as served and with the trailing slash:
   - `https://indiasjourney.netlify.app/`
   - `https://shubhankart101.github.io/India-s-Journey/`
   - `http://localhost:5173/` (local development)
5. Under **Certificates & secrets**, create a client secret and copy its **Value**, not its ID. Secrets expire; rotate before the expiry date.
6. Under **API permissions**, keep only Microsoft Graph `User.Read` (delegated).

## Local development

1. Copy [`.env.example`](../.env.example) to `.env` in the repository root and fill in the client ID and secret. `.env` is gitignored and excluded from the Docker image. Django reads it on start; real environment variables take precedence, and `manage.py test` ignores the file. Set `DJANGO_ENV_FILE` to read a different file.
2. Register `http://localhost:8000/accounts/microsoft/login/callback/` as a **Web** redirect URI (Microsoft only allows plain `http` for `localhost`).
3. Build the frontend (`cd frontend; npm run build`), start Django (`cd webapp; python manage.py runserver 8000`), and open **http://localhost:8000/login**. Use `localhost`, not `127.0.0.1`, so the callback matches the registered URI.

Check what is configured with `curl http://localhost:8000/api/auth/providers/`.

## Admin

Run `python webapp/manage.py createsuperuser` and sign in at `/admin/`. Staff can view users and their linked social accounts, and can manage Social applications there.
