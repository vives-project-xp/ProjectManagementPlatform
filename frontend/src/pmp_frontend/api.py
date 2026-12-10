"""The only way the frontend talks to the backend: its REST API over HTTP (ADR 0003)."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

import httpx

from pmp_frontend.settings import Settings

_transport: httpx.AsyncBaseTransport | None = None

# Seconds to wait for the backend. The actions for all Projects call GitHub or
# Trello several times per Project, so they get much longer (#87).
TIMEOUT = 5
BULK_TIMEOUT = 300
# Sending up to 5 files of 10 MB.
UPLOAD_TIMEOUT = 60
# Sending a video of up to 200 MB (#113).
VIDEO_TIMEOUT = 300


def use_transport(transport: httpx.AsyncBaseTransport | None) -> None:
    """Send API calls through `transport` instead of the network (used by tests)."""
    global _transport
    _transport = transport


def _client(timeout: float = TIMEOUT) -> httpx.AsyncClient:
    base_url = "http://backend" if _transport else Settings().backend_url
    return httpx.AsyncClient(base_url=base_url, transport=_transport, timeout=timeout)


class ApiError(Exception):
    """The backend refused a request; `message` is fit to show to the User."""

    def __init__(self, status_code: int, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        # Set when the page must react specifically, e.g. "move_confirmation_needed".
        self.code = code

    @property
    def is_unauthorized(self) -> bool:
        return self.status_code == 401


def _validation_message(errors: list[Any]) -> str:
    """Turn the backend's field validation errors into one readable sentence."""
    problems = []
    for error in errors:
        location = error.get("loc") or ["value"]
        field = str(location[-1]).replace("_", " ").capitalize()
        if error.get("type") == "string_pattern_mismatch":
            problems.append(f"{field} is not valid.")
        else:
            problems.append(f"{field}: {error.get('msg', 'is not valid')}.")
    return " ".join(problems) or "Something went wrong."


async def _response(
    method: str,
    path: str,
    *,
    token: str | None = None,
    json: Any = None,
    files: Any = None,
    data: Any = None,
    timeout: float = TIMEOUT,
) -> httpx.Response:
    """The backend's answer; ApiError when it refuses or cannot be reached."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        async with _client(timeout) as client:
            response = await client.request(
                method, path, headers=headers, json=json, files=files, data=data
            )
    except httpx.HTTPError as error:
        raise ApiError(503, "The server cannot be reached. Try again later.") from error
    if response.is_error:
        try:
            body = response.json()
        except ValueError:
            body = {}
        detail = body.get("detail")
        if isinstance(detail, str):
            message = detail
        elif isinstance(detail, list):
            message = _validation_message(detail)
        else:
            message = "Something went wrong."
        raise ApiError(response.status_code, message, body.get("code"))
    return response


async def _request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    json: Any = None,
    files: Any = None,
    data: Any = None,
    timeout: float = TIMEOUT,
) -> Any:
    response = await _response(
        method, path, token=token, json=json, files=files, data=data, timeout=timeout
    )
    return response.json() if response.content else None


@dataclass(frozen=True)
class CurrentUser:
    first_name: str
    last_name: str
    email: str
    role: str
    must_change_password: bool
    github_username: str | None = None
    daily_email: bool = True
    # Browser notifications (#148): Chat messages, TikTok alerts (staff).
    chat_notifications: bool = True
    tiktok_alerts: bool = True
    # A Student's Project, if any.
    project_id: int | None = None

    @classmethod
    def of(cls, body: dict[str, Any]) -> "CurrentUser":
        return cls(
            first_name=body["first_name"],
            last_name=body["last_name"],
            email=body["email"],
            role=body["role"],
            must_change_password=body["must_change_password"],
            github_username=body.get("github_username"),
            daily_email=body.get("daily_email", True),
            chat_notifications=body.get("chat_notifications", True),
            tiktok_alerts=body.get("tiktok_alerts", True),
            project_id=body.get("project_id"),
        )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


async def login(email: str, password: str) -> tuple[str, CurrentUser]:
    """The token and the logged-in User."""
    body = await _request(
        "POST", "/api/auth/login", json={"email": email, "password": password}
    )
    return body["access_token"], CurrentUser.of(body["user"])


async def vives_start() -> dict[str, Any] | None:
    """What sending the browser to VIVES login needs (configured,
    authorization_endpoint, client_id, scope, redirect_uri); None when the
    backend or Authentik can't be reached."""
    try:
        return await _request("GET", "/api/auth/vives/start")
    except ApiError:
        return None


async def vives_login(
    code: str, code_verifier: str, nonce: str
) -> tuple[str, CurrentUser]:
    """Finish a VIVES login: the token and the logged-in User."""
    body = await _request(
        "POST",
        "/api/auth/vives",
        json={"code": code, "code_verifier": code_verifier, "nonce": nonce},
    )
    return body["access_token"], CurrentUser.of(body["user"])


async def break_glass(code: str) -> tuple[str, CurrentUser]:
    """Log in with a one-time Break-glass link (#163)."""
    body = await _request("POST", "/api/auth/break-glass", json={"code": code})
    return body["access_token"], CurrentUser.of(body["user"])


