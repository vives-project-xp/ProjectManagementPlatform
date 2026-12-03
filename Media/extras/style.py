"""The look shared by everything assemble.py draws: the VIVES house style
(colours, Poppins), small animation helpers and the subtitles.
"""

from functools import cache, lru_cache
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFont

MEDIA = Path(__file__).resolve().parent
WORK = MEDIA / "work"
FONTS = WORK / "fonts"
LOGO = (
    MEDIA.parent.parent
    / "frontend"
    / "src"
    / "pmp_frontend"
    / "static"
    / "vives-logo.png"
)

W, H, FPS = 1920, 1080, 30
# House style (Huisstijlgids): VIVES red, black, white, sand; one accent.
RED = (224, 0, 32)
BLACK = (30, 30, 30)
WHITE = (255, 255, 255)
SAND = (239, 238, 233)
GREY = (120, 120, 120)  # 60% black
TEAL = (44, 123, 114)  # accent, for the pass marks only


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


def canvas(frame: Image.Image) -> ImageDraw.ImageDraw:
    """Something to draw on a frame with: colours with an alpha blend with what
    is under them. Text in a fully transparent colour is left out, because
    Pillow draws that solid."""
    draw = ImageDraw.Draw(frame, "RGBA")
    solid = draw.text

    def text(position, words, fill=None, **options):
        if fill is not None and len(fill) == 4 and fill[3] == 0:
            return
        solid(position, words, fill=fill, **options)

    draw.text = text
    return draw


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
