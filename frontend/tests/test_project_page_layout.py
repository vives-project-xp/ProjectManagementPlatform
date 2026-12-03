"""R19: the Project page centered in two columns, and the Chat as an icon with
the Unread count next to the title (also on a Client's Project page)."""

from nicegui.testing import User

from pmp_frontend import api
from tests.conftest import ready_to_work
from tests.test_chat import api_token, drone_with_the_student
from tests.test_client_projects import JAN


async def test_the_project_page_has_two_columns(user: User):
    staff = await api_token("superuser")
    project = await drone_with_the_student(staff)
    await ready_to_work(user, "teacher")

    await user.open(f"/projects/{project}")

    await user.should_see(marker="project-columns", retries=30)
    await user.should_see(marker="project-left")
    await user.should_see(marker="project-right")
    await user.should_see(marker="status-card")


async def test_the_chat_icon_shows_unread_messages(user: User):
    staff = await api_token("superuser")
    project = await drone_with_the_student(staff)
    student, _ = await api.login("student@pmp.local", "student-secret-1")
    await api.change_password(student, "student-secret-1", "student-api-password")
    await api.send_chat_message(student, project, "Motors are in!")
    # The Teacher is the Product Owner, so it's one of their own Chats.
    await ready_to_work(user, "teacher")

    await user.open(f"/projects/{project}")

    await user.should_see(marker="open-chat", retries=30)
    await user.should_see(marker="open-chat-unread")
    user.find(marker="open-chat").click()
    await user.should_see("Motors are in!", retries=30)


async def test_a_client_opens_the_chat_from_the_project_page(user: User):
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
    await user.should_see(marker="open-chat", retries=30)
    user.find(marker="open-chat").click()

    await user.should_see(marker="chat-input", retries=30)