async def vives_login_screen(token: str) -> dict[str, Any]:
    """The VIVES login screen (#162, Superuser): redirect_uri, scope,
    from_environment, issuer_url, client_id, secret_set, groups, programme_claim,
    year_claim, tested_at, tested_role, test_is_current, enabled_at, enabled_by."""
    return await _request("GET", "/api/vives-login", token=token)


async def save_vives_login(token: str, body: dict[str, Any]) -> dict[str, Any]:
    return await _request("PUT", "/api/vives-login", token=token, json=body)


async def check_vives_login(token: str) -> dict[str, Any]:
    """Fetch Authentik's configuration and keys; {"message": …}."""
    return await _request("POST", "/api/vives-login/check", token=token)


async def vives_login_test_start(token: str) -> dict[str, Any]:
    """Where to send the browser for a Setup test (like vives_start)."""
    return await _request("POST", "/api/vives-login/test-start", token=token)


async def vives_login_setup_test(
    token: str, code: str, code_verifier: str, nonce: str
) -> dict[str, Any]:
    """What a Setup test received: email, name, groups, programme, year, and
    the role it gives or the refusal."""
    return await _request(
        "POST",
        "/api/vives-login/setup-test",
        token=token,
        json={"code": code, "code_verifier": code_verifier, "nonce": nonce},
    )


async def switch_on_vives_login(token: str) -> dict[str, Any]:
    return await _request("POST", "/api/vives-login/switch-on", token=token)


async def github_account(token: str, username: str) -> dict[str, Any]:
    """The GitHub account (login, name, avatar_url); ApiError when unknown."""
    return await _request(
        "GET", f"/api/github/users/{quote(username.strip(), safe='')}", token=token
    )


async def set_my_github_username(token: str, username: str | None) -> dict[str, Any]:
    """Save (or, with None, clear) your own GitHub username; the saved User."""
    return await _request(
        "PUT",
        "/api/me/github-username",
        token=token,
        json={"github_username": username},
    )


async def set_github_username(
    token: str, user_id: int, username: str | None
) -> dict[str, Any]:
    """The Superuser saves (or clears) any User's GitHub username."""
    return await _request(
        "PUT",
        f"/api/users/{user_id}/github-username",
        token=token,
        json={"github_username": username},
    )


async def notifications(token: str, since: int | None) -> dict[str, Any]:
    """What to show as browser notifications (#148): `latest` (the next
    `since`) and `chat`, the new messages of others in the User's own Chats
    after `since` (message_id, project_id, project_title, author, text,
    mentions_me); nothing on the first call (`since` None). `tiktok`: the
    User's TikTok alerts right now (key, text, url; #151)."""
    query = "" if since is None else f"?since={since}"
    return await _request("GET", f"/api/notifications{query}", token=token)


async def push_key(token: str) -> dict[str, Any]:
    """Web Push (#171): `public_key`, None when the server has no push."""
    return await _request("GET", "/api/push/key", token=token)


async def push_subscribe(token: str, subscription: dict[str, Any]) -> None:
    """This browser (endpoint, p256dh, auth) gets the User's pushes."""
    await _request("POST", "/api/push/subscriptions", token=token, json=subscription)


async def push_unsubscribe(token: str, endpoint: str) -> None:
    await _request(
        "POST",
        "/api/push/subscriptions/remove",
        token=token,
        json={"endpoint": endpoint},
    )


async def push_test(token: str) -> int:
    """A test push to every browser of the User; how many went out."""
    body = await _request("POST", "/api/push/test", token=token)
    return body["sent"]


async def set_notifications(token: str, **switches: bool) -> CurrentUser:
    """Switch chat_notifications and/or tiktok_alerts on or off."""
    body = await _request("PUT", "/api/me/notifications", token=token, json=switches)
    return CurrentUser.of(body)


async def set_daily_email(token: str, on: bool) -> CurrentUser:
    """Switch your own 08:30 Daily email on or off."""
    body = await _request(
        "PUT", "/api/me/daily-email", token=token, json={"daily_email": on}
    )
    return CurrentUser.of(body)


async def me(token: str) -> CurrentUser:
    return CurrentUser.of(await _request("GET", "/api/auth/me", token=token))


async def change_password(token: str, current_password: str, new_password: str) -> None:
    await _request(
        "POST",
        "/api/auth/change-password",
        token=token,
        json={"current_password": current_password, "new_password": new_password},
    )


async def logout(token: str) -> None:
    await _request("POST", "/api/auth/logout", token=token)


async def list_programmes(token: str) -> list[dict[str, Any]]:
    """The Programme list (id and name), sorted by name."""
    return await _request("GET", "/api/programmes", token=token)


async def programmes(token: str) -> list[str]:
    """The Programme names, to pick from in forms and filters."""
    return [programme["name"] for programme in await list_programmes(token)]


async def add_programme(token: str, name: str) -> dict[str, Any]:
    return await _request("POST", "/api/programmes", token=token, json={"name": name})


async def rename_programme(token: str, programme_id: int, name: str) -> dict[str, Any]:
    """Also renames the Programme for every User who has it."""
    return await _request(
        "PUT", f"/api/programmes/{programme_id}", token=token, json={"name": name}
    )


async def remove_programme(token: str, programme_id: int) -> None:
    await _request("DELETE", f"/api/programmes/{programme_id}", token=token)


