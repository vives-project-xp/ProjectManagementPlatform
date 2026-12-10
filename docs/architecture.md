# Architecture

This document shows how the Project Management Platform is built, in the style of the course guide's example architecture document (Appendix A): one block per part, grouped by what it does, with every connection labelled with **what flows over it and how**. Capitalised terms (Project, Member, Weekly update, …) are defined in [`CONTEXT.md`](../CONTEXT.md). The decisions behind the design are in [`adr/`](adr/) (listed at the end).

## 1. Block diagram

The backend is the centre, like the microcontroller in Appendix A: every rule, every database access and every external service goes through it. The browser only ever talks to the frontend.

```mermaid
flowchart LR
    subgraph People["People (browser, phone)"]
        B["Browser<br/>Superuser · Teacher · Student · Client"]
    end

    subgraph Edge["Ingress (HTTPS)"]
        IN["Reverse proxy<br/>Caddy (repo) or VIVES' nginx (live site)"]
    end

    subgraph App["Application (Docker Compose)"]
        FE["Frontend<br/>NiceGUI · Python 3.12<br/>port 8080"]
        BE["Backend<br/>FastAPI REST API · Python 3.12<br/>port 8000<br/>+ background jobs"]
    end

    subgraph Data["Storage"]
        DB[("PostgreSQL 16<br/>Alembic migrations")]
        VOL[("Docker volumes<br/>photos · chat-files · social-media")]
        BK["backup service<br/>pg_dump + tar"]
        BKD[("Backup folder<br/>/opt/pmp/backups")]
    end

    subgraph Ext["External services"]
        AUTH["VIVES Authentik<br/>(OpenID Connect)"]
        GH["GitHub API"]
        TR["Trello API"]
        LLM["School LLM<br/>(OpenAI-compatible)"]
        IG["Instagram Graph API"]
        TT["TikTok API"]
        SMTP["SMTP mailbox"]
        WP["Browser push services"]
    end

    B -->|"HTTPS 443: pages + WebSocket"| IN
    IN -->|"HTTP: every page"| FE
    IN -->|"HTTP: only /api/health and /social/(code)"| BE
    FE -->|"HTTP REST + JWT (Docker network)"| BE
    B -.->|"browser redirect: VIVES login"| AUTH
    BE -->|"SQL (psycopg)"| DB
    BE -->|"files"| VOL
    BK -->|"pg_dump"| DB
    BK -->|"read-only"| VOL
    BK -->|"dumps + archives"| BKD
    BE -->|"HTTPS: code exchange, ID-token keys"| AUTH
    BE -->|"HTTPS REST + token: repos, invites"| GH
    BE -->|"HTTPS REST + key/token: boards, members"| TR
    BE -->|"HTTPS: title, text, photos, video → JSON"| LLM
    BE -->|"HTTPS: publish Reels and photo posts"| IG
    BE -->|"HTTPS: videos, slideshow to inbox"| TT
    IG -.->|"downloads a photo via /social/(code)"| IN
    TT -.->|"downloads a photo via /social/(code)"| IN
    BE -->|"SMTP 587 STARTTLS: Daily email"| SMTP
    BE -->|"HTTPS Web Push (VAPID)"| WP
    WP -.->|"notification"| B
```

