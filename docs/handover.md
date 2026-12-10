# Handover to VIVES IT

The platform runs today on **the student team's own test accounts**: a team Gmail, a GitHub test organisation, a team member's Trello account, a personal school LLM key, and test Instagram and TikTok accounts. This guide moves every one of them to accounts owned by VIVES. Follow it from top to bottom and nothing keeps depending on the team.

Installing the platform on a fresh server, and every setting with where to get it, is in [`installation.md`](installation.md); this guide is about the live server and its accounts.

Secret values never go in this repository, in chat, or in an issue. They live in **one file on the server**, `/opt/pmp/.env` (owner `github-runner`, mode `600`). Only the TikTok account's tokens live in the database, set with **Connect TikTok** (section 9).

**State on 2026-12-03:** the site runs at `https://projectmanagement.voltlab.net` behind VIVES' own nginx (section 2), everyone logs in with **VIVES login** (Authentik), and the team's test Users, test Projects, test repositories and test Trello boards are deleted. What still runs on the team's accounts: GitHub token + test organisation, Trello, Gmail, the LLM key, Instagram and TikTok.

## Swapping a credential: the short version

Every external account below is swapped the same way:

1. **Get the new value** as described in its section (e.g. a new GitHub token).
2. **Put it in `/opt/pmp/.env`** on the VM, as root:
   ```bash
   nano /opt/pmp/.env          # change the line KEY=value
   chown github-runner:github-runner /opt/pmp/.env && chmod 600 /opt/pmp/.env
   ```
   One `KEY=value` per line, Unix line endings (section 11).
3. **Recreate the backend** so it reads the file again (section 12, a few seconds of downtime).
4. **Check that it works** (table below), then **delete or revoke the old value** at its provider.

| What | Settings | Check after swapping |
|---|---|---|
| GitHub | `GITHUB_ORG`, `GITHUB_TOKEN` | **Projects → GitHub → Check all members** runs without an error |
| Trello | `TRELLO_API_KEY`, `TRELLO_TOKEN` | **Projects → Trello → Check all Trello members** runs without an error |
| Email | `SMTP_*`, `MAIL_FROM` | the next 08:30 Daily email arrives; failures are in `docker logs pmp-backend-1` |
| AI | `LLM_API_KEY` | the next Post suggestion is written; failures are in `docker logs pmp-backend-1` |
| Instagram | `INSTAGRAM_*` | the next Scheduled post is published; failures show on **Scheduled posts** |
| TikTok app | `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REDIRECT_URI` | then **Social media → TikTok → Connect again** (the old tokens belong to the old app); the card says "Connected as …" |
| TikTok account only | nothing in `.env` | **Social media → TikTok → Connect again**, logged in with the other TikTok account |
| VIVES login | the **VIVES login** screen, or `AUTHENTIK_*` | a Setup test on the **VIVES login** screen ([`authentik.md`](authentik.md)) |
| Web Push keys | `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` (section 12b) | **My account → Send a test notification** says "Sent as a push" |

## 1. What is replaced

| What | Today (student team test) | Replace with (VIVES) | Section |
|---|---|---|---|
| Server | VM `10.20.10.33` with hostname `projectmanagement.voltlab.net` (done) behind VIVES' nginx; `PUBLIC_MEDIA_URL` not set yet | `PUBLIC_MEDIA_URL`, a VIVES-managed root password, backups off the VM | 2 |
| Code and deploys | Repo `vives-project-xp/ProjectManagementPlatform`, self-hosted runner `px6-vm` | Same repo (or a fork owned by VIVES), runner registered by VIVES | 3 |
| Project repositories | GitHub test organisation `ProjectManagementVives` | The VIVES organisation for student projects (e.g. `vives-project-xp`) and a token from its owner | 4 |
| Trello boards | A team member's **personal** Trello account | A **dedicated** Trello account of VIVES | 5 |
| Daily email | The team's Gmail with an app password | A VIVES mailbox (or VIVES SMTP relay) | 6 |
| AI for Post suggestions | A personal key from the school's LiteLLM portal | A key for VIVES (a service key, not a person's) | 7 |
| Instagram | Test account `@vivesbruggepx6` with the team's Meta app *VIVES PMP* | The real VIVES Instagram, with a Meta app owned by VIVES | 8 |
| TikTok | Team developer app *VIVES PMP* (sandbox), team test account | The real VIVES TikTok, with a TikTok developer app owned by VIVES | 9 |
| Logins | **Done:** VIVES login (Authentik) is on, test Users and test data removed (2026-12-03) | Nothing; Users come from Authentik | 10 |

