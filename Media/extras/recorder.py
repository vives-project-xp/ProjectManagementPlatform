"""Records one scene of the real site: the browser's own screencast frames
plus a log of what happened (mouse path, clicks, subtitles, zooms).

The cursor, zooms and subtitles are not in the frames: assemble.py draws
them from the log, so they stay sharp and can be changed without recording
again.
"""

import base64
import json
import math
import time
from pathlib import Path

from playwright.sync_api import Locator, Page

# The page is laid out at 1920x1080 and drawn 1.5 times as fine, so a zoom of
# up to 1.5 in the video is still sharp. Chromium's screencast ignores the
# context's device scale factor; this flag is what makes its frames 2880x1620.
VIEWPORT = {"width": 1920, "height": 1080}
# --lang: date fields as day/month/year with a 24-hour clock.
BROWSER_ARGS = ["--force-device-scale-factor=1.5", "--lang=en-GB"]


class Recorder:
    def __init__(self, page: Page, folder: Path) -> None:
        self.page = page
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*"):
            old.unlink()
        self.frames: list[dict] = []
        self.mouse: list[dict] = []
        self.clicks: list[dict] = []
        self.captions: list[dict] = []
        self.camera: list[dict] = []
        self.inserts: list[dict] = []
        self.marks: dict[str, float] = {}
        self.position = (VIEWPORT["width"] / 2, VIEWPORT["height"] / 2)
        self.started = 0.0
        self.paused_total = 0.0
        self.paused_at: float | None = None
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.on("Page.screencastFrame", self._frame)

    # The scene's clock: seconds of recording, not counting pauses.

    def now(self) -> float:
        moment = self.paused_at if self.paused_at is not None else time.time()
        return moment - self.started - self.paused_total

    def start(self) -> None:
        self.started = time.time()
        self.cdp.send(
            "Page.startScreencast",
            {"format": "jpeg", "quality": 92, "everyNthFrame": 1},
        )
        self.mouse.append({"t": 0.0, "x": self.position[0], "y": self.position[1]})
        self.hold(0.3)

    def _frame(self, event: dict) -> None:
        self.cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})
        name = f"{len(self.frames):05d}.jpg"
        (self.folder / name).write_bytes(base64.b64decode(event["data"]))
        self.frames.append({"t": self.now(), "file": name})

    def pause(self) -> None:
        """Stop the clock: what happens until resume() is cut out."""
        self.hold(0.1)
        self.paused_at = time.time()

    def resume(self) -> None:
        self.page.wait_for_timeout(300)
        self.paused_total += time.time() - self.paused_at
        self.paused_at = None

    def stop(self) -> None:
        self.hold(0.2)
        duration = self.now()
        self.cdp.send("Page.stopScreencast")
        self.cdp.detach()
        log = {
            "duration": duration,
            "frames": self.frames,
            "mouse": self.mouse,
            "clicks": self.clicks,
            "captions": self.captions,
            "camera": self.camera,
            "inserts": self.inserts,
            "marks": self.marks,
        }
        (self.folder / "log.json").write_text(json.dumps(log), encoding="utf-8")

    # What the viewer sees

    def hold(self, seconds: float) -> None:
        self.page.wait_for_timeout(seconds * 1000)

    def caption(self, text: str, top: bool = False) -> None:
        """The subtitle from now until the next one ("" for none); at the top
        when what matters is at the bottom of the page."""
        self.captions.append({"t": self.now(), "text": text, "top": top})

    def mark(self, name: str) -> None:
        self.marks[name] = self.now()

    def insert(self, name: str) -> None:
        """Freeze the picture here and let assemble.py play an overlay."""
        self.inserts.append({"t": self.now(), "name": name})

    def zoom(self, target: Locator | tuple, scale: float = 1.4, dy: float = 0) -> None:
        """Move the camera to a part of the page (a locator, or x, y)."""
        if isinstance(target, tuple):
            x, y = target
        else:
            box = target.bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.camera.append({"t": self.now(), "x": x, "y": y + dy, "scale": scale})

    def zoom_out(self) -> None:
        self.camera.append(
            {
                "t": self.now(),
                "x": VIEWPORT["width"] / 2,
                "y": VIEWPORT["height"] / 2,
                "scale": 1.0,
            }
        )

    # The mouse

    def move(self, x: float, y: float) -> None:
        """Glide the mouse there, eased, the way a hand does."""
        x0, y0 = self.position
        distance = math.hypot(x - x0, y - y0)
        if distance < 2:
            return
        # A calm hand: the viewer's eye has to be able to follow it.
        duration = min(0.9, 0.3 + distance / 2000)
        steps = max(4, int(duration / 0.02))
        begin = time.time()
        for step in range(1, steps + 1):
            eased = 0.5 - 0.5 * math.cos(math.pi * step / steps)
            px, py = x0 + (x - x0) * eased, y0 + (y - y0) * eased
            self.page.mouse.move(px, py)
            self.mouse.append({"t": self.now(), "x": px, "y": py})
            wait = begin + duration * step / steps - time.time()
            if wait > 0:
                self.page.wait_for_timeout(wait * 1000)
        self.position = (x, y)

    def point(self, target: Locator) -> tuple[float, float]:
        target.scroll_into_view_if_needed()
        box = target.bounding_box()
        return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

    def click(self, target: Locator, after: float = 0.6) -> None:
        """Move there, rest a moment, click, and let the result be seen."""
        x, y = self.point(target)
        self.move(x, y)
        self.hold(0.3)
        self.clicks.append({"t": self.now(), "x": x, "y": y})
        self.page.mouse.click(x, y)
        self.hold(after)

    def type(self, target: Locator, text: str, delay: int = 45) -> None:
        self.click(target, after=0.3)
        self.page.keyboard.type(text, delay=delay)
        self.hold(0.4)

    def centre(self, target: Locator, y: float = 480) -> None:
        """Scroll until the target's middle is at height `y` of the window (as
        far as the page allows), so it stays clear of the subtitle."""
        target.scroll_into_view_if_needed()
        box = target.bounding_box()
        distance = box["y"] + box["height"] / 2 - y
        if abs(distance) > 20:
            self.scroll(distance, 0.9)

    def scroll(self, pixels: float, seconds: float = 1.0) -> None:
        """Scroll the page smoothly: slow at both ends."""
        steps = max(1, int(seconds / 0.025))
        done = 0.0
        for step in range(1, steps + 1):
            eased = 0.5 - 0.5 * math.cos(math.pi * step / steps)
            self.page.mouse.wheel(0, pixels * eased - done)
            done = pixels * eased
            self.page.wait_for_timeout(25)
        self.hold(0.3)
