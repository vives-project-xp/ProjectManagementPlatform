"""Scheduled posts (spec #110, #116, #117, #147, #150; layout R24): counts on
top; To post today (posts whose Posting time has come that weren't published
automatically, to publish by hand); every channel's Scheduled posts as day
cards like Planning; and the posts published lately as a photo grid."""

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any

from nicegui import ui

from pmp_frontend import api, demo_tools
from pmp_frontend.planning import date_block
from pmp_frontend.shell import ErrorMessage, confirm, role_page, token
from pmp_frontend.slideshow_card import SlideshowCard
from pmp_frontend.social_page import medium_url
from pmp_frontend.times import BRUSSELS, local, shown

PRIVACY = {
    "PUBLIC_TO_EVERYONE": "Everyone",
    "MUTUAL_FOLLOW_FRIENDS": "Friends",
    "FOLLOWER_OF_CREATOR": "Followers",
    "SELF_ONLY": "Only me",
}

# The channel tags: Instagram black, TikTok outlined, the slideshow sand.
TAGS = {
    "instagram": ("Instagram", "bg-[#1e1e1e] text-white"),
    "tiktok": ("TikTok", "bg-white text-[#1e1e1e] border border-[#1e1e1e]"),
    "slideshow": ("Slideshow", "bg-[#efeee9] text-[#1e1e1e] border border-[#c9c7bf]"),
}


def _tag(channel: str) -> None:
    text, colours = TAGS[channel]
    ui.label(text).classes(
        "text-[10px] font-semibold uppercase tracking-wider px-2 py-[1px] rounded "
        + colours
    ).mark(f"tag-{channel}")


def _chip(text: str) -> None:
    ui.label(text).classes("text-xs px-2 py-[1px] rounded-full bg-[#e3f1f7]")


def _thumbnail(medium: dict[str, Any] | None, size: str = "w-14 h-14") -> None:
    """A photo, or a dark tile with a play sign for a video; clicked, it opens
    big (R31)."""
    if medium is not None and medium["kind"] == "photo":
        tile = ui.image(medium_url(medium)).props("fit=cover")
        tile.classes(f"{size} rounded shrink-0 cursor-pointer")
    else:
        tile = ui.element("div").classes(
            f"{size} rounded shrink-0 bg-[#1e1e1e] flex items-center justify-center"
        )
        with tile:
            ui.icon("play_arrow" if medium else "image", color="white")
        if medium is not None:
            tile.classes("cursor-pointer")
    if medium is not None:
        tile.on("click", lambda: _open_big(medium)).mark(f"open-medium-{medium['id']}")


def _open_big(medium: dict[str, Any]) -> None:
    """The photo or video large, in a dialog; the video plays."""
    with (
        ui.dialog() as dialog,
        ui.card().classes("p-2 items-center max-w-[90vw]"),
    ):
        if medium["kind"] == "photo":
            ui.image(medium_url(medium)).props("fit=contain").classes(
                "w-[80vw] max-w-3xl h-[75vh]"
            )
        else:
            ui.video(medium_url(medium), autoplay=True).classes(
                "max-h-[75vh] max-w-[85vw]"
            ).mark("big-video")
        ui.button("Close", on_click=dialog.close).props("flat color=dark")
    dialog.on("hide", dialog.delete)
    dialog.open()


def post_text(post: dict[str, Any]) -> str:
    """What to paste on Instagram: the title as the caption's first line."""
    return f"{post['title']}\n\n{post['caption']}"


def _download_name(post: dict[str, Any]) -> str:
    medium = post["chosen"]
    extension = "jpg" if medium["kind"] == "photo" else "mp4"
    return f"{post['project']['title']}-{medium['id']}.{extension}"


TO_POST_CARD = "w-full border-l-4 border-[#e00020]"
# The same limits as in Review (post_ai.MAX_TITLE, slideshows.MAX_TITLE).
MAX_TITLE = 80
MAX_SLIDESHOW_TITLE = 90