## 2. Server

Requirements: Debian (or another Linux) with **Docker** and **Docker Compose v2**, 2 vCPU, 4 GB RAM, 40 GB disk (more if many videos are kept; staff see a warning above 80%).

1. **Hostname, certificate and ingress (done by VIVES' Superuser, 2026-11-27).** The site is `https://projectmanagement.voltlab.net` (Cloudflare in front). `SITE_URL=https://projectmanagement.voltlab.net` is in `/opt/pmp/.env`. The repo's Caddy is switched off on this VM: `COMPOSE_FILE=compose.yml:/etc/pmpIngress/compose.yaml` in `.env` adds VIVES' own override. It scales `caddy` to 0, adds an nginx `ingress` (config `/etc/pmpIngress/nginx.conf`, certificate in `/etc/pmpIngress/tls`), and runs the backend and frontend read-only as uid 21001/21002. So:
   - changes to the repo's `Caddyfile` **don't reach this VM**: change `/etc/pmpIngress/nginx.conf` instead (it already forwards only `/api/health` and `/social/<code>` to the backend, like ADR 0006);
   - the Deploy works with it unchanged (`docker compose` reads `COMPOSE_FILE` from `.env`);
   - `SITE_ADDRESS` stays `10.20.10.33`: the Deploy's health check uses it.
2. **`/social/*` from the internet:** `https://projectmanagement.voltlab.net/social/<code>` already reaches the backend. Instagram and TikTok download photos from these short-lived links (ADR 0010). Set `PUBLIC_MEDIA_URL=https://projectmanagement.voltlab.net` to switch photo publishing on.
3. **Ports:** 80 and 443 in, and 443 out (GitHub, Trello, Meta, TikTok, the LLM, Authentik, Google Fonts) plus 587 out (SMTP).
4. **Backups:** the `backup` service writes nightly database dumps and weekly media archives to `/opt/pmp/backups` on the same VM, so they still need copying off the VM. See [`backups.md`](backups.md).
5. **Root password:** it was shared with the student team and VIVES' Superuser. Change it once the team is done.

## 3. Code and deploys

1. **Repository:** keep `vives-project-xp/ProjectManagementPlatform`, or fork it into a VIVES organisation. Every change goes through a pull request; CI runs on GitHub's own runners.
2. **Self-hosted runner** on the VM (Deploy only, ADR 0001):
   - Repo → **Settings → Actions → Runners → New self-hosted runner** (Linux x64). Install it under a user `github-runner` in the `docker` group, with the labels `self-hosted, linux, x64, vm`, as a systemd service (`./svc.sh install github-runner && ./svc.sh start`).
   - Remove the old runner `px6-vm` from the repo settings.
   - The repo is **public**, so the runner is only used for pushes to `main`, never for pull requests. Keep it that way.
3. **First deploy:** create `/opt/pmp/.env` (section 11) and `/opt/pmp/logins.txt` (section 10), owned by `github-runner`, mode `600`. Then push to `main` (or re-run the last **Deploy** workflow). The Deploy builds the images, runs the database migrations, starts everything, checks `/api/health` and runs a restore test of the backup.

## 4. GitHub: Project repositories

The platform creates one public, empty repository per Project in an organisation, and gives Members write access and the Product Owner admin access (spec #49).

1. Pick the organisation, e.g. `vives-project-xp`. Its **owner** creates a **fine-grained personal access token**:
   - Resource owner: that organisation. Repository access: **All repositories**.
   - Permissions: Repository **Administration: Read and write** (creating repositories, inviting collaborators) and **Metadata: Read**; Organisation **Members: Read**.
   - The longest expiry the organisation allows, with a calendar reminder to renew it.
2. In `/opt/pmp/.env`: `GITHUB_ORG=<organisation>` and `GITHUB_TOKEN=<token>`.
3. Recreate the backend (section 12) and check it (top of this guide).
4. **Clean up:** the test organisation `ProjectManagementVives` is empty since 2026-12-03 (test repositories deleted). Delete the team's old token (GitHub → Settings → Developer settings → Fine-grained tokens), then the organisation itself if nobody needs it.
5. Projects that already have a repository keep pointing at their repository. Re-linking to another organisation isn't built in: transfer those repositories first (GitHub's **Transfer**), or ask the team for a small script.

## 5. Trello: Project boards

One free Workspace per Project with one private board (lists Backlog/To do/Doing/Review/Done), owned by **one dedicated Trello account** (spec #61, ADR 0007).

1. Create a Trello account for VIVES, e.g. `pmp@vives.be` (not a person's own account).
2. Logged in as that account, go to <https://trello.com/power-ups/admin> → **New** (a Power-Up / API key for "VIVES PMP") → **API key**. Next to the key, click **Token** and allow it. That gives the token.
3. In `/opt/pmp/.env`: `TRELLO_API_KEY=<key>` and `TRELLO_TOKEN=<token>`. Recreate the backend (section 12) and check it (top of this guide).
4. **Clean up:** the test boards were deleted on 2026-12-03. Boards the platform makes before the swap belong to the team member's personal account: add the VIVES account as admin (Trello → board → Share) before the swap. Then the team member **revokes** the old token: Trello → Account → Settings → Applications → Revoke.

## 6. Email: the 08:30 Daily email

1. A VIVES mailbox that may send over SMTP with STARTTLS (port 587), or the VIVES SMTP relay.
2. In `/opt/pmp/.env`: `SMTP_HOST`, `SMTP_PORT=587`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM="VIVES Project Experience <pmp@vives.be>"`, and `SITE_URL` (the address in the email's link).
3. **Clean up:** in the team's Gmail, delete the app password (Google account → Security → App passwords) and change the account's password.

## 7. AI: Post suggestions

The school's shared LLM endpoint (ADR 0009) at `https://api.llm.mechatronics.be/v1`, model `qwen3.8-27b`.

1. Ask the endpoint's owner for a key in VIVES' name (a service key), not a person's.
2. In `/opt/pmp/.env`: `LLM_API_KEY=<key>` (keep `LLM_BASE_URL` and `LLM_MODEL` unless the endpoint changes).
3. **Clean up:** the team member deletes their personal key in the LiteLLM portal.

## 8. Instagram

Full details are in [`instagram.md`](instagram.md). In short:

1. The VIVES Instagram account must be a **Business** (professional) account.
2. A **Meta developer app** owned by VIVES, under a **business portfolio** of VIVES (business.facebook.com). Since 2026, Meta gives new apps **API setup with Unified login**: Instagram API → configuration with the Instagram account as asset → **2. Generate access tokens** lists the account with its id (`1784…`).
3. In `/opt/pmp/.env`:
   - `INSTAGRAM_TOKEN=<token>`
   - `INSTAGRAM_API_URL=https://graph.facebook.com/v23.0`
   - `INSTAGRAM_ACCOUNT_ID=<the 1784… id>`
   - `INSTAGRAM_REFRESH_URL=` (empty: this token never expires)
   - `PUBLIC_MEDIA_URL=https://<hostname>` (for photo posts; section 2)
4. To post for real (not only for app roles), the app needs Meta's **App Review** for `instagram_business_basic` / `instagram_content_publish` and a **verified business portfolio**.
5. **Note (2026-12-03):** Meta blocked the team app for a while ("suspicious activity"); after that was solved, the platform published a real photo post itself the same day. A VIVES-owned app replaces it anyway; check its App Dashboard for alerts.
6. **Clean up:**
   - remove the test Reel on `@vivesbruggepx6` (still there; the API can't delete it, do it in the Instagram app);
   - in the team's portfolio, remove the team's people, or **transfer the app**: add VIVES admins to the app (App roles) and the portfolio, then remove the students;
   - stop using the old token.

## 9. TikTok

Built (spec #145): Also on TikTok videos, the Weekly slideshow through the TikTok inbox, TikTok alerts. Today it runs on the team's developer app *VIVES PMP* (organisation "PX6 Project Management team", sandbox `test`) at <https://developers.tiktok.com> and a team test account.

1. A TikTok developer **organisation** for VIVES, with an app (type **Other**): products **Login Kit** and **Content Posting API** (Direct Post), scopes `user.info.basic`, `video.upload`, `video.publish`.
2. Terms of Service and Privacy Policy: [`legal/terms-of-service.md`](legal/terms-of-service.md) and [`legal/privacy-policy.md`](legal/privacy-policy.md) (adapt the contact to VIVES). TikTok wants **verified URLs** (URL properties) for production. Put them on the VIVES domain, or verify a GitHub Pages address.
3. Until TikTok's **audit** is approved, everything an app posts is visible only to the account itself, and the account must be set to **Private** in the TikTok app (otherwise TikTok refuses every post). The audit needs a demo video of the working flow.
4. **Settings** in `/opt/pmp/.env` (see [`tiktok.md`](tiktok.md)):
   - `TIKTOK_CLIENT_KEY` and `TIKTOK_CLIENT_SECRET`: the VIVES app's **Client key** and **Client secret** (app page, "Credentials");
   - `TIKTOK_REDIRECT_URI`: the redirect URI registered under Login Kit. Today it's the GitHub repo's address; with a hostname it can be any page of the VIVES site. The value in `.env` must match the registered one exactly.

   - once the VM is public (`PUBLIC_MEDIA_URL`): in the developer portal, add the URL prefix `<PUBLIC_MEDIA_URL>/social/` for the Content Posting API; TikTok gives a file name and content to put at that prefix: set them as `TIKTOK_VERIFICATION_FILE` and `TIKTOK_VERIFICATION_CONTENT`, recreate the backend, then press Verify. Until then the Weekly slideshow is posted by hand from To post today.

   Recreate the backend, then the Superuser clicks **Connect TikTok** on the **Social media** screen, logs in with the VIVES TikTok account and pastes the address TikTok opens. The platform keeps the account's tokens in the database and refreshes them every day. The connection lasts a year without use; the screen says when to connect again.
5. **Only another TikTok account** (same app): on **Social media → TikTok**, click **Connect again** and log in with that account. Nothing changes in `.env`.
6. **Clean up:** delete the test video on the team's test account (in the TikTok app: TikTok's API can't delete videos), and invite VIVES into the team's TikTok organisation and hand over ownership, or delete the team's app once VIVES has its own.

## 10. Logins and test data

**Done (2026-11-27 / 2026-12-03).** VIVES login (Authentik) is switched on: people exist only in Authentik (Role from a group; Programme and Year were dropped on 2026-12-10, #179), there's no password login and no Test login on the site, and Users are created at their first login. See [`authentik.md`](authentik.md). The team's test Users, test Projects and their data were deleted on 2026-12-03 (a backup from just before is in `/opt/pmp/backups`).

- **Way in when Authentik fails:** `docker exec pmp-backend-1 pmp-break-glass` on the VM prints a one-time Superuser login link; `docker exec pmp-backend-1 pmp-vives-login-off` switches VIVES login off.
- **Swapping the Authentik connection** (new client secret, other provider): the **VIVES login** screen can't change it while VIVES login is on. Use `AUTHENTIK_ISSUER_URL`, `AUTHENTIK_CLIENT_ID` and `AUTHENTIK_CLIENT_SECRET` in `.env` (they win over the screen), then recreate the backend and log in once to check.
- `/opt/pmp/logins.txt` only matters for an empty database with VIVES login off. The Test login (`DEV_LOGIN`) was removed from the code on 2026-12-03; a leftover `DEV_LOGIN` line in `.env` does nothing.

## 11. `/opt/pmp/.env`: every setting

Empty or missing optional settings switch that feature off (the platform keeps working).

| Setting | Required | What |
|---|---|---|
| `SITE_ADDRESS` | yes | The address the Deploy's health check uses (and Caddy serves, where Caddy runs): `10.20.10.33` |
| `SITE_URL` | | The site's address (emails, VIVES login's redirect URI): `https://projectmanagement.voltlab.net` |
| `COMPOSE_FILE` | | `compose.yml:/etc/pmpIngress/compose.yaml`: VIVES' nginx and hardening (section 2) |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | yes | The database. Changing them on an existing database needs a manual step, so keep them |
| `JWT_SECRET` | yes | Signs login tokens: `openssl rand -hex 32`. Changing it logs everyone out |
| `STORAGE_SECRET` | yes | Signs the browser session: `openssl rand -hex 32` |
| `LOGINS_PATH` | yes | `/opt/pmp/logins.txt` |
| `GITHUB_ORG`, `GITHUB_TOKEN` | | Section 4 |
| `TRELLO_API_KEY`, `TRELLO_TOKEN` | | Section 5 |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` | | Section 6 |
| `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` | | Section 7 |
| `INSTAGRAM_TOKEN`, `INSTAGRAM_API_URL`, `INSTAGRAM_ACCOUNT_ID`, `INSTAGRAM_REFRESH_URL` | | Section 8 |
| `PUBLIC_MEDIA_URL` | | Section 2: the public address Instagram/TikTok download photos from |
| `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REDIRECT_URI` | | Section 9 |
| `AUTHENTIK_ISSUER_URL`, `AUTHENTIK_CLIENT_ID`, `AUTHENTIK_CLIENT_SECRET` | | VIVES login, as an alternative to the VIVES login screen ([`authentik.md`](authentik.md)) |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` | | Web Push (section 12b). `VAPID_SUBJECT` defaults to `SITE_URL` |
| `TIKTOK_VERIFICATION_FILE`, `TIKTOK_VERIFICATION_CONTENT` | | Section 9: TikTok's URL-prefix verification of `PUBLIC_MEDIA_URL/social/` |
| `FOOTER_INSTAGRAM`, `FOOTER_TIKTOK`, `FOOTER_YOUTUBE`, `FOOTER_LINKEDIN`, `FOOTER_PRIVACY_URL`, `FOOTER_ADDRESS` | | The footer links; empty keeps the VIVES default, `none` hides one |
| `BACKUP_PATH` | | Where backups go, default `/opt/pmp/backups` |
| `DEMO_TOOLS` | | Temporary, for a live demo (#181): `true` adds **Make the AI suggestion now** and **Make the slideshow now** (Post suggestions) and **Publish now** / **Send now** (Scheduled posts) for Teachers and the Superuser. Remove the line (or set `false`) after the demo and recreate the backend |

How to write the file safely:
- one `KEY=value` per line, no spaces around `=`, and no quotes unless the value has spaces;
- **Unix line endings**: a Windows `\r` at the end of a line becomes part of the value and breaks tokens;
- `chown github-runner:github-runner /opt/pmp/.env && chmod 600 /opt/pmp/.env`.

## 12. After changing `.env`

From the runner's checkout (`/home/github-runner/actions-runner/_work/ProjectManagementPlatform/ProjectManagementPlatform`):

```bash
COMPOSE_PROJECT_NAME=pmp docker compose --env-file /opt/pmp/.env up -d --no-build backend frontend
```

(After changing nginx's config: `docker restart pmp-ingress-1`.) The site is unreachable for a few seconds. Check it with `curl -s https://<hostname>/api/health`, which should answer `{"status":"ok","database":"ok"}`.

## 12b. Web Push keys

Notifications reach browsers even without an open tab through **Web Push** (#171). It needs one key pair of the server (VAPID); no external account.

1. Make a pair on the VM: `docker exec pmp-backend-1 pmp-vapid-keys`. It prints two lines.
2. Put `VAPID_PUBLIC_KEY=…` and `VAPID_PRIVATE_KEY=…` in `/opt/pmp/.env` and recreate the backend (section 12).
3. Check: **My account → Allow notifications in this browser**, then **Send a test notification**.

Without the keys everything still works: notifications then only come from an open tab of the site. **New keys** (e.g. after a leak) make every browser subscribe again by itself at its next visit; until then, those browsers get no pushes. Keep the keys only in `.env`.

## 13. Checklist

- [x] Hostname + certificate (`projectmanagement.voltlab.net`, VIVES' nginx), `SITE_URL`, `/social/*` reachable
- [ ] `PUBLIC_MEDIA_URL` set
- [ ] Runner registered by VIVES, old runner `px6-vm` removed
- [ ] GitHub: VIVES organisation + token; old token deleted (test repositories already deleted)
- [ ] Trello: dedicated VIVES account + key/token; the personal token revoked (test boards already deleted)
- [ ] Email: VIVES mailbox; the team Gmail app password deleted
- [ ] LLM: VIVES key; the personal key deleted
- [ ] Instagram: VIVES Business account, VIVES Meta app + App Review; the team's app handed over or removed; test Reel deleted
- [ ] TikTok: VIVES developer organisation + app + audit, Connect again; the team's app handed over or removed; test video deleted
- [x] VIVES login on, Test login removed, test Users and test data removed
- [ ] Web Push keys in `.env` (`pmp-vapid-keys`)
- [ ] VM root password changed; backups copied off the VM
