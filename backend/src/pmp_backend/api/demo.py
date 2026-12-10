"""Demo tools (#181): mounted only while DEMO_TOOLS=true, so without it these
routes don't exist."""

from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Request, status
from pydantic import BaseModel

from pmp_backend.api.deps import SessionDep, SettingsDep, TeacherOrSuperuserDep
from pmp_backend.api.schemas import ProjectRefOut
from pmp_backend.services import demo, slideshows, suggestions

router = APIRouter(prefix="/api/demo", tags=["demo"])


class DemoUpdateOut(BaseModel):
    id: int
    project: ProjectRefOut
    closes_at: datetime
    photos: int
    videos: int


class MadeOut(BaseModel):
    id: int


@router.get("/weekly-updates")
def weekly_updates(
    session: SessionDep, staff: TeacherOrSuperuserDep
) -> list[DemoUpdateOut]:
    """Weekly updates that could get a Post suggestion now."""
    found = []
    for update, project in demo.without_suggestion(session):
        photos, videos = demo.counts(update)
        found.append(
            DemoUpdateOut(
                id=update.id,
                project=ProjectRefOut(id=project.id, title=project.title),
                closes_at=update.closes_at,
                photos=photos,
                videos=videos,
            )
        )
    return found


@router.post(
    "/weekly-updates/{update_id}/suggestion", status_code=status.HTTP_201_CREATED
)
def make_suggestion(
    update_id: int,
    request: Request,
    background: BackgroundTasks,
    session: SessionDep,
    settings: SettingsDep,
    staff: TeacherOrSuperuserDep,
) -> MadeOut:
    """The AI starts on it right away; the answer comes in the background."""
    suggestion_id = demo.make_suggestion(session, update_id)
    background.add_task(
        suggestions.attempt_now,
        request.app.state.sessionmaker,
        request.app.state.llm,
        settings.social_media_dir,
        suggestion_id,
    )
    return MadeOut(id=suggestion_id)


@router.post(
    "/post-suggestions/{suggestion_id}/publish-now",
    status_code=status.HTTP_204_NO_CONTENT,
)
def publish_now(
    suggestion_id: int, session: SessionDep, staff: TeacherOrSuperuserDep
) -> None:
    """The publishing job takes it within a minute."""
    demo.publish_now(session, suggestion_id)


def _write_slideshow(make_session, llm, slideshow_id: int) -> None:
    with make_session() as session:
        slideshows.attempt(
            session, llm, slideshow_id, datetime.now(slideshows.BRUSSELS)
        )


@router.post("/slideshow", status_code=status.HTTP_201_CREATED)
def make_slideshow(
    request: Request,
    background: BackgroundTasks,
    session: SessionDep,
    staff: TeacherOrSuperuserDep,
) -> MadeOut:
    """This week's Weekly slideshow now; the AI writes its text in the
    background."""
    slideshow_id = demo.make_slideshow(session)
    background.add_task(
        _write_slideshow,
        request.app.state.sessionmaker,
        request.app.state.llm,
        slideshow_id,
    )
    return MadeOut(id=slideshow_id)


@router.post(
    "/slideshows/{slideshow_id}/publish-now", status_code=status.HTTP_204_NO_CONTENT
)
def publish_slideshow_now(
    slideshow_id: int, session: SessionDep, staff: TeacherOrSuperuserDep
) -> None:
    """The publishing job sends it to the TikTok inbox within a minute."""
    demo.publish_slideshow_now(session, slideshow_id)
