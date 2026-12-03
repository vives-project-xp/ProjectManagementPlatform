"""Start the real frontend for the promo video on a port of its own.

The same as frontend/src/pmp_frontend/main.py, which always takes port 8080.
"""

import os

from nicegui import ui

from pmp_frontend.pages import register_pages
from pmp_frontend.settings import Settings
from pmp_frontend.theme import STATIC_DIR, register_static_files

settings = Settings()
register_static_files()
register_pages()

ui.run(
    host="127.0.0.1",
    port=int(os.environ["PROMO_FRONTEND_PORT"]),
    title="Project Management Platform | VIVES",
    favicon=STATIC_DIR / "favicon.ico",
    reload=False,
    show=False,
    storage_secret=settings.storage_secret,
    session_middleware_kwargs={"https_only": False, "same_site": "lax"},
)
