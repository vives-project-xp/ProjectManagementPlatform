"""Web Push (#171): the server's public key, and this browser's subscription."""

from fastapi import APIRouter, Request, status
from pydantic import BaseModel, Field

from pmp_backend.api.deps import CurrentUserDep, SessionDep
from pmp_backend.services import push

router = APIRouter(prefix="/api/push", tags=["push"])


class KeyOut(BaseModel):
    # None: Web Push isn't set up on the server (no VAPID keys).
    public_key: str | None


class SubscriptionIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000)
    p256dh: str = Field(min_length=10, max_length=200)
    auth: str = Field(min_length=4, max_length=100)


class EndpointIn(BaseModel):
    endpoint: str = Field(max_length=2000)


class SentOut(BaseModel):
    sent: int


@router.get("/key")
def key(request: Request, _: CurrentUserDep) -> KeyOut:
    return KeyOut(public_key=request.app.state.pusher.public_key)


@router.post("/subscriptions", status_code=status.HTTP_204_NO_CONTENT)
def subscribe(body: SubscriptionIn, session: SessionDep, user: CurrentUserDep) -> None:
    """This browser gets the User's pushes from now on."""
    push.subscribe(session, user, body.endpoint, body.p256dh, body.auth)


@router.post("/subscriptions/remove", status_code=status.HTTP_204_NO_CONTENT)
def unsubscribe(body: EndpointIn, session: SessionDep, user: CurrentUserDep) -> None:
    """This browser stops getting the User's pushes (logging out)."""
    push.unsubscribe(session, user, body.endpoint)


@router.post("/test")
def test(request: Request, session: SessionDep, user: CurrentUserDep) -> SentOut:
    """A test push to every browser of the User (My account)."""
    return SentOut(sent=push.test(session, request.app.state.pusher, user))
