"""The fictional demo set, made through the platform's own REST API.

Every name is invented. Nothing here touches a database directly, except the
one clearly marked "time travel" in record.py.
"""

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import stack

BRUSSELS = ZoneInfo("Europe/Brussels")
PHOTOS = Path(__file__).parent / "photos"

TEACHER = {
    "first_name": "Noor",
    "last_name": "Dewinter",
    "email": "noor.dewinter@demo.local",
}
OTHER_TEACHER = {
    "first_name": "Ruben",
    "last_name": "Claes",
    "email": "ruben.claes@demo.local",
}
# (first name, last name, year); the first joins the Project on camera, the
# next two right after.
STUDENTS = [
    ("Lina", "Peeters", "2"),
    ("Jonas", "Maes", "2"),
    ("Amira", "Haddad", "2"),
    ("Milan", "Wouters", "2"),
    ("Sofie", "Lambrecht", "2"),
    ("Yusuf", "Kaya", "2"),
    ("Tibo", "Goossens", "3"),
    ("Elise", "Vandamme", "3"),
    ("Daan", "Mertens", "3"),
    ("Hanne", "Coppens", "1"),
    ("Arne", "Desmet", "1"),
]
# The Project the Teacher creates on camera.
NEW_PROJECT = {
    "title": "Smart Greenhouse",
    "description": (
        "Sensors and a small fan keep tomato plants happy, all by themselves."
    ),
}
PROJECTS = [
    {
        "title": "Line-Following Robot",
        "description": "A small robot that follows a track and avoids obstacles.",
        "owner": "teacher",
        "members": [3, 4, 5],
        "photo": "cover-board.jpg",
    },
    {
        "title": "Campus Air Quality Monitor",
        "description": (
            "Measures CO2 and fine dust in the classrooms and shows it live."
        ),
        "owner": "teacher",
        "members": [6, 7, 8],
        "photo": "cover-sensors.jpg",
    },
    {
        "title": "Retro Arcade Cabinet",
        "description": "A two-player arcade cabinet built around a Raspberry Pi.",
        "owner": "other",
        "members": [9, 10],
        "photo": None,
    },
]


class Api:
    """A logged-in User talking to the backend's REST API."""

    def __init__(self, email: str, password: str) -> None:
        self.http = httpx.Client(base_url=stack.BACKEND_URL, timeout=120)
        body = self.call(
            "POST", "/api/auth/login", json={"email": email, "password": password}
        )
        self.http.headers["Authorization"] = f"Bearer {body['access_token']}"
        self.user = body["user"]

    def call(self, method: str, path: str, **kwargs):
        response = self.http.request(method, path, **kwargs)
        if response.status_code >= 400:
            raise RuntimeError(
                f"{method} {path}: {response.status_code} {response.text}"
            )
        return response.json() if response.content else None


def first_login(email: str, temporary_password: str) -> Api:
    """Log in with the Temporary password and replace it, as every User must."""
    api = Api(email, temporary_password)
    api.call(
        "POST",
        "/api/auth/change-password",
        json={"current_password": temporary_password, "new_password": stack.PASSWORD},
    )
    return Api(email, stack.PASSWORD)


def email_of(first: str, last: str) -> str:
    return f"{first}.{last}@demo.local".lower()


def at(days: int, hour: int, minute: int = 0) -> str:
    """A moment `days` from today in Belgian time, as the API wants it."""
    day = datetime.now(BRUSSELS).date() + timedelta(days=days)
    return datetime(
        day.year, day.month, day.day, hour, minute, tzinfo=BRUSSELS
    ).isoformat()


