import pytest
from fastapi.testclient import TestClient

from tests.conftest import auth, ready_to_work

NEW_TEACHER = {
    "role": "teacher",
    "first_name": "Ann",
    "last_name": "Janssens",
    "email": "Ann.Janssens@vives.be",
}
NEW_STUDENT = {
    "role": "student",
    "first_name": "Lisa",
    "last_name": "Peeters",
    "email": "lisa.peeters@student.vives.be",
}


def test_superuser_lists_all_users(client: TestClient):
    headers = ready_to_work(client, "superuser")

    response = client.get("/api/users", headers=headers)

    assert response.status_code == 200
    users = response.json()
    assert sorted(user["role"] for user in users) == ["student", "superuser", "teacher"]
    student = next(user for user in users if user["role"] == "student")
    assert student["is_active"] is True
    assert "programme" not in student and "year" not in student


def test_superuser_creates_a_teacher_who_must_change_their_password(
    client: TestClient,
):
    headers = ready_to_work(client, "superuser")

    response = client.post("/api/users", json=NEW_TEACHER, headers=headers)

    assert response.status_code == 201, response.text
    created = response.json()
    assert created["email"] == "ann.janssens@vives.be"
    assert created["role"] == "teacher"
    login = client.post(
        "/api/auth/login",
        json={
            "email": "ann.janssens@vives.be",
            "password": created["temporary_password"],
        },
    )
    assert login.status_code == 200
    assert login.json()["user"]["must_change_password"] is True
    listed = client.get("/api/users", headers=headers).json()
    assert "ann.janssens@vives.be" in [user["email"] for user in listed]


def test_superuser_creates_a_student_with_only_a_name_and_email(client: TestClient):
    headers = ready_to_work(client, "superuser")

    response = client.post("/api/users", json=NEW_STUDENT, headers=headers)

    assert response.status_code == 201, response.text
    assert response.json()["role"] == "student"


@pytest.mark.parametrize(
    "changes",
    [
        {"role": "superuser"},
        {"first_name": " "},
        {"email": "not-an-email"},
    ],
)
def test_invalid_new_user_is_refused(client: TestClient, changes: dict):
    headers = ready_to_work(client, "superuser")

    response = client.post("/api/users", json=NEW_TEACHER | changes, headers=headers)

    assert response.status_code == 422


def test_duplicate_email_is_refused_case_insensitively(client: TestClient):
    headers = ready_to_work(client, "superuser")
    client.post("/api/users", json=NEW_TEACHER, headers=headers)

    response = client.post(
        "/api/users",
        json=NEW_STUDENT | {"email": "ANN.JANSSENS@vives.be"},
        headers=headers,
    )

    assert response.status_code == 409
    assert "ann.janssens@vives.be is already in use" in response.json()["detail"]


@pytest.mark.parametrize("role", ["teacher", "student"])
def test_only_the_superuser_manages_users(client: TestClient, role: str):
    headers = ready_to_work(client, role)

    listed = client.get("/api/users", headers=headers)
    created = client.post("/api/users", json=NEW_TEACHER, headers=headers)

    assert listed.status_code == 403
    assert created.status_code == 403


def test_users_api_needs_a_login(client: TestClient):
    assert client.get("/api/users").status_code == 401
    assert client.get("/api/users", headers=auth("not-a-token")).status_code == 401


def test_there_is_no_programmes_list_any_more(client: TestClient):
    headers = ready_to_work(client, "superuser")

    assert client.get("/api/programmes", headers=headers).status_code == 404
