"""Turn the recorded scenes into media/promo.mp4.

    media/.venv/Scripts/python.exe media/assemble.py [--preview]

Reads media/work/recording/ (from record.py), media/work/upload/quality.json
(from quality.py: what the platform's Quality check really measured) and
media/stats.json (from stats.py), and draws every frame itself: the camera
(zooms), the cursor and click rings, the subtitles, the title card, the
Quality check overlay and the closing part. ffmpeg (from imageio-ffmpeg) only
encodes. --preview writes media/work/preview.mp4 instead.
"""

import json
import math
import subprocess
import sys
from functools import cache, lru_cache
from pathlib import Path

import httpx
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

MEDIA = Path(__file__).resolve().parent
WORK = MEDIA / "work"
RECORDING = WORK / "recording"
FONTS = WORK / "fonts"
LOGO = MEDIA.parent / "frontend" / "src" / "pmp_frontend" / "static" / "vives-logo.png"

W, H, FPS = 1920, 1080, 30
# House style (Huisstijlgids): VIVES red, black, white, sand; one accent.
RED = (224, 0, 32)
BLACK = (30, 30, 30)
WHITE = (255, 255, 255)
SAND = (239, 238, 233)
GREY = (120, 120, 120)  # 60% black
TEAL = (44, 123, 114)  # accent, for the pass marks only

CROSSFADE = 0.4
CAMERA_SECONDS = 0.7

# The storyboard: what is shown, in order, and how long each part may take.
# A scene is sped up evenly to fit its seconds.
STORYBOARD = [
    ("card", "title", 4.0),
    ("scene", "1-project", 10.4),
    ("scene", "2-planning", 8.0),
    ("scene", "3-weekly-update", 15.6),
    ("scene", "4-review", 10.8),
    ("scene", "5-chat", 5.0),
    ("card", "closing", 8.4),
]
# How long an overlay freezes its scene.
INSERTS = {"quality": 7.4}


# Fonts: Poppins (house style; regular, medium and light only), else Arial.


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return _font(weight, int(size))


@cache
def _font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONTS / f"Poppins-{weight}.ttf"
    if not path.exists():
        FONTS.mkdir(parents=True, exist_ok=True)
        url = f"https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/{path.name}"
        try:
            path.write_bytes(
                httpx.get(url, timeout=30, follow_redirects=True)
                .raise_for_status()
                .content
            )
        except httpx.HTTPError:
            print("Poppins couldn't be downloaded; using Arial.")
            return ImageFont.truetype("arial.ttf", size)
    return ImageFont.truetype(str(path), size)


# Small helpers


def ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def out_back(x: float) -> float:
    """Overshoots a little: for things that pop in."""
    x = min(1.0, max(0.0, x))
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def lerp(a: float, b: float, x: float) -> float:
    return a + (b - a) * x


def fade(colour: tuple, alpha: float) -> tuple:
    return (*colour[:3], int(255 * min(1.0, max(0.0, alpha))))


def text_width(text: str, face: ImageFont.FreeTypeFont) -> float:
    return face.getlength(text)


def wrap(text: str, face: ImageFont.FreeTypeFont, width: float) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and text_width(trial, face) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def check_mark(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    r: float,
    ok: bool,
    alpha: float = 1.0,
) -> None:
    """A round pass (teal, tick) or fail (red, cross) mark around (x, y)."""
    draw.ellipse((x - r, y - r, x + r, y + r), fill=fade(TEAL if ok else RED, alpha))
    stroke = max(2, int(r / 4))
    white = fade(WHITE, alpha)
    if ok:
        draw.line(
            [
                (x - r * 0.45, y + r * 0.02),
                (x - r * 0.12, y + r * 0.36),
                (x + r * 0.46, y - r * 0.3),
            ],
            fill=white, width=stroke, joint="curve",
        )  # fmt: skip
    else:
        d = r * 0.36
        draw.line([(x - d, y - d), (x + d, y + d)], fill=white, width=stroke)
        draw.line([(x - d, y + d), (x + d, y - d)], fill=white, width=stroke)


def logo(height: int) -> Image.Image:
    """The VIVES logo, only ever scaled in proportion (never changed)."""
    image = Image.open(LOGO).convert("RGBA")
    return image.resize(
        (round(image.width * height / image.height), height), Image.LANCZOS
    )


