"""Download the demo photos from Wikimedia Commons into Media/extras/photos/.

Only files whose licence Commons reports as CC0 are accepted, so they are free
to publish. The result is committed (with CREDITS.md); run this again only to
replace them. To use the team's own photos instead, put JPGs with the same
names in Media/extras/photos/ (short side at least 1080 pixels).

    Media/extras/.venv/Scripts/python.exe Media/extras/fetch_photos.py
"""

import io
import time
from pathlib import Path

import httpx
from PIL import Image

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "promo-video-photo-fetch/1.0 (generic client)"}
PHOTOS = Path(__file__).parent / "photos"
# The short side of the stored copy: above the Quality check's 1080 minimum.
SHORT_SIDE = 1200

# Our file name -> the file on Commons.
SOURCES = {
    # The Student's Weekly update: three that pass the Quality check...
    "sensor-wiring.jpg": (
        "File:Linux Day Ivrea 2021 - talk FabLab Arduino sensore qualità aria.jpg"
    ),
    "fan-test.jpg": "File:Toys (18391697821).jpg",
    "tomato-plants.jpg": "File:Tomato plants (black cherry and others).jpg",
    # ...and the sources of the two that fail (record.py blurs and darkens them).
    "led-test.jpg": "File:Arduino Farbmischer.jpg",
    "greenhouse.jpg": (
        "File:5820Farm Ready Seedling Facility East West Seed Philippines 36.jpg"
    ),
    # Project photos (covers).
    "cover-greenhouse.jpg": (
        "File:5770Farm Ready Seedling Facility East West Seed Philippines 27.jpg"
    ),
    "cover-board.jpg": "File:Arduino Uno board.jpg",
    "cover-sensors.jpg": "File:GL5528 photoresistors 02.jpg",
}


def main() -> None:
    PHOTOS.mkdir(exist_ok=True)
    credits = [
        "# Demo photos",
        "",
        "All from Wikimedia Commons, each released by its author under",
        "[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (public",
        "domain dedication): free to copy, change and publish without asking.",
        "Downloaded by `Media/extras/fetch_photos.py`, which refuses any other",
        "licence,",
        f"and scaled down to a short side of {SHORT_SIDE} pixels.",
        "",
        "| File | Source on Commons | Licence |",
        "|---|---|---|",
    ]
    with httpx.Client(headers=HEADERS, timeout=60, follow_redirects=True) as client:
        for name, title in SOURCES.items():
            answer = client.get(
                API,
                params={
                    "action": "query",
                    "titles": title,
                    "prop": "imageinfo",
                    "iiprop": "url|size|extmetadata",
                    # Commons asks scripts to take one of its standard
                    # thumbnail sizes instead of the original.
                    "iiurlwidth": 1920,
                    "format": "json",
                },
            ).json()
            info = next(iter(answer["query"]["pages"].values()))["imageinfo"][0]
            licence = info["extmetadata"]["LicenseShortName"]["value"]
            if not licence.startswith("CC0"):
                raise SystemExit(f"{title} is {licence}, not CC0: not used.")
            url = info["thumburl"]
            if info["thumbheight"] < SHORT_SIDE:
                url = url.replace("/1920px-", "/3840px-")
            # Commons slows down quick downloads (429): wait and try again.
            for attempt in range(6):
                download = client.get(url)
                if download.status_code == 200:
                    break
                time.sleep(10 * (attempt + 1))
            download.raise_for_status()
            image = Image.open(io.BytesIO(download.content)).convert("RGB")
            scale = SHORT_SIDE / min(image.size)
            image = image.resize(
                (round(image.width * scale), round(image.height * scale)),
                Image.LANCZOS,
            )
            # Saved without EXIF: no camera or location data.
            image.save(PHOTOS / name, "JPEG", quality=88, optimize=True)
            credits.append(
                f"| `{name}` | [{title}]({info['descriptionurl']}) | {licence} |"
            )
            print(name, image.size, licence)
            time.sleep(1)
    (PHOTOS / "CREDITS.md").write_text("\n".join(credits) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