async def list_users(
    token: str, *, role: str | None = None, active: bool | None = None
) -> list[dict[str, Any]]:
    params: dict[str, str] = {}
    if role:
        params["role"] = role
    if active is not None:
        params["active"] = str(active).lower()
    query = f"?{urlencode(params)}" if params else ""
    return await _request("GET", f"/api/users{query}", token=token)


async def get_user(token: str, user_id: int) -> dict[str, Any]:
    return await _request("GET", f"/api/users/{user_id}", token=token)


async def update_user(
    token: str, user_id: int, fields: dict[str, Any]
) -> dict[str, Any]:
    """`fields`: first_name, last_name, email, programme, year, organisation
    (never the Role)."""
    return await _request("PUT", f"/api/users/{user_id}", token=token, json=fields)


async def deactivate_user(token: str, user_id: int) -> dict[str, Any]:
    return await _request("POST", f"/api/users/{user_id}/deactivate", token=token)


async def reactivate_user(token: str, user_id: int) -> dict[str, Any]:
    return await _request("POST", f"/api/users/{user_id}/reactivate", token=token)


async def delete_user(token: str, user_id: int) -> None:
    await _request("DELETE", f"/api/users/{user_id}", token=token)


async def reset_password(token: str, user_id: int) -> str:
    """Give the User a new generated Temporary password; that password."""
    body = await _request("POST", f"/api/users/{user_id}/reset-password", token=token)
    return body["temporary_password"]


async def import_users(
    token: str,
    filename: str,
    content: bytes,
    *,
    role: str,
    programme: str | None = None,
    year: str | None = None,
    organisation: str | None = None,
) -> dict[str, Any]:
    """Import a `Firstname,Lastname,email` CSV file: `created` (each with its
    temporary_password) and `skipped` (line, email, reason)."""
    form = {"role": role}
    if programme:
        form["programme"] = programme
    if year:
        form["year"] = year
    if organisation:
        form["organisation"] = organisation
    return await _request(
        "POST",
        "/api/users/import",
        token=token,
        files={"file": (filename, content, "text/csv")},
        data=form,
    )


async def create_user(token: str, new_user: dict[str, Any]) -> dict[str, Any]:
    """Create a Teacher, Student or Client; `new_user` matches the backend's
    create body.
    The result includes the generated `temporary_password`, shown once."""
    return await _request("POST", "/api/users", token=token, json=new_user)


async def teachers(token: str) -> list[dict[str, Any]]:
    """The active Teachers (id and name), to choose a Product Owner from."""
    return await _request("GET", "/api/teachers", token=token)


MOVE_CONFIRMATION_NEEDED = "move_confirmation_needed"


async def students(
    token: str,
    *,
    without_project: bool = False,
    programme: str | None = None,
    year: str | None = None,
) -> list[dict[str, Any]]:
    """Students with their Project (or None), optionally filtered."""
    params: dict[str, str] = {}
    if without_project:
        params["without_project"] = "true"
    if programme:
        params["programme"] = programme
    if year:
        params["year"] = year
    query = f"?{urlencode(params)}" if params else ""
    return await _request("GET", f"/api/students{query}", token=token)


async def add_member(
    token: str, project_id: int, student_id: int, *, confirm_move: bool = False
) -> dict[str, Any]:
    """The Project's details after adding; raises ApiError with code
    MOVE_CONFIRMATION_NEEDED when the Student is a Member elsewhere."""
    return await _request(
        "POST",
        f"/api/projects/{project_id}/members",
        token=token,
        json={"student_id": student_id, "confirm_move": confirm_move},
    )


async def remove_member(token: str, project_id: int, student_id: int) -> dict[str, Any]:
    return await _request(
        "DELETE", f"/api/projects/{project_id}/members/{student_id}", token=token
    )


async def my_project(token: str) -> dict[str, Any] | None:
    """The logged-in Student's Project (title, description, product_owner,
    fellow_members), or None when they have none yet."""
    return await _request("GET", "/api/my-project", token=token)


async def list_projects(
    token: str, *, status: str | None = None
) -> list[dict[str, Any]]:
    """All Projects, or only those with `status` ("active" or "archived")."""
    query = f"?status={status}" if status else ""
    return await _request("GET", f"/api/projects{query}", token=token)


async def set_open_for_choice(
    token: str, project_id: int, value: bool
) -> dict[str, Any]:
    return await _request(
        "PUT",
        f"/api/projects/{project_id}/open-for-choice",
        token=token,
        json={"open": value},
    )


async def top3_round(token: str) -> dict[str, Any]:
    """The Top 3 round: `deadline` (ISO, or None before the first) and `is_open`."""
    return await _request("GET", "/api/top3/round", token=token)


async def set_top3_deadline(token: str, deadline: str) -> dict[str, Any]:
    """Open, reopen or move the round; `deadline` is ISO with a time zone."""
    return await _request(
        "PUT", "/api/top3/round", token=token, json={"deadline": deadline}
    )


async def close_top3_round(token: str) -> dict[str, Any]:
    return await _request("POST", "/api/top3/round/close", token=token)


async def start_new_top3_round(token: str, deadline: str) -> dict[str, Any]:
    """Clear every Top 3 and open the round with this deadline."""
    return await _request(
        "POST", "/api/top3/round/new", token=token, json={"deadline": deadline}
    )


async def my_top3(token: str) -> dict[str, Any]:
    """The logged-in Student's view of the Top 3: round, can_submit, places,
    projects to choose from, and their submitted top3 (or None)."""
    return await _request("GET", "/api/my-top3", token=token)


