"""Social media (spec #110): the Superuser's settings, the Members' Weekly
update and the Weekly updates on a Project's page."""

import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from nicegui import app, events, ui
from starlette.responses import Response

from pmp_frontend import api
from pmp_frontend.shell import ErrorMessage, SaveButton, confirm, role_page, token
from pmp_frontend.times import shown

WEEKDAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]
MAX_UPDATE_LENGTH = 4000
MAX_PHOTOS = 5
MAX_PHOTO_BYTES = 15 * 1024 * 1024
PHOTO_TYPES = ".jpg,.jpeg,.png,.heic,.heif"
MAX_VIDEO_BYTES = 200 * 1024 * 1024
VIDEO_TYPES = ".mp4,.mov"
CONSENT = (
    "Everyone recognisable in these photos and videos agrees to them being shown "
    "to the Project's Clients and posted on VIVES social media."
)
# How often the page looks again while a video is being processed.
PROCESSING_SECONDS = 5.0
DISK_WARNING = (
    "The server's disk is more than 80% full. Ask the Superuser to make room "
    "before uploads fail."
)


def medium_url(medium: dict[str, Any]) -> str:
    return f"/weekly-media/{medium['id']}"


def media_grid(
    media: list[dict[str, Any]], on_remove: Callable[[dict], Any] | None = None
) -> None:
    """Thumbnails and the video with who uploaded them; with Remove while the
    week is open."""
    with ui.row().classes("w-full gap-3"):
        for medium in media:
            with ui.column().classes("gap-1").mark(f"medium-{medium['id']}"):
                if medium["kind"] == "photo":
                    ui.image(medium_url(medium)).props("fit=cover").classes(
                        "w-40 h-28 rounded-borders"
                    )
                elif medium["state"] == "ready":
                    ui.video(medium_url(medium), autoplay=False).classes("w-64")
                elif medium["state"] == "processing":
                    with ui.row().classes("w-64 h-28 items-center gap-2"):
                        ui.spinner(color="dark")
                        ui.label("Preparing the video…").mark("video-processing")
                else:
                    ui.label(
                        "This video couldn't be prepared. Remove it and upload "
                        "another one."
                    ).classes("w-64").mark("video-failed")
                ui.label(medium["uploaded_by"]).classes("text-caption")
                if on_remove is not None:
                    ui.button("Remove", on_click=lambda m=medium: on_remove(m)).props(
                        "flat dense color=dark"
                    ).mark(f"remove-medium-{medium['id']}")


def _week_text(week: dict[str, Any]) -> str:
    return week["text"] or "Nothing was written."


def _edited(week: dict[str, Any]) -> str:
    if week["edited_at"] is None:
        return "Nobody has written anything yet."
    return f"Last edited by {week['edited_by']} on {shown(week['edited_at'])}."


def _earlier_weeks(weeks: list[dict[str, Any]]) -> None:
    for week in weeks:
        with ui.card().classes("w-full max-w-2xl").mark("earlier-week"):
            ui.label(f"Upload week until {shown(week['closes_at'])}").classes(
                "font-medium"
            )
            ui.label(_week_text(week)).classes("whitespace-pre-wrap")
            media_grid(week["media"])
            if week["media_removed_at"]:
                ui.label(MEDIA_REMOVED).classes("text-caption").mark("media-removed")
            ui.label(_edited(week)).classes("text-caption")
            _outcome(week)


MEDIA_REMOVED = (
    "The photos and video that weren't posted were removed 4 months after this week."
)


def outcome_text(week: dict[str, Any]) -> str:
    """What happened to the week's Post suggestion, as far as the team sees it."""
    state = week["suggestion_state"]
    if state == "refused":
        reason = week["refusal_reason"]
        return "Not posted on social media this week" + (
            f": {reason}" if reason else "."
        )
    if state in ("generating", "waiting"):
        return "Post suggestion waiting for Review."
    if state in ("scheduled", "to_post_by_hand"):
        return f"Scheduled to be posted on {shown(week['scheduled_for'])}."
    if state == "published":
        return "Published on Instagram."
    if state == "posted_by_hand":
        return f"Posted on social media on {shown(week['posted_at'])}."
    return "No Post suggestion this week."


