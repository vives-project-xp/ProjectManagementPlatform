import pytest
from fastapi.testclient import TestClient

from tests.conftest import add_member, create_project, create_student, ready_to_work


@pytest.fixture
def superuser(client: TestClient) -> dict[str, str]:
    """A Superuser with three Students: Lisa (in Drone), Tom and the starting
    Student account."""
    superuser = ready_to_work(client, "superuser")
    drone = create_project(client, superuser, "Drone")
    add_member(client, superuser, drone, create_student(client, superuser, "Lisa"))
    create_student(client, superuser, "Tom")
    return superuser


def names(client: TestClient, headers: dict[str, str], query: str = "") -> list[str]:
    response = client.get(f"/api/students{query}", headers=headers)
    assert response.status_code == 200, response.text
    return [student["name"] for student in response.json()]


def test_all_students_are_listed_with_their_project(
    client: TestClient, superuser: dict[str, str]
):
    students = client.get("/api/students", headers=superuser).json()

    assert [(s["name"], (s["project"] or {}).get("title")) for s in students] == [
        ("Student Account", None),
        ("Lisa Peeters", "Drone"),
        ("Tom Peeters", None),
    ]
    assert "programme" not in students[0] and "year" not in students[0]


def test_students_without_a_project_can_be_listed(
    client: TestClient, superuser: dict[str, str]
):
    assert names(client, superuser, "?without_project=true") == [
        "Student Account",
        "Tom Peeters",
    ]


def test_teachers_can_read_the_students_list(client: TestClient):
    teacher = ready_to_work(client, "teacher")

    assert names(client, teacher) == ["Student Account"]


def test_students_cannot_read_the_students_list(client: TestClient):
    student = ready_to_work(client, "student")

    assert client.get("/api/students", headers=student).status_code == 403