async def submit_top3(token: str, project_ids: list[int]) -> dict[str, Any]:
    """Submit a ranked Top 3: the first id is the 1st choice."""
    return await _request(
        "POST", "/api/my-top3", token=token, json={"project_ids": project_ids}
    )


async def top3_overview(
    token: str,
    *,
    programme: str | None = None,
    year: str | None = None,
    without_top3: bool = False,
) -> dict[str, Any]:
    """Every active Student with their Top 3 (`students`), and per open Project
    how often it was chosen 1st, 2nd and 3rd (`summary`)."""
    params: dict[str, str] = {}
    if programme:
        params["programme"] = programme
    if year:
        params["year"] = year
    if without_top3:
        params["without_top3"] = "true"
    query = f"?{urlencode(params)}" if params else ""
    return await _request("GET", f"/api/top3/overview{query}", token=token)


async def reset_top3(token: str, student_id: int) -> None:
    await _request("DELETE", f"/api/top3/students/{student_id}", token=token)


async def github_status(token: str) -> dict[str, Any]:
    """Whether GitHub is connected (`connected`) and the organisation (`org`)."""
    return await _request("GET", "/api/github/status", token=token)


async def create_repos(token: str) -> list[dict[str, Any]]:
    """Create repositories for all Projects that need one; a result per Project
    (project_id, title, created, message)."""
    return await _request(
        "POST", "/api/github/repos", token=token, timeout=BULK_TIMEOUT
    )


async def trello_status(token: str) -> dict[str, Any]:
    """Whether Trello is connected (`connected`)."""
    return await _request("GET", "/api/trello/status", token=token)


async def create_trello_boards(token: str) -> list[dict[str, Any]]:
    """Create a Workspace and board for all Projects that need one; a result per
    Project (project_id, title, created, message)."""
    return await _request(
        "POST", "/api/trello/boards", token=token, timeout=BULK_TIMEOUT
    )


async def check_trello_members(token: str, project_id: int) -> dict[str, Any]:
    """Bring the board in line with the Project: invited, removed, updated,
    renamed, board_gone and a `message`."""
    return await _request(
        "POST", f"/api/projects/{project_id}/trello/check", token=token
    )


async def check_all_trello_members(token: str) -> list[dict[str, Any]]:
    """Check every Active Project's board: project_id, title, message."""
    return await _request(
        "POST", "/api/trello/check-all", token=token, timeout=BULK_TIMEOUT
    )


async def board_access(token: str, project_id: int) -> dict[str, Any]:
    """The board's `board_url` and `people` (name, role, email, status)."""
    return await _request("GET", f"/api/projects/{project_id}/trello", token=token)


async def my_trello_board(token: str) -> dict[str, Any]:
    """The Student's board: board_url, status (no_board, not_invited, invited,
    has_access) and the email they were invited with."""
    return await _request("GET", "/api/my-project/trello", token=token)


async def project_planning(token: str, project_id: int) -> dict[str, Any]:
    """The Project's agenda: `items` (deadlines, meetings and this week's weekly
    meetings, earliest first: kind, id, project_id, project_title, title,
    starts_at, ends_at, place, details, when) and its `weekly_slot` (or None)."""
    return await _request("GET", f"/api/projects/{project_id}/planning", token=token)


async def add_deadline(
    token: str, project_id: int | None, deadline: dict[str, Any]
) -> dict[str, Any]:
    """A deadline for one Project, or for every Active Project (`project_id` None)."""
    path = f"/api/projects/{project_id}/deadlines" if project_id else "/api/deadlines"
    return await _request("POST", path, token=token, json=deadline)


async def update_deadline(
    token: str, deadline_id: int, deadline: dict[str, Any]
) -> dict[str, Any]:
    return await _request(
        "PUT", f"/api/deadlines/{deadline_id}", token=token, json=deadline
    )


async def delete_deadline(token: str, deadline_id: int) -> None:
    await _request("DELETE", f"/api/deadlines/{deadline_id}", token=token)


async def planning(token: str, *, mine: bool = False) -> dict[str, Any]:
    """What is coming up across Active Projects: `items` and `weekly_slots`."""
    path = "/api/planning?mine=true" if mine else "/api/planning"
    return await _request("GET", path, token=token)


async def my_planning(token: str) -> dict[str, Any]:
    """The Student's Project's agenda: `items` and `weekly_slot`."""
    return await _request("GET", "/api/my-project/planning", token=token)


async def add_meeting(
    token: str, project_id: int, meeting: dict[str, Any]
) -> dict[str, Any]:
    return await _request(
        "POST", f"/api/projects/{project_id}/meetings", token=token, json=meeting
    )


async def update_meeting(
    token: str, meeting_id: int, meeting: dict[str, Any]
) -> dict[str, Any]:
    return await _request(
        "PUT", f"/api/meetings/{meeting_id}", token=token, json=meeting
    )


async def delete_meeting(token: str, meeting_id: int) -> None:
    await _request("DELETE", f"/api/meetings/{meeting_id}", token=token)


async def set_weekly_slot(
    token: str, project_id: int, slot: dict[str, Any]
) -> dict[str, Any]:
    """`slot`: weekday (0 = Monday), starts, ends ("HH:MM"), place."""
    return await _request(
        "PUT", f"/api/projects/{project_id}/weekly-slot", token=token, json=slot
    )


