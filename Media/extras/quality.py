"""What the platform's Quality check measures for the demo photos.

Run with the BACKEND's Python, because it imports the real code
(backend/src/pmp_backend/services/media.py):

    backend/.venv/Scripts/python.exe Media/extras/quality.py <work folder> <photo>...

It first makes the two photos that must fail (a blurred and a darkened copy
of real photos), then writes quality.json with, per photo, the numbers the
overlay in the video shows.

`check_photo` gives only the verdict, so the three measures are taken here
the way `check_photo` takes them: the same grey copy of at most
`media._MEASURED_SIDE` pixels, `media.sharpness()` itself, and the mean and
histogram for brightness and white share. The thresholds are the module's own
constants, and the verdict and its message come from `check_photo` itself.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageStat

from pmp_backend.services import media

PHOTOS = Path(__file__).parent / "photos"


def make_failing(folder: Path) -> list[Path]:
    """A blurred and an underexposed copy, as a shaky or evening photo would be."""
    blurry = folder / "led-test-blurry.jpg"
    Image.open(PHOTOS / "led-test.jpg").filter(ImageFilter.GaussianBlur(9)).save(
        blurry, "JPEG", quality=88
    )
    dark = folder / "greenhouse-dark.jpg"
    ImageEnhance.Brightness(Image.open(PHOTOS / "greenhouse.jpg")).enhance(0.16).save(
        dark, "JPEG", quality=88
    )
    return [blurry, dark]


def measure(path: Path) -> dict:
    data = path.read_bytes()
    image = media._open(data)
    grey = image.convert("L")
    grey.thumbnail((media._MEASURED_SIDE, media._MEASURED_SIDE))
    histogram = grey.histogram()
    brightness = ImageStat.Stat(grey).mean[0]
    white_share = sum(histogram[250:]) / sum(histogram)
    sharpness = media.sharpness(grey)
    try:
        media.check_photo(data)
        accepted, message = True, ""
    except media.PhotoRefused as refused:
        accepted, message = False, str(refused)
    return {
        "file": path.name,
        "path": str(path),
        "width": image.width,
        "height": image.height,
        "sharpness": sharpness,
        "brightness": brightness,
        "white_share": white_share,
        "sharpness_ok": sharpness >= media.MIN_SHARPNESS,
        "brightness_ok": media.MIN_BRIGHTNESS <= brightness <= media.MAX_BRIGHTNESS,
        "white_share_ok": white_share <= media.MAX_WHITE_SHARE,
        "accepted": accepted,
        "message": message,
    }


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    failing = make_failing(folder)
    order = [Path(name) for name in sys.argv[2:]] or [
        PHOTOS / "sensor-wiring.jpg",
        failing[0],
        PHOTOS / "fan-test.jpg",
        failing[1],
        PHOTOS / "tomato-plants.jpg",
    ]
    result = {
        "thresholds": {
            "min_sharpness": media.MIN_SHARPNESS,
            "min_brightness": media.MIN_BRIGHTNESS,
            "max_brightness": media.MAX_BRIGHTNESS,
            "max_white_share": media.MAX_WHITE_SHARE,
            "min_short_side": media.MIN_SHORT_SIDE,
        },
        "photos": [measure(path) for path in order],
    }
    (folder / "quality.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    for photo in result["photos"]:
        print(
            f"{photo['file']:26} sharp {photo['sharpness']:7.1f}  bright "
            f"{photo['brightness']:6.1f}  white {photo['white_share']:.3f}  "
            + ("ACCEPTED" if photo["accepted"] else "REFUSED: " + photo["message"][:40])
        )


if __name__ == "__main__":
    main()
