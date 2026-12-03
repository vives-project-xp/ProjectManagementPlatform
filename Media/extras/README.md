# Promo video

`promo.mp4` is a promo of the platform of 2 minutes 39 seconds (1920×1080,
H.264, no sound, English subtitles burned in), paced for people who have
never seen the project. The first 1:44 show what the platform is and the site
at work; the last 55 seconds show how the team built it, by following one
feature (the Quality check) through the workflow.

| Start | Part |
|---|---|
| 0:00 | Title card |
| 0:05 | What it is and who uses it: Teachers, Students, the school's AI |
| 0:13 | 1 of 5, Projects and teams: a Teacher creates the Project "Smart Greenhouse" and adds a Member |
| 0:32 | 2 of 5, Planning: the Planning screen, today first, then the days ahead |
| 0:42 | 3 of 5, The Weekly update: a Student writes the update, ticks Consent and uploads photos |
| 0:51 | The Quality check (overlay): the five photos one at a time, a pause on the two refusals |
| 1:05 | The kept photos and the reason of a refusal, on the page |
| 1:12 | 4 of 5, The AI's Post suggestion: the photo choice, the text, the actions, Post |
| 1:35 | 5 of 5, Chat: the Teacher writes, a Student's answer arrives |
| 1:44 | How we built it: the seven steps |
| 1:49 | Discovery: 26 questions, and three decisions as the spec records them |
| 1:54 | Spec: issue #110, its sections and one of its user stories |
| 1:59 | Tickets: #111 to #118 with what each waits for |
| 2:05 | Implement: ticket #112, its acceptance criteria, the thresholds in the code, its tests |
| 2:11 | Pull request #120: its size and a line of its description |
| 2:16 | CI: the checks of that change with their durations |
| 2:21 | Deploy: the steps of that Deploy run |
| 2:27 | What stays written down: `CONTEXT.md`, an ADR, the changelog |
| 2:33 | The repository's numbers and address |

## Pace

The video is made to be followed, not to be short:

- The site plays at 1.12 times the recorded speed (`SPEED` in `assemble.py`;
  the first version played at about 1.5). The calm is in the recording
  itself: `recorder.py` rests before and after every click and moves the
  mouse slowly, and `record.py` holds every result.
- Every subtitle is one idea, stays at least 2.5 seconds and asks for at most
  14 characters per second. `assemble.py` prints each subtitle's time and
  reading speed (and writes them to `work/subtitles.json`) and marks one that
  breaks the rule with `!!`; `assemble.py --plan` only prints, without
  drawing.
- To stay under 2:40, things were left out rather than sped up: typing a
  description for the Project, adding a deadline by hand, and a card between
  the parts (a red label in the site's header names each part for its first
  three seconds instead).

Everything of the site is recorded from the real site running **locally**,
on a database of its own with invented people. It never touches the live
site.

## What is real and what is not

- **The site**: the real backend and frontend of this repository, driven by a
  headless Chromium (Playwright). Nothing on screen is mocked.
- **The Quality check numbers** in the overlay are computed by the backend's
  own code (`backend/src/pmp_backend/services/media.py`) for the very photos
  uploaded in the video; see `quality.py`.
- **The Post suggestion** is written by the school's AI during the recording
  (or, with `--fake-llm`, by the repo's `testing.FakeLLM`: then it is a
  stand-in).
- **Cuts**: the Project's page loading, the reload after saving the Weekly
  update and the uploads themselves are cut out (`rec.pause()` in
  `record.py`).
- **One shortcut**: the AI writes a week after an Upload week closed. The
  recording moves the Weekly update two weeks back in its local database
  (`time_travel` in `record.py`) so the backend's own job makes the suggestion
  right away. When the AI's answer breaks a rule, the backend tries again 20
  minutes later; the recording clears that wait in the same way.
- **The photos** are CC0 photos from Wikimedia Commons (`photos/CREDITS.md`).
  The two refused ones are a blurred and a darkened copy, made by `quality.py`.
- **The people and Projects** are invented (`seed.py`).
- **"How we built it"** shows real artefacts of this repository, collected by
  `workflow_data.py` into `workflow.json`: the texts of spec #110, ticket #112
  and pull request #120, the tickets' blocked-by links, the steps and
  durations of that merge's CI and Deploy runs, the constants in `media.py`,
  the test names, the `CONTEXT.md` term, the ADR and the changelog entry. They
  are **drawn** by `workflow.py` in the house style, not recorded from
  GitHub's pages, so no names or pictures of people appear. The numbers at the
  end are counted by `stats.py` (`stats.json`).
