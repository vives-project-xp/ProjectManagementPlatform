# Promo video

`promo.mp4` is a one-minute promo of the platform (1920×1080, H.264, no sound,
English subtitles burned in): a Teacher creates a Project and adds Members,
plans a deadline, a Student writes a Weekly update with photos, the Quality
check, the AI's Post suggestion and its Review, the Chat, and how the team
built it.

Everything in it is recorded from the real site running **locally**, on a
database of its own with invented people. It never touches the live site.

| Start | Part |
|---|---|
| 0:00 | Title card |
| 0:04 | A Teacher creates the Project "Smart Greenhouse" and adds a Member |
| 0:14 | A deadline on the Project's page, then the Planning screen with the Today banner |
| 0:21 | A Student writes the Weekly update and uploads photos; the Quality check (overlay); the kept photos and the refusal |
| 0:36 | The AI's Post suggestion, its Review, Post |
| 0:47 | The Project's Chat |
| 0:51 | How we built it |

## What is real and what is not

- **The site**: the real backend and frontend of this repository, driven by a
  headless Chromium (Playwright). Nothing on screen is mocked.
- **The Quality check numbers** in the overlay are computed by the backend's
  own code (`backend/src/pmp_backend/services/media.py`) for the very photos
  uploaded in the video; see `quality.py`.
- **The Post suggestion** is written by the school's AI during the recording
  (or, with `--fake-llm`, by the repo's `testing.FakeLLM`: then it is a
  stand-in).
- **One shortcut**: the AI writes a week after an Upload week closed. The
  recording moves the Weekly update two weeks back in its local database
  (`time_travel` in `record.py`) so the backend's own job makes the suggestion
  right away. When the AI's answer breaks a rule, the backend tries again 20
  minutes later; the recording clears that wait in the same way.
- **The photos** are CC0 photos from Wikimedia Commons (`photos/CREDITS.md`).
  The two refused ones are a blurred and a darkened copy, made by `quality.py`.
- **The people and Projects** are invented (`seed.py`).
- **The numbers in the closing part** are counted from this repository by
  `stats.py` (`stats.json`).
- The cursor, zooms, subtitles, title card, Quality check overlay and closing
  part are drawn by `assemble.py`.

## Record it again

Needs Docker, `uv`, the `gh` CLI (only for `stats.py`) and, for the real AI,
an `LLM_API_KEY` (in the environment, or the file named by `LLM_KEY_FILE`).
Never commit a key. From the repository root (on Windows; elsewhere the
Pythons are in `.venv/bin/`):

```
python -m uv sync --project backend --no-dev
python -m uv sync --project frontend --no-dev
python -m uv venv media/.venv --python 3.12
python -m uv pip install --python media/.venv/Scripts/python.exe playwright pillow imageio-ffmpeg httpx
media/.venv/Scripts/python.exe -m playwright install chromium

python media/stats.py                                   # the closing part's numbers
media/.venv/Scripts/python.exe media/record.py          # about 5 minutes; --fake-llm without a key
media/.venv/Scripts/python.exe media/assemble.py        # writes media/promo.mp4
media/.venv/Scripts/python.exe media/stack.py remove-db # when done
```

`record.py` starts a PostgreSQL container `pmp-video-db` on port 5440, the
backend on 8040 and the frontend on 8041, so it never meets the test database
(5433) or a site you run yourself. `python media/stack.py up` keeps that demo
site running to look around.

Work files (the recording, logs, the Poppins font that `assemble.py` downloads
once) go to `media/work/`; they and `media/.venv/` are not committed.

The AI writes a new text every time, so a new recording has another post.
After assembling, look at the result: `assemble.py` also saves three stills
per part in `media/work/frames/`. If a longer text pushes a button under the
subtitle, move the camera in that scene (`rec.centre`, `rec.zoom`).

## Change it

| To change | Edit |
|---|---|
| The order and length of the parts, the title card, the closing part, the look of subtitles and overlay | `assemble.py` (no new recording needed) |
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
| `record.py` | the storyboard |
| `assemble.py` | draws every frame and encodes the mp4 |
| `stats.py` | counts specs, tickets, pull requests and tests |