def _to_post_card(post: dict[str, Any], reload) -> None:
    async def posted() -> None:
        if not await confirm(f"Did you post {post['title']}?", "Posted"):
            return
        try:
            await api.mark_posted(token(), post["id"])
        except api.ApiError as problem:
            error.show(problem.message)
            return
        ui.notify("Marked as posted.")
        await reload()

    def copy() -> None:
        ui.clipboard.write(post_text(post))
        ui.notify("The caption was copied.")

    with ui.card().classes(TO_POST_CARD).mark(f"to-post-{post['id']}"):
        with ui.row().classes("w-full items-center"):
            _tag("instagram")
            ui.label(post["project"]["title"]).classes("text-h6")
            ui.label(f"Posting time {shown(post['scheduled_for'])}").classes(
                "text-caption"
            )
        with ui.row().classes("w-full gap-4 items-start no-wrap"):
            medium = post["chosen"]
            if medium and medium["kind"] == "video":
                ui.video(medium_url(medium), autoplay=False).classes("w-64 shrink-0")
            elif medium:
                _thumbnail(medium, "w-40 h-28")
            with ui.column().classes("gap-1 min-w-0"):
                ui.label(post["title"]).classes("font-medium")
                ui.label(post["caption"]).classes("whitespace-pre-wrap")
        if post["publish_error"]:
            # Why automatic publishing didn't do it (#117).
            with ui.row().classes("items-center gap-2 no-wrap").mark("publish-error"):
                ui.icon("warning", color="primary")
                ui.label(post["publish_error"])
        error = ErrorMessage()
        with ui.row().classes("items-center gap-2"):
            if post["chosen"]:
                ui.button(
                    "Download media",
                    icon="download",
                    on_click=lambda: ui.download(
                        medium_url(post["chosen"]), _download_name(post)
                    ),
                ).props("outline color=dark").mark("download-media")
            ui.button("Copy caption", icon="content_copy", on_click=copy).props(
                "outline color=dark"
            ).mark("copy-caption")
            ui.button("Posted", icon="done", on_click=posted).mark("mark-posted")


def channel_notice(channel: dict[str, Any]) -> str | None:
    """What staff should know about automatic publishing, if anything."""
    if not channel["automatic"]:
        return (
            "Automatic publishing on Instagram isn't set up: publish the posts "
            "yourself: download the photo or video, copy the caption, then press "
            "Posted."
        )
    if channel["refresh_error"]:
        until = (
            f" It stops working on {shown(channel['expires_at'])}."
            if channel["expires_at"]
            else ""
        )
        return (
            f"Instagram's token couldn't be refreshed: {channel['refresh_error']}."
            f"{until}"
        )
    if not channel["photos_automatic"]:
        return (
            "Reels are published automatically; photo posts come here until the "
            "site is reachable from the internet."
        )
    return None


