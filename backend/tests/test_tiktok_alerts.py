"""TikTok alerts for staff (spec #145, #151): from the Weekly slideshow's state,
until someone has done the step."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from pmp_backend.models import WeeklySlideshow
from tests.conftest import ready_to_work

BRUSSELS = ZoneInfo("Europe/Brussels")


def slideshow(client: TestClient, state: str) -> int:
    with client.app.state.sessionmaker() as session:
        found = WeeklySlideshow(
            closes_at=datetime(2026, 12, 3, 10, tzinfo=BRUSSELS), state=state
        )
        session.add(found)
        session.commit()
        return found.id


def alerts(client: TestClient, headers) -> list[dict]:
    response = client.get("/api/notifications", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["tiktok"]


@pytest.mark.parametrize(
    ("state", "text", "url"),
    [
        ("waiting", "The Weekly slideshow is ready for Review.", "/post-suggestions"),
        ("failed", "The Weekly slideshow is ready for Review.", "/post-suggestions"),
        (
            "in_inbox",
            "The Weekly slideshow is waiting for its song in the TikTok app.",
            "/scheduled-posts",
        ),
        (
            "to_post_by_hand",
            "The Weekly slideshow is waiting on To post today.",
            "/scheduled-posts",
        ),
    ],
)
def test_staff_get_an_alert_while_the_slideshow_needs_them(
    client: TestClient, state: str, text: str, url: str
):
    teacher = ready_to_work(client, "teacher")
    superuser = ready_to_work(client, "superuser")
    found = slideshow(client, state)

    for headers in (teacher, superuser):
        assert alerts(client, headers) == [
            {"key": f"{found}:{state}", "text": text, "url": url}
        ]


@pytest.mark.parametrize(
    "state", ["generating", "refused", "none", "scheduled", "posted", "dropped"]
)
def test_no_alert_once_the_step_is_done(client: TestClient, state: str):
    teacher = ready_to_work(client, "teacher")
    slideshow(client, state)

    assert alerts(client, teacher) == []


def test_students_never_get_them(client: TestClient):
    student = ready_to_work(client, "student")
    slideshow(client, "waiting")

    assert alerts(client, student) == []


def test_the_switch_turns_them_off(client: TestClient):
    teacher = ready_to_work(client, "teacher")
    slideshow(client, "waiting")

    switched = client.put(
        "/api/me/notifications", json={"tiktok_alerts": False}, headers=teacher
    )

    assert switched.status_code == 200, switched.text
    assert switched.json()["tiktok_alerts"] is False
    assert alerts(client, teacher) == []
