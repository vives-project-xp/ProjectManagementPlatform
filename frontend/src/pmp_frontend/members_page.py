"""The Members screen: every Student and their Project, to complete the teams
(Teachers and the Superuser; read-only)."""

from typing import Any

from nicegui import ui

from pmp_frontend import api
from pmp_frontend.shell import role_page, token

COLUMNS = [
    {
        "name": "name",
        "label": "Name",
        "field": "name",
        "sortable": True,
        "align": "left",
    },
    {"name": "project", "label": "Project", "field": "project", "align": "left"},
]


def _row(student: dict[str, Any]) -> dict[str, Any]:
    suffix = "" if student["is_active"] else " (deactivated)"
    project = student["project"]
    return {
        "id": student["id"],
        "name": f"{student['name']}{suffix}",
        "project": project["title"] if project else "No Project yet",
    }


def register() -> None:
    @role_page("/members", "Members", {"superuser", "teacher"})
    async def members_page(user: api.CurrentUser) -> None:
        async def refresh() -> None:
            found = await api.students(token(), without_project=without_project.value)
            table.rows = [_row(student) for student in found]

        ui.label("Members").classes("text-h4")
        with ui.row().classes("items-center gap-4"):
            without_project = ui.checkbox("No Project yet", on_change=refresh)
            without_project.mark("without-project")
        table = ui.table(columns=COLUMNS, rows=[], row_key="id").classes("w-full")
        table.mark("students")
        await refresh()