Every external service is **optional**: without its settings that feature is switched off and the rest keeps working (see the settings table in [`installation.md`](installation.md#5-every-setting)).

## 2. The blocks

| Block | Technology | What it does | Code |
|---|---|---|---|
| **Frontend** | NiceGUI (Python), Quasar/Vue in the browser | Every screen. Holds the user's login token in its own per-browser storage (signed cookie, `STORAGE_SECRET`) and calls the backend for everything; it never touches the database (ADR 0003). Serves Project photos and Chat files to the browser through its own routes, and the Web Push service worker (`/sw.js`). | `frontend/src/pmp_frontend/` — one module per screen (`projects_page.py`, `planning.py`, `chat_page.py`, …), shared frame and menu in `shell.py`, house style in `theme.py`, all backend calls in `api.py` |
| **Backend** | FastAPI, SQLAlchemy 2.0, Pydantic | The REST API under `/api/...`, all business rules and permissions, and the background jobs (section 4). | `backend/src/pmp_backend/` — `api/` (HTTP only), `services/` (rules and integrations), `models.py` (tables), `settings.py` (every setting) |
| **Database** | PostgreSQL 16 | All data. The schema is created and changed only by Alembic migrations (`backend/migrations/versions/0001` … `0039`). | `backend/migrations/` |
| **Volumes** | Docker named volumes | Files that don't belong in the database: Project photos (`photos`), Chat files (`chat-files`), Weekly update photos and videos (`social-media`), and the frontend's login storage (`frontend-storage`, so a deploy doesn't log everyone out). | `compose.yml` |
| **backup** | `postgres:16` image running a shell script | Nightly database dump and file archives, weekly social media archive, restore test after every deploy (ADR 0005). | `backup/backup.sh`, [`backups.md`](backups.md) |
| **Ingress** | Caddy 2 (in the repo) or VIVES' own nginx (live site) | HTTPS, security headers, and the rule that only the frontend is public: of the backend only `/api/health` and the Publish links `/social/<code>` are forwarded (ADR 0006, ADR 0010). | `Caddyfile`; live site: see [`handover.md`](handover.md) section 2 |

### External services

| Service | Used for | Settings | More |
|---|---|---|---|
| VIVES **Authentik** | VIVES login for every Role (OpenID Connect, Authorization Code + PKCE); the Role comes from a Role group | VIVES login screen, or `AUTHENTIK_*` | [`authentik.md`](authentik.md), ADR 0011 |
| **GitHub** | One empty public repository per Project, Members get write and the Product Owner admin (Check members) | `GITHUB_ORG`, `GITHUB_TOKEN` | [`handover.md`](handover.md) §4 |
| **Trello** | One private board per Project in its own free Workspace | `TRELLO_API_KEY`, `TRELLO_TOKEN` | ADR 0002, ADR 0007, [`handover.md`](handover.md) §5 |
| School **LLM** | Post suggestions and the Weekly slideshow text; gets only fixed inputs, answers in strict JSON | `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` | ADR 0009 |
| **Instagram** | Publishing Scheduled posts (Reels uploaded directly, photos via a Publish link) | `INSTAGRAM_*`, `PUBLIC_MEDIA_URL` | [`instagram.md`](instagram.md), ADR 0010 |
| **TikTok** | Also on TikTok videos (Direct Post) and the Weekly slideshow (to the TikTok inbox) | `TIKTOK_*`; the account itself via **Connect TikTok** | [`tiktok.md`](tiktok.md) |
| **SMTP** mailbox | The 08:30 Daily email | `SMTP_*`, `MAIL_FROM`, `SITE_URL` | [`handover.md`](handover.md) §6 |
| Browser **push services** | Browser notifications without an open tab (Web Push) | `VAPID_*` | [`handover.md`](handover.md) §12b |

## 3. Data model

The main tables (all in `backend/src/pmp_backend/models.py`), grouped like the screens:

| Group | Tables |
|---|---|
| People and Projects | `users` (every User, one Role, `project_id` for a Student's one Project), `projects` (Product Owner, Team size, status, Makers, repository and Trello board ids), `project_clients` |
| Top 3 | `top3_round` (one row), `top3_choices` |
| GitHub / Trello | `repo_grants`, `trello_grants` (who the platform itself gave access, so Check members never removes people it didn't add) |
| Planning | `deadlines`, `meetings`, `weekly_slots`, `weekly_slot_skips`, `daily_emails_sent` |
| Chat | `chat_messages`, `chat_files`, `chat_reactions`, `chat_mentions`, `chat_reads`, `chat_guests` |
| Social media | `social_settings` (one row), `weekly_updates`, `weekly_media`, `post_suggestions`, `tiktok_posts`, `weekly_slideshows`, `weekly_slideshow_photos`, `publish_links`, `channel_tokens` |
| Login and notifications | `vives_login_settings`, `break_glass_codes`, `push_subscriptions` |

ADR 0004 explains the starting point (a Student is a Member of at most one Project, so membership is a column, not a link table).

## 4. Background jobs

The backend runs these tasks itself (started in `app.py`, no separate scheduler or cron). All times are Belgian time.

| Job | When | What | Needs |
|---|---|---|---|
| Daily email | checks every 5 min; sends from 08:30, catching up until 18:00 | One email per person on days with Deadlines or Meetings | `SMTP_HOST` |
| Post suggestions | checks every minute; 07:00 on the Upload deadline's weekday, a week after the Upload week | Asks the LLM for a Post suggestion per Project; 3 tries, 20 min apart | `LLM_API_KEY` |
| Posting | every minute | Publishes Scheduled posts at their Posting time, retries once after 10 min, else moves them to To post today | Instagram/TikTok settings (else everything goes to To post today) |
| Weekly slideshow | every minute | Puts the slideshow together at the Slideshow cut-off and lets the LLM write its text | — |
| TikTok alerts as Web Push | every 30 s | Pushes new alert states to staff | `VAPID_*` |
| Chat clean-up | daily | Deletes Chats of Projects archived more than 6 months ago | — |
| Media clean-up | daily | Deletes never-posted Weekly update media 4 months after their Upload week, and expired Publish links | — |
| Video processing | on upload, and resumed after a restart | Makes an Instagram-ready copy and a small copy for the AI (ffmpeg from `imageio-ffmpeg`) | — |

The jobs and the "is typing" state live in the one backend process, so the backend runs as a single process (ADR 0008).

## 5. Two flows step by step

### Logging in with VIVES login

```mermaid
sequenceDiagram
    actor U as Browser
    participant FE as Frontend
    participant BE as Backend
    participant A as Authentik
    U->>FE: Log in with VIVES
    FE->>BE: Authentik's address and client id
    FE->>FE: make PKCE verifier, state and nonce (kept in this browser's session)
    FE-->>U: redirect to Authentik
    U->>A: log in (VIVES account)
    A-->>U: redirect to /auth/callback?code=…
    U->>FE: /auth/callback
    FE->>BE: code + PKCE verifier
    BE->>A: exchange code, fetch signing keys (HTTPS)
    BE->>BE: check ID token, find or create the User, Role from the Role group
    BE-->>FE: platform token (JWT, 8 h)
    FE-->>U: home screen of the Role
```

Because the redirect is done by the browser, this works even while the server has only a private address; the server only needs outgoing HTTPS to Authentik (ADR 0011). When Authentik is down, `pmp-break-glass` on the server prints a one-time Superuser link.

### From a Weekly update to a post

```mermaid
flowchart LR
    S["Students<br/>Weekly update:<br/>text + ≤5 photos + 1 video"] -->|"Quality check, Consent tick"| WU[("weekly_updates<br/>weekly_media")]
    WU -->|"07:00, a week later"| AI["School LLM<br/>Post suggestion (JSON)"]
    AI --> R["Teacher: Review<br/>edit · Refuse · Generate again"]
    R -->|"Post"| SP["Scheduled post<br/>next free Posting time"]
    SP -->|"automatic"| CH["Instagram / TikTok"]
    SP -->|"no settings or failed twice"| TP["To post today<br/>(by hand)"]
```

Nothing reaches social media without a person's Review, and the AI never sees names or settings (ADR 0009).

## 6. Deployment

```mermaid
flowchart TB
    DEV["Developer<br/>branch + pull request"] --> GHR
    subgraph GitHub["GitHub (vives-project-xp/ProjectManagementPlatform)"]
        GHR["Repository"]
        CI["CI workflow<br/>GitHub-hosted runner:<br/>Ruff + backend and frontend tests<br/>on PostgreSQL 16"]
    end
    GHR -->|"every PR and push to main"| CI
    CI -->|"green on a push to main"| DEP
    subgraph VM["Server (Debian + Docker)"]
        DEP["Deploy workflow<br/>self-hosted runner (user github-runner)"]
        ENV[["/opt/pmp/.env<br/>(secrets, mode 600)"]]
        subgraph Compose["Compose project pmp"]
            C1["db"]
            C2["backend"]
            C3["frontend"]
            C4["backup"]
            C5["ingress: caddy or VIVES nginx"]
        end
    end
    ENV --> DEP
    DEP -->|"build · migrate · up · health check · restore test"| Compose
```

- **CI** (`.github/workflows/ci.yml`) runs on GitHub's own runners for every pull request and every push to `main`.
- **Deploy** (`.github/workflows/deploy.yml`) runs only after CI passed for a push to `main`, on the self-hosted runner on the server (ADR 0001). It builds the images on the server (no image registry), starts the database, runs `alembic upgrade head`, starts everything, checks `https://<SITE_ADDRESS>/api/health`, and runs a backup restore test.
- The repository is public, so the self-hosted runner is **never** used for pull requests (a fork could run code on the server).
- Secrets live only in `/opt/pmp/.env` on the server, never in the repository.
- **Live site (December 2026):** VIVES' own nginx ingress replaces the repo's Caddy through an extra Compose file (`COMPOSE_FILE` in `.env`) and runs the backend and frontend read-only as fixed users; details in [`handover.md`](handover.md) section 2.

How to set it up from scratch: [`installation.md`](installation.md).

## 7. Security choices

| Choice | Why | Where |
|---|---|---|
| Only the frontend is public; the REST API stays inside Docker | Smaller attack surface; the API's errors and endpoints aren't reachable | ADR 0006, `Caddyfile` |
| VIVES login (OIDC), checked by the backend; no password login once on | One place where people are managed; no password form to attack | ADR 0011, [`authentik.md`](authentik.md) |
| Break-glass link only from a command on the server | A way in when Authentik fails without a hidden password form | ADR 0011 |
| Role checks in the backend for every endpoint | The frontend hides what you can't do, the backend refuses it | `backend/src/pmp_backend/api/deps.py` |
| Every API route needs a logged-in User (except logging in and Publish links), guarded by a test; Students and Clients only reach their own Projects' data | A new route can't be added without a login check by mistake | `backend/tests/test_every_route_is_protected.py`, the services' access checks (`chat.readable_project`, `photos.read_photo`, `social.read_medium`, `clients.followed_project`) |
| Chat files, Project photos and Weekly media are sent `Cache-Control: no-store` | Someone removed from a Project loses access at once, not after the browser's copy expires (R34) | `chat_page.py`, `photos.py`, `social_page.py` |
| Passwords hashed with Argon2, JWT valid 8 hours, 15-minute lock after 5 wrong passwords | Only for password login (VIVES login off) | `services/auth.py`, `security.py` |
| Security headers, `Secure` + `SameSite=Lax` session cookie | Clickjacking, sniffing, cookie theft | `Caddyfile`, `frontend/.../main.py` |
| The AI gets fixed inputs only and its answer is checked; a person reviews every post | Prompt injection can at worst change a caption a Teacher reads first | ADR 0009 |
| Publish links are random, single-purpose and expire after 1 hour | Photos are public only while a Channel downloads them | ADR 0010 |
| Consent tick and Quality check at every upload; never-posted media deleted after 4 months | Image rights and privacy of Students | `CONTEXT.md` (Consent tick, Media) |
| Secrets only in `/opt/pmp/.env` (mode 600); `.gitignore` blocks `.env`, `logins.txt` and key files | Public repository | `.gitignore`, [`handover.md`](handover.md) |
| Self-hosted runner only on pushes to `main` | Public repository: forks must not run code on the server | ADR 0001, `deploy.yml` |

## 8. Architecture decisions (ADRs)

| ADR | Decision |
|---|---|
| [0001](adr/0001-deploy-from-self-hosted-runner-on-the-vm.md) | Deploy from a self-hosted runner on the server |
| [0002](adr/0002-integrate-trello-instead-of-building-a-task-board.md) | Integrate Trello instead of building a task board |
| [0003](adr/0003-nicegui-frontend-as-a-separate-app-over-the-rest-api.md) | NiceGUI frontend as a separate app over the REST API |
| [0004](adr/0004-two-table-data-model-for-the-mvp.md) | Two-table data model for the MVP |
| [0005](adr/0005-database-backups-in-a-compose-service.md) | Database backups in a Compose service |
| [0006](adr/0006-only-the-frontend-is-public.md) | Only the frontend is public |
| [0007](adr/0007-one-free-trello-workspace-per-project.md) | One free Trello Workspace per Project |
| [0008](adr/0008-chat-updates-by-polling.md) | Chat updates by polling |
| [0009](adr/0009-post-suggestions-from-the-school-llm-with-fixed-inputs.md) | Post suggestions from the school LLM with fixed inputs |
| [0010](adr/0010-media-for-channels-served-by-short-lived-links.md) | Media for Channels served by short-lived links |
| [0011](adr/0011-vives-login-through-authentik-oidc.md) | VIVES login through Authentik (OpenID Connect) |