def _tiktok_to_post_card(post: dict[str, Any], reload) -> None:
    """A TikTok video whose Posting time has come and that wasn't published
    automatically (#147): download it, copy the caption, post it by hand; or
    (R25) one in the TikTok inbox: add sound and post it in the app."""
    tiktok = post["tiktok"]
    in_inbox = tiktok["state"] == "in_inbox"

    async def posted() -> None:
        if not await confirm(f"Did you post {post['title']} on TikTok?", "Posted"):
            return
        try:
            await api.mark_tiktok_posted(token(), post["id"])
        except api.ApiError as problem:
            error.show(problem.message)
            return
        ui.notify("Marked as posted on TikTok.")
        await reload()

    def copy() -> None:
        ui.clipboard.write(post_text(post))
        ui.notify("The caption was copied.")

    with ui.card().classes(TO_POST_CARD).mark(f"tiktok-to-post-{post['id']}"):
        with ui.row().classes("w-full items-center"):
            _tag("tiktok")
            ui.label(post["project"]["title"]).classes("text-h6")
            ui.label(f"Posting time {shown(tiktok['scheduled_for'])}").classes(
                "text-caption"
            )
        if in_inbox:
            with ui.row().classes("items-center gap-2 no-wrap").mark("tiktok-in-inbox"):
                ui.icon("inbox", color="primary")
                ui.label(
                    "In the TikTok inbox: open TikTok on the VIVES account and "
                    "open the video from your inbox. TikTok doesn't take text "
                    "with a video: press Copy caption below and paste it there "
                    "yourself. Add sound or music, choose who can see it and "
                    "post it; then press Posted."
                )
        ui.label(post["title"]).classes("font-medium")
        ui.label(post["caption"]).classes("whitespace-pre-wrap")
        if not in_inbox:
            ui.label(
                "Who can see it: "
                + PRIVACY.get(tiktok["privacy_level"], tiktok["privacy_level"])
            ).classes("text-caption")
        if tiktok["error"]:
            with ui.row().classes("items-center gap-2 no-wrap").mark("tiktok-error"):
                ui.icon("warning", color="primary")
                ui.label(tiktok["error"])
        error = ErrorMessage()
        with ui.row().classes("items-center gap-2"):
            if tiktok["medium_id"]:
                ui.button(
                    "Download video",
                    icon="download",
                    on_click=lambda: ui.download(
                        medium_url({"id": tiktok["medium_id"]}),
                        f"{post['project']['title']}-{tiktok['medium_id']}.mp4",
                    ),
                ).props("outline color=dark").mark("download-tiktok-video")
            ui.button("Copy caption", icon="content_copy", on_click=copy).props(
                "outline color=dark"
            ).mark("copy-tiktok-caption")
            ui.button("Posted", icon="done", on_click=posted).mark("mark-tiktok-posted")


# Scheduled: day cards