def _outcome(week: dict[str, Any]) -> None:
    marker = "refused-outcome" if week["suggestion_state"] == "refused" else "outcome"
    with ui.row().classes("items-center gap-2").mark(marker):
        ui.icon("campaign", color="dark")
        ui.label(outcome_text(week))
        if week.get("published_url"):
            ui.link("View on Instagram", week["published_url"], new_tab=True).mark(
                "instagram-link"
            )
    if week.get("slideshow_at"):
        with ui.row().classes("items-center gap-2").mark("slideshow-outcome"):
            ui.icon("collections", color="dark")
            ui.label(f"In the Weekly slideshow of {shown(week['slideshow_at'])}.")
    if week.get("tiktok_state"):
        with ui.row().classes("items-center gap-2").mark("tiktok-outcome"):
            ui.icon("music_note", color="dark")
            ui.label(tiktok_outcome(week))


def tiktok_outcome(week: dict[str, Any]) -> str:
    """Where the week's video stands on TikTok (#147)."""
    state = week["tiktok_state"]
    if state in ("scheduled", "to_post_by_hand", "in_inbox"):
        return f"Also on TikTok: scheduled for {shown(week['tiktok_scheduled_for'])}."
    if state == "published":
        return "Also on TikTok: published."
    return f"Also on TikTok: posted on {shown(week['tiktok_posted_at'])}."


def disk_warning(storage: dict[str, Any]) -> None:
    """A warning for staff when the media disk is more than 80% full."""
    if storage["warning"]:
        with ui.row().classes("items-center gap-2").mark("disk-warning"):
            ui.icon("warning", color="primary")
            ui.label(DISK_WARNING)


async def weekly_updates_card(project_id: int) -> None:
    """A Project's Weekly updates for Teachers and the Superuser, newest first."""
    weeks = await api.project_weekly_updates(token(), project_id)
    storage = await api.social_storage(token())
    with ui.card().classes("w-full max-w-lg").mark("weekly-updates-card"):
        ui.label("Weekly updates").classes("text-h6")
        disk_warning(storage)
        if not weeks:
            ui.label("No Weekly updates yet.")
            return
        for week in weeks:
            state = "open" if week["is_open"] else "closed"
            with ui.expansion(
                f"Until {shown(week['closes_at'])} ({state})", value=week is weeks[0]
            ).classes("w-full"):
                ui.label(_week_text(week)).classes("whitespace-pre-wrap")
                media_grid(week["media"])
                ui.label(_edited(week)).classes("text-caption")


