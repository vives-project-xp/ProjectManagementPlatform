"""While the backend restarts (a Deploy), pages wait instead of showing the
password login, and you come back where you were, still logged in."""

import sys

from nicegui.testing import User

from tests.conftest import ready_to_work

UPDATING = "The platform is being updated"


async def test_the_login_page_waits_while_the_backend_is_down(user: User, monkeypatch):
    api = sys.modules["pmp_frontend.api"]

    async def unreachable():
        return None

    monkeypatch.setattr(api, "vives_start", unreachable)

    await user.open("/login")

    await user.should_see(UPDATING, retries=30)
    await user.should_not_see(marker="password")


async def test_after_the_update_you_return_to_your_page(user: User, monkeypatch):
    await ready_to_work(user, "teacher")
    api = sys.modules["pmp_frontend.api"]
    real_me, real_start = api.me, api.vives_start
    down = {"on": True}

    async def me(token):
        if down["on"]:
            raise api.ApiError(503, "The backend can't be reached.")
        return await real_me(token)

    async def vives_start():
        return None if down["on"] else await real_start()

    monkeypatch.setattr(api, "me", me)
    monkeypatch.setattr(api, "vives_start", vives_start)

    await user.open("/planning")
    await user.should_see(UPDATING, retries=30)
    down["on"] = False

    await user.should_see(marker="only-mine", retries=100)
