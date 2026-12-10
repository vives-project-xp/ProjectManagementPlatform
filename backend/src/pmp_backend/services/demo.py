"""Demo tools (#181), only while DEMO_TOOLS=true: show the whole social-media
flow on demand. A Weekly update gets its AI Post suggestion now instead of a
week after its Upload week, and a Scheduled post is published now instead of
at its Posting time; the Weekly slideshow is put together now instead of at
the Slideshow cut-off, and sent to the TikTok inbox now. Temporary: switch
DEMO_TOOLS off after the demo."""

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from pmp_backend.domain import ProjectStatus
from pmp_backend.errors import Conflict, NotFound
from pmp_backend.models import (
    PostSuggestion,
    Project,
    TikTokPost,
    WeeklySlideshow,
    WeeklyUpdate,
)
from pmp_backend.services import slideshows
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


ON_ITS_WAY = "It is already on its way: give it a minute."


def _on_its_way(scheduled_for, retry_at, now) -> bool:
    """Its Posting time has come and no failed try waits for a retry: the
    publishing job takes it within a minute, so Send now again does nothing.
    After a failure (a retry waiting) it may be sent now again."""
    return scheduled_for is not None and scheduled_for <= now and retry_at is None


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
    instagram_due = suggestion.state == "scheduled" and _on_its_way(
        suggestion.scheduled_for, suggestion.publish_retry_at, now
    )
    tiktok_due = tiktok is None or _on_its_way(
        tiktok.scheduled_for, tiktok.retry_at, now
    )
    if (suggestion.state != "scheduled" or instagram_due) and tiktok_due:
        raise DemoError(ON_ITS_WAY)
    if suggestion.state == "scheduled":
        suggestion.scheduled_for = now
    if tiktok is not None:
        tiktok.scheduled_for = now
    session.commit()


# The Weekly slideshow (the slideshow demo button)

# A slideshow in these states may be put together again.
REPLACEABLE = (*slideshows.STILL_IN_REVIEW, "none", "refused", "dropped")


def make_slideshow(session: Session) -> int:
    """Put together the Weekly slideshow of the latest Upload week with a
    Posted suggestion now, without waiting for the Slideshow cut-off; one of
    that week still in Review is put together again. Its id."""
    week = session.scalar(
        select(WeeklyUpdate.closes_at)
        .join(PostSuggestion, PostSuggestion.weekly_update_id == WeeklyUpdate.id)
        .where(PostSuggestion.state.in_(slideshows.POSTED))
        .order_by(WeeklyUpdate.closes_at.desc())
        .limit(1)
    )
    if week is None:
        raise DemoError("No Post suggestion was Posted yet: Post one first.")
    existing = session.scalar(
        select(WeeklySlideshow)
        .where(WeeklySlideshow.closes_at == week)
        .with_for_update(of=WeeklySlideshow)
    )
    if existing is not None:
        if existing.state not in REPLACEABLE:
            raise DemoError("This week's slideshow was already Posted.")
        session.execute(
            delete(WeeklySlideshow).where(WeeklySlideshow.id == existing.id)
        )
        session.flush()
    slideshow_id = slideshows.build_for(session, week)
    if slideshow_id is None:
        raise DemoError("The slideshow is being put together already.")
    return slideshow_id


def publish_slideshow_now(session: Session, slideshow_id: int) -> None:
    """Give a Posted (Scheduled) slideshow the Posting time now: it goes to
    the TikTok inbox within a minute."""
    slideshow = session.scalar(
        select(WeeklySlideshow)
        .where(WeeklySlideshow.id == slideshow_id)
        .with_for_update(of=WeeklySlideshow)
    )
    if slideshow is None:
        raise NotFound("Weekly slideshow not found.")
    if slideshow.state != "scheduled":
        raise DemoError("Only a Posted (Scheduled) slideshow can be sent now.")
    now = session.scalar(select(func.now()))
    if _on_its_way(slideshow.scheduled_for, slideshow.publish_retry_at, now):
        raise DemoError(ON_ITS_WAY)
    slideshow.scheduled_for = now
    slideshow.publish_retry_at = None
    session.commit()