def _settings_form(settings: dict[str, Any]) -> None:
    async def save() -> None:
        body = {
            "upload_weekday": weekday.value,
            "upload_time": deadline_time.value or None,
            "instagram_weekdays": sorted(posting_days.value or []),
            "instagram_times": [t for t in (first.value, second.value) if t],
            "fixed_hashtags": hashtags.value or "",
            "tiktok_weekdays": sorted(tiktok_days.value or []),
            "tiktok_times": [t for t in (tiktok_first.value, tiktok_second.value) if t],
            "slideshow_weekday": slideshow_day.value,
            "slideshow_time": slideshow_time.value or None,
            "slideshow_cutoff_weekday": cutoff_day.value,
            "slideshow_cutoff_time": cutoff_time.value or None,
        }
        try:
            await api.set_social_settings(token(), body)
        except api.ApiError as problem:
            error.show(problem.message)
            return
        error.hide()
        save_button.saved()
        ui.notify("The social media settings were saved.")

    days = dict(enumerate(WEEKDAYS))
    with ui.card().classes("w-full max-w-lg"):
        ui.label("Upload deadline").classes("text-h6")
        ui.label(
            "Every Project's Weekly update closes at this moment (Belgian time). "
            "A changed deadline closes the open Upload week at the next matching "
            "moment."
        ).classes("text-caption")
        weekday = ui.select(days, value=settings["upload_weekday"], label="Weekday")
        weekday.classes("w-full").mark("upload-weekday")
        deadline_time = ui.input("Time (HH:MM)", value=settings["upload_time"] or "")
        deadline_time.mark("upload-time")
    with ui.card().classes("w-full max-w-lg"):
        ui.label("Instagram Posting times").classes("text-h6")
        posting_days = (
            ui.select(
                days,
                value=settings["instagram_weekdays"],
                label="Weekdays",
                multiple=True,
            )
            .classes("w-full")
            .mark("instagram-weekdays")
        )
        times = settings["instagram_times"] + ["", ""]
        with ui.row():
            first = ui.input("Time 1 (HH:MM)", value=times[0]).mark("instagram-time-1")
            second = ui.input("Time 2 (HH:MM)", value=times[1]).mark("instagram-time-2")
    with ui.card().classes("w-full max-w-lg"):
        ui.label("Fixed hashtags").classes("text-h6")
        ui.label("Every caption carries these.").classes("text-caption")
        hashtags = ui.input("Hashtags", value=settings["fixed_hashtags"])
        hashtags.classes("w-full").mark("fixed-hashtags")
    with ui.card().classes("w-full max-w-lg"):
        ui.label("TikTok Posting times").classes("text-h6")
        ui.label("Videos ticked Also on TikTok go out at these times.").classes(
            "text-caption"
        )
        tiktok_days = (
            ui.select(
                days, value=settings["tiktok_weekdays"], label="Weekdays", multiple=True
            )
            .classes("w-full")
            .mark("tiktok-weekdays")
        )
        tiktok_clock = settings["tiktok_times"] + ["", ""]
        with ui.row():
            tiktok_first = ui.input("Time 1 (HH:MM)", value=tiktok_clock[0])
            tiktok_first.mark("tiktok-time-1")
            tiktok_second = ui.input("Time 2 (HH:MM)", value=tiktok_clock[1])
            tiktok_second.mark("tiktok-time-2")
    with ui.card().classes("w-full max-w-lg"):
        ui.label("Weekly slideshow").classes("text-h6")
        ui.label(
            "The slideshow is put together at the cut-off from the Projects "
            "Posted that week, and goes to TikTok at its Posting time."
        ).classes("text-caption")
        with ui.row():
            cutoff_day = ui.select(
                days, value=settings["slideshow_cutoff_weekday"], label="Cut-off day"
            ).mark("slideshow-cutoff-weekday")
            cutoff_time = ui.input(
                "Cut-off time (HH:MM)", value=settings["slideshow_cutoff_time"]
            ).mark("slideshow-cutoff-time")
        with ui.row():
            slideshow_day = ui.select(
                days, value=settings["slideshow_weekday"], label="Posting day"
            ).mark("slideshow-weekday")
            slideshow_time = ui.input(
                "Posting time (HH:MM)", value=settings["slideshow_time"]
            ).mark("slideshow-time")
    error = ErrorMessage()
    save_button = SaveButton(
        [
            weekday,
            deadline_time,
            posting_days,
            first,
            second,
            hashtags,
            tiktok_days,
            tiktok_first,
            tiktok_second,
            cutoff_day,
            cutoff_time,
            slideshow_day,
            slideshow_time,
        ],
        save,
    )
    save_button.button.mark("save-social-settings")


TIKTOK_STEPS = [
    "Click Connect TikTok and log in with the VIVES TikTok account.",
    "TikTok then opens this project's GitHub page: copy the whole address "
    "from the address bar.",
    "Paste it below and click Connect, within a few minutes.",
]


