import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import sessionmaker

from pmp_backend.api import (
    auth,
    chat,
    github,
    planning,
    programmes,
    projects,
    publish_links,
    social,
    students,
    top3,
    trello,
    users,
)
from pmp_backend.api import demo as demo_api
from pmp_backend.api import push as push_api
from pmp_backend.api import vives_login as vives_login_api
from pmp_backend.database import is_reachable, make_engine
from pmp_backend.errors import Conflict, Forbidden, NotFound, Refused, Unavailable
from pmp_backend.services import (
    daily_email,
    mail,
    posting,
    push,
    slideshows,
    suggestions,
)
from pmp_backend.services.auth import LoginGuard
from pmp_backend.services.chat import TypingBoard, clean_up_forever
from pmp_backend.services.github import HttpGitHub
from pmp_backend.services.instagram import HttpInstagram
from pmp_backend.services.post_ai import HttpLLM, is_configured
from pmp_backend.services.seeding import seed_starting_accounts
from pmp_backend.services.social import clean_up_forever as clean_up_media_forever
from pmp_backend.services.social import resume_processing
from pmp_backend.services.tiktok import HttpTikTok
from pmp_backend.services.trello import HttpTrello
from pmp_backend.services.vives_login import HttpOidc
from pmp_backend.settings import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url)
    make_session = sessionmaker(engine, expire_on_commit=False)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        with make_session() as session:
            seed_starting_accounts(session, settings.logins_file)
        # The 08:30 Daily email, only with a mailbox configured (spec #68).
        sender = None
        if mail.is_configured(settings):
            sender = asyncio.create_task(
                daily_email.run_forever(make_session, app.state.mailer, settings)
            )
        # Archived Projects' Chats are deleted 6 months after archiving (#98).
        cleaner = asyncio.create_task(
            clean_up_forever(make_session, settings.chat_files_dir)
        )
        # Videos a restart interrupted are processed again (#113).
        resumer = asyncio.create_task(
            asyncio.to_thread(
                resume_processing, make_session, settings.social_media_dir
            )
        )
        # Post suggestions at 07:00, a week after an Upload week (#114).
        writer = None
        if is_configured(settings):
            writer = asyncio.create_task(
                suggestions.run_forever(
                    make_session, app.state.llm, settings.social_media_dir
                )
            )
        # Scheduled posts move to To post today at their Posting time (#116).
        poster = asyncio.create_task(
            posting.run_forever(
                make_session,
                lambda: app.state.instagram,
                settings,
                tiktok_of=lambda: app.state.tiktok,
            )
        )
        # The Weekly slideshow at its cut-off, and its AI text (#149).
        slideshow_writer = asyncio.create_task(
            slideshows.run_forever(
                make_session,
                lambda: app.state.llm,
                lambda: app.state.tiktok,
                settings,
            )
        )
        # New TikTok alert states as Web Push (#171).
        alert_pusher = asyncio.create_task(
            push.run_forever(make_session, lambda: app.state.pusher)
        )
        # Never-posted Media go 4 months after their Upload week (#118).
        media_cleaner = asyncio.create_task(
            clean_up_media_forever(make_session, settings.social_media_dir)
        )
        yield
        for task in (
            sender,
            cleaner,
            resumer,
            writer,
            poster,
            media_cleaner,
            slideshow_writer,
            alert_pusher,
        ):
            if task is not None:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
        engine.dispose()

    app = FastAPI(title="VIVES Project Management Platform API", lifespan=lifespan)
    app.state.settings = settings
    app.state.sessionmaker = make_session
    app.state.login_guard = LoginGuard()
    # "Is typing…" in the Chats (in memory, like the LoginGuard).
    app.state.chat_typing = TypingBoard()
    # Tests replace it with testing.FakeGitHub.
    app.state.github = HttpGitHub(settings)
    # Tests replace it with testing.FakeTrello.
    app.state.trello = HttpTrello(settings)
    # Tests replace it with testing.FakeMailer.
    app.state.mailer = mail.SmtpMailer(settings)
    # The school's LLM (ADR 0009); tests replace it with testing.FakeLLM.
    app.state.llm = HttpLLM(settings)
    # Instagram as a Channel (#117); tests replace it with testing.FakeInstagram.
    app.state.instagram = HttpInstagram(settings)
    # TikTok as a Channel (spec #145); tests replace it with testing.FakeTikTok.
    app.state.tiktok = HttpTikTok(settings)
    # VIVES login's Authentik (ADR 0011); tests use testing.FakeAuthentik.
    app.state.oidc = HttpOidc()
    # Web Push (#171); tests replace it with testing.FakePusher.
    app.state.pusher = push.HttpPusher(settings)
    app.include_router(auth.router)
    app.include_router(vives_login_api.router)
    app.include_router(users.router)
    app.include_router(programmes.router)
    app.include_router(projects.router)
    app.include_router(students.router)
    app.include_router(top3.router)
    app.include_router(github.router)
    app.include_router(trello.router)
    app.include_router(planning.router)
    app.include_router(chat.router)
    app.include_router(push_api.router)
    app.include_router(social.router)
    # Publish links only once the VM is reachable from the internet (ADR 0010).
    if settings.public_media_url:
        app.include_router(publish_links.router)
    # Demo tools (#181), only while DEMO_TOOLS=true.
    if settings.demo_tools:
        app.include_router(demo_api.router)

    @app.exception_handler(Refused)
    def refused(request: Request, error: Refused) -> JSONResponse:
        # Services refuse with a message fit to show; only the status differs.
        if isinstance(error, NotFound):
            code = status.HTTP_404_NOT_FOUND
        elif isinstance(error, Forbidden):
            code = status.HTTP_403_FORBIDDEN
        elif isinstance(error, Conflict):
            code = status.HTTP_409_CONFLICT
        elif isinstance(error, Unavailable):
            code = status.HTTP_503_SERVICE_UNAVAILABLE
        else:
            code = status.HTTP_422_UNPROCESSABLE_CONTENT
        body = {"detail": str(error)}
        if error.code:
            body["code"] = error.code
        return JSONResponse(body, status_code=code)

    @app.get("/api/health")
    def health() -> JSONResponse:
        if is_reachable(engine):
            return JSONResponse({"status": "ok", "database": "ok"})
        return JSONResponse(
            {"status": "degraded", "database": "unreachable"}, status_code=503
        )

    return app