# Subtitles


@lru_cache(maxsize=64)
def caption_image(text: str) -> Image.Image:
    """A subtitle: white on a black bar with rounded corners, at most 2 lines."""
    face = font("Regular", 38)
    lines = wrap(text, face, 1500)
    if len(lines) == 2:
        # Two lines of about the same length, not one word left over.
        narrow = 1500
        while narrow > 400 and len(wrap(text, face, narrow - 40)) == 2:
            narrow -= 40
        lines = wrap(text, face, narrow)
    width = int(max(text_width(line, face) for line in lines)) + 80
    height = 56 * len(lines) + 36
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=18, fill=(*BLACK, 235))
    for number, line in enumerate(lines):
        draw.text(
            (width / 2, 18 + 28 + 56 * number), line, font=face, fill=WHITE, anchor="mm"
        )
    return image


def draw_caption(
    frame: Image.Image, text: str, alpha: float, top: bool = False
) -> None:
    if not text or alpha <= 0:
        return
    image = caption_image(text)
    if alpha < 1:
        image = image.copy()
        image.putalpha(image.getchannel("A").point(lambda a: int(a * alpha)))
    # Bottom (or top) centre, clear of the edge (title-safe).
    y = 64 if top else H - 64 - image.height
    frame.paste(image, ((W - image.width) // 2, y), image)


# The cursor

CURSOR = [(0, 0), (0, 33), (8, 26), (14, 39), (20, 36), (14, 24), (24, 24)]


@lru_cache(maxsize=1)
def cursor_image() -> Image.Image:
    """The arrow, black with a white edge; drawn 4x too large and scaled down
    so its edges are smooth."""
    size = 4 * 1.25
    big = Image.new("RGBA", (int(34 * size), int(48 * size)), (0, 0, 0, 0))
    points = [(4 * 4 + px * size, 4 * 4 + py * size) for px, py in CURSOR]
    ImageDraw.Draw(big).polygon(points, fill=BLACK, outline=WHITE, width=10)
    return big.resize((big.width // 4, big.height // 4), Image.LANCZOS)


def draw_cursor(frame: Image.Image, x: float, y: float) -> None:
    image = cursor_image()
    # The arrow's tip sits 4 pixels inside the image.
    frame.paste(image, (round(x) - 4, round(y) - 4), image)


# A recorded scene


class Scene:
    def __init__(self, name: str, seconds: float) -> None:
        self.name = name
        self.folder = RECORDING / name
        log = json.loads((self.folder / "log.json").read_text(encoding="utf-8"))
        self.log = log
        self.frames = log["frames"]
        self.inserts = [
            (insert["t"], insert["name"], INSERTS[insert["name"]])
            for insert in log["inserts"]
        ]
        frozen = sum(length for _, _, length in self.inserts)
        self.duration = seconds
        # Scene seconds per output second.
        self.speed = log["duration"] / (seconds - frozen)
        self._decoded: tuple[int, Image.Image] | None = None
        self._base: tuple[tuple, Image.Image] | None = None

    def scene_time(self, t: float) -> tuple[float, tuple[str, float] | None]:
        """Output seconds -> the recording's seconds, and the overlay playing
        (name, its own seconds) when the picture is frozen for one."""
        shift = 0.0
        for at, name, length in self.inserts:
            begins = at / self.speed + shift
            if t < begins:
                break
            if t < begins + length:
                return at, (name, t - begins)
            shift += length
        return (t - shift) * self.speed, None

    def output_time(self, scene_seconds: float) -> float:
        shift = sum(length for at, _, length in self.inserts if at < scene_seconds)
        return scene_seconds / self.speed + shift

    def camera(self, ts: float) -> tuple[float, float, float]:
        state = (W / 2, H / 2, 1.0)
        length = CAMERA_SECONDS * self.speed
        keys = self.log["camera"]
        for index, key in enumerate(keys):
            if key["t"] > ts:
                break
            until = min(ts, keys[index + 1]["t"]) if index + 1 < len(keys) else ts
            x = ease((until - key["t"]) / length)
            state = (
                lerp(state[0], key["x"], x),
                lerp(state[1], key["y"], x),
                lerp(state[2], key["scale"], x),
            )
        return state

    def source(self, ts: float) -> Image.Image:
        index = 0
        for number, frame in enumerate(self.frames):
            if frame["t"] > ts:
                break
            index = number
        if self._decoded is None or self._decoded[0] != index:
            image = Image.open(self.folder / self.frames[index]["file"]).convert("RGB")
            self._decoded = (index, image)
            self._base = None
        return self._decoded[1]

    def mouse(self, ts: float) -> tuple[float, float]:
        path = self.log["mouse"]
        before = path[0]
        for point in path:
            if point["t"] > ts:
                span = point["t"] - before["t"]
                x = (ts - before["t"]) / span if span > 0 else 1.0
                return lerp(before["x"], point["x"], x), lerp(
                    before["y"], point["y"], x
                )
            before = point
        return before["x"], before["y"]

    def caption(self, t: float, ts: float) -> tuple[str, float, bool]:
        text, since, top = "", 0.0, False
        for caption in self.log["captions"]:
            if caption["t"] <= ts + 1e-6:
                text, since = caption["text"], self.output_time(caption["t"])
                top = caption.get("top", False)
        return text, ease((t - since) / 0.3), top

    def frame(self, t: float) -> Image.Image:
        t = min(max(t, 0.0), self.duration - 1e-3)
        ts, overlay = self.scene_time(t)
        source = self.source(ts)
        cx, cy, scale = self.camera(ts)
        width, height = W / scale, H / scale
        left = min(max(cx - width / 2, 0), W - width)
        top = min(max(cy - height / 2, 0), H - height)
        key = (round(left, 2), round(top, 2), round(scale, 4))
        if self._base is None or self._base[0] != key:
            # The recording's pixels per CSS pixel.
            pixels = source.width / W
            box = tuple(
                value * pixels for value in (left, top, left + width, top + height)
            )
            self._base = (key, source.resize((W, H), Image.LANCZOS, box=box))
        frame = self._base[1].copy()
        if overlay is not None:
            frame = OVERLAYS[overlay[0]](frame, overlay[1], INSERTS[overlay[0]])
        else:
            draw = ImageDraw.Draw(frame, "RGBA")
            for click in self.log["clicks"]:
                age = (ts - click["t"]) / self.speed
                if 0 <= age < 0.5:
                    x, y = (click["x"] - left) * scale, (click["y"] - top) * scale
                    radius = 12 + 46 * ease(age / 0.5)
                    draw.ellipse(
                        (x - radius, y - radius, x + radius, y + radius),
                        outline=fade(RED, 1 - age / 0.5), width=6,
                    )  # fmt: skip
                    draw.ellipse(
                        (x - 10, y - 10, x + 10, y + 10),
                        fill=fade(RED, 0.5 * (1 - age / 0.5)),
                    )
            mx, my = self.mouse(ts)
            draw_cursor(frame, (mx - left) * scale, (my - top) * scale)
        text, alpha, top = self.caption(t, ts)
        draw_caption(frame, text, alpha, top)
        return frame


# The Quality check overlay: the numbers the backend's code computed for the
# very photos uploaded in the scene (media/quality.py).


@cache
def quality() -> dict:
    return json.loads((WORK / "upload" / "quality.json").read_text(encoding="utf-8"))


@cache
def thumbnail(path: str, width: int, height: int) -> Image.Image:
    image = Image.open(path).convert("RGB")
    scale = max(width / image.width, height / image.height)
    image = image.resize(
        (math.ceil(image.width * scale), math.ceil(image.height * scale)), Image.LANCZOS
    )
    left, top = (image.width - width) // 2, (image.height - height) // 2
    return image.crop((left, top, left + width, top + height))


def quality_overlay(frame: Image.Image, t: float, length: float) -> Image.Image:
    data = quality()
    limits = data["thresholds"]
    appear = ease(min(t / 0.4, (length - t) / 0.35))
    frame = ImageEnhance.Brightness(frame).enhance(1 - 0.62 * appear)
    # The panel is drawn on a white sheet (so fading parts blend with white)
    # and laid over the scene through a mask with rounded corners.
    layer = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(layer, "RGBA")
    panel = (70, 96, W - 70, 880)
    draw.text(
        (118, 168), "Quality check", font=font("Regular", 56), fill=BLACK, anchor="lm"
    )
    draw.rectangle((118, 212, 118 + 150 * ease(t / 0.8), 218), fill=RED)
    note = (
        "No AI here: the platform measures every photo. "
        "These are the real numbers for these five photos."
    )
    draw.text((W - 118, 172), note, font=font("Regular", 24), fill=GREY, anchor="rm")

    cards = data["photos"]
    gap = 22
    width = (panel[2] - panel[0] - 96 - gap * (len(cards) - 1)) // len(cards)
    top = 256
    rows = [
        (
            "Sharpness",
            "sharpness",
            lambda v: f"{v:.0f}",
            f"min {limits['min_sharpness']:.0f}",
        ),
        ("Brightness", "brightness", lambda v: f"{v:.0f}",
         f"{limits['min_brightness']:.0f}–{limits['max_brightness']:.0f}"),
        ("White share", "white_share", lambda v: f"{v * 100:.1f}%",
         f"max {limits['max_white_share'] * 100:.0f}%"),
    ]  # fmt: skip
    for number, photo in enumerate(cards):
        local = t - 0.5 - number * 0.85
        left = panel[0] + 48 + number * (width + gap)
        shown = ease(local / 0.3 + 1)
        if shown <= 0:
            continue
        draw.rounded_rectangle(
            (left, top, left + width, top + 580), radius=18, fill=fade(SAND, shown)
        )
        picture = thumbnail(photo["path"], width - 24, 196)
        scan = min(1.0, max(0.0, local / 0.7))
        if scan < 1:
            # Not looked at yet: greyed, until the scan line has passed.
            grey = ImageEnhance.Brightness(picture.convert("L").convert("RGB")).enhance(
                0.75
            )
            edge = int(picture.width * scan)
            picture = picture.copy()
            picture.paste(
                grey.crop((edge, 0, picture.width, picture.height)), (edge, 0)
            )
        layer.paste(picture, (left + 12, top + 12))
        if 0 < scan < 1:
            x = left + 12 + picture.width * scan
            draw.rectangle((x - 3, top + 12, x + 3, top + 12 + 196), fill=RED)
        name = photo["file"]
        draw.text(
            (left + 16, top + 238),
            name,
            font=font("Medium", 22),
            fill=fade(BLACK, shown),
            anchor="lm",
        )
        draw.text(
            (left + 16, top + 268), f"{photo['width']} × {photo['height']} pixels",
            font=font("Regular", 19), fill=fade(GREY, shown), anchor="lm",
        )  # fmt: skip
        for row, (label, key, show, limit) in enumerate(rows):
            age = local - 0.7 - row * 0.28
            if age <= 0:
                continue
            alpha = ease(age / 0.2)
            y = top + 322 + row * 62
            draw.text(
                (left + 16, y - 12),
                label,
                font=font("Regular", 19),
                fill=fade(GREY, alpha),
                anchor="lm",
            )
            draw.text(
                (left + 16, y + 14),
                limit,
                font=font("Regular", 17),
                fill=fade(GREY, alpha),
                anchor="lm",
            )
            value = photo[key] * ease(age / 0.45)
            draw.text(
                (left + width - 58, y), show(value), font=font("Regular", 30),
                fill=fade(BLACK, alpha), anchor="rm",
            )  # fmt: skip
            if age > 0.45:
                check_mark(
                    draw,
                    left + width - 30,
                    y,
                    15 * out_back((age - 0.45) / 0.25),
                    photo[f"{key}_ok"],
                )
        verdict = local - 1.75
        if verdict > 0:
            pop = out_back(verdict / 0.3)
            ok = photo["accepted"]
            reason = ""
            if not ok:
                reason = photo["message"].split(":")[0].replace("This photo is ", "")
            label = "Accepted" if ok else f"Refused: {reason}"
            centre_x, centre_y = left + width / 2, top + 532
            half_w, half_h = (width / 2 - 14) * pop, 28 * pop
            draw.rounded_rectangle(
                (
                    centre_x - half_w,
                    centre_y - half_h,
                    centre_x + half_w,
                    centre_y + half_h,
                ),
                radius=int(half_h), fill=BLACK if ok else RED,
            )  # fmt: skip
            if verdict > 0.15:
                draw.text(
                    (centre_x, centre_y),
                    label,
                    font=font("Medium", 24),
                    fill=WHITE,
                    anchor="mm",
                )
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(panel, radius=28, fill=int(255 * appear))
    frame.paste(layer, (0, 0), mask)
    return frame


OVERLAYS = {"quality": quality_overlay}


# Cards


class Card:
    def __init__(self, name: str, seconds: float) -> None:
        self.name = name
        self.duration = seconds
        self.draw = {"title": title_card, "closing": closing_card}[name]

    def frame(self, t: float) -> Image.Image:
        return self.draw(min(max(t, 0.0), self.duration), self.duration)


def rise(
    draw_text,
    t: float,
    start: float,
    x: float,
    y: float,
    text: str,
    face,
    colour,
    anchor="mm",
) -> None:
    """Text that fades in while rising a little."""
    x_in = ease((t - start) / 0.5)
    if x_in > 0:
        draw_text(
            (x, y + 24 * (1 - x_in)),
            text,
            font=face,
            fill=fade(colour, x_in),
            anchor=anchor,
        )


def title_card(t: float, length: float) -> Image.Image:
    frame = Image.new("RGB", (W, H), WHITE)
    mark = logo(200)
    # Clear space around the logo: far more than the smile's height.
    alpha = ease(t / 0.3)
    faded = mark.copy()
    faded.putalpha(mark.getchannel("A").point(lambda a: int(a * alpha)))
    frame.paste(faded, ((W - mark.width) // 2, 210), faded)
    draw = ImageDraw.Draw(frame, "RGBA")
    rise(
        draw.text,
        t,
        0.2,
        W / 2,
        560,
        "Project Management Platform",
        font("Regular", 84),
        BLACK,
    )
    bar = 260 * ease((t - 0.5) / 0.6)
    draw.rectangle((W / 2 - bar, 640, W / 2 + bar, 648), fill=RED)
    rise(
        draw.text, t, 0.8, W / 2, 720,
        "From a project idea to a social media post, in one place",
        font("Light", 44), BLACK,
    )  # fmt: skip
    rise(
        draw.text, t, 1.3, W / 2, 800,
        "for the Teachers and Students of VIVES Project Experience",
        font("Light", 32), GREY,
    )  # fmt: skip
    return frame


STEPS = [
    ("Discovery", "questions first"),
    ("Spec", "a GitHub Issue"),
    ("Tickets", "small, in order"),
    ("Implement", "one ticket at a time"),
    ("Pull request", "reviewed"),
    ("CI", "lint and tests"),
    ("Deploy", "to the VIVES server"),
]


@cache
def stats() -> dict:
    return json.loads((MEDIA / "stats.json").read_text(encoding="utf-8"))


def closing_card(t: float, length: float) -> Image.Image:
    frame = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(frame, "RGBA")
    rise(
        draw.text, t, 0.0, 140, 150, "How we built it", font("Regular", 76), BLACK, "lm"
    )
    draw.rectangle((140, 208, 140 + 180 * ease((t - 0.2) / 0.6), 216), fill=RED)
    rise(
        draw.text, t, 0.3, 140, 268,
        "A student team and an AI-assisted workflow (Claude Code), "
        "the same steps for every feature",
        font("Light", 32), BLACK, "lm",
    )  # fmt: skip

    # The seven steps, lighting up one after the other.
    gap = 34
    width = (W - 280 - gap * (len(STEPS) - 1)) / len(STEPS)
    top = 370
    for number, (name, note) in enumerate(STEPS):
        start = 0.8 + number * 0.42
        x_in = ease((t - start) / 0.35)
        if x_in <= 0:
            continue
        left = 140 + number * (width + gap)
        current = start <= t < start + 0.42 and number < len(STEPS) - 1
        fill = RED if current or (number == len(STEPS) - 1 and t >= start) else BLACK
        lift = 18 * (1 - x_in)
        draw.rounded_rectangle(
            (left, top + lift, left + width, top + 96 + lift),
            radius=48,
            fill=fade(fill, x_in),
        )
        draw.text(
            (left + width / 2, top + 48 + lift), name, font=font("Regular", 30),
            fill=fade(WHITE, x_in), anchor="mm",
        )  # fmt: skip
        draw.text(
            (left + width / 2, top + 136), note, font=font("Regular", 21),
            fill=fade(GREY, x_in), anchor="mm",
        )  # fmt: skip
        if number:
            # The arrow from the step before.
            x = left - gap / 2
            draw.line(
                [(x - 9, top + 48), (x + 7, top + 48)], fill=fade(BLACK, x_in), width=4
            )
            draw.polygon(
                [(x + 11, top + 48), (x + 1, top + 40), (x + 1, top + 56)],
                fill=fade(BLACK, x_in),
            )

    # The repository's own numbers (media/stats.py), counting up.
    numbers = stats()
    counters = [
        (numbers["specs"], "specs"),
        (numbers["tickets"], "tickets"),
        (numbers["merged_pull_requests"], "merged pull requests"),
        (numbers["tests"], "automated tests"),
    ]
    column = (W - 280) / len(counters)
    for number, (value, label) in enumerate(counters):
        start = 3.9 + number * 0.3
        x_in = ease((t - start) / 0.4)
        if x_in <= 0:
            continue
        x = 140 + column * (number + 0.5)
        draw.rounded_rectangle(
            (x - column / 2 + 16, 600, x + column / 2 - 16, 840),
            radius=24,
            fill=fade(SAND, x_in),
        )
        shown = round(value * ease((t - start) / 1.1))
        draw.text(
            (x, 692),
            str(shown),
            font=font("Regular", 104),
            fill=fade(BLACK, x_in),
            anchor="mm",
        )
        draw.text(
            (x, 790),
            label,
            font=font("Regular", 30),
            fill=fade(BLACK, x_in),
            anchor="mm",
        )

    rise(
        draw.text, t, 5.3, 140, 950,
        "github.com/vives-project-xp/ProjectManagementPlatform",
        font("Regular", 30), BLACK, "lm",
    )  # fmt: skip
    rise(
        draw.text, t, 5.3, 140, 996,
        f"Numbers counted from the repository on {numbers['counted_on']}",
        font("Regular", 21), GREY, "lm",
    )  # fmt: skip
    mark = logo(110)
    alpha = ease((t - 5.3) / 0.5)
    if alpha > 0:
        faded = mark.copy()
        faded.putalpha(mark.getchannel("A").point(lambda a: int(a * alpha)))
        frame.paste(faded, (W - 140 - mark.width, 918), faded)
    return frame


# Putting it together


def main() -> None:
    preview = "--preview" in sys.argv
    target = WORK / "preview.mp4" if preview else MEDIA / "promo.mp4"
    parts = [
        Card(name, seconds) if kind == "card" else Scene(name, seconds)
        for kind, name, seconds in STORYBOARD
    ]
    starts, moment = [], 0.0
    for part in parts:
        starts.append(moment)
        moment += part.duration - CROSSFADE
    total = moment + CROSSFADE
    stills = WORK / "frames"
    stills.mkdir(parents=True, exist_ok=True)
    for old in stills.glob("*.png"):
        old.unlink()
    print(f"{total:.1f} s:")
    for part, start in zip(parts, starts, strict=True):
        speed = f", {part.speed:.2f}x" if isinstance(part, Scene) else ""
        print(f"  {start:5.1f}  {part.name} ({part.duration:.1f} s{speed})")

    encoder = subprocess.Popen(
        [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-an", "-c:v", "libx264", "-preset", "veryfast" if preview else "slow",
            "-crf", "23" if preview else "19", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(target),
        ],
        stdin=subprocess.PIPE,
    )  # fmt: skip
    count = round(total * FPS)
    for number in range(count):
        t = number / FPS
        index = max(i for i, start in enumerate(starts) if start <= t)
        local = t - starts[index]
        frame = parts[index].frame(local)
        fading = local - (parts[index].duration - CROSSFADE)
        if fading > 0 and index + 1 < len(parts):
            frame = Image.blend(
                frame, parts[index + 1].frame(fading), ease(fading / CROSSFADE)
            )
        # Stills to check every part by eye: three per part.
        for step, share in enumerate((0.25, 0.55, 0.85)):
            if number == round((starts[index] + parts[index].duration * share) * FPS):
                frame.save(stills / f"{index}-{parts[index].name}-{step}.png")
        encoder.stdin.write(frame.tobytes())
        if number % 150 == 0:
            print(f"  frame {number} of {count}", flush=True)
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("ffmpeg failed.")
    print(f"Wrote {target} ({target.stat().st_size / 1e6:.1f} MB, {total:.1f} s)")


if __name__ == "__main__":
    main()