async def clear_weekly_slot(token: str, project_id: int) -> None:
    await _request("DELETE", f"/api/projects/{project_id}/weekly-slot", token=token)


async def skip_date(token: str, project_id: int, day: str) -> dict[str, Any]:
    """No weekly meeting on `day` (ISO date)."""
    return await _request(
        "POST", f"/api/projects/{project_id}/weekly-slot/skips/{day}", token=token
    )


async def unskip_date(token: str, project_id: int, day: str) -> dict[str, Any]:
    return await _request(
        "DELETE", f"/api/projects/{project_id}/weekly-slot/skips/{day}", token=token
    )


async def set_repo_name(
    token: str, project_id: int, name: str | None
) -> dict[str, Any]:
    """Choose the repository name (None: back to the suggested one)."""
    return await _request(
        "PUT",
        f"/api/projects/{project_id}/repo-name",
        token=token,
        json={"repo_name": name},
    )


async def repository_access(token: str, project_id: int) -> dict[str, Any]:
    """The repository's `repo_url` and `people` (name, role, github_username,
    status: has_access / invited / not_invited / no_username)."""
    return await _request("GET", f"/api/projects/{project_id}/github", token=token)


async def check_members(token: str, project_id: int) -> dict[str, Any]:
    """Bring the repository's access in line with the Project: invited, removed,
    updated, repo_gone and a `message`."""
    return await _request(
        "POST", f"/api/projects/{project_id}/github/check", token=token
    )


async def check_all_members(token: str) -> list[dict[str, Any]]:
    """Check every Active Project's repository: project_id, title, message."""
    return await _request(
        "POST", "/api/github/check-all", token=token, timeout=BULK_TIMEOUT
    )


async def my_repository(token: str) -> dict[str, Any]:
    """The Student's repository: repo_url, status (no_repository, no_username,
    not_invited, invited, has_access) and invitation_url."""
    return await _request("GET", "/api/my-project/github", token=token)


async def delete_project(token: str, project_id: int) -> None:
    await _request("DELETE", f"/api/projects/{project_id}", token=token)


async def archive_project(token: str, project_id: int) -> dict[str, Any]:
    return await _request("POST", f"/api/projects/{project_id}/archive", token=token)


async def restore_project(token: str, project_id: int) -> dict[str, Any]:
    return await _request("POST", f"/api/projects/{project_id}/restore", token=token)


async def get_project(token: str, project_id: int) -> dict[str, Any]:
    return await _request("GET", f"/api/projects/{project_id}", token=token)


async def upload_photo(
    token: str, project_id: int, name: str, data: bytes, content_type: str
) -> dict[str, Any]:
    return await _request(
        "PUT",
        f"/api/projects/{project_id}/photo",
        token=token,
        files={"photo": (name, data, content_type)},
    )


async def remove_photo(token: str, project_id: int) -> dict[str, Any]:
    return await _request("DELETE", f"/api/projects/{project_id}/photo", token=token)


async def project_photo(token: str, project_id: int) -> tuple[bytes, str]:
    """The photo's bytes and media type."""
    response = await _response("GET", f"/api/projects/{project_id}/photo", token=token)
    return response.content, response.headers["content-type"]


async def create_project(token: str, fields: dict[str, Any]) -> dict[str, Any]:
    """`fields`: title, description, product_owner_id, team_size_min/max."""
    return await _request("POST", "/api/projects", token=token, json=fields)


async def update_project(
    token: str, project_id: int, fields: dict[str, Any]
) -> dict[str, Any]:
    return await _request(
        "PUT", f"/api/projects/{project_id}", token=token, json=fields
    )


async def chat(token: str, project_id: int) -> dict[str, Any]:
    """A Project's Chat: project_id, title, read_only."""
    return await _request("GET", f"/api/projects/{project_id}/chat", token=token)


async def chat_messages(
    token: str, project_id: int, *, since: int | None = None
) -> list[dict[str, Any]]:
    """The newest messages, oldest first (id, author, body, files, created_at,
    mine, revision, edited, deleted, reply_to, can_edit, can_delete); with
    `since` (a revision): every message sent, edited or deleted after it."""
    query = f"?since={since}" if since is not None else ""
    return await _request(
        "GET", f"/api/projects/{project_id}/chat/messages{query}", token=token
    )


async def send_chat_message(
    token: str,
    project_id: int,
    body: str,
    files: list[tuple[str, bytes, str]] | None = None,
    reply_to_id: int | None = None,
) -> dict[str, Any]:
    """`files`: up to 5 (name, bytes, media type); `reply_to_id`: the message
    it answers."""
    data = {"body": body}
    if reply_to_id is not None:
        data["reply_to_id"] = str(reply_to_id)
    return await _request(
        "POST",
        f"/api/projects/{project_id}/chat/messages",
        token=token,
        data=data,
        files=[("files", file) for file in files or []],
        timeout=UPLOAD_TIMEOUT,
    )


async def chat_updates(token: str, project_id: int, since: int) -> dict[str, Any]:
    """What changed since revision `since`: messages, typing (first names) and
    reads (name, last_read_id of the other Chat people)."""
    return await _request(
        "GET", f"/api/projects/{project_id}/chat/updates?since={since}", token=token
    )


