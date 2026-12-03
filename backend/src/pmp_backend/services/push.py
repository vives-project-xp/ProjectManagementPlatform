"""Web Push (#171): Chat messages and TikTok alerts reach a browser even when
no tab of the site is open. Each browser that allowed notifications has a
PushSubscription; the push services (Google, Mozilla, Apple, Microsoft) take
the encrypted message to it. Without VAPID keys there is no push and the open
tabs show notifications as before (#148, #151)."""

import asyncio
import base64
import json
import logging
from collections.abc import Callable
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from pmp_backend.models import (
    ChatMention,
    ChatMessage,
    Project,
    PushSubscription,
    User,
)
from pmp_backend.settings import Settings

log = logging.getLogger(__name__)

SENT, GONE, FAILED = "sent", "gone", "failed"
# How often the TikTok alerts are looked at.
ALERT_SECONDS = 30
# A push not delivered within an hour is dropped by the push service.
TTL_SECONDS = 3600
TEXT_LENGTH = 100


class Pusher(Protocol):
    """Sends one push; tests use testing.FakePusher."""

    public_key: str | None

    def send(self, subscription: PushSubscription, payload: dict) -> str: ...


def _subject(settings: Settings) -> str:
    return settings.vapid_subject or settings.site_url


class HttpPusher:
    """Web Push over HTTPS with the server's VAPID keys (pywebpush)."""

    def __init__(self, settings: Settings) -> None:
        configured = settings.vapid_public_key and settings.vapid_private_key
        self.public_key = settings.vapid_public_key if configured else None
        self._private_key = settings.vapid_private_key
        self._subject = _subject(settings)

    def send(self, subscription: PushSubscription, payload: dict) -> str:
        if not self.public_key:
            return FAILED
        from pywebpush import WebPushException, webpush

        try:
            webpush(
                {
                    "endpoint": subscription.endpoint,
                    "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth},
                },
                data=json.dumps(payload),
                vapid_private_key=self._private_key,
                vapid_claims={"sub": self._subject},
                ttl=TTL_SECONDS,
                timeout=10,
            )
        except WebPushException as error:
            status = error.response.status_code if error.response is not None else None
            if status in (404, 410):
                return GONE
            log.warning("A Web Push failed (%s)", status or error)
            return FAILED
        except Exception as error:  # network trouble: try again next time
            log.warning("A Web Push failed (%s)", type(error).__name__)
            return FAILED
        return SENT


def new_keys() -> tuple[str, str]:
    """A fresh VAPID key pair (public, private), base64url as browsers and
    pywebpush expect them."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    key = ec.generate_private_key(ec.SECP256R1())
    public = key.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    private = key.private_numbers().private_value.to_bytes(32, "big")
    return b64(public), b64(private)


# Subscriptions


def subscribe(
    session: Session, user: User, endpoint: str, p256dh: str, auth: str
) -> None:
    """This browser now gets the User's pushes (a browser that another User
    used before is moved over: the last one logged in gets them)."""
    found = session.scalar(
        select(PushSubscription).where(PushSubscription.endpoint == endpoint)
    )
    if found is None:
        found = PushSubscription(endpoint=endpoint)
        session.add(found)
    found.user_id, found.p256dh, found.auth = user.id, p256dh, auth
    session.commit()


def unsubscribe(session: Session, user: User, endpoint: str) -> None:
    """This browser stops getting the User's pushes (logging out)."""
    found = session.scalar(
        select(PushSubscription).where(
            PushSubscription.endpoint == endpoint, PushSubscription.user_id == user.id
        )
    )
    if found is not None:
        session.delete(found)
        session.commit()


def send_to(session: Session, pusher: Pusher, users: list[User], payload: dict) -> int:
    """Push to every browser of these Users; the ones the push service says
    are gone are forgotten. How many went out."""
    if not pusher.public_key or not users:
        return 0
    found = session.scalars(
        select(PushSubscription).where(
            PushSubscription.user_id.in_([user.id for user in users])
        )
    ).all()
    sent = 0
    for subscription in found:
        outcome = pusher.send(subscription, payload)
        if outcome == GONE:
            session.delete(subscription)
        sent += outcome == SENT
    session.commit()
    return sent


# What is pushed


def chat_message(session: Session, pusher: Pusher, message_id: int) -> int:
    """A new Chat message to the Chat people who get notifications for it:
    the same as the open tabs' (#148), never the author."""
    from pmp_backend.services import chat

    message = session.get(ChatMessage, message_id)
    if message is None or message.deleted_at is not None:
        return 0
    project = session.get(Project, message.project_id)
    mentioned = set(
        session.scalars(
            select(ChatMention.user_id).where(ChatMention.message_id == message.id)
        )
    )
    author = message.author.display_name if message.author else "Deleted user"
    text = (message.body.strip() or "Sent a file.")[:TEXT_LENGTH]
    sent = 0
    for person in chat.chat_people_of(session, project):
        user = person.user
        if user.id == message.author_id or not user.is_active:
            continue
        if not user.chat_notifications:
            continue
        sent += send_to(
            session,
            pusher,
            [user],
            {
                "title": f"{author} in {project.title}",
                "body": ("@ " if user.id in mentioned else "") + text,
                "url": f"/chats/{project.id}",
                "tag": f"pmp-chat-{message.id}",
                "chat": project.id,
            },
        )
    return sent


def tiktok_alerts(session: Session, pusher: Pusher) -> int:
    """Every Weekly slideshow whose alert state hasn't been pushed yet: to
    every Teacher and the Superuser with TikTok alerts on, once per state."""
    from pmp_backend.models import WeeklySlideshow
    from pmp_backend.services import slideshows

    if not pusher.public_key:
        return 0
    waiting = session.scalars(
        select(WeeklySlideshow).where(WeeklySlideshow.state.in_(slideshows.ALERTS))
    ).all()
    sent = 0
    for slideshow in waiting:
        if slideshow.pushed_state == slideshow.state:
            continue
        text, url = slideshows.ALERTS[slideshow.state]
        staff = session.scalars(
            select(User).where(
                User.role.in_(slideshows.STAFF),
                User.is_active.is_(True),
                User.tiktok_alerts.is_(True),
            )
        ).all()
        sent += send_to(
            session,
            pusher,
            list(staff),
            {
                "title": "TikTok",
                "body": text,
                "url": url,
                "tag": f"pmp-tiktok-{slideshow.id}:{slideshow.state}",
            },
        )
        slideshow.pushed_state = slideshow.state
        session.commit()
    return sent


def test(session: Session, pusher: Pusher, user: User) -> int:
    """My account's test notification, to every browser of the User."""
    return send_to(
        session,
        pusher,
        [user],
        {
            "title": "Project Management Platform",
            "body": "Test notification: this browser gets the platform's pushes.",
            "url": "/account",
            "tag": "pmp-test",
        },
    )


def in_background(
    make_session: Callable[[], Session], pusher: Pusher, message_id: int
) -> None:
    """Pushes a new Chat message after the answer was sent: a failing push
    service never slows down or breaks sending a message."""
    try:
        with make_session() as session:
            chat_message(session, pusher, message_id)
    except Exception:
        log.exception("Pushing Chat message %s failed", message_id)


async def run_forever(make_session: Callable[[], Session], pusher_of) -> None:
    """Every 30 seconds: push new TikTok alert states."""

    def run() -> None:
        with make_session() as session:
            tiktok_alerts(session, pusher_of())

    while True:
        try:
            await asyncio.to_thread(run)
        except Exception:
            log.exception("Pushing TikTok alerts failed")
        await asyncio.sleep(ALERT_SECONDS)