def seed() -> dict:
    """Users, Projects with Members and photos, deadlines, meetings and the
    Upload deadline. Returns what record.py needs."""
    superuser = first_login(*stack.STARTING["superuser"])
    programme = superuser.call("GET", "/api/programmes")[0]["name"]

    # The starting Teacher and Student get a fictional name.
    users = superuser.call("GET", "/api/users")
    starting_teacher = next(u for u in users if u["role"] == "teacher")
    starting_student = next(u for u in users if u["role"] == "student")
    first_login(*stack.STARTING["teacher"])
    first_login(*stack.STARTING["student"])
    superuser.call("PUT", f"/api/users/{starting_teacher['id']}", json=TEACHER)
    first, last, year = STUDENTS[0]
    superuser.call(
        "PUT",
        f"/api/users/{starting_student['id']}",
        json={
            "first_name": first, "last_name": last, "email": email_of(first, last),
            "programme": programme, "year": year,
        },
    )  # fmt: skip
    student_ids = [starting_student["id"]]
    for first, last, year in STUDENTS[1:]:
        created = superuser.call(
            "POST",
            "/api/users",
            json={
                "role": "student", "first_name": first, "last_name": last,
                "email": email_of(first, last), "programme": programme, "year": year,
            },
        )  # fmt: skip
        first_login(created["email"], created["temporary_password"])
        student_ids.append(created["id"])
    created = superuser.call(
        "POST", "/api/users", json={"role": "teacher", **OTHER_TEACHER}
    )
    first_login(created["email"], created["temporary_password"])
    other_teacher_id = created["id"]

    # The Upload deadline: Weekly updates are open from now on.
    settings = superuser.call("GET", "/api/social/settings")
    superuser.call(
        "PUT",
        "/api/social/settings",
        json={
            "upload_weekday": 3,
            "upload_time": "10:00",
            "instagram_weekdays": settings["instagram_weekdays"],
            "instagram_times": settings["instagram_times"],
            "fixed_hashtags": settings["fixed_hashtags"],
        },
    )

    teacher = Api(TEACHER["email"], stack.PASSWORD)
    project_ids = []
    for project in PROJECTS:
        owner = (
            starting_teacher["id"]
            if project["owner"] == "teacher"
            else other_teacher_id
        )
        made = teacher.call(
            "POST",
            "/api/projects",
            json={
                "title": project["title"], "description": project["description"],
                "product_owner_id": owner, "team_size_min": 3, "team_size_max": 4,
            },
        )  # fmt: skip
        project_ids.append(made["id"])
        for index in project["members"]:
            teacher.call(
                "POST", f"/api/projects/{made['id']}/members",
                json={"student_id": student_ids[index]},
            )  # fmt: skip
        if project["photo"]:
            set_photo(teacher, made["id"], project["photo"])

    # Planning: something today (the Today banner) and in the coming days.
    robot, air, arcade = project_ids
    teacher.call(
        "POST", f"/api/projects/{robot}/deadlines",
        json={"title": "Demo of the first prototype", "due_at": at(0, 17),
              "description": "Show the robot following the test track."},
    )  # fmt: skip
    teacher.call(
        "POST", f"/api/projects/{air}/meetings",
        json={"starts_at": at(0, 14), "ends_at": at(0, 14, 30),
              "place": "Lab B2.04", "note": "Sprint review"},
    )  # fmt: skip
    teacher.call(
        "POST", "/api/deadlines",
        json={"title": "Hand in the project poster", "due_at": at(6, 23, 59)},
    )  # fmt: skip
    teacher.call(
        "POST", f"/api/projects/{air}/deadlines",
        json={"title": "Sensor calibration report", "due_at": at(3, 12)},
    )  # fmt: skip
    return {
        "student_ids": student_ids,
        "teacher_id": starting_teacher["id"],
        "project_ids": project_ids,
    }


def set_photo(api: Api, project_id: int, name: str) -> None:
    api.call(
        "PUT",
        f"/api/projects/{project_id}/photo",
        files={"photo": (name, small(PHOTOS / name), "image/jpeg")},
    )


def small(path: Path) -> bytes:
    """A Project photo may be at most 5 MB; ours are scaled down anyway."""
    import io

    from PIL import Image

    image = Image.open(path)
    image.thumbnail((1600, 1600))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return out.getvalue()


def after_project_made(project_id: int, more_members: list[int]) -> None:
    """Once the Teacher made the Project on camera (with one Member): the rest
    of the team, its Project photo and a meeting."""
    teacher = Api(TEACHER["email"], stack.PASSWORD)
    for student_id in more_members:
        teacher.call(
            "POST",
            f"/api/projects/{project_id}/members",
            json={"student_id": student_id},
        )
    set_photo(teacher, project_id, "cover-greenhouse.jpg")
    teacher.call(
        "POST", f"/api/projects/{project_id}/meetings",
        json={"starts_at": at(1, 10), "ends_at": at(1, 10, 30),
              "place": "Lab B2.04", "note": "Kick-off with the team"},
    )  # fmt: skip


def chat(first: str, last: str, project_id: int, body: str) -> None:
    student = Api(email_of(first, last), stack.PASSWORD)
    student.call(
        "POST", f"/api/projects/{project_id}/chat/messages", data={"body": body}
    )