async def chat_typing(token: str, project_id: int) -> None:
    await _request("POST", f"/api/projects/{project_id}/chat/typing", token=token)


async def search_chat(
    token: str,
    project_id: int,
    text: str,
    *,
    author_id: int | None = None,
    files_only: bool = False,
) -> list[dict[str, Any]]:
    """Messages whose text or file names contain `text`, newest first."""
    params: dict[str, Any] = {"q": text, "files_only": str(files_only).lower()}
    if author_id is not None:
        params["from"] = author_id
    return await _request(
        "GET",
        f"/api/projects/{project_id}/chat/search?{urlencode(params)}",
        token=token,
    )


async def edit_chat_message(token: str, message_id: int, body: str) -> dict[str, Any]:
    return await _request(
        "PUT", f"/api/chat/messages/{message_id}", token=token, json={"body": body}
    )


async def add_chat_reaction(token: str, message_id: int, emoji: str) -> dict[str, Any]:
    """One of 👍 ❤️ 😂 😮 😢 🎉; returns the message with its reactions."""
    return await _request(
        "PUT", f"/api/chat/messages/{message_id}/reactions/{emoji}", token=token
    )


async def remove_chat_reaction(
    token: str, message_id: int, emoji: str
) -> dict[str, Any]:
    return await _request(
        "DELETE", f"/api/chat/messages/{message_id}/reactions/{emoji}", token=token
    )


async def delete_chat_message(token: str, message_id: int) -> None:
    await _request("DELETE", f"/api/chat/messages/{message_id}", token=token)


async def chat_file(token: str, file_id: int) -> httpx.Response:
    """A Chat photo or file: the backend's answer, with its headers."""
    return await _response("GET", f"/api/chat-files/{file_id}", token=token)


async def mark_chat_read(token: str, project_id: int, message_id: int) -> None:
    await _request(
        "POST",
        f"/api/projects/{project_id}/chat/read",
        token=token,
        json={"message_id": message_id},
    )


async def chats(token: str, *, mine: bool = False) -> list[dict[str, Any]]:
    """The Chats the User sees (with `mine`: only those where they are one of the
    Chat people): project_id, title, unread, mine."""
    query = "?mine=true" if mine else ""
    return await _request("GET", f"/api/chats{query}", token=token)


async def chat_unread(token: str) -> dict[str, Any]:
    """The badge: `count` of Unread messages in the User's own Chats, and
    `has_chat`."""
    return await _request("GET", "/api/chats/unread", token=token)


async def chat_people(token: str, project_id: int) -> list[dict[str, Any]]:
    """The Product Owner, the Members, then the Guests: id, name, kind."""
    return await _request("GET", f"/api/projects/{project_id}/chat/people", token=token)


async def chat_guest_candidates(token: str, project_id: int) -> list[dict[str, Any]]:
    """Active Users who could join the Chat as a Guest: id, name."""
    return await _request(
        "GET", f"/api/projects/{project_id}/chat/guests/candidates", token=token
    )


async def add_chat_guest(token: str, project_id: int, user_id: int) -> dict[str, Any]:
    return await _request(
        "POST",
        f"/api/projects/{project_id}/chat/guests",
        token=token,
        json={"user_id": user_id},
    )


async def remove_chat_guest(token: str, project_id: int, user_id: int) -> None:
    """Remove a Guest; with your own id, leave the Chat."""
    await _request(
        "DELETE", f"/api/projects/{project_id}/chat/guests/{user_id}", token=token
    )


async def leave_chat(token: str, project_id: int) -> None:
    """A Guest leaves the Chat."""
    await _request("POST", f"/api/projects/{project_id}/chat/leave", token=token)


async def social_settings(token: str) -> dict[str, Any]:
    """The social media settings (Superuser): upload_weekday (0 = Monday) and
    upload_time ("HH:MM"), both None until set; instagram_weekdays,
    instagram_times and fixed_hashtags; tiktok_weekdays, tiktok_times,
    slideshow_weekday/slideshow_time and slideshow_cutoff_weekday/
    slideshow_cutoff_time."""
    return await _request("GET", "/api/social/settings", token=token)


async def set_social_settings(token: str, body: dict[str, Any]) -> dict[str, Any]:
    return await _request("PUT", "/api/social/settings", token=token, json=body)


async def my_weekly_update(token: str) -> dict[str, Any] | None:
    """The Member's Project, the open Upload week's Weekly update (`current`,
    None until the Upload deadline is set) and the `earlier` ones; None
    without a Project."""
    return await _request("GET", "/api/my-weekly-update", token=token)


async def save_weekly_update(token: str, text: str) -> dict[str, Any]:
    return await _request(
        "PUT", "/api/my-weekly-update", token=token, json={"text": text}
    )


async def project_weekly_updates(token: str, project_id: int) -> list[dict[str, Any]]:
    """A Project's Weekly updates, newest first (Teachers and the Superuser)."""
    return await _request(
        "GET", f"/api/projects/{project_id}/weekly-updates", token=token
    )


async def upload_weekly_photo(
    token: str, name: str, data: bytes, content_type: str, *, consent: bool
) -> dict[str, Any]:
    """Add a photo to the team's open Weekly update; the same answer as
    my_weekly_update. Refused (with the reason) by the Quality check."""
    return await _request(
        "POST",
        "/api/my-weekly-update/photos",
        token=token,
        files={"photo": (name, data, content_type or "application/octet-stream")},
        data={"consent": "true" if consent else "false"},
        timeout=UPLOAD_TIMEOUT,
    )


