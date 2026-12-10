# Installation

How to run the Project Management Platform on your own computer, run its tests, and install it on a fresh server. Everything here works from a clean clone of this repository; no file from outside the repo is needed except the secrets you make yourself.

- [1. What you need](#1-what-you-need)
- [2. Run it on your computer](#2-run-it-on-your-computer)
- [3. Run the tests](#3-run-the-tests)
- [4. Install it on a server](#4-install-it-on-a-server)
- [5. Every setting](#5-every-setting)
- [6. Accounts and tokens it can use](#6-accounts-and-tokens-it-can-use)
- [7. When something doesn't work](#7-when-something-doesnt-work)

How the parts fit together is in [`architecture.md`](architecture.md); how to use the site once it runs is in [`user-guide.md`](user-guide.md).

## 1. What you need

| For | Install |
|---|---|
| Running the site | [Git](https://git-scm.com/) and [Docker](https://docs.docker.com/get-docker/) with Compose v2 (Docker Desktop on Windows/macOS, Docker Engine on Linux) |
| Running the tests | [uv](https://docs.astral.sh/uv/getting-started/installation/) (it downloads Python 3.12 itself) and Docker for the test database |
| A server | Debian (or another Linux) with Docker Engine + Compose v2, 2 vCPU, 4 GB RAM, 40 GB disk (more if many videos are kept) |

On Windows, run the commands below in **Git Bash** (comes with Git) or adapt them to PowerShell (`Copy-Item` instead of `cp`).

## 2. Run it on your computer

This starts the same containers as on the server: PostgreSQL, the backend, the frontend, the backup service and Caddy for HTTPS on `https://localhost`. Every external service (GitHub, Trello, AI, Instagram, TikTok, email, VIVES login) stays off, and you log in with a password.

1. **Get the code**
   ```bash
   git clone https://github.com/vives-project-xp/ProjectManagementPlatform.git
   cd ProjectManagementPlatform
   ```

2. **Make your `.env`** from the example (it is gitignored; never commit it):
   ```bash
   cp .env.example .env
   ```
   Then edit `.env`:
   - `POSTGRES_PASSWORD`: any password for the local database.
   - `JWT_SECRET` and `STORAGE_SECRET`: two different random values. Make one with `openssl rand -hex 32` (Git Bash, Linux) or `python -c "import secrets; print(secrets.token_hex(32))"`.
   - Add `BACKUP_PATH=./backups` so the backup service writes into the project folder (gitignored) instead of `/opt/pmp/backups`.
   - Add `SITE_URL=https://localhost` (used in links the platform makes).
   - Leave `SITE_ADDRESS=localhost`.

3. **Make the starting accounts.** Create a file `logins.txt` next to `.env` (gitignored) with one `role,email,password` line per Role. Create it **before** starting the containers: if it's missing, Docker makes an empty folder with that name instead.
   ```text
   superuser,superuser@example.com,a-temporary-password
   teacher,teacher@example.com,a-temporary-password
   student,student@example.com,a-temporary-password
   ```
   The backend creates these Users the first time it starts with an empty database, and never again (so changed passwords survive restarts). Each must choose a new password at the first login.

4. **Build, create the database tables, start** (the same order the Deploy workflow uses):
   ```bash
   docker compose build
   docker compose up -d --wait db
   docker compose run --rm backend alembic upgrade head
   docker compose up -d
   ```

5. **Open <https://localhost>.** The browser warns about the certificate (Caddy signs it with its own local CA): continue anyway. Log in with an account from `logins.txt` and choose a new password. Check the backend with <https://localhost/api/health>: it answers `{"status":"ok","database":"ok"}`.

Useful afterwards:

| What | Command |
|---|---|
| See the logs | `docker compose logs -f backend frontend` |
| Apply a code change | `docker compose up -d --build backend frontend` (run `docker compose run --rm backend alembic upgrade head` first if there is a new migration) |
| Stop | `docker compose down` |
| Start over with an empty database | `docker compose down -v` (deletes the database and all uploaded files), then step 4 again |
| Try the demo buttons | add `DEMO_TOOLS=true` to `.env` and `docker compose up -d backend` (see [`user-guide.md`](user-guide.md#demo-tools)) |

To try an external service locally, add its settings from [section 5](#5-every-setting) to `.env` and run `docker compose up -d backend`. Use test accounts, never VIVES' production ones.

## 3. Run the tests

The tests use a real PostgreSQL (no database mocks, see [`coding-standards.md`](coding-standards.md)). External services are replaced by fakes (`backend/src/pmp_backend/testing.py`), so no account or token is needed.

```bash
docker compose -f compose.test.yml up -d     # test database on port 5433

cd backend
uv sync
uv run pytest                                # API tests

cd ../frontend
uv sync
uv run pytest                                # NiceGUI tests, driving the real backend in-process
```

- Run the backend and frontend suites **one after the other, never at the same time**: they share the test database and reset it.
- A different test database: set `TEST_DATABASE_URL` (default `postgresql+psycopg://pmp:pmp@localhost:5433/pmp_test`).
- One file or one test: `uv run pytest tests/test_planning.py` or `uv run pytest -k weekly_slot`.

Lint and format check, as CI does (from the repository root):

```bash
uvx ruff check .
uvx ruff format --check .
```

CI (`.github/workflows/ci.yml`) runs exactly these on every pull request and every push to `main`.

## 4. Install it on a server

The live site runs on a VIVES virtual machine; [`handover.md`](handover.md) describes that server and how VIVES IT takes over every account. This section is the general recipe for a **fresh** server.

### 4.1 Prepare the server

1. Install Docker Engine and the Compose plugin: <https://docs.docker.com/engine/install/debian/>.
2. Open the ports: **80 and 443 in**; **443 out** (GitHub, Trello, Meta, TikTok, the LLM, Authentik, Google Fonts) and **587 out** (SMTP).
3. Create the user the deploys run as, in the `docker` group:
   ```bash
   adduser --disabled-password --gecos "" github-runner
   usermod -aG docker github-runner
   ```

### 4.2 Secrets on the server

Everything secret lives in **one folder outside the repository**, `/opt/pmp/`:

```bash
mkdir -p /opt/pmp
nano /opt/pmp/.env          # start from .env.example, see section 5
nano /opt/pmp/logins.txt    # only needed for the first start, see below
chown github-runner:github-runner /opt/pmp/.env /opt/pmp/logins.txt
chmod 600 /opt/pmp/.env /opt/pmp/logins.txt
```

In `/opt/pmp/.env` set at least the **required** settings of [section 5](#5-every-setting), with:

- `SITE_ADDRESS` = the server's hostname or IP (the Deploy's health check calls `https://<SITE_ADDRESS>/api/health`, and Caddy serves on it);
- `SITE_URL` = `https://<the address people use>` (emails, VIVES login's redirect URI, the Break-glass link);
- `LOGINS_PATH=/opt/pmp/logins.txt`.

Write the file with **Unix line endings**: a Windows `\r` at the end of a line becomes part of the value and breaks passwords and tokens.

`logins.txt` (same format as in [section 2](#2-run-it-on-your-computer)) gives the first Superuser, Teacher and Student when the database is empty. The file must exist (otherwise Docker creates a folder with that name), but its lines only matter for that first start. Once VIVES login is switched on, nobody logs in with these accounts any more.

### 4.3 The self-hosted runner

Deploys run on the server itself, through a GitHub Actions runner (ADR 0001):

1. In the repository on GitHub: **Settings → Actions → Runners → New self-hosted runner**, Linux x64. GitHub shows the download and `config.sh` commands with a one-time token.
2. Run them **as `github-runner`** (e.g. in `/home/github-runner/actions-runner`), and give the runner the extra label `vm` (the Deploy workflow asks for `[self-hosted, vm]`).
3. Install it as a service (as root, in that folder): `./svc.sh install github-runner && ./svc.sh start`.

The repository is public, so this runner is only used by the Deploy workflow on pushes to `main`, **never for pull requests**. Keep it that way.

### 4.4 First deploy

Push to `main`, or open **Actions → Deploy** and re-run the last run. The Deploy workflow (`.github/workflows/deploy.yml`), as the Compose project `pmp` with `/opt/pmp/.env`:

1. builds the images on the server;
2. starts the database and runs `alembic upgrade head`;
3. starts every service (the backend creates the starting accounts on an empty database);
4. recreates `caddy` and `backup` so they read the new `Caddyfile` and `backup.sh`;
5. waits for `https://<SITE_ADDRESS>/api/health`;
6. makes a backup and restores it into a scratch database to prove it works.

After that, **every merge into `main` deploys by itself** once CI is green. The site is unreachable for a minute or two while the containers are recreated; the login page says "The platform is being updated" and comes back by itself.

Without the runner (e.g. to try a server by hand), the same steps from a checkout of the repo:

```bash
export COMPOSE_PROJECT_NAME=pmp
docker compose --env-file /opt/pmp/.env build
docker compose --env-file /opt/pmp/.env up -d --wait db
docker compose --env-file /opt/pmp/.env run --rm backend alembic upgrade head
docker compose --env-file /opt/pmp/.env up -d
```

### 4.5 HTTPS and the address

- The repo's `Caddyfile` always uses `tls internal`: Caddy signs the certificate with its own CA, so browsers warn. That is fine for a private IP address.
- For a hostname with a **trusted certificate**, put the site behind your own reverse proxy, as VIVES did on the live site (their nginx replaces Caddy through an extra Compose file named in `COMPOSE_FILE`, see [`handover.md`](handover.md) section 2), or change `tls internal` in the `Caddyfile`. Whatever is in front must forward every path to `frontend:8080`, except `/api/health` and `/social/<code>` to `backend:8000`, and answer 404 for every other `/api/...` (ADR 0006).
- `/social/<code>` must be reachable from the internet, and `PUBLIC_MEDIA_URL` set, before Instagram photo posts and the TikTok inbox work automatically (ADR 0010).

### 4.6 After the first deploy

1. **Log in** as the Superuser from `logins.txt`, choose a new password.
2. **VIVES login**: connect Authentik and switch it on, following [`authentik.md`](authentik.md). From then on everyone logs in with their VIVES account and the starting accounts stop working. If Authentik fails: `docker exec pmp-backend-1 pmp-break-glass` on the server prints a one-time Superuser login link.
3. **Integrations** you want: add their settings to `/opt/pmp/.env` (section 5) and recreate the backend:
   ```bash
   cd /home/github-runner/actions-runner/_work/ProjectManagementPlatform/ProjectManagementPlatform
   COMPOSE_PROJECT_NAME=pmp docker compose --env-file /opt/pmp/.env up -d --no-build backend frontend
   ```
   How to get each account and token, and how to check it works, is in [`handover.md`](handover.md) sections 4-9.
4. **Web Push** (notifications without an open tab): `docker exec pmp-backend-1 pmp-vapid-keys` prints two lines for `.env`; recreate the backend.
5. **Social media settings** (Upload deadline, Posting times, Fixed hashtags) on the Superuser's **Social media** screen ([`user-guide.md`](user-guide.md#social-media-superuser)).
6. **Backups**: they run by themselves (nightly database + files, weekly social media). Copy `/opt/pmp/backups` off the server regularly; restoring is described in [`backups.md`](backups.md).

## 5. Every setting

All settings are environment variables, read from `.env` by Docker Compose (`compose.yml` passes them to the containers) and by pydantic-settings in `backend/src/pmp_backend/settings.py` and `frontend/src/pmp_frontend/settings.py`. Empty or missing optional settings switch that feature off; the rest keeps working.

### Required

| Setting | What | Where to get it |
|---|---|---|
| `SITE_ADDRESS` | Address Caddy serves on and the Deploy's health check calls (`localhost` locally) | Your server's hostname or IP |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | The database account and name. Changing them on an existing database needs a manual step, so choose them once | Make them up |
| `JWT_SECRET` | Signs the backend's login tokens; changing it logs everyone out | `openssl rand -hex 32` |
| `STORAGE_SECRET` | Signs the frontend's browser session cookie | `openssl rand -hex 32` (a different value) |
| `LOGINS_PATH` | Path of `logins.txt` on the host (default `./logins.txt`; on the server `/opt/pmp/logins.txt`) | Section 4.2 |

### Address, server and features

| Setting | Default | What |
|---|---|---|
| `SITE_URL` | `https://10.20.10.33` | The site's address as people type it: links in emails, VIVES login's redirect URI (`SITE_URL` + `/auth/callback`), the Break-glass link. Always set it |
| `COMPOSE_FILE` | (only `compose.yml`) | Extra Compose files, e.g. a server's own ingress: `compose.yml:/path/to/override.yaml` |
| `BACKUP_PATH` | `/opt/pmp/backups` | Where the backup service writes (outside the runner's checkout, which is wiped on every deploy) |
| `DEMO_TOOLS` | `false` | `true` adds buttons for a live demo: **Make the AI suggestion now**, **Make the slideshow now**, **Publish now** and **Send now**. Temporary; switch it off after the demo |
| `PUBLIC_MEDIA_URL` | empty | `https://<public hostname>` once `/social/<code>` is reachable from the internet; switches on Instagram photo posts and the TikTok inbox (ADR 0010) |

### Integrations (all optional)

| Setting | Feature | Where to get it | Guide |
|---|---|---|---|
| `AUTHENTIK_ISSUER_URL`, `AUTHENTIK_CLIENT_ID`, `AUTHENTIK_CLIENT_SECRET` | VIVES login (usually set on the VIVES login screen instead; `.env` wins) | An OAuth2/OpenID provider + application in VIVES' Authentik | [`authentik.md`](authentik.md) |
| `GITHUB_ORG`, `GITHUB_TOKEN` | Project repositories, Check members | The organisation's owner makes a fine-grained token (Administration: read and write, Metadata: read; Organisation Members: read) | [`handover.md`](handover.md) §4 |
| `TRELLO_API_KEY`, `TRELLO_TOKEN` | Trello boards | A dedicated Trello account: <https://trello.com/power-ups/admin> → API key → Token | [`handover.md`](handover.md) §5 |
| `SMTP_HOST`, `SMTP_PORT` (587), `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` | The 08:30 Daily email | A mailbox that may send over SMTP with STARTTLS | [`handover.md`](handover.md) §6 |
| `LLM_API_KEY` (+ `LLM_BASE_URL`, `LLM_MODEL`, defaults: the school's endpoint and `qwen3.8-27b`) | Post suggestions and the Weekly slideshow text | A key from the school's LiteLLM portal | [`handover.md`](handover.md) §7, ADR 0009 |
| `INSTAGRAM_TOKEN`, `INSTAGRAM_ACCOUNT_ID`, `INSTAGRAM_API_URL`, `INSTAGRAM_REFRESH_URL` | Automatic Instagram publishing | A Meta developer app with the Instagram Business account | [`instagram.md`](instagram.md) |
| `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REDIRECT_URI` | TikTok (the account itself is connected on the Social media screen) | A TikTok developer app (Login Kit + Content Posting API) | [`tiktok.md`](tiktok.md) |
| `TIKTOK_VERIFICATION_FILE`, `TIKTOK_VERIFICATION_CONTENT` | TikTok's check of the `PUBLIC_MEDIA_URL/social/` prefix | TikTok's developer portal | [`tiktok.md`](tiktok.md) |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` (+ `VAPID_SUBJECT`, default `SITE_URL`) | Web Push notifications | `docker exec pmp-backend-1 pmp-vapid-keys` | [`handover.md`](handover.md) §12b |
| `FOOTER_INSTAGRAM`, `FOOTER_TIKTOK`, `FOOTER_YOUTUBE`, `FOOTER_LINKEDIN`, `FOOTER_PRIVACY_URL`, `FOOTER_ADDRESS` | The footer links; empty keeps VIVES' default, `none` hides one | — | `.env.example` |

### Set by `compose.yml` (don't put these in `.env`)

`DATABASE_URL`, `LOGINS_FILE`, `PHOTOS_DIR`, `CHAT_FILES_DIR`, `SOCIAL_MEDIA_DIR` (backend) and `BACKEND_URL`, `SECURE_COOKIES` (frontend) are fixed in `compose.yml`. They only matter when you run the Python apps without Docker.

### After changing `.env`

Locally: `docker compose up -d backend frontend`. On the server: the `docker compose ... up -d --no-build backend frontend` command of section 4.6. The site is unreachable for a few seconds.

## 6. Accounts and tokens it can use

None is needed to run the platform; each one switches a feature on. Values never go in the repository, in an issue or in chat: only in `/opt/pmp/.env` (or, for TikTok's account and VIVES login set up on screen, in the database).

| Service | Account needed | Who provides it | Today (December 2026) |
|---|---|---|---|
| GitHub | An organisation for the Project repositories + a fine-grained token from its owner | VIVES (e.g. the `vives-project-xp` owner) | The team's test organisation; see [`handover.md`](handover.md) §1 |
| Trello | One dedicated Trello account | VIVES | A team member's account |
| Email | An SMTP mailbox | VIVES | The team's Gmail |
| AI | An API key for the school's LLM endpoint | The endpoint's owner | A team member's personal key |
| Instagram | A Business account + a Meta developer app (App Review for real posts) | VIVES communication | The team's test account and app |
| TikTok | A TikTok account + a developer app (audit for public posts) | VIVES communication | The team's test account and sandbox app |
| VIVES login | An application in VIVES' Authentik + four Role groups | VIVES' Authentik admin | Live |
| Server | A Linux VM with Docker, a hostname and certificate | VIVES IT | Live, VIVES' nginx in front |

[`handover.md`](handover.md) is the step-by-step list for replacing every team account with one of VIVES, with a checklist.

## 7. When something doesn't work

| Symptom | Look at |
|---|---|
| The site doesn't load | `docker compose ps` (all `running`?), `docker compose logs --tail 50 backend frontend caddy` |
| `/api/health` says `degraded` | The backend can't reach the database: `docker compose logs db` |
| "No logins file", no starting accounts | `logins.txt` missing, or Docker made a folder `logins.txt` because the file didn't exist at the first start: remove the folder, create the file, `docker compose up -d --force-recreate backend` |
| Starting accounts not created | They are only created when the `users` table is empty |
| A token "doesn't work" on the server | A `\r` at the end of the line in `.env` (Windows line endings) |
| A setting change has no effect | The container wasn't recreated (section 5, "After changing `.env`") |
| The Deploy fails at "Health check" | `SITE_ADDRESS` in `/opt/pmp/.env` isn't the address the server serves HTTPS on |
| The Deploy fails at "Backup and restore test" | The workflow log shows which table or archive didn't match; [`backups.md`](backups.md) |
| Nobody can log in (Authentik down) | `docker exec pmp-backend-1 pmp-break-glass` for a one-time Superuser link; `docker exec pmp-backend-1 pmp-vives-login-off` switches VIVES login off |
| A feature says it "isn't set up" or "isn't connected" | Its settings are missing (section 5); the screen names the setting |

Testing the REST API by hand: it isn't reachable through the ingress (ADR 0006). Call it from inside the backend container (`docker compose exec backend ...` locally, `docker exec pmp-backend-1 ...` on the server), where it listens on `http://localhost:8000`.