def _tiktok_card(status: dict[str, Any]) -> None:
    """Connect the TikTok account (#146): TikTok's login, then paste the
    address it redirects to."""

    @ui.refreshable
    def card(status: dict[str, Any]) -> None:
        with ui.card().classes("w-full max-w-lg").mark("tiktok-card"):
            ui.label("TikTok").classes("text-h6")
            if not status["configured"]:
                ui.label(
                    "TikTok isn't set up on the server yet (TIKTOK_CLIENT_KEY and "
                    "TIKTOK_CLIENT_SECRET), so TikTok posts go to To post today."
                ).mark("tiktok-not-configured")
                return
            if status["connected"]:
                ui.label(
                    f"Connected as {status['account_name']} since "
                    f"{shown(status['connected_at'])}."
                ).mark("tiktok-connected")
            else:
                ui.label("Not connected: TikTok posts go to To post today.").mark(
                    "tiktok-not-connected"
                )
            if status["error"]:
                with ui.row().classes("items-center gap-2").mark("tiktok-error"):
                    ui.icon("warning", color="primary")
                    ui.label(status["error"])
            with ui.column().classes("gap-1"):
                for number, step in enumerate(TIKTOK_STEPS, start=1):
                    ui.label(f"{number}. {step}").classes("text-caption")
            label = "Connect again" if status["account_name"] else "Connect TikTok"
            ui.button(
                label,
                icon="open_in_new",
                on_click=lambda: ui.navigate.to(status["connect_url"], new_tab=True),
            ).props("color=dark").mark("connect-tiktok")
            pasted = ui.input("The address TikTok opened").classes("w-full")
            pasted.mark("tiktok-pasted")
            error = ErrorMessage()

            async def send() -> None:
                if not (pasted.value or "").strip():
                    error.show("Paste the address TikTok sent you to.")
                    return
                try:
                    new = await api.connect_tiktok(token(), pasted.value)
                except api.ApiError as problem:
                    error.show(problem.message)
                    return
                ui.notify("TikTok is connected.")
                card.refresh(new)

            ui.button("Connect", on_click=send).props("color=dark").mark(
                "send-tiktok-code"
            )

    card(status)


def _media_card(media: list[dict[str, Any]]) -> None:
    """Upload, see and remove the team's photos and video of the open Upload
    week."""

    @ui.refreshable
    def photos(media: list[dict[str, Any]]) -> None:
        count = sum(1 for medium in media if medium["kind"] == "photo")
        videos = sum(1 for medium in media if medium["kind"] == "video")
        ui.label(f"{count} of {MAX_PHOTOS} photos, {videos} of 1 video").mark(
            "photo-count"
        )
        media_grid(media, on_remove=remove)
        # Look again until the video is ready.
        checker.active = any(medium["state"] == "processing" for medium in media)

    def show(mine: dict[str, Any]) -> None:
        photos.refresh(mine["current"]["media"])

    async def check_processing() -> None:
        try:
            mine = await api.my_weekly_update(token())
        except api.ApiError:
            return
        if mine and mine["current"]:
            show(mine)

    async def upload_video(event: events.UploadEventArguments) -> None:
        file = event.file
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "video"
            await file.save(path)
            try:
                mine = await api.upload_weekly_video(
                    token(),
                    path,
                    file.name,
                    file.content_type,
                    consent=bool(consent.value),
                )
            except api.ApiError as problem:
                error.show(f"{file.name}: {problem.message}")
                return
        error.hide()
        show(mine)

    async def upload(event: events.UploadEventArguments) -> None:
        file = event.file
        try:
            mine = await api.upload_weekly_photo(
                token(),
                file.name,
                await file.read(),
                file.content_type,
                consent=bool(consent.value),
            )
        except api.ApiError as problem:
            error.show(f"{file.name}: {problem.message}")
            return
        error.hide()
        show(mine)

    async def remove(medium: dict[str, Any]) -> None:
        if not await confirm(f"Remove this {medium['kind']}?", "Remove"):
            return
        try:
            show(await api.remove_weekly_medium(token(), medium["id"]))
        except api.ApiError as problem:
            error.show(problem.message)

    checker = ui.timer(PROCESSING_SECONDS, check_processing, active=False)
    with ui.column().classes("w-full gap-2").mark("photos"):
        ui.label("Photos and video").classes("text-h6")
        ui.label(
            f"Up to {MAX_PHOTOS} photos: JPG, PNG or HEIC, at most 15 MB, the short "
            "side at least 1080 pixels. Blurry, dark or overexposed photos are "
            "refused straight away. One video: MP4 or MOV, at most 200 MB and 90 "
            "seconds."
        ).classes("text-caption")
        consent = ui.checkbox(CONSENT).mark("consent")
        ui.upload(
            label="Upload photos",
            multiple=True,
            auto_upload=True,
            max_file_size=MAX_PHOTO_BYTES,
            on_upload=upload,
            on_rejected=lambda: error.show(
                "Only JPG, PNG and HEIC photos up to 15 MB are accepted."
            ),
        ).props(f'accept="{PHOTO_TYPES}" flat bordered').classes(
            "w-full"
        ).bind_enabled_from(consent, "value").mark("photo-upload")
        ui.upload(
            label="Upload a video",
            auto_upload=True,
            max_file_size=MAX_VIDEO_BYTES,
            on_upload=upload_video,
            on_rejected=lambda: error.show(
                "Only MP4 and MOV videos up to 200 MB are accepted."
            ),
        ).props(f'accept="{VIDEO_TYPES}" flat bordered').classes(
            "w-full"
        ).bind_enabled_from(consent, "value").mark("video-upload")
        error = ErrorMessage()
        photos(media)


