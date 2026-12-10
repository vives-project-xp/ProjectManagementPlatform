"""Clients on Projects (#134): staff link one; the Client opens the page."""

from nicegui.testing import User

from pmp_frontend import api
from tests.conftest import eventually, ready_to_work
from tests.test_chat import api_token, drone_with_the_student

JAN = {
    "role": "client",
    "first_name": "Jan",
    "last_name": "Peeters",
    "email": "jan@barco.example",
    "organisation": "Barco",
}


async def test_staff_link_a_client_and_give_the_label(user: User):
    staff = await api_token("superuser")
    project = await drone_with_the_student(staff)
    created = await api.create_user(staff, JAN)
    await ready_to_work(user, "teacher")
    await user.open(f"/projects/{project}")
    await user.should_see(marker="client-choice", retries=30)

    choice = user.find(marker="client-choice").elements.pop()
    choice.set_value(next(iter(choice.options)))
    user.find(marker="add-client").click()
    await user.should_see(marker=f"client-{created['id']}", retries=30)
    user.find(marker="make-client-product-owner").click()

    await user.should_see("Jan Peeters (Barco), Client Product Owner", retries=30)
    details = await api.get_project(staff, project)
    assert details["clients"][0]["is_client_product_owner"] is True


async def test_a_client_opens_a_followed_project(user: User):
    staff = await api_token("superuser")
    project = await drone_with_the_student(staff)
    created = await api.create_user(staff, JAN)
    await api.add_client(staff, project, created["id"])
    token, _ = await api.login("jan@barco.example", created["temporary_password"])
    await api.change_password(token, created["temporary_password"], "client-password")

    await user.open("/login")
    user.find(marker="email").type("jan@barco.example")
    user.find(marker="password").type("client-password")
    user.find(marker="log-in").click()
    await user.should_see(marker=f"followed-{project}", retries=30)
    await user.open(f"/my-projects/{project}")

    await user.should_see(marker="followed-team", retries=30)
    await user.should_see("Student Account")
    await user.should_see("Product Owner: Teacher Account")
    # The planning is on the Planning tab now (R28).
    await user.should_not_see(marker="my-planning")


async def test_a_client_sees_the_followed_projects_planning(user: User):
    staff = await api_token("superuser")
    project = await drone_with_the_student(staff)
    created = await api.create_user(staff, JAN)
    await api.add_client(staff, project, created["id"])
    await api.add_deadline(
        staff, project, {"title": "Poster due", "due_at": "2099-01-05T23:59:00+01:00"}
    )
    await api.add_deadline(
        staff, None, {"title": "Demo day", "due_at": "2099-01-06T12:00:00+01:00"}
    )
    token, _ = await api.login("jan@barco.example", created["temporary_password"])
    await api.change_password(token, created["temporary_password"], "client-password")

    await user.open("/login")
    user.find(marker="email").type("jan@barco.example")
    user.find(marker="password").type("client-password")
    user.find(marker="log-in").click()
    await user.should_see(marker=f"followed-{project}", retries=30)
    await user.open("/planning")

    await user.should_see(marker="planning", retries=30)
    await user.should_see("Poster due", retries=30)
    await user.should_see("Demo day")
    await user.should_see(marker="tag-deadline")
    await user.should_not_see(marker="edit-deadline")


async def test_a_client_reads_the_teams_weekly_updates(user: User):
    from tests.test_social import WEDNESDAY_17

    staff = await api_token("superuser")
    await api.set_social_settings(staff, WEDNESDAY_17)
    project = await drone_with_the_student(staff)
    created = await api.create_user(staff, JAN)
    await api.add_client(staff, project, created["id"])
    student, _ = await api.login("student@pmp.local", "student-secret-1")
    await api.change_password(student, "student-secret-1", "student-api-password")
    await api.save_weekly_update(student, "We tested the motors.")
    token, _ = await api.login("jan@barco.example", created["temporary_password"])
    await api.change_password(token, created["temporary_password"], "client-password")

    await user.open("/login")
    user.find(marker="email").type("jan@barco.example")
    user.find(marker="password").type("client-password")
    user.find(marker="log-in").click()
    await user.should_see(marker=f"followed-{project}", retries=30)
    await user.open(f"/my-projects/{project}")

    await user.should_see(marker="followed-week", retries=30)
    await user.should_see("We tested the motors.")
    await user.should_not_see("Post suggestion")


async def test_a_client_chats_with_the_team(user: User):
    from tests.test_chat import navigation_targets

    staff = await api_token("superuser")
    project = await drone_with_the_student(staff)
    created = await api.create_user(staff, JAN)
    await api.add_client(staff, project, created["id"])
    token, _ = await api.login("jan@barco.example", created["temporary_password"])
    await api.change_password(token, created["temporary_password"], "client-password")

    await user.open("/login")
    user.find(marker="email").type("jan@barco.example")
    user.find(marker="password").type("client-password")
    user.find(marker="log-in").click()
    await user.should_see(marker=f"followed-{project}", retries=30)
    await eventually(lambda: "/chat" in navigation_targets(user))
    await user.open("/chat")
    await user.should_see(marker="chat-input", retries=30)
    user.find(marker="chat-input").type("Hello from Barco!")
    user.find(marker="chat-send").click()

    await user.should_see("Hello from Barco!", retries=30)
    await user.should_see("Jan Peeters (Barco)")
