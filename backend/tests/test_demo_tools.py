from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from pmp_backend.app import create_app
from pmp_backend.services import posting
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
    with client.app.state.sessionmaker() as session:
        assert posting.run_once(session, datetime.now(moment.tzinfo)) == [suggestion_id]
