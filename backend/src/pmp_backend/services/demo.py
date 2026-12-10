"""Demo tools (#181), only while DEMO_TOOLS=true: show the whole social-media
flow on demand. A Weekly update gets its AI Post suggestion now instead of a
week after its Upload week, and a Scheduled post is published now instead of
at its Posting time. Temporary: switch DEMO_TOOLS off after the demo."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from pmp_backend.domain import ProjectStatus
from pmp_backend.errors import Conflict, NotFound
from pmp_backend.models import (
    PostSuggestion,
    Project,
    TikTokPost,
    WeeklyUpdate,
)
from pmp_backend.services.suggestions import _usable


class DemoError(Conflict):
    pass


def without_suggestion(session: Session) -> list[tuple[WeeklyUpdate, Project]]:
    """Weekly updates of Active Projects with a usable photo or video and no
    Post suggestion yet, newest first."""
    rows = session.execute(
        select(WeeklyUpdate, Project)
        .join(Project, Project.id == WeeklyUpdate.project_id)
        .outerjoin(PostSuggestion, PostSuggestion.weekly_update_id == WeeklyUpdate.id)
        .where(
            Project.status == ProjectStatus.ACTIVE.value,
            PostSuggestion.id.is_(None),
        )
        .order_by(WeeklyUpdate.closes_at.desc(), Project.title)
    ).all()
    return [(update, project) for update, project in rows if _usable(update)]


def counts(update: WeeklyUpdate) -> tuple[int, int]:
    """How many usable photos and videos."""
    usable = _usable(update)
    return (
        sum(1 for m in usable if m.kind == "photo"),
        sum(1 for m in usable if m.kind == "video"),
    )


def make_suggestion(session: Session, update_id: int) -> int:
    """Start the AI Post suggestion for a Weekly update now; its id."""
    update = session.scalar(
        select(WeeklyUpdate)
        .where(WeeklyUpdate.id == update_id)
        .with_for_update(of=WeeklyUpdate)
    )
    if update is None:
        raise NotFound("Weekly update not found.")
    project = session.get(Project, update.project_id)
    if project.status != ProjectStatus.ACTIVE.value:
        raise DemoError("Only an Active Project's Weekly update.")
    already = session.scalar(
        select(PostSuggestion.id).where(PostSuggestion.weekly_update_id == update.id)
    )
    if already is not None:
        raise DemoError("This Weekly update already has a Post suggestion.")
    if not _usable(update):
        raise DemoError("This Weekly update has no usable photo or video yet.")
    suggestion = PostSuggestion(weekly_update_id=update.id, ranking=[])
    session.add(suggestion)
    session.commit()
    return suggestion.id


def publish_now(session: Session, suggestion_id: int) -> None:
    """Give a Scheduled post (and its Scheduled TikTok video) the Posting time
    now: the publishing job takes it within a minute."""
    suggestion = session.scalar(
        select(PostSuggestion)
        .where(PostSuggestion.id == suggestion_id)
        .with_for_update(of=PostSuggestion)
    )
    if suggestion is None:
        raise NotFound("Post suggestion not found.")
    tiktok = session.scalar(
        select(TikTokPost)
        .where(
            TikTokPost.suggestion_id == suggestion.id,
            TikTokPost.state == "scheduled",
        )
        .with_for_update(of=TikTokPost)
    )
    if suggestion.state != "scheduled" and tiktok is None:
        raise DemoError("Only a Scheduled post can be published now.")
    now = session.scalar(select(func.now()))
    if suggestion.state == "scheduled":
        suggestion.scheduled_for = now
    if tiktok is not None:
        tiktok.scheduled_for = now
    session.commit()