async def remove_weekly_medium(token: str, medium_id: int) -> dict[str, Any]:
    return await _request(
        "DELETE", f"/api/my-weekly-update/media/{medium_id}", token=token
    )


async def weekly_medium(token: str, medium_id: int) -> httpx.Response:
    """A photo or video of a Weekly update: the backend's answer, with its headers."""
    return await _response("GET", f"/api/weekly-media/{medium_id}", token=token)


async def upload_weekly_video(
    token: str, path: Path, name: str, content_type: str, *, consent: bool
) -> dict[str, Any]:
    """Add the video in the file at `path` to the team's open Weekly update; the
    same answer as my_weekly_update, with the video still "processing"."""
    with path.open("rb") as video:
        return await _request(
            "POST",
            "/api/my-weekly-update/video",
            token=token,
            files={"video": (name, video, content_type or "video/mp4")},
            data={"consent": "true" if consent else "false"},
            timeout=VIDEO_TIMEOUT,
        )


async def social_storage(token: str) -> dict[str, Any]:
    """How full the disk with the media is: used_share (0-1) and warning (above
    80%). Teachers and the Superuser."""
    return await _request("GET", "/api/social/storage", token=token)


async def social_status(token: str) -> dict[str, Any]:
    """Whether the AI is configured (ai_configured); Superuser only."""
    return await _request("GET", "/api/social/status", token=token)


async def tiktok_status(token: str) -> dict[str, Any]:
    """The TikTok connection (Superuser): configured, connected, account_name,
    connected_at, expires_at, refresh_expires_at, error and connect_url
    (TikTok's login page)."""
    return await _request("GET", "/api/social/tiktok", token=token)


async def connect_tiktok(token: str, pasted: str) -> dict[str, Any]:
    """Connect the account with the address TikTok redirected to (or its
    code); the new status."""
    return await _request(
        "POST", "/api/social/tiktok/connect", token=token, json={"pasted": pasted}
    )


async def post_suggestions(token: str, *, mine: bool = False) -> list[dict[str, Any]]:
    """Every Post suggestion, newest Upload week first (Teachers, Superuser):
    project, closes_at, state ("generating", "waiting", "failed", …), title,
    caption, chosen and ranking (Media), why, attempts and last_error."""
    query = "?mine=true" if mine else ""
    return await _request("GET", f"/api/post-suggestions{query}", token=token)


async def edit_suggestion(
    token: str, suggestion_id: int, body: dict[str, Any]
) -> dict[str, Any]:
    """Save title, caption and chosen_medium_id (also to write a failed one)."""
    return await _request(
        "PUT", f"/api/post-suggestions/{suggestion_id}", token=token, json=body
    )


async def refuse_suggestion(
    token: str, suggestion_id: int, reason: str | None
) -> dict[str, Any]:
    return await _request(
        "POST",
        f"/api/post-suggestions/{suggestion_id}/refuse",
        token=token,
        json={"reason": reason},
    )


async def generate_suggestion(token: str, suggestion_id: int) -> dict[str, Any]:
    """Let the AI start over; it answers in the background (1-2 minutes)."""
    return await _request(
        "POST", f"/api/post-suggestions/{suggestion_id}/generate", token=token
    )


