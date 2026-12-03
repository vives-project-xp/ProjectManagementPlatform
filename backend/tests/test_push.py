"""Web Push (#171): Chat messages and TikTok alerts reach browsers that have
a push subscription, also without an open tab."""

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from pmp_backend.models import PushSubscription, User, WeeklySlideshow
from pmp_backend.services import push
from pmp_backend.testing import FakePusher
from tests.conftest import ready_to_work
from tests.test_chat import send
from tests.test_notifications import drone


def subscribe(client: TestClient, headers, endpoint: str) -> None:
    response = client.post(
        "/api/push/subscriptions",
        json={"endpoint": endpoint, "p256dh": "p256dh-key-value", "auth": "auth-key"},
        headers=headers,
    )
    assert response.status_code == 204, response.text


def test_the_public_key_is_given_to_logged_in_users(client: TestClient):
    teacher = ready_to_work(client, "teacher")

    response = client.get("/api/push/key", headers=teacher)

    assert response.json() == {"public_key": "test-vapid-public-key"}
    assert client.get("/api/push/key").status_code == 401


def test_a_chat_message_is_pushed_to_the_others_not_the_author(
    client: TestClient, pusher: FakePusher
):
    teacher, student, project = drone(client)
    subscribe(client, teacher, "https://push.example/teacher")
    subscribe(client, student, "https://push.example/student")

    send(client, student, project, "@Teacher Account the motors are in")

    [(endpoint, payload)] = pusher.sent
    assert endpoint == "https://push.example/teacher"
    assert payload["title"] == "Student Account in Drone"
    assert payload["body"] == "@ @Teacher Account the motors are in"
    assert payload["url"] == f"/chats/{project}"
    assert payload["chat"] == project


def test_the_chat_switch_stops_the_pushes(client: TestClient, pusher: FakePusher):
    teacher, student, project = drone(client)
    subscribe(client, teacher, "https://push.example/teacher")
    client.put(
        "/api/me/notifications", json={"chat_notifications": False}, headers=teacher
    )

    send(client, student, project, "Hello")

    assert pusher.sent == []


def test_a_gone_browser_is_forgotten(client: TestClient, pusher: FakePusher):
    teacher, student, project = drone(client)
    subscribe(client, teacher, "https://push.example/old-browser")
    pusher.gone.add("https://push.example/old-browser")

    send(client, student, project, "Hello")

    with client.app.state.sessionmaker() as session:
        assert session.query(PushSubscription).count() == 0


def test_logging_out_removes_this_browser(client: TestClient, pusher: FakePusher):
    teacher, student, project = drone(client)
    subscribe(client, teacher, "https://push.example/teacher")

    removed = client.post(
        "/api/push/subscriptions/remove",
        json={"endpoint": "https://push.example/teacher"},
        headers=teacher,
    )
    send(client, student, project, "Hello")

    assert removed.status_code == 204
    assert pusher.sent == []


def test_a_browser_moves_to_the_user_who_logged_in_last(
    client: TestClient, pusher: FakePusher
):
    teacher, student, project = drone(client)
    subscribe(client, teacher, "https://push.example/shared")
    subscribe(client, student, "https://push.example/shared")

    send(client, teacher, project, "For the student")

    assert [endpoint for endpoint, _ in pusher.sent] == ["https://push.example/shared"]


def test_a_tiktok_alert_is_pushed_once_per_state(
    client: TestClient, pusher: FakePusher
):
    teacher = ready_to_work(client, "teacher")
    student = ready_to_work(client, "student")
    subscribe(client, teacher, "https://push.example/teacher")
    subscribe(client, student, "https://push.example/student")
    with client.app.state.sessionmaker() as session:
        slideshow = WeeklySlideshow(
            closes_at=datetime(2026, 12, 4, 12, tzinfo=ZoneInfo("Europe/Brussels")),
            state="waiting",
        )
        session.add(slideshow)
        session.commit()

        assert push.tiktok_alerts(session, pusher) == 1
        assert push.tiktok_alerts(session, pusher) == 0
        slideshow.state = "in_inbox"
        session.commit()
        assert push.tiktok_alerts(session, pusher) == 1

    assert [payload["body"] for _, payload in pusher.sent] == [
        "The Weekly slideshow is ready for Review.",
        "The Weekly slideshow is waiting for its song in the TikTok app.",
    ]
    assert {endpoint for endpoint, _ in pusher.sent} == {"https://push.example/teacher"}


def test_the_test_push_goes_to_every_browser_of_the_user(
    client: TestClient, pusher: FakePusher
):
    teacher = ready_to_work(client, "teacher")
    subscribe(client, teacher, "https://push.example/laptop")
    subscribe(client, teacher, "https://push.example/phone")

    response = client.post("/api/push/test", headers=teacher)

    assert response.json() == {"sent": 2}


def test_without_vapid_keys_nothing_is_pushed(client: TestClient):
    teacher, student, project = drone(client)
    client.app.state.pusher = push.HttpPusher(client.app.state.settings)
    subscribe(client, teacher, "https://push.example/teacher")

    assert client.get("/api/push/key", headers=teacher).json() == {"public_key": None}
    assert client.post("/api/push/test", headers=teacher).json() == {"sent": 0}


def test_new_keys_have_the_browser_format():
    public, private = push.new_keys()

    # 65-byte uncompressed point and a 32-byte private value, base64url.
    assert len(public) == 87 and len(private) == 43
    assert "=" not in public + private


def test_deleted_users_lose_their_subscriptions(client: TestClient):
    teacher = ready_to_work(client, "teacher")
    subscribe(client, teacher, "https://push.example/teacher")
    with client.app.state.sessionmaker() as session:
        user = session.query(User).filter_by(email="teacher@pmp.local").one()
        session.delete(user)
        session.commit()
        assert session.query(PushSubscription).count() == 0