- The cursor, zooms, subtitles, chapter labels, the two cards at the start and
  the Quality check overlay are drawn by `assemble.py`.

## Record it again

Needs Docker, `uv`, the `gh` CLI (for `stats.py` and `workflow_data.py`) and,
for the real AI, the key in `LLM_API_KEY` or in a file named by
`LLM_KEY_FILE`. Never commit a key. From the repository root (on Windows;
elsewhere the Pythons are in `.venv/bin/`):

```
python -m uv sync --project backend --no-dev
python -m uv sync --project frontend --no-dev
python -m uv venv Media/extras/.venv --python 3.12
python -m uv pip install --python Media/extras/.venv/Scripts/python.exe playwright pillow imageio-ffmpeg httpx tzdata
Media/extras/.venv/Scripts/python.exe -m playwright install chromium

python Media/extras/stats.py                                   # the numbers at the end
python Media/extras/workflow_data.py                           # the artefacts of "How we built it"
Media/extras/.venv/Scripts/python.exe Media/extras/record.py          # about 5 minutes; --fake-llm without a key
Media/extras/.venv/Scripts/python.exe Media/extras/assemble.py --plan # the parts and every subtitle's reading time
Media/extras/.venv/Scripts/python.exe Media/extras/assemble.py        # about 10 minutes; writes Media/promo.mp4
Media/extras/.venv/Scripts/python.exe Media/extras/check.py           # stills of the result, to look at
Media/extras/.venv/Scripts/python.exe Media/extras/stack.py remove-db # when done
```

`record.py` starts a PostgreSQL container `pmp-video-db` on port 5440, the
backend on 8040 and the frontend on 8041, so it never meets the test database
(5433) or a site you run yourself. `python Media/extras/stack.py up` keeps that demo
site running to look around.

Work files (the recording, logs, the Poppins font that `assemble.py` downloads
once) go to `Media/extras/work/`; they and `Media/extras/.venv/` are not committed.

The AI writes a new text every time, so a new recording has another post.
A longer or shorter text also changes the video's length a little. After
assembling, look at the result: `check.py` lays a still of every three seconds
on sheets in `Media/extras/work/check/` (`--every 1` for more, `--at 71.5 72`
for full-size stills of those moments). If a longer text pushes a button under
the subtitle, move the camera in that scene (`rec.centre`, `rec.zoom`).

## Change it

| To change | Edit |
|---|---|
| The order of the site's parts, their speed, the two cards at the start, the pace of the Quality check overlay, the look of subtitles | `assemble.py` and `style.py` (no new recording needed) |
| How long a part of the site lasts | the `rec.hold(...)` seconds in its scene in `record.py` (new recording) |
| "How we built it": the beats, their texts, lengths and subtitles, and how fast things arrive in them | `BEATS`, `TEMPO` and the functions above them in `workflow.py` |
| The feature it follows | the numbers at the top of `workflow_data.py`, then run it |
| What happens on screen, the subtitle texts, where the camera zooms | the scene functions in `record.py` |
| The people, Projects, deadlines | `seed.py` |
| The photos | put JPGs with the same names in `photos/` (short side at least 1080 pixels) |

| File | What it does |
|---|---|
| `stack.py` | the local database, backend and frontend |
| `run_backend.py`, `run_frontend.py` | start the real apps on other ports |
| `seed.py` | the demo set, through the REST API |
| `fetch_photos.py` | downloaded the CC0 photos (already in `photos/`) |
| `quality.py` | makes the two failing photos and measures all five with the backend's code |
| `recorder.py` | saves the browser's frames and a log of mouse, clicks, subtitles and zooms |
| `record.py` | the storyboard of the site's part |
| `style.py` | house style, fonts, subtitles: shared by what is drawn |
| `assemble.py` | draws every frame and encodes the mp4 |
| `workflow_data.py` | collects one feature's artefacts from GitHub and this repository |
| `workflow.py` | draws "How we built it" from them |
| `stats.py` | counts specs, tickets, pull requests and tests |
| `check.py` | lays stills of the finished video on sheets, to check it by eye |
