"""Demo tools (#181): Make the AI suggestion now and Publish now."""

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from nicegui.testing import User

from pmp_backend.testing import FakeLLM
from pmp_frontend import api
from tests.conftest import ready_to_work
from tests.test_chat import api_token, drone_with_the_student
from tests.test_review import suggestion_waiting
from tests.test_social import WEDNESDAY_17, photo


async def update_with_a_photo(backend) -> tuple[str, int]:
    """Drone's Weekly update with a photo and no suggestion yet; the
    Superuser's token and the update's id."""
    staff = await api_token("superuser")
    await api.set_social_settings(staff, WEDNESDAY_17)
    await drone_with_the_student(staff)
    student, _ = await api.login("student@pmp.local", "student-secret-1")
    await api.change_password(student, "student-secret-1", "student-api-password")
    await api.save_weekly_update(student, "We tested the motors.")
    await api.upload_weekly_photo(
        student, "photo.jpg", photo(), "image/jpeg", consent=True
    )
    backend.state.llm = FakeLLM()
    [update] = await api.demo_weekly_updates(staff)
    return staff, update["id"]


async def test_without_demo_tools_there_is_no_demo_card(
    user: User,
) -> None:
    staff = await api_token("superuser")
    assert await api.demo_weekly_updates(staff) is None
    await ready_to_work(user, "teacher")
    await user.open("/post-suggestions")
    await user.should_see("No Post suggestions yet.")
    await user.should_not_see(marker="demo-suggestions")


@pytest.mark.demo_tools
async def test_a_teacher_makes_the_ai_suggestion_now(
    user: User, backend_in_process
) -> None:
    staff, update = await update_with_a_photo(backend_in_process)
    await ready_to_work(user, "teacher")
    await user.open("/post-suggestions")
    await user.should_see(marker="demo-suggestions")

    user.find(marker=f"demo-make-{update}").click()

    await user.should_see(marker="suggestion-title", retries=30)
    [found] = await api.post_suggestions(staff)
    assert found["state"] == "waiting"
    await user.should_see(marker="demo-nothing")


@pytest.mark.demo_tools
async def test_a_teacher_publishes_a_scheduled_post_now(
    user: User, backend_in_process, tmp_path: Path
) -> None:
    staff, suggestion, _ = await suggestion_waiting(backend_in_process, tmp_path)
    planned = await api.post_suggestion(staff, suggestion)
    await ready_to_work(user, "teacher")
    await user.open("/scheduled-posts")
    await user.should_see(marker=f"demo-publish-{suggestion}")

    user.find(marker=f"demo-publish-{suggestion}").click()

    await user.should_see("It is published within a minute", retries=30)
    [found] = (await api.scheduled_posts(staff))["scheduled"]
    moment = datetime.fromisoformat(found["scheduled_for"])
    assert moment < datetime.fromisoformat(planned["scheduled_for"])
    assert moment <= datetime.now(UTC) + timedelta(seconds=5)
    # After a reload it still can't be pressed again: it is on its way.
    await user.open("/scheduled-posts")
    await user.should_see(marker=f"demo-publish-{suggestion}", retries=30)
    [button] = user.find(marker=f"demo-publish-{suggestion}").elements
    assert not button.enabled


@pytest.mark.demo_tools
async def test_a_teacher_makes_the_slideshow_and_sends_it_now(
    user: User, backend_in_process, tmp_path: Path
) -> None:
    staff, suggestion, _ = await suggestion_waiting(backend_in_process, tmp_path)
    await api.post_suggestion(staff, suggestion)
    await ready_to_work(user, "teacher")
    await user.open("/post-suggestions")
    await user.should_see(marker="demo-make-slideshow")

    user.find(marker="demo-make-slideshow").click()

    await user.should_see("The slideshow is put together", retries=30)
    await user.should_see(marker="slideshow-card", retries=30)
    found = await api.latest_slideshow(staff)
    assert found is not None
    for _ in range(60):
        found = await api.latest_slideshow(staff)
        if found["state"] == "waiting":
            break
        await asyncio.sleep(0.2)
    assert found["state"] == "waiting", found
    await api.post_slideshow(staff, found["id"])
    await user.open("/scheduled-posts")
    await user.should_see(marker=f"demo-publish-slideshow-{found['id']}")

    user.find(marker=f"demo-publish-slideshow-{found['id']}").click()

    await user.should_see("It goes to the TikTok inbox within a minute", retries=30)
    # Once is enough: the button can't be pressed again.
    [button] = user.find(marker=f"demo-publish-slideshow-{found['id']}").elements
    assert not button.enabled
    now = await api.latest_slideshow(staff)
    moment = datetime.fromisoformat(now["scheduled_for"])
    assert moment <= datetime.now(UTC) + timedelta(seconds=5)
