"""TikTok alerts for staff (spec #145, #151): a red count on the menu item, a
banner on Planning, a browser notification, and the switch on My account."""

from datetime import datetime
from zoneinfo import ZoneInfo

from nicegui import ui
from nicegui.testing import User

from pmp_backend.models import WeeklySlideshow
from pmp_frontend import api
from pmp_frontend.shell import alert_items
from tests.conftest import STARTING_ACCOUNTS, eventually, ready_to_work

REVIEW = "The Weekly slideshow is ready for Review."


def slideshow(backend, state: str) -> int:
    with backend.state.sessionmaker() as session:
        found = WeeklySlideshow(
            closes_at=datetime(2026, 12, 3, 10, tzinfo=ZoneInfo("Europe/Brussels")),
            state=state,
        )
        session.add(found)
        session.commit()
        return found.id


async def test_staff_see_a_count_on_review_and_a_banner_on_planning(
    user: User, backend_in_process
):
    slideshow(backend_in_process, "waiting")
    await ready_to_work(user, "teacher")

    await user.open("/planning")

    await user.should_see(marker="tiktok-banner", retries=30)
    await user.should_see(REVIEW)
    badge = user.find(marker="alert-badge-/post-suggestions").elements.pop()
    await eventually(lambda: badge.visible)
    assert badge.text == "1"
    await user.should_not_see(marker="alert-badge-/scheduled-posts")


async def test_no_banner_while_nothing_is_waiting(user: User, backend_in_process):
    slideshow(backend_in_process, "posted")
    await ready_to_work(user, "teacher")

    await user.open("/planning")

    await user.should_see("Planning", retries=30)
    await user.should_not_see(marker="tiktok-banner")


async def test_switching_tiktok_alerts_off(user: User, backend_in_process):
    slideshow(backend_in_process, "waiting")
    await ready_to_work(user, "teacher")
    await user.open("/account")
    await user.should_see(marker="tiktok-alerts", retries=30)
    switch = user.find(marker="tiktok-alerts").elements.pop()
    assert isinstance(switch, ui.switch)
    assert switch.value is True

    switch.set_value(False)

    await user.should_see("No more TikTok alerts.", retries=30)
    email, _ = STARTING_ACCOUNTS["teacher"]
    token, me = await api.login(email, "teacher-own-password")
    assert me.tiktok_alerts is False
    assert (await api.notifications(token, None))["tiktok"] == []


async def test_students_have_no_tiktok_alerts_switch(user: User):
    await ready_to_work(user, "student")
    await user.open("/account")

    await user.should_see(marker="chat-notifications", retries=30)
    await user.should_not_see(marker="tiktok-alerts")


def test_an_alert_becomes_a_notification_that_opens_its_screen():
    [item] = alert_items(
        [{"key": "7:waiting", "text": REVIEW, "url": "/post-suggestions"}]
    )

    assert item == {
        "key": "7:waiting",
        "title": "TikTok",
        "body": REVIEW,
        "url": "/post-suggestions",
    }
