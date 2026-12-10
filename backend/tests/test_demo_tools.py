from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from pmp_backend.app import create_app
from pmp_backend.models import WeeklySlideshow
from pmp_backend.services import demo, posting
from pmp_backend.settings import Settings
from pmp_backend.testing import FakeLLM
from tests.conftest import ready_to_work
from tests.test_post_suggestions import listed
from tests.test_scheduled_posts import Teams, act, make_suggestions, scheduled


@pytest.fixture
def settings(settings: Settings) -> Settings:
    return settings.model_copy(update={"demo_tools": True})


def demo_updates(client: TestClient, headers: dict) -> list[dict]:
    response = client.get("/api/demo/weekly-updates", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_without_demo_tools_the_routes_dont_exist(settings: Settings):
    app = create_app(settings.model_copy(update={"demo_tools": False}))
    with TestClient(app) as off:
        assert off.get("/api/demo/weekly-updates").status_code == 404
        assert off.post("/api/demo/weekly-updates/1/suggestion").status_code == 404


def test_a_weekly_update_gets_its_suggestion_now(client: TestClient, llm: FakeLLM):
    teams = Teams(client)
    teams.project("Alpha")
    teams.week("Alpha")
    # Still in its Upload week: normally the AI waits a week after it closes.
    [update] = demo_updates(client, teams.staff)
    assert (update["project"]["title"], update["photos"], update["videos"]) == (
        "Alpha",
        1,
        0,
    )

    teacher = ready_to_work(client, "teacher")
    response = client.post(
        f"/api/demo/weekly-updates/{update['id']}/suggestion", headers=teacher
    )

    assert response.status_code == 201, response.text
    [made] = listed(client, teams.staff)
    assert (made["id"], made["state"]) == (response.json()["id"], "waiting")
    assert len(llm.requests) == 1
    assert demo_updates(client, teams.staff) == []
    again = client.post(
        f"/api/demo/weekly-updates/{update['id']}/suggestion", headers=teacher
    )
    assert again.status_code == 409
    assert "already" in again.json()["detail"]


def test_only_staff_use_the_demo_tools(client: TestClient):
    teams = Teams(client)
    teams.project("Alpha")
    teams.week("Alpha")
    student = teams.members["Alpha"]

    assert client.get("/api/demo/weekly-updates", headers=student).status_code == 403
    assert (
        client.post(
            "/api/demo/weekly-updates/1/suggestion", headers=student
        ).status_code
        == 403
    )


def test_a_scheduled_post_is_published_now(
    client: TestClient, llm: FakeLLM, settings: Settings
):
    teams = Teams(client)
    teams.project("Alpha")
    closes = teams.week("Alpha")
    [suggestion_id] = make_suggestions(client, llm, settings, teams.staff, closes)[
        "Alpha"
    ]
    not_yet = client.post(
        f"/api/demo/post-suggestions/{suggestion_id}/publish-now", headers=teams.staff
    )
    assert not_yet.status_code == 409
    act(client, teams.staff, suggestion_id, "post")
    [(_, planned)] = scheduled(client, teams.staff)

    response = client.post(
        f"/api/demo/post-suggestions/{suggestion_id}/publish-now", headers=teams.staff
    )

    assert response.status_code == 204, response.text
    [(_, moment)] = scheduled(client, teams.staff)
    assert moment < planned
    assert moment <= datetime.now(moment.tzinfo) + timedelta(seconds=5)
    # Pressed again before the job took it: once is enough.
    again = client.post(
        f"/api/demo/post-suggestions/{suggestion_id}/publish-now", headers=teams.staff
    )
    assert again.status_code == 409
    assert again.json()["detail"] == demo.ON_ITS_WAY
    with client.app.state.sessionmaker() as session:
        assert posting.run_once(session, datetime.now(moment.tzinfo)) == [suggestion_id]


def test_the_weekly_slideshow_is_made_and_sent_now(
    client: TestClient, llm: FakeLLM, settings: Settings
):
    teams = Teams(client)
    teams.project("Alpha")
    closes = teams.week("Alpha")
    [suggestion_id] = make_suggestions(client, llm, settings, teams.staff, closes)[
        "Alpha"
    ]
    nothing_posted = client.post("/api/demo/slideshow", headers=teams.staff)
    assert nothing_posted.status_code == 409
    assert "Post one first" in nothing_posted.json()["detail"]
    act(client, teams.staff, suggestion_id, "post")

    # Long before the Slideshow cut-off.
    made = client.post("/api/demo/slideshow", headers=teams.staff)

    assert made.status_code == 201, made.text
    found = client.get("/api/slideshows/latest", headers=teams.staff).json()
    assert (found["id"], found["state"]) == (made.json()["id"], "waiting")
    assert len(found["photos"]) == 1
    # Still in Review: put together again (e.g. after another Post).
    again = client.post("/api/demo/slideshow", headers=teams.staff)
    assert again.status_code == 201, again.text
    slideshow = again.json()["id"]
    not_yet = client.post(
        f"/api/demo/slideshows/{slideshow}/publish-now", headers=teams.staff
    )
    assert not_yet.status_code == 409
    posted = client.post(f"/api/slideshows/{slideshow}/post", headers=teams.staff)
    assert posted.status_code == 200, posted.text
    planned = datetime.fromisoformat(posted.json()["scheduled_for"])

    response = client.post(
        f"/api/demo/slideshows/{slideshow}/publish-now", headers=teams.staff
    )

    assert response.status_code == 204, response.text
    now = client.get("/api/slideshows/latest", headers=teams.staff).json()
    moment = datetime.fromisoformat(now["scheduled_for"])
    assert moment <= planned
    assert moment <= datetime.now(moment.tzinfo) + timedelta(seconds=5)
    assert client.post("/api/demo/slideshow", headers=teams.staff).status_code == 409
    twice = client.post(
        f"/api/demo/slideshows/{slideshow}/publish-now", headers=teams.staff
    )
    assert twice.status_code == 409
    # After a failed try (a retry waiting) it may be sent now again.
    with client.app.state.sessionmaker() as session:
        row = session.get(WeeklySlideshow, slideshow)
        row.publish_error = "TikTok answered 400: update the app"
        row.publish_retry_at = row.scheduled_for + timedelta(minutes=10)
        session.commit()
    listed = client.get("/api/slideshows", headers=teams.staff).json()
    assert listed["scheduled"][0]["publish_error"].startswith("TikTok answered 400")
    retried = client.post(
        f"/api/demo/slideshows/{slideshow}/publish-now", headers=teams.staff
    )
    assert retried.status_code == 204, retried.text