async def post_suggestion(
    token: str, suggestion_id: int, tiktok: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Accept it: it gets Instagram's next free Posting time (scheduled_for).
    `tiktok` (#147): also_on_tiktok, privacy_level, allow_comment, allow_duet
    and allow_stitch; its video then also gets TikTok's next free time."""
    return await _request(
        "POST",
        f"/api/post-suggestions/{suggestion_id}/post",
        token=token,
        json=tiktok,
    )


async def pull_back_tiktok(token: str, suggestion_id: int) -> dict[str, Any]:
    """Take the video out of TikTok's line; the Instagram post stays."""
    return await _request(
        "POST", f"/api/post-suggestions/{suggestion_id}/tiktok/pull-back", token=token
    )


async def mark_tiktok_posted(token: str, suggestion_id: int) -> dict[str, Any]:
    return await _request(
        "POST", f"/api/post-suggestions/{suggestion_id}/tiktok/posted", token=token
    )


async def latest_slideshow(token: str) -> dict[str, Any] | None:
    """The newest Weekly slideshow (#149), or None: id, closes_at, state
    ("generating", "waiting", "failed", "refused", "none"), title, caption,
    last_error, reviewed_by/at, refusal_reason, photos (project, medium) in
    order, and projects (project, photos) to swap with."""
    return await _request("GET", "/api/slideshows/latest", token=token)


async def edit_slideshow(
    token: str, slideshow_id: int, title: str, caption: str
) -> dict[str, Any]:
    return await _request(
        "PUT",
        f"/api/slideshows/{slideshow_id}",
        token=token,
        json={"title": title, "caption": caption},
    )


async def set_slideshow_photos(
    token: str, slideshow_id: int, medium_ids: list[int]
) -> dict[str, Any]:
    return await _request(
        "PUT",
        f"/api/slideshows/{slideshow_id}/photos",
        token=token,
        json={"medium_ids": medium_ids},
    )


async def generate_slideshow(token: str, slideshow_id: int) -> dict[str, Any]:
    return await _request(
        "POST", f"/api/slideshows/{slideshow_id}/generate", token=token
    )


async def refuse_slideshow(
    token: str, slideshow_id: int, reason: str | None
) -> dict[str, Any]:
    return await _request(
        "POST",
        f"/api/slideshows/{slideshow_id}/refuse",
        token=token,
        json={"reason": reason},
    )


async def post_slideshow(token: str, slideshow_id: int) -> dict[str, Any]:
    """Accept it (#150): it waits for its Posting time (scheduled_for), or
    goes out within a minute when that has passed."""
    return await _request("POST", f"/api/slideshows/{slideshow_id}/post", token=token)


async def pull_back_slideshow(token: str, slideshow_id: int) -> dict[str, Any]:
    return await _request(
        "POST", f"/api/slideshows/{slideshow_id}/pull-back", token=token
    )


async def mark_slideshow_posted(
    token: str, slideshow_id: int, song_checked: bool
) -> dict[str, Any]:
    """Posted in the TikTok app; refused without the Song check."""
    return await _request(
        "POST",
        f"/api/slideshows/{slideshow_id}/posted",
        token=token,
        json={"song_checked": song_checked},
    )


async def slideshow_lists(token: str) -> dict[str, Any]:
    """Slideshows to finish (in the TikTok inbox or to post by hand),
    Scheduled, and lately posted (#150)."""
    return await _request("GET", "/api/slideshows", token=token)


async def slideshow_zip(token: str, slideshow_id: int) -> httpx.Response:
    """The slideshow's photos in order as one zip: the backend's answer."""
    return await _response(
        "GET", f"/api/slideshows/{slideshow_id}/photos.zip", token=token
    )


async def tiktok_creator_info(token: str) -> dict[str, Any]:
    """What the TikTok account may post (Teachers, Superuser): connected,
    nickname, privacy_levels ({TikTok name: shown}), comment_disabled,
    duet_disabled, stitch_disabled and error."""
    return await _request("GET", "/api/social/tiktok/creator-info", token=token)


async def pull_back_suggestion(token: str, suggestion_id: int) -> dict[str, Any]:
    return await _request(
        "POST", f"/api/post-suggestions/{suggestion_id}/pull-back", token=token
    )


async def mark_posted(token: str, suggestion_id: int) -> dict[str, Any]:
    return await _request(
        "POST", f"/api/post-suggestions/{suggestion_id}/posted", token=token
    )


async def scheduled_posts(token: str) -> dict[str, Any]:
    """`to_post` (due, to publish by hand) and `scheduled` (the line)."""
    return await _request("GET", "/api/scheduled-posts", token=token)


# Demo tools (#181): only while the backend has DEMO_TOOLS=true.


async def demo_weekly_updates(token: str) -> list[dict[str, Any]] | None:
    """Weekly updates that can get their AI Post suggestion now (id, project,
    closes_at, photos, videos); None when the demo tools are off."""
    try:
        return await _request("GET", "/api/demo/weekly-updates", token=token)
    except ApiError as problem:
        if problem.status_code == 404:
            return None
        raise


async def demo_make_suggestion(token: str, update_id: int) -> dict[str, Any]:
    return await _request(
        "POST", f"/api/demo/weekly-updates/{update_id}/suggestion", token=token
    )


async def demo_publish_now(token: str, suggestion_id: int) -> None:
    await _response(
        "POST", f"/api/demo/post-suggestions/{suggestion_id}/publish-now", token=token
    )


# Clients (spec #132, #134)


async def clients(token: str) -> list[dict[str, Any]]:
    """The active Clients (id and name with Organisation), to add one."""
    return await _request("GET", "/api/clients", token=token)


async def add_client(token: str, project_id: int, client_id: int) -> dict[str, Any]:
    return await _request(
        "POST",
        f"/api/projects/{project_id}/clients",
        token=token,
        json={"client_id": client_id},
    )


async def remove_client(token: str, project_id: int, client_id: int) -> dict[str, Any]:
    return await _request(
        "DELETE", f"/api/projects/{project_id}/clients/{client_id}", token=token
    )


async def set_client_product_owner(
    token: str, project_id: int, client_id: int | None
) -> dict[str, Any]:
    """Give one Client the Client Product Owner label; None takes it away."""
    return await _request(
        "PUT",
        f"/api/projects/{project_id}/client-product-owner",
        token=token,
        json={"client_id": client_id},
    )


async def my_projects(token: str) -> list[dict[str, Any]]:
    """The Projects a Client follows (id, title, status, photo_version)."""
    return await _request("GET", "/api/my-projects", token=token)


async def followed_project(token: str, project_id: int) -> dict[str, Any]:
    """A followed Project, read-only, for its Client."""
    return await _request("GET", f"/api/my-projects/{project_id}", token=token)


async def followed_planning(token: str, project_id: int) -> dict[str, Any]:
    return await _request("GET", f"/api/my-projects/{project_id}/planning", token=token)


async def followed_weekly_updates(token: str, project_id: int) -> list[dict[str, Any]]:
    """A followed Project's Weekly updates (open week included), newest first."""
    return await _request(
        "GET", f"/api/my-projects/{project_id}/weekly-updates", token=token
    )
