# Project Management Platform

A central web application for coaches and students of **Project Experience** at VIVES University of Applied Sciences (Elektronica-ICT Brugge, project 6). Coaches create and follow up student projects (with a GitHub repository and a Trello board made automatically), students log their weekly progress with photos and videos, and the school's AI turns those updates into social media posts that a coach reviews before they go out.

**Product owner:** Ronny Mees · **Team:** Delmar Ramcic, Ocean Dekeyser, Finn Van Peteghem · **Live:** <https://projectmanagement.voltlab.net> (VIVES login)

![A Project's page](docs/images/project-page.png)

> **New here?** Use the platform: [user guide](docs/user-guide.md). Install or run it: [installation](docs/installation.md). Take it over (VIVES IT): [handover](docs/handover.md).

## Why

Running student projects means many separate steps and tools: creating teams and projects, setting up repositories, granting students access, tracking tasks, following up progress, and a lot of valuable photo and video material gets lost along the way.

This platform centralises and automates that work so coaches can spend more time on actual coaching, and turns weekly student updates into a visual project log and AI-assisted communication material.

## What it does

| For | Features |
|---|---|
| **Teachers** (coaches) | Projects with a cover photo, teams (Members) and Clients; the **Top 3** round in which Students choose a Project; one-click **GitHub repositories** and **Trello boards** with the right people and permissions; **Planning** with Deadlines, Meetings and a weekly meeting; a **Chat** per Project; **Post suggestions** from the school's AI to review, and **Scheduled posts** on Instagram and TikTok |
| **Students** | Choose a Top 3, see their Project, repository and board, write the **Weekly update** with photos and a video (checked for quality at upload), see their planning, chat, get a **Daily email** and browser notifications |
| **Clients** (outside VIVES) | Follow their Projects read-only, including the Weekly updates, and talk in the Chat |
| **Superuser** | Users, the social media settings (Upload deadline, Posting times, hashtags, TikTok connection) and **VIVES login** (Authentik) |

| | |
|---|---|
| ![Planning](docs/images/planning.png) | ![Weekly update](docs/images/weekly-update.png) |
| ![AI Post suggestion in Review](docs/images/post-suggestion.png) | ![Chat](docs/images/chat.png) |

A 2-minute-39 tour of the site and of how it was built: [`Media/promo.mp4`](Media/promo.mp4).

## Documentation

| Document | What's in it |
|---|---|
| [User guide](docs/user-guide.md) | How to use every screen, per Role (Superuser, Teacher, Student, Client), and a semester step by step |
| [Installation](docs/installation.md) | Run it on your computer, run the tests, install it on a fresh server, **every setting**, every account it can use, troubleshooting |
| [Architecture](docs/architecture.md) | Block diagram, components, data model, background jobs, deployment, security choices |
| [Development process](docs/development-process.md) | How the team worked: discovery → spec → tickets → one ticket at a time → pull request + CI → review → deploy; tests; where everything is written down |
| [`CONTEXT.md`](CONTEXT.md) | The domain language: what Project, Member, Weekly update, Post suggestion, … mean exactly |
| [ADRs](docs/adr/) | The 11 architecture decisions and why |
| [Handover](docs/handover.md) | For VIVES IT: the live server, and how to replace every team account and token with one of VIVES, with a checklist |
| [VIVES login](docs/authentik.md) · [Instagram](docs/instagram.md) · [TikTok](docs/tiktok.md) · [Backups](docs/backups.md) | Setting up each integration; backups and restoring |
| [Coding standards](docs/coding-standards.md) | Rules every change follows |
| [Changelog](docs/CHANGELOG.md) | Everything built and changed, including every change the team asked for (before → asked → changed) |
| [Scrum notes](Scrum/scrum.md) | Weekly scrum of the team (Dutch) |
| [Terms](docs/legal/terms-of-service.md) · [Privacy](docs/legal/privacy-policy.md) | For the TikTok developer app |

## Quick start

With [Git](https://git-scm.com/) and [Docker](https://docs.docker.com/get-docker/):

```bash
git clone https://github.com/vives-project-xp/ProjectManagementPlatform.git
cd ProjectManagementPlatform
cp .env.example .env          # set POSTGRES_PASSWORD, JWT_SECRET, STORAGE_SECRET; add BACKUP_PATH=./backups
# create logins.txt with one "role,email,password" line per Role (see docs/installation.md)
docker compose build
docker compose up -d --wait db
docker compose run --rm backend alembic upgrade head
docker compose up -d
```

Open <https://localhost>, accept the certificate warning, log in with an account from `logins.txt`. Details, the tests and the server install: [`docs/installation.md`](docs/installation.md).

## Tech stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16 (`backend/`)
- **Frontend:** Python 3.12, NiceGUI, talking to the backend only through its REST API (`frontend/`, ADR 0003)
- **Delivery:** Docker Compose; CI on GitHub Actions; deployed by a self-hosted runner on the server (ADR 0001). HTTPS by Caddy (`Caddyfile`), or, on the live site, by VIVES' own nginx
- **Integrations:** VIVES Authentik (OpenID Connect), GitHub, Trello, the school's LLM, Instagram, TikTok, SMTP, Web Push
- **Tooling:** [uv](https://docs.astral.sh/uv/), Ruff, pytest

## Repository layout

```text
backend/            FastAPI REST API: api/ (HTTP), services/ (rules + integrations), models.py, migrations/
frontend/           NiceGUI screens, one module per screen; api.py talks to the backend
backup/backup.sh    nightly backups and the restore test (docs/backups.md)
compose.yml         the production stack; compose.test.yml: the test database
Caddyfile           HTTPS and the "only the frontend is public" rule
.github/workflows/  ci.yml (lint + tests), deploy.yml (deploy on the server)
docs/               all documentation; docs/adr/ the decisions; docs/images/ screenshots
Media/              promo video; Media/extras/ the scripts and CC0 photos that made it
Scrum/              weekly scrum notes
CONTEXT.md          the domain language
```

## Project deliverables

| Deliverable | File |
|---|---|
| Introduction poster | [`poster_project_manager.png`](Media/poster_project_manager.png) |
| Final poster | [`Final_Poster_Project_Management_Platform.pdf`](Media/Final_Poster_Project_Management_Platform.pdf) |
| Photos and video for social media | [`Media/promo.mp4`](Media/promo.mp4), screenshots in [`docs/images/`](docs/images/) |
| Final presentation | **TODO (team):** add the slides (PDF) of the 17 December 2026 presentation, e.g. as `docs/presentation.pdf`, and link them here |
| Documentation | [`docs/`](docs/) (see the table above) |

## Scope and what's next

The MVP (project management and automation for coaches) and the project log with AI content for students from the project brief are built. The brief's possible extensions are **not** built:

- **v2, budget and orders:** project budget, expenses and orders, linked documents, budget visualisation;
- **v3, evaluation and feedback:** evaluation moments, feedback per student or team, progress over time.

Open items for taking the platform over (VIVES accounts instead of the team's test accounts, backups off the server) are in the checklist at the end of [`docs/handover.md`](docs/handover.md).