class Entry:
    """One post on its way out: an Instagram post, a TikTok video or the
    Weekly slideshow, with its Posting time and how to pull it back."""

    def __init__(
        self,
        channel: str,
        moment: str,
        medium: dict[str, Any] | None,
        title: str,
        project: str,
        state: str,
        marker: str,
        pull_back: Callable[[], Awaitable[None]],
        pull_back_marker: str,
        demo_id: int | None = None,
        caption: str = "",
        demo_slideshow_id: int | None = None,
        error: str | None = None,
        edit: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self.channel = channel
        self.moment = local(moment)
        self.medium = medium
        self.title = title
        self.project = project
        self.state = state
        self.marker = marker
        self.pull_back = pull_back
        self.pull_back_marker = pull_back_marker
        self.demo_id = demo_id
        self.caption = caption
        self.demo_slideshow_id = demo_slideshow_id
        # Why the last try to send it failed; it is tried once more.
        self.error = error
        # Opens the dialog to change the title and caption (R32).
        self.edit = edit


def _pulling_back(
    call: Callable[[str, int], Awaitable[Any]], item_id: int, done: str, reload
) -> Callable[[], Awaitable[None]]:
    async def pull_back() -> None:
        try:
            await call(token(), item_id)
        except api.ApiError as problem:
            ui.notify(problem.message, type="negative")
            return
        ui.notify(done)
        await reload()

    return pull_back


def _editing(
    call: Callable[[str, int, str, str], Awaitable[Any]],
    item_id: int,
    title: str,
    caption: str,
    max_title: int,
    reload,
) -> Callable[[], Awaitable[None]]:
    """The Edit button's action: a dialog with the title and caption; Save
    keeps the Posting time (R32)."""

    async def open_editor() -> None:
        with ui.dialog() as dialog, ui.card().classes("w-full max-w-2xl"):
            ui.label("Change the post").classes("text-h6")
            ui.label(
                "Its Posting time and photo stay. To choose another photo, pull "
                "it back to Review."
            ).classes("text-caption")
            new_title = (
                ui.input(f"Title (at most {max_title} characters)", value=title)
                .props(f"counter maxlength={max_title}")
                .classes("w-full")
                .mark("edit-title")
            )
            new_caption = (
                ui.textarea("Caption", value=caption)
                .props("autogrow counter")
                .classes("w-full")
                .mark("edit-caption")
            )
            error = ErrorMessage()

            async def save() -> None:
                try:
                    await call(
                        token(), item_id, new_title.value or "", new_caption.value or ""
                    )
                except api.ApiError as problem:
                    error.show(problem.message)
                    return
                dialog.close()
                ui.notify("The post was changed; its Posting time stays.")
                await reload()

            with ui.row().classes("w-full justify-end"):
                ui.button("Cancel", on_click=dialog.close).props("flat color=dark")
                ui.button("Save", on_click=save).mark("save-edit")
        dialog.on("hide", dialog.delete)
        dialog.open()

    return open_editor


def _entries(found: dict[str, Any], slideshows: dict[str, Any], reload) -> list[Entry]:
    on_instagram = {post["id"] for post in found["scheduled"]}
    entries = [
        Entry(
            "instagram",
            post["scheduled_for"],
            post["chosen"],
            post["title"] or "",
            post["project"]["title"],
            "Scheduled",
            f"scheduled-{post['id']}",
            _pulling_back(
                api.pull_back_suggestion,
                post["id"],
                "The post was pulled back to Review.",
                reload,
            ),
            "pull-back",
            demo_id=post["id"],
            caption=post["caption"] or "",
            error=post["publish_error"],
            edit=_editing(
                api.edit_scheduled_post,
                post["id"],
                post["title"] or "",
                post["caption"] or "",
                MAX_TITLE,
                reload,
            ),
        )
        for post in found["scheduled"]
    ]
    entries += [
        Entry(
            "tiktok",
            post["tiktok"]["scheduled_for"],
            {"id": post["tiktok"]["medium_id"], "kind": "video"},
            post["title"] or "",
            post["project"]["title"],
            "Scheduled · "
            + (
                "to the inbox"
                if post["tiktok"]["to_inbox"]
                else PRIVACY.get(
                    post["tiktok"]["privacy_level"], post["tiktok"]["privacy_level"]
                )
            ),
            f"tiktok-scheduled-{post['id']}",
            _pulling_back(
                api.pull_back_tiktok,
                post["id"],
                "The video was taken off TikTok's line.",
                reload,
            ),
            f"tiktok-row-pull-back-{post['id']}",
            # Publish now does Instagram and TikTok together: once is enough.
            demo_id=None if post["id"] in on_instagram else post["id"],
            caption=post["caption"] or "",
            error=post["tiktok"]["error"],
            edit=_editing(
                api.edit_scheduled_post,
                post["id"],
                post["title"] or "",
                post["caption"] or "",
                MAX_TITLE,
                reload,
            ),
        )
        for post in found["tiktok_scheduled"]
    ]
    entries += [
        Entry(
            "slideshow",
            slideshow["scheduled_for"],
            slideshow["photos"][0]["medium"] if slideshow["photos"] else None,
            slideshow["title"] or "",
            f"{len(slideshow['projects'])} Projects",
            "Scheduled",
            f"slideshow-scheduled-{slideshow['id']}",
            _pulling_back(
                api.pull_back_slideshow,
                slideshow["id"],
                "The slideshow was pulled back to Review.",
                reload,
            ),
            "pull-back-slideshow",
            caption=slideshow["caption"] or "",
            demo_slideshow_id=slideshow["id"],
            error=slideshow["publish_error"],
            edit=_editing(
                api.edit_scheduled_slideshow,
                slideshow["id"],
                slideshow["title"] or "",
                slideshow["caption"] or "",
                MAX_SLIDESHOW_TITLE,
                reload,
            ),
        )
        for slideshow in slideshows["scheduled"]
    ]
    return sorted(entries, key=lambda entry: entry.moment)


def _entry_row(entry: Entry, *, first: bool, demo: bool, watch) -> None:
    with (
        ui.row()
        .classes(
            "w-full no-wrap items-center gap-4 px-4 py-3"
            + ("" if first else " border-t border-[#f0efe9]")
        )
        .mark(entry.marker)
    ):
        ui.label(entry.moment.strftime("%H:%M")).classes("font-semibold w-14 shrink-0")
        _thumbnail(entry.medium)
        with ui.column().classes("gap-1 grow min-w-0"):
            with ui.row().classes("items-center gap-2 no-wrap"):
                _tag(entry.channel)
                title = ui.label(entry.title).classes("font-medium")
                if entry.caption:
                    title.tooltip(entry.caption)
            with ui.row().classes("items-center gap-2"):
                _chip(entry.project)
                ui.label(entry.state).classes(
                    "text-xs px-2 py-[1px] rounded-full bg-[#f4f3ef]"
                )
            if entry.error:
                with (
                    ui.row()
                    .classes("items-start gap-1 no-wrap")
                    .mark(f"{entry.marker}-error")
                ):
                    ui.icon("error", color="primary").classes("mt-[2px]")
                    ui.label(
                        f"The last try failed: {entry.error} It is tried once "
                        "more 10 minutes later, then it comes to To post today."
                    ).classes("text-xs text-[#e00020]")
        if entry.edit is not None:
            ui.button("Edit", icon="edit", on_click=entry.edit).props(
                "outline no-caps color=dark"
            ).classes("shrink-0").mark(f"{entry.marker}-edit")
        ui.button("Pull back", icon="undo", on_click=entry.pull_back).props(
            "outline no-caps color=dark"
        ).classes("shrink-0").mark(entry.pull_back_marker)
        # Its time has come and no failed try waits: the publishing job takes
        # it within a minute, so Publish now can't be pressed (again).
        on_its_way = entry.moment <= datetime.now(entry.moment.tzinfo) and not (
            entry.error
        )
        if demo and entry.demo_id is not None:
            demo_tools.publish_now_button(entry.demo_id, watch, on_its_way=on_its_way)
        if demo and entry.demo_slideshow_id is not None:
            demo_tools.publish_slideshow_now_button(
                entry.demo_slideshow_id, watch, on_its_way=on_its_way
            )


def _day_cards(entries: list[Entry], *, demo: bool, watch) -> None:
    today = datetime.now(BRUSSELS).date()
    days: dict[Any, list[Entry]] = {}
    for entry in entries:
        days.setdefault(entry.moment.date(), []).append(entry)
    for day, on_day in days.items():
        card = ui.card().tight().classes("w-full overflow-hidden")
        if day == today:
            card.mark("today-card")
        with card, ui.row().classes("w-full no-wrap gap-0 items-stretch"):
            date_block(on_day[0].moment.isoformat(), today=day == today)
            with ui.column().classes("grow gap-0 min-w-0"):
                for index, entry in enumerate(on_day):
                    _entry_row(entry, first=index == 0, demo=demo, watch=watch)


# Counts and the published grid


def _count(number: int, label: str, marker: str, *, red: bool = False) -> None:
    with (
        ui.card()
        .classes(
            "grow basis-0 min-w-[150px] gap-0 px-4 py-3"
            + (" border-t-4 border-[#e00020]" if red and number else "")
        )
        .mark(marker)
    ):
        ui.label(str(number)).classes("text-3xl font-semibold")
        ui.label(label).classes("text-caption text-grey-8")


def _published_tile(
    channel: str,
    medium: dict[str, Any] | None,
    title: str,
    when: str | None,
    url: str | None,
    marker: str,
) -> None:
    with ui.column().classes("gap-1 w-40").mark(marker):
        with ui.element("div").classes("relative"):
            _thumbnail(medium, "w-40 h-40")
            with ui.row().classes("absolute left-1 bottom-1"):
                _tag(channel)
        # Long words (a URL, "projectmanagementplatform") break inside the
        # tile; at most two lines, the whole title on hover.
        ui.label(title).classes(
            "w-full text-sm font-medium leading-tight [overflow-wrap:anywhere]"
        ).style(
            "display:-webkit-box;-webkit-line-clamp:2;"
            "-webkit-box-orient:vertical;overflow:hidden"
        ).tooltip(title)
        with ui.row().classes("items-center gap-2"):
            if when:
                ui.label(local(when).strftime("%d/%m %H:%M")).classes("text-caption")
            if url:
                link = ui.link("View", url, new_tab=True).classes("text-caption")
                if channel == "instagram":
                    link.mark("instagram-link")


def _published_grid(found: dict[str, Any], slideshows: dict[str, Any]) -> int:
    """The posts published lately on every channel, newest first."""
    tiles = [
        (
            post["posted_at"] or "",
            "instagram",
            post["chosen"],
            post["title"] or "",
            post["published_url"],
            f"published-{post['id']}",
        )
        for post in found["published"]
    ]
    tiles += [
        (
            post["tiktok"]["posted_at"] or "",
            "tiktok",
            {"id": post["tiktok"]["medium_id"], "kind": "video"},
            post["title"] or "",
            post["tiktok"]["published_url"],
            f"tiktok-published-{post['id']}",
        )
        for post in found["tiktok_published"]
    ]
    tiles += [
        (
            slideshow["posted_at"] or "",
            "slideshow",
            slideshow["photos"][0]["medium"] if slideshow["photos"] else None,
            slideshow["title"] or "",
            None,
            f"slideshow-posted-{slideshow['id']}",
        )
        for slideshow in slideshows["posted"]
    ]
    if tiles:
        _heading("Published lately")
        with ui.row().classes("w-full gap-3"):
            for when, channel, medium, title, url, marker in sorted(
                tiles, key=lambda tile: tile[0], reverse=True
            ):
                _published_tile(channel, medium, title, when or None, url, marker)
    return len(tiles)


def _heading(text: str) -> None:
    ui.label(text).classes(
        "text-sm font-semibold uppercase tracking-wider text-grey-7 mt-4"
    )


def _notice(text: str, marker: str) -> None:
    with ui.row().classes("items-center gap-2 no-wrap").mark(marker):
        ui.icon("info", color="dark")
        ui.label(text).classes("text-caption")


def register() -> None:
    @role_page("/scheduled-posts", "Scheduled posts", {"superuser", "teacher"})
    async def scheduled_page(user: api.CurrentUser) -> None:
        @ui.refreshable
        async def lists() -> None:
            found = await api.scheduled_posts(token())
            slideshows = await api.slideshow_lists(token())
            demo = await demo_tools.is_on()
            entries = _entries(found, slideshows, lists.refresh)
            today = datetime.now(BRUSSELS).date()
            by_hand = (
                len(found["to_post"])
                + len(found["tiktok_to_post"])
                + len(slideshows["to_finish"])
            )
            published = (
                len(found["published"])
                + len(found["tiktok_published"])
                + len(slideshows["posted"])
            )
            with ui.row().classes("w-full gap-3"):
                _count(by_hand, "To post by hand", "count-by-hand", red=True)
                _count(
                    sum(entry.moment.date() == today for entry in entries),
                    "Going out today",
                    "count-today",
                )
                _count(len(entries), "Scheduled", "count-scheduled")
                _count(published, "Published lately", "count-published")

            notice = channel_notice(found["channel"])
            if notice:
                _notice(notice, "channel-notice")
            if not found["tiktok_automatic"]:
                _notice(
                    found["tiktok_error"]
                    or "TikTok isn't connected (Social media screen): publish the "
                    "videos yourself, then press Posted.",
                    "tiktok-notice",
                )

            _heading("To post today")
            if not by_hand:
                ui.label("Nothing to post right now.").classes("text-caption").mark(
                    "nothing-to-post"
                )
            else:
                ui.label(
                    "Their Posting time has come but they weren't published "
                    "automatically: download the photo or video, copy the caption, "
                    "post it yourself, then press Posted."
                ).classes("text-caption")
            for post in found["to_post"]:
                _to_post_card(post, lists.refresh)
            for post in found["tiktok_to_post"]:
                _tiktok_to_post_card(post, lists.refresh)
            for slideshow in slideshows["to_finish"]:
                SlideshowCard(slideshow, lists.refresh)

            _heading("Scheduled")
            if not entries:
                ui.label("No Scheduled posts.").classes("text-caption").mark(
                    "nothing-scheduled"
                )
            _day_cards(entries, demo=demo, watch=watch)

            _published_grid(found, slideshows)

        watch = demo_tools.watcher(lists.refresh)
        with ui.column().classes("w-full max-w-5xl gap-3"):
            await lists()
