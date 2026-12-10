# Development process

How the team built the Project Management Platform: the method, where every kind of information lives, how a change goes from an idea to the live site, and how quality is checked. The promo video [`Media/promo.mp4`](../Media/promo.mp4) shows the same process from 1:44, following one feature (the Quality check) from discovery to deploy.

## 1. Team and method

- **Team:** Delmar Ramcic, Ocean Dekeyser and Finn Van Peteghem (Elektronica-ICT, VIVES Brugge), Project Experience 2026-2027, semester 1.
- **Product owner:** Ronny Mees. The project brief is "PX 6 Projectfiche Project Management Platform".
- **Scrum** in weekly iterations: every week a short scrum (what was done, what's next), written down in [`Scrum/scrum.md`](../Scrum/scrum.md) (in Dutch, newest week on top). The demos of 15 October and 19 November and the final presentation on 17 December 2026 are the course's fixed milestones.
- **AI-assisted development:** the team used **Claude Code** (Anthropic's coding assistant) with a set of workflow skills by Matt Pocock. The AI asks the questions, writes specs, tickets, code, tests and documentation; **the team decides**: they answer every discovery question, choose between options, review and test every change and decide what is merged. Every decision is written down in the repository, not left in a chat.

## 2. From idea to live site

```mermaid
flowchart LR
    D["1. Discovery<br/>grilling session"] --> S["2. Spec<br/>parent issue"]
    S --> T["3. Tickets<br/>sub-issues, blocked-by"]
    T --> I["4. Implement<br/>one ticket, one branch"]
    I --> P["5. Pull request<br/>+ CI"]
    P --> R["6. Review + test<br/>by the team"]
    R --> M["7. Merge into main"]
    M --> DEP["8. Deploy<br/>to the server"]
```

1. **Discovery ("grilling", `/grill-with-docs`).** Before a feature is built, the AI asks the team numbered questions in rounds (for example Q1-Q26 for social media, Q1-Q31 for VIVES login), each with a recommended answer. The answers settle scope, rules and edge cases. New domain words go into [`CONTEXT.md`](../CONTEXT.md) (the glossary every screen and every line of code uses), and decisions that are hard to reverse become an **ADR** in [`docs/adr/`](adr/).
2. **Spec (`/to-spec`).** The result becomes one GitHub issue, the **spec**: the problem, the solution, user stories, decisions, what is out of scope and how it will be tested. Example: [#110 Social media posts](https://github.com/vives-project-xp/ProjectManagementPlatform/issues/110).
3. **Tickets (`/to-tickets`).** The spec is cut into **tickets**: GitHub sub-issues of the spec, each a thin vertical slice (database, API, screen and tests) that can be built, tested and deployed on its own, with acceptance criteria. GitHub's native **blocked-by** links fix the order. Example: #111 → #116, then #117 and #118.
4. **Implement (`/implement #N`).** **One ticket at a time**, always an unblocked one, on its own branch (`feat/…`, `fix/…`, `docs/…`). Code follows [`coding-standards.md`](coding-standards.md); tests are written with the change.
5. **Pull request + CI.** Every change reaches `main` only through a pull request **against `main`** (never stacked on another branch). CI runs Ruff and the backend and frontend test suites on GitHub's runners.
6. **Review and test by the team.** A team member reads the pull request, tries the change and merges it. Visual changes are checked with a screenshot of a local preview first. Whatever happens on the pull request, nothing is deployed unless CI passes again on `main`.
7. **Merge.** The ticket is closed with a comment; the spec is closed when its last ticket is.
8. **Deploy.** CI runs again on `main`; when it is green, the Deploy workflow puts the change live on the server, including database migrations and a backup restore test (see [`installation.md`](installation.md#44-first-deploy)).

Smaller things follow a lighter path: a **change request** from the team (a different layout, a new button) is done in one pull request without a spec, and recorded in the changelog.

### Why GitHub Issues and not Trello

The course guide asks teams to plan in Trello and not in GitHub Issues. This team deliberately keeps its **specs, tickets and backlog in GitHub Issues**, because the AI workflow reads and writes them with the `gh` command line tool: a ticket, its spec, the pull request that implements it and the commits are linked to each other, and stay in the repository's history for whoever takes the platform over. The weekly scrum notes are in `Scrum/scrum.md`. The issue tracker conventions are in [`docs/agents/`](agents/) (`issue-tracker.md`, `triage-labels.md`, `domain.md`): the configuration the AI skills read.

## 3. What was built, in order

| Date (2026) | Spec | What |
|---|---|---|
| 1 Oct | #3, #24 | Discovery (Q1-Q32), the MVP (#4-#13: login, Users, Projects, Members, archive, My project, backups) and the first improvements |
| 8 Oct | #37, #49 | Top 3; security hardening; GitHub repositories; CSV import |
| 15 Oct | #61, #68 | Trello boards; Deadlines, Meetings and the Daily email; the footer |
| 22-29 Oct | #91 | Project Chat (files, replies, reactions, mentions, search, clean-up) |
| 12 Nov | #110 | Social media: Weekly updates, Quality check, AI Post suggestions, Review, Scheduled posts |
| 19 Nov | #110, #132 | Instagram publishing, 4-month clean-up; Clients |
| 26 Nov | #145, #160 | TikTok and browser notifications; VIVES login (Authentik) |
| 3-10 Dec | — | Web Push, layout change requests (R19-R22), Programme/Year removed, promo video, final documentation |

[`CHANGELOG.md`](CHANGELOG.md) has the full list: every change request (before → asked → changed → where), every spec, ticket and fix by date, and every commit.

## 4. Quality

| Check | What | When |
|---|---|---|
| **Backend tests** (`backend/tests/`) | API-level tests with pytest against a real PostgreSQL (no database mocks) | Every pull request and push to `main` |
| **Frontend tests** (`frontend/tests/`) | NiceGUI's test client clicks through the real screens, with the real backend running in the same process | Every pull request and push to `main` |
| **Fakes for external services** | GitHub, Trello, the LLM, Instagram, TikTok, Authentik, email and Web Push are replaced by fakes in `backend/src/pmp_backend/testing.py`, so tests need no account and never touch real data | Always |
| **Ruff** | Lint and formatting (`ruff.toml`) | Every pull request |
| **Real tries** | Each integration was tried once against a real test account (results commented on the ticket) | Once per integration |
| **Deploy checks** | Health check and a backup restore test after every deploy | Every deploy |
| **Team review** | Reading the pull request and using the change on the site | Every pull request |

How to run the tests yourself: [`installation.md`](installation.md#3-run-the-tests).

## 5. Where everything is written down

| What | Where |
|---|---|
| What the platform is, quick start | [`README.md`](../README.md) |
| The domain language (every term the screens use) | [`CONTEXT.md`](../CONTEXT.md) |
| Decisions and why | [`docs/adr/`](adr/) |
| How it is built | [`docs/architecture.md`](architecture.md) |
| Installing, testing, deploying, every setting | [`docs/installation.md`](installation.md) |
| Using it, per Role | [`docs/user-guide.md`](user-guide.md) |
| Handing it over to VIVES IT | [`docs/handover.md`](handover.md), [`docs/authentik.md`](authentik.md), [`docs/instagram.md`](instagram.md), [`docs/tiktok.md`](tiktok.md), [`docs/backups.md`](backups.md) |
| Rules for code | [`docs/coding-standards.md`](coding-standards.md) |
| Everything that changed | [`docs/CHANGELOG.md`](CHANGELOG.md) |
| Specs and tickets | [GitHub Issues](https://github.com/vives-project-xp/ProjectManagementPlatform/issues?q=is%3Aissue) |
| Weekly scrum notes | [`Scrum/scrum.md`](../Scrum/scrum.md) |
| Posters, promo video, demo photos | [`poster_project_manager.png`](../Media/poster_project_manager.png), [`Final_Poster_Project_Management_Platform.pdf`](../Media/Final_Poster_Project_Management_Platform.pdf), [`Media/`](../Media/) |
| Terms of Service and Privacy Policy (for the TikTok app) | [`docs/legal/`](legal/) |

Secrets (tokens, passwords, keys) are never written in any of these: only in `/opt/pmp/.env` on the server.
