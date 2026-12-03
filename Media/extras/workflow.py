"""The "How we built it" part of the promo video: the team's workflow, one
step at a time, shown with the real artefacts of one feature (the Quality
check the video has just shown).

Everything on screen comes from Media/extras/workflow.json (workflow_data.py: GitHub
and files of this repository) and Media/extras/stats.json (stats.py). Nothing is
recorded from GitHub's pages: the content is drawn here in the house style,
without anybody's name or picture.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from functools import cache

from PIL import Image, ImageDraw
from style import (
    BLACK,
    GREY,
    MEDIA,
    RED,
    SAND,
    WHITE,
    H,
    W,
    canvas,
    check_mark,
    ease,
    fade,
    font,
    logo,
    out_back,
    wrap,
)

LEFT, RIGHT = 120, 1800
STEPS = ["Discovery", "Spec", "Tickets", "Implement", "Pull request", "CI", "Deploy"]
LIGHT_GREY = (205, 205, 205)  # 20% black


@cache
def data() -> dict:
    return json.loads((MEDIA / "workflow.json").read_text(encoding="utf-8"))


@cache
def stats() -> dict:
    return json.loads((MEDIA / "stats.json").read_text(encoding="utf-8"))


# Drawing helpers


def shown(t: float, start: float, length: float = 0.4) -> float:
    """0 to 1: how far something that starts appearing at `start` has come."""
    return ease((t - start) / length)


def para(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    size: int,
    width: float,
    alpha: float = 1.0,
    colour: tuple = BLACK,
    weight: str = "Regular",
    leading: float = 1.38,
) -> float:
    """A paragraph, wrapped to `width`; returns where the next line would go."""
    face = font(weight, size)
    for line in wrap(text, face, width):
        if alpha > 0:
            draw.text((x, y), line, font=face, fill=fade(colour, alpha), anchor="la")
        y += size * leading
    return y


def box(
    draw: ImageDraw.ImageDraw,
    area: tuple,
    alpha: float,
    fill: tuple = SAND,
    outline: tuple | None = None,
    radius: int = 24,
) -> None:
    if alpha > 0:
        draw.rounded_rectangle(
            area,
            radius=radius,
            fill=fade(fill, alpha),
            outline=fade(outline, alpha) if outline else None,
            width=5 if outline else 0,
        )


def tag(
    draw: ImageDraw.ImageDraw, x: float, y: float, text: str, alpha: float
) -> float:
    """A small black label such as "Issue #110"; returns its right edge."""
    face = font("Medium", 24)
    width = face.getlength(text) + 44
    if alpha > 0:
        draw.rounded_rectangle(
            (x, y, x + width, y + 48), radius=24, fill=fade(BLACK, alpha)
        )
        draw.text(
            (x + width / 2, y + 24),
            text,
            font=face,
            fill=fade(WHITE, alpha),
            anchor="mm",
        )
    return x + width


def quote(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    size: int,
    width: float,
    alpha: float,
) -> float:
    """A quoted text with the red line of a callout on its left."""
    end = para(draw, x + 30, y, text, size, width - 30, alpha)
    if alpha > 0:
        draw.rectangle((x, y + 6, x + 7, end - size * 0.3), fill=fade(RED, alpha))
    return end


def pills(
    draw: ImageDraw.ImageDraw,
    top: float,
    height: float,
    current: int,
    alpha_of: Callable[[int], float] = lambda number: 1.0,
) -> None:
    """The seven steps in a row: done in black, the current one in red, the
    ones to come as outlines."""
    gap = 22
    width = (RIGHT - LEFT - gap * (len(STEPS) - 1)) / len(STEPS)
    face = font("Regular", min(32, int(height * 0.44)))
    for number, name in enumerate(STEPS):
        alpha = alpha_of(number)
        if alpha <= 0:
            continue
        left = LEFT + number * (width + gap)
        area = (left, top, left + width, top + height)
        if number > current:
            draw.rounded_rectangle(
                area, radius=height / 2, outline=fade(LIGHT_GREY, alpha), width=3
            )
            colour = GREY
        else:
            fill = RED if number == current else BLACK
            draw.rounded_rectangle(area, radius=height / 2, fill=fade(fill, alpha))
            colour = WHITE
        draw.text(
            (left + width / 2, top + height / 2),
            name,
            font=face,
            fill=fade(colour, alpha),
            anchor="mm",
        )


def page(current: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """A white page with the heading and the steps, the current one in red."""
    frame = Image.new("RGB", (W, H), WHITE)
    draw = canvas(frame)
    draw.text(
        (LEFT, 74), "How we built it", font=font("Regular", 40), fill=BLACK, anchor="lm"
    )
    draw.text(
        (RIGHT, 76),
        "One feature from start to finish: the Quality check",
        font=font("Regular", 26),
        fill=GREY,
        anchor="rm",
    )
    pills(draw, 124, 56, current)
    return frame, draw


def duration(seconds: int) -> str:
    if seconds < 1:
        return "under 1 s"
    minutes, rest = divmod(seconds, 60)
    return f"{minutes} min {rest} s" if minutes else f"{rest} s"


def check_rows(
    draw: ImageDraw.ImageDraw, t: float, steps: list[dict], top: float, row: float
) -> None:
    """The steps of a run, each ticked off with how long it took."""
    for number, step in enumerate(steps):
        start = 0.5 + number * 0.38
        alpha = shown(t, start)
        y = top + number * row
        box(draw, (LEFT, y, RIGHT, y + row - 18), alpha)
        middle = y + (row - 18) / 2
        if alpha > 0:
            draw.text(
                (LEFT + 110, middle),
                step["name"],
                font=font("Regular", 36),
                fill=fade(BLACK, alpha),
                anchor="lm",
            )
            draw.text(
                (RIGHT - 40, middle),
                duration(step["seconds"]),
                font=font("Regular", 30),
                fill=fade(GREY, alpha),
                anchor="rm",
            )
        if t > start + 0.3:
            check_mark(
                draw, LEFT + 56, middle, 24 * out_back((t - start - 0.3) / 0.25), True
            )


# The beats


def intro(t: float, length: float) -> Image.Image:
    frame = Image.new("RGB", (W, H), WHITE)
    draw = canvas(frame)
    alpha = shown(t, 0.0)
    draw.text(
        (W / 2, 300 + 20 * (1 - alpha)),
        "How we built it",
        font=font("Regular", 92),
        fill=fade(BLACK, alpha),
        anchor="mm",
    )
    bar = 150 * shown(t, 0.2, 0.6)
    draw.rectangle((W / 2 - bar, 372, W / 2 + bar, 380), fill=RED)
    draw.text(
        (W / 2, 450),
        "A student team and an AI-assisted workflow (Claude Code)",
        font=font("Light", 38),
        fill=fade(BLACK, shown(t, 0.4)),
        anchor="mm",
    )
    pills(draw, 560, 84, len(STEPS), lambda number: shown(t, 0.8 + number * 0.2, 0.3))
    draw.text(
        (W / 2, 740),
        "Follow one feature through all seven: the Quality check you just saw",
        font=font("Regular", 36),
        fill=fade(BLACK, shown(t, 2.3)),
        anchor="mm",
    )
    return frame


def discovery(t: float, length: float) -> Image.Image:
    spec = data()["spec"]
    frame, draw = page(0)
    alpha = shown(t, 0.2)
    box(draw, (LEFT, 240, 620, 840), alpha)
    count = round(spec["questions"] * ease((t - 0.3) / 0.9))
    draw.text(
        (370, 430),
        str(count),
        font=font("Regular", 190),
        fill=fade(BLACK, alpha),
        anchor="mm",
    )
    draw.text(
        (370, 580),
        "questions",
        font=font("Regular", 44),
        fill=fade(BLACK, alpha),
        anchor="mm",
    )
    draw.text(
        (370, 650),
        f"in {spec['sessions']} sessions, before any code",
        font=font("Regular", 28),
        fill=fade(GREY, alpha),
        anchor="mm",
    )
    draw.text(
        (370, 750),
        "asked by the AI,",
        font=font("Regular", 28),
        fill=fade(GREY, alpha),
        anchor="mm",
    )
    draw.text(
        (370, 790),
        "answered by the team",
        font=font("Regular", 28),
        fill=fade(GREY, alpha),
        anchor="mm",
    )
    draw.text(
        (680, 262),
        f"Decisions, as written down in spec #{spec['number']}",
        font=font("Regular", 28),
        fill=fade(GREY, shown(t, 0.6)),
        anchor="lm",
    )
    for number, decision in enumerate(spec["decisions"]):
        alpha = shown(t, 0.9 + number * 0.45)
        top = 300 + number * 182
        box(draw, (680, top, RIGHT, top + 162), alpha)
        text = decision[0].upper() + decision[1:]
        lines = wrap(text, font("Regular", 34), 1000)
        quote(draw, 716, top + 81 - len(lines) * 23.5, text, 34, 1040, alpha)
    return frame


def spec(t: float, length: float) -> Image.Image:
    spec = data()["spec"]
    frame, draw = page(1)
    alpha = shown(t, 0.2)
    box(draw, (LEFT, 240, RIGHT, 840), alpha)
    tag(draw, LEFT + 44, 276, f"GitHub issue #{spec['number']}", alpha)
    y = para(draw, LEFT + 44, 348, spec["title"], 42, 1580, alpha)
    x = LEFT + 44
    for number, section in enumerate(spec["sections"][:5]):
        chip = shown(t, 0.7 + number * 0.12, 0.3)
        face = font("Regular", 26)
        width = face.getlength(section) + 48
        if chip > 0:
            draw.rounded_rectangle(
                (x, y + 14, x + width, y + 68), radius=27, fill=fade(WHITE, chip)
            )
            draw.text(
                (x + width / 2, y + 41),
                section,
                font=face,
                fill=fade(BLACK, chip),
                anchor="mm",
            )
        x += width + 16
    alpha = shown(t, 1.5)
    draw.text(
        (LEFT + 44, y + 126),
        f"{spec['user_stories']} user stories, for example:",
        font=font("Regular", 28),
        fill=fade(GREY, alpha),
        anchor="lm",
    )
    quote(draw, LEFT + 44, y + 160, spec["story"], 31, 1580, alpha)
    return frame


def tickets(t: float, length: float) -> Image.Image:
    found = data()["tickets"]
    chosen = data()["ticket"]["number"]
    frame, draw = page(2)
    half = (len(found) + 1) // 2
    for number, ticket in enumerate(found):
        alpha = shown(t, 0.3 + number * 0.14)
        column, row = divmod(number, half)
        left = LEFT + column * 860
        top = 240 + row * 152
        area = (left, top, left + 820, top + 132)
        highlighted = ticket["number"] == chosen and t > 1.9
        box(draw, area, alpha, outline=RED if highlighted else None)
        if alpha <= 0:
            continue
        draw.text(
            (left + 34, top + 66),
            f"#{ticket['number']}",
            font=font("Regular", 38),
            fill=fade(BLACK, alpha),
            anchor="lm",
        )
        title = ticket["title"][0].upper() + ticket["title"][1:]
        lines = wrap(title, font("Regular", 27), 470)
        para(draw, left + 150, top + 66 - len(lines) * 18.6, title, 27, 470, alpha)
        after = ", ".join(f"#{blocker}" for blocker in ticket["blocked_by"])
        draw.text(
            (left + 790, top + 44),
            f"after {after}" if after else "first",
            font=font("Regular", 23),
            fill=fade(GREY, alpha),
            anchor="rm",
        )
        if ticket["closed"]:
            check_mark(draw, left + 772, top + 92, 15, True, alpha)
        else:
            draw.text(
                (left + 790, top + 92),
                "open",
                font=font("Regular", 23),
                fill=fade(GREY, alpha),
                anchor="rm",
            )
    return frame


def implement(t: float, length: float) -> Image.Image:
    ticket, code, tests = data()["ticket"], data()["code"], data()["tests"]
    frame, draw = page(3)
    alpha = shown(t, 0.2)
    box(draw, (LEFT, 240, 1000, 840), alpha)
    tag(draw, LEFT + 40, 272, f"Ticket #{ticket['number']}", alpha)
    title = ticket["title"][0].upper() + ticket["title"][1:]
    y = para(draw, LEFT + 40, 340, title, 34, 800, alpha)
    criteria = ticket["criteria"][1:4]
    draw.text(
        (LEFT + 40, y + 30),
        f"Acceptance criteria ({len(criteria)} of {len(ticket['criteria'])})",
        font=font("Regular", 24),
        fill=fade(GREY, alpha),
        anchor="lm",
    )
    y += 66
    for number, criterion in enumerate(criteria):
        done = 1.3 + number * 0.6
        end = para(draw, LEFT + 100, y, criterion, 25, 740, alpha)
        draw.ellipse(
            (LEFT + 42, y + 2, LEFT + 78, y + 38), outline=fade(GREY, alpha), width=3
        )
        if t > done:
            check_mark(draw, LEFT + 60, y + 20, 19 * out_back((t - done) / 0.25), True)
        y = end + 18

    alpha = shown(t, 0.6)
    box(draw, (1040, 240, RIGHT, 566), alpha)
    draw.text(
        (1076, 282),
        code["file"],
        font=font("Regular", 22),
        fill=fade(GREY, alpha),
        anchor="lm",
    )
    for number, line in enumerate(code["lines"]):
        name, value = line.split(" = ")
        y = 340 + number * 44
        draw.text(
            (1076, y),
            name,
            font=font("Regular", 30),
            fill=fade(BLACK, alpha),
            anchor="lm",
        )
        draw.text(
            (RIGHT - 40, y),
            value,
            font=font("Medium", 30),
            fill=fade(BLACK, alpha),
            anchor="rm",
        )

    alpha = shown(t, 1.0)
    box(draw, (1040, 590, RIGHT, 840), alpha)
    draw.text(
        (1076, 650),
        f"{tests['count']} new tests",
        font=font("Regular", 44),
        fill=fade(BLACK, alpha),
        anchor="lm",
    )
    draw.text(
        (1076, 708),
        tests["file"],
        font=font("Regular", 22),
        fill=fade(GREY, alpha),
        anchor="lm",
    )
    for number, name in enumerate(tests["names"][1:3]):
        draw.text(
            (1076, 760 + number * 38),
            name,
            font=font("Regular", 23),
            fill=fade(BLACK, alpha),
            anchor="lm",
        )
    return frame


def pull_request(t: float, length: float) -> Image.Image:
    pull = data()["pull_request"]
    frame, draw = page(4)
    alpha = shown(t, 0.2)
    box(draw, (LEFT, 240, RIGHT, 840), alpha)
    tag(draw, LEFT + 44, 272, f"Pull request #{pull['number']}", alpha)
    para(draw, LEFT + 44, 340, pull["title"], 38, 1580, alpha)
    tiles = [
        (pull["additions"], "lines added"),
        (pull["deletions"], "lines removed"),
        (pull["files"], "files"),
        (pull["passed"]["backend"] + pull["passed"]["frontend"], "tests passed"),
    ]
    width = (RIGHT - LEFT - 88 - 3 * 24) / 4
    for number, (value, label) in enumerate(tiles):
        tile = shown(t, 0.7 + number * 0.15)
        left = LEFT + 44 + number * (width + 24)
        box(draw, (left, 420, left + width, 590), tile, fill=WHITE)
        if tile > 0:
            count = round(value * ease((t - 0.7 - number * 0.15) / 0.8))
            draw.text(
                (left + width / 2, 484),
                str(count),
                font=font("Regular", 64),
                fill=fade(BLACK, tile),
                anchor="mm",
            )
            draw.text(
                (left + width / 2, 552),
                label,
                font=font("Regular", 26),
                fill=fade(GREY, tile),
                anchor="mm",
            )
    alpha = shown(t, 1.6)
    draw.text(
        (LEFT + 44, 640),
        "From its description: a photo is blurry when",
        font=font("Regular", 27),
        fill=fade(GREY, alpha),
        anchor="lm",
    )
    quote(draw, LEFT + 44, 672, pull["blurry"], 31, 1580, alpha)
    return frame


def ci(t: float, length: float) -> Image.Image:
    pull = data()["pull_request"]
    frame, draw = page(5)
    draw.text(
        (LEFT, 262),
        "The CI run for this change, with how long each check took",
        font=font("Regular", 28),
        fill=fade(GREY, shown(t, 0.2)),
        anchor="lm",
    )
    check_rows(draw, t, data()["ci"], 300, 118)
    alpha = shown(t, 2.3)
    draw.text(
        (LEFT, 806),
        f"Opened at {pull['opened'][-5:]}, all green, merged at {pull['merged'][-5:]}",
        font=font("Regular", 34),
        fill=fade(BLACK, alpha),
        anchor="lm",
    )
    return frame


def deploy(t: float, length: float) -> Image.Image:
    pull, run = data()["pull_request"], data()["deploy"]
    frame, draw = page(6)
    draw.text(
        (LEFT, 262),
        f"The Deploy run after that merge ({duration(run['seconds'])} in all)",
        font=font("Regular", 28),
        fill=fade(GREY, shown(t, 0.2)),
        anchor="lm",
    )
    check_rows(draw, t, run["steps"], 300, 98)
    minutes = round(
        (
            datetime.fromisoformat(run["finished"])
            - datetime.fromisoformat(pull["opened"])
        ).total_seconds()
        / 60
    )
    alpha = shown(t, 2.6)
    draw.text(
        (LEFT, 816),
        f"Live at {run['finished'][-5:]}, {minutes} minutes after the pull request "
        "was opened",
        font=font("Regular", 34),
        fill=fade(BLACK, alpha),
        anchor="lm",
    )
    return frame


def records(t: float, length: float) -> Image.Image:
    kept, pull = data()["records"], data()["pull_request"]
    frame, draw = page(len(STEPS))
    gap = 30
    width = (RIGHT - LEFT - 2 * gap) / 3
    cards = [
        (
            "CONTEXT.md, the glossary",
            kept["term"],
            kept["definition"].split(";")[0] + "…",
        ),
        (
            f"docs/adr, {kept['adrs']} decision records",
            f"ADR {kept['adr_number']:04d}",
            kept["adr"],
        ),
        (
            "docs/CHANGELOG.md",
            pull["merged"][:10],
            kept["changelog"],
        ),
    ]
    for number, (source, title, text) in enumerate(cards):
        alpha = shown(t, 0.3 + number * 0.4)
        left = LEFT + number * (width + gap)
        box(draw, (left, 240, left + width, 720), alpha)
        if alpha <= 0:
            continue
        draw.text(
            (left + 36, 290),
            source,
            font=font("Regular", 24),
            fill=fade(GREY, alpha),
            anchor="lm",
        )
        draw.rectangle((left + 36, 326, left + 96, 332), fill=fade(RED, alpha))
        draw.text(
            (left + 36, 390),
            title,
            font=font("Regular", 42),
            fill=fade(BLACK, alpha),
            anchor="lm",
        )
        para(draw, left + 36, 446, text, 29, width - 72, alpha)
    return frame


def closing(t: float, length: float) -> Image.Image:
    frame = Image.new("RGB", (W, H), WHITE)
    draw = canvas(frame)
    alpha = shown(t, 0.0)
    draw.text(
        (LEFT, 200),
        "The whole platform was built this way",
        font=font("Regular", 68),
        fill=fade(BLACK, alpha),
        anchor="lm",
    )
    draw.rectangle((LEFT, 256, LEFT + 180 * shown(t, 0.2, 0.6), 264), fill=RED)
    pills(
        draw, 330, 64, len(STEPS) - 1, lambda number: shown(t, 0.3 + number * 0.08, 0.3)
    )

    # The repository's own numbers (Media/extras/stats.py), counting up.
    numbers = stats()
    counters = [
        (numbers["specs"], "specs"),
        (numbers["tickets"], "tickets"),
        (numbers["merged_pull_requests"], "merged pull requests"),
        (numbers["tests"], "automated tests"),
    ]
    column = (RIGHT - LEFT + 32) / len(counters)
    for number, (value, label) in enumerate(counters):
        start = 1.0 + number * 0.25
        alpha = shown(t, start)
        x = LEFT - 16 + column * (number + 0.5)
        box(draw, (x - column / 2 + 16, 470, x + column / 2 - 16, 730), alpha)
        if alpha <= 0:
            continue
        count = round(value * ease((t - start) / 1.1))
        draw.text(
            (x, 570),
            str(count),
            font=font("Regular", 112),
            fill=fade(BLACK, alpha),
            anchor="mm",
        )
        draw.text(
            (x, 676),
            label,
            font=font("Regular", 30),
            fill=fade(BLACK, alpha),
            anchor="mm",
        )

    alpha = shown(t, 2.4, 0.5)
    draw.text(
        (LEFT, 850),
        "github.com/vives-project-xp/ProjectManagementPlatform",
        font=font("Regular", 38),
        fill=fade(BLACK, alpha),
        anchor="lm",
    )
    draw.text(
        (LEFT, 906),
        f"Numbers counted from the repository on {numbers['counted_on']}",
        font=font("Regular", 24),
        fill=fade(GREY, alpha),
        anchor="lm",
    )
    if alpha > 0:
        mark = logo(130)
        faded = mark.copy()
        faded.putalpha(mark.getchannel("A").point(lambda a: int(a * alpha)))
        # Clear space around the logo, on white, never changed.
        frame.paste(faded, (RIGHT - mark.width, 810), faded)
    return frame


# Every beat's animation plays at this share of its drawn pace, so a
# first-time viewer can follow what arrives; the finished picture then stays
# for about three seconds.
TEMPO = 0.92


@dataclass(frozen=True)
class Beat:
    name: str
    seconds: float
    picture: Callable[[float, float], Image.Image]
    # The subtitle: the step in plain words, for someone new to this workflow.
    # One idea, short enough to read in the beat's time.
    caption: str

    def draw(self, t: float, length: float) -> Image.Image:
        return self.picture(t * TEMPO, length * TEMPO)


BEATS = [
    Beat(
        "how-intro",
        5.0,
        intro,
        "Every feature was built in the same seven steps",
    ),
    Beat(
        "how-discovery",
        5.8,
        discovery,
        "Discovery: the AI questions the team until every decision is made",
    ),
    Beat(
        "how-spec",
        5.8,
        spec,
        "Spec: the decisions become one GitHub issue with user stories",
    ),
    Beat(
        "how-tickets",
        5.8,
        tickets,
        "Tickets: the spec is cut into small tickets, done one after another",
    ),
    Beat(
        "how-implement",
        6.2,
        implement,
        "Implement: one ticket at a time, with tests written alongside the code",
    ),
    Beat(
        "how-pull-request",
        5.8,
        pull_request,
        "Pull request: the change is explained and reviewed before it is merged",
    ),
    Beat(
        "how-ci",
        5.8,
        ci,
        "CI: GitHub checks the code style and runs every automated test",
    ),
    Beat(
        "how-deploy",
        6.2,
        deploy,
        "Deploy: when all is green, the server updates itself and tests its backup",
    ),
    Beat(
        "how-records",
        5.8,
        records,
        "What was decided stays written down: glossary, decisions, changelog",
    ),
    Beat("how-closing", 6.6, closing, ""),
]
