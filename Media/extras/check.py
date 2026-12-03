"""Look at the finished video: stills laid out on sheets, to check by eye.

    Media/extras/.venv/Scripts/python.exe Media/extras/check.py [--preview]
        [--every 3] [--at 41.5 42 42.5]

Writes Media/extras/work/check/sheet-NN.jpg: nine stills per sheet, one every
`--every` seconds, each with its time. `--at` writes those moments as full
1920x1080 stills instead (to read small text, or to look around a click).
"""

import subprocess
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw
from style import BLACK, MEDIA, WHITE, WORK, H, W, font

CHECK = WORK / "check"
COLUMNS, ROWS = 3, 3


def numbers(flag: str) -> list[float]:
    if flag not in sys.argv:
        return []
    found = []
    for word in sys.argv[sys.argv.index(flag) + 1 :]:
        if word.startswith("--"):
            break
        found.append(float(word))
    return found


def seconds(video: str) -> float:
    """The video's length, read from what ffmpeg says about it."""
    said = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-i", video],
        capture_output=True, text=True,
    ).stderr  # fmt: skip
    clock = said.split("Duration: ")[1].split(",")[0]
    hours, minutes, rest = clock.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest)


def still(video: str, moment: float) -> Image.Image:
    raw = subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error",
            "-ss", f"{moment:.3f}", "-i", video, "-frames:v", "1",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True, check=True,
    ).stdout  # fmt: skip
    return Image.frombytes("RGB", (W, H), raw)


def main() -> None:
    video = str(
        WORK / "preview.mp4" if "--preview" in sys.argv else MEDIA.parent / "promo.mp4"
    )
    CHECK.mkdir(parents=True, exist_ok=True)
    for old in CHECK.glob("*.jpg"):
        old.unlink()
    for moment in numbers("--at"):
        still(video, moment).save(CHECK / f"at-{moment:07.2f}.jpg", quality=92)
    if "--at" in sys.argv:
        return
    every = (numbers("--every") or [3.0])[0]
    length = seconds(video)
    moments = [index * every for index in range(int(length / every) + 1)]
    width, height = W // 2, H // 2
    for sheet in range(0, len(moments), COLUMNS * ROWS):
        page = Image.new("RGB", (COLUMNS * width, ROWS * height), BLACK)
        draw = ImageDraw.Draw(page)
        for place, moment in enumerate(moments[sheet : sheet + COLUMNS * ROWS]):
            x, y = (place % COLUMNS) * width, (place // COLUMNS) * height
            picture = still(video, min(moment, length - 0.05))
            page.paste(picture.resize((width, height), Image.LANCZOS), (x, y))
            label = f"{int(moment // 60)}:{moment % 60:04.1f}"
            draw.rectangle((x, y, x + 96, y + 34), fill=BLACK)
            draw.text((x + 8, y + 4), label, font=font("Regular", 20), fill=WHITE)
        page.save(CHECK / f"sheet-{sheet // (COLUMNS * ROWS):02d}.jpg", quality=88)
    print(f"{length:.1f} s, {len(moments)} stills in {CHECK}")


if __name__ == "__main__":
    main()
