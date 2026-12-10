"""Every API route needs a logged-in User, except the few that can't (R34)."""

import importlib

import pytest

ROUTERS = [
    "auth",
    "vives_login",
    "users",
    "projects",
    "students",
    "top3",
    "github",
    "trello",
    "planning",
    "chat",
    "push",
    "social",
    "publish_links",
    "demo",
]
# Before logging in, or fetched by TikTok/Instagram with a short-lived code.
PUBLIC = {
    ("POST", "/api/auth/login"),
    ("GET", "/api/auth/vives/start"),
    ("POST", "/api/auth/vives"),
    ("POST", "/api/auth/break-glass"),
    ("GET", "/social/{code}"),
}
LOGGED_IN = {"current_user", "current_user_allowing_temporary_password"}


def _calls(dependant) -> set[str]:
    found = set()
    for dependency in dependant.dependencies:
        found.add(getattr(dependency.call, "__name__", ""))
        found |= _calls(dependency)
    return found


def _routes():
    for name in ROUTERS:
        module = importlib.import_module(f"pmp_backend.api.{name}")
        for route in module.router.routes:
            for method in route.methods:
                yield method, route.path, route


@pytest.mark.parametrize(
    ("method", "path", "route"),
    list(_routes()),
    ids=[f"{m} {p}" for m, p, _ in _routes()],
)
def test_the_route_needs_a_login(method, path, route):
    if (method, path) in PUBLIC:
        return
    assert _calls(route.dependant) & LOGGED_IN, f"{method} {path} has no login check"