def _weekly_update_page(mine: dict[str, Any]) -> None:
    current = mine["current"]

    async def save() -> None:
        try:
            await api.save_weekly_update(token(), editor.value or "")
        except api.ApiError as problem:
            error.show(problem.message)
            return
        ui.notify("The Weekly update was saved.")
        ui.navigate.to("/weekly-update")

    ui.label(mine["project"]["title"]).classes("text-h6")
    with ui.card().classes("w-full max-w-2xl").mark("current-week"):
        if current is None:
            ui.label("The Upload deadline hasn't been set yet. Check back later.")
        else:
            ui.label(
                f"This Upload week closes on {shown(current['closes_at'])} "
                "(Belgian time). Until then, every Member can edit it."
            )
            editor = (
                ui.textarea(
                    "What did your team do this week?",
                    value=current["text"],
                    validation={
                        "Too long": lambda value: len(value or "") <= MAX_UPDATE_LENGTH
                    },
                )
                .props(f"counter maxlength={MAX_UPDATE_LENGTH} autogrow")
                .classes("w-full")
                .mark("weekly-update-text")
            )
            ui.label(_edited(current)).classes("text-caption")
            error = ErrorMessage()
            SaveButton([editor], save).button.mark("save-weekly-update")
        if current is not None:
            _media_card(current["media"])
    if mine["earlier"]:
        ui.label("Earlier weeks").classes("text-h6")
        _earlier_weeks(mine["earlier"])


def register() -> None:
    @app.get("/weekly-media/{medium_id}")
    async def weekly_medium(medium_id: int) -> Response:
        """A Weekly update's photo or video, fetched with the User's token."""
        if not token():
            return Response(status_code=401)
        try:
            found = await api.weekly_medium(token(), medium_id)
        except api.ApiError as error:
            return Response(status_code=error.status_code)
        # Never kept by the browser: who may see it can change (removed from a
        # Project), and every view must go through the backend's check (R34).
        return Response(
            found.content,
            media_type=found.headers["content-type"],
            headers={"Cache-Control": "no-store"},
        )

    @role_page("/social-media", "Social media", {"superuser"})
    async def settings_page(user: api.CurrentUser) -> None:
        _settings_form(await api.social_settings(token()))
        status = await api.social_status(token())
        with ui.card().classes("w-full max-w-lg").mark("ai-card"):
            ui.label("AI").classes("text-h6")
            if status["ai_configured"]:
                ui.label("The school's AI is set up: Post suggestions are made.")
            else:
                ui.label(
                    "The AI isn't set up yet (LLM_API_KEY on the server), so no "
                    "Post suggestions are made."
                )
        _tiktok_card(await api.tiktok_status(token()))
        storage = await api.social_storage(token())
        with ui.card().classes("w-full max-w-lg").mark("storage-card"):
            ui.label("Storage").classes("text-h6")
            ui.label(f"The server's disk is {storage['used_share']:.0%} full.")
            disk_warning(storage)

    @role_page("/weekly-update", "Weekly update", {"student"})
    async def weekly_update_page(user: api.CurrentUser) -> None:
        mine = await api.my_weekly_update(token())
        if mine is None:
            ui.label("You're not in a Project yet.")
            return
        _weekly_update_page(mine)
