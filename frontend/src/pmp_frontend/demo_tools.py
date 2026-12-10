"""Demo tools (#181), only while the backend has DEMO_TOOLS=true: Make the AI
suggestion now and Make the slideshow now (Post suggestions), and Publish now
(Scheduled posts), so the whole social-media flow can be shown on demand.
Temporary."""

from collections.abc import Awaitable, Callable
from typing import Any

from nicegui import ui

from pmp_frontend import api
from pmp_frontend.shell import token
from pmp_frontend.times import shown

# How long Scheduled posts looks again by itself after Publish now: the
# publishing job runs every minute.
WATCH_SECONDS = 150
WATCH_EVERY = 15


async def is_on() -> bool:
    return await api.demo_weekly_updates(token()) is not None


async def suggestion_card(
    after: Callable[[], Awaitable[None]],
    slideshow_made: Callable[[], Any] | None = None,
) -> None:
    """Weekly updates that can get their AI Post suggestion now, and the
    Weekly slideshow now."""
    found = await api.demo_weekly_updates(token())
    if found is None:
        return

    async def make(update: dict[str, Any]) -> None:
        try:
            await api.demo_make_suggestion(token(), update["id"])
        except api.ApiError as problem:
            ui.notify(problem.message, type="negative")
            return
        ui.notify("The AI is writing the suggestion; it appears below within a minute.")
        await after()

    with (
        ui.card()
        .classes("w-full max-w-3xl border-l-4 border-[#e00020]")
        .mark("demo-suggestions")
    ):
        ui.label("Demo").classes("text-h6")
        ui.label(
            "Make a Weekly update's Post suggestion now, instead of a week after "
            "its Upload week."
        ).classes("text-caption")
        if not found:
            ui.label("No Weekly update with a photo or video is waiting.").mark(
                "demo-nothing"
            )
        for update in found:
            with _line():
                with ui.column().classes("gap-0 min-w-0 flex-1"):
                    ui.label(update["project"]["title"]).classes("font-medium")
                    ui.label(
                        f"week until {shown(update['closes_at'])} · "
                        f"{update['photos']} photo(s), {update['videos']} video(s)"
                    ).classes("text-caption")
                ui.button(
                    "Make the AI suggestion now",
                    icon="auto_awesome",
                    on_click=lambda update=update: make(update),
                ).props("dense no-wrap").classes(BUTTON).mark(
                    f"demo-make-{update['id']}"
                )
        if slideshow_made is not None:
            _slideshow_row(slideshow_made)


# The Demo card's buttons: one line each, all as wide (under the text on a
# phone).
BUTTON = "shrink-0 w-full sm:w-72"


def _line() -> ui.row:
    """One line of the Demo card: what it is on the left, its button always on
    the right (R37)."""
    return ui.row().classes(
        "w-full items-center justify-between flex-wrap sm:flex-nowrap gap-2"
    )


def _slideshow_row(made: Callable[[], Any]) -> None:
    async def make() -> None:
        try:
            await api.demo_make_slideshow(token())
        except api.ApiError as problem:
            ui.notify(problem.message, type="negative")
            return
        ui.notify(
            "The slideshow is put together from this week's Posted photos; the AI "
            "writes its text within a minute (top of this page)."
        )
        made()

    ui.separator()
    with _line():
        with ui.column().classes("gap-0 min-w-0 flex-1"):
            ui.label("Weekly slideshow").classes("font-medium")
            ui.label(
                "Put it together now from this week's Posted suggestions, instead "
                "of at the Slideshow cut-off."
            ).classes("text-caption")
        ui.button("Make the slideshow now", icon="collections", on_click=make).props(
            "dense no-wrap"
        ).classes(BUTTON).mark("demo-make-slideshow")


def watcher(reload: Callable[[], Any]) -> Callable[[], None]:
    """A page-level timer that reloads for a while; the function starts it."""
    timer = ui.timer(WATCH_EVERY, reload, active=False)

    def stop() -> None:
        timer.active = False

    def start() -> None:
        timer.active = True
        ui.timer(WATCH_SECONDS, stop, once=True)

    return start


def publish_now_button(
    suggestion_id: int, started: Callable[[], None], *, on_its_way: bool = False
) -> None:
    async def publish() -> None:
        try:
            await api.demo_publish_now(token(), suggestion_id)
        except api.ApiError as problem:
            ui.notify(problem.message, type="negative")
            return
        # Once is enough: the page reloads when it went out (or failed).
        button.disable()
        ui.notify("It is published within a minute; this page looks again by itself.")
        started()

    button = ui.button("Publish now (demo)", icon="bolt", on_click=publish).props(
        "outline no-caps color=primary"
    )
    button.classes("shrink-0").mark(f"demo-publish-{suggestion_id}")
    if on_its_way:
        button.disable()


def publish_slideshow_now_button(
    slideshow_id: int, started: Callable[[], None], *, on_its_way: bool = False
) -> None:
    async def publish() -> None:
        try:
            await api.demo_publish_slideshow_now(token(), slideshow_id)
        except api.ApiError as problem:
            ui.notify(problem.message, type="negative")
            return
        # Once is enough: the page reloads when it went out (or failed).
        button.disable()
        ui.notify(
            "It goes to the TikTok inbox within a minute; this page looks again "
            "by itself."
        )
        started()

    button = ui.button("Send now (demo)", icon="bolt", on_click=publish).props(
        "outline no-caps color=primary"
    )
    button.classes("shrink-0").mark(f"demo-publish-slideshow-{slideshow_id}")
    if on_its_way:
        button.disable()
