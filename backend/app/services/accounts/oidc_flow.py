"""A round trip to the sign-in provider, kept by the browser that makes it (plan 06_oidcAccess of release 1.5).

Nothing stays in the process: what the return must be compared with travels in the cookie ``oidc_flow``, signed here for
that purpose alone, so any worker can finish a round another one began and the cookie is never a session. It is signed, not
encrypted: its own browser could read it, a script cannot (HttpOnly).

A round lasts ``FLOW_TTL``, written inside. The browser keeps the cookie longer, so who comes back late is told so.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import timedelta
from typing import Any, Literal, get_args

from backend.app.config import API_V1_PREFIX
from backend.app.services.accounts import auth_service
from backend.app.services.accounts.oidc_client import OidcProtocolError, new_secret

FLOW_COOKIE = "oidc_flow"
FLOW_COOKIE_PATH = f"{API_V1_PREFIX}/auth/oidc"
FLOW_COOKIE_SECONDS = 60 * 60
FLOW_TTL = timedelta(minutes=10)
_PURPOSE = "oidc_flow"

#: Where a sign-in lands without a page to go back to, as the login page does.
DEFAULT_LANDING = "/dashboard"
#: A longer page, as the cookie writes it, is not kept: a browser drops a cookie over 4 KB without a word.
_LANDING_MAX_LENGTH = 1000

#: What a round is for: come in, open the account of an invitation, link the account signed in, take its address from the
#: provider, or link the account of an administrator's reset link.
FlowKind = Literal["login", "invite", "link", "sync", "reset_link"]
#: The rounds that begin and end on a page of somebody signed in; the others end on the login page when they fail.
FROM_PROFILE: frozenset[FlowKind] = frozenset({"link", "sync"})


class FlowExpiredError(Exception):
    """There is no round to finish: too late (``flow`` is the round that was), or its cookie did not come back."""

    def __init__(self, flow: Flow | None = None):
        super().__init__("no round to finish")
        self.flow = flow


@dataclass(frozen=True)
class Flow:
    """What the return is compared with, and what the round is for: a round of Profile names the account and the session that
    began it, one of a link carries its token."""

    kind: FlowKind
    issuer: str
    landing: str
    invite_token: str | None = field(default=None, repr=False)
    reset_token: str | None = field(default=None, repr=False)
    user_id: int | None = None
    session_version: int | None = None
    state: str = field(default_factory=new_secret, repr=False)
    nonce: str = field(default_factory=new_secret, repr=False)
    verifier: str = field(default_factory=new_secret, repr=False)


def pack(flow: Flow) -> str:
    """The cookie's value."""
    return auth_service.create_purpose_token(_PURPOSE, {"flow": asdict(flow)}, FLOW_TTL)


def unpack(value: str | None) -> Flow:
    """The round of a cookie. ``FlowExpiredError`` without one or past its time, ``OidcProtocolError`` for one not signed here."""
    if not value:
        raise FlowExpiredError()
    try:
        claims = auth_service.read_purpose_token(_PURPOSE, value)
    except auth_service.PurposeTokenExpiredError as exc:
        raise FlowExpiredError(_read(exc.claims)) from None
    if claims is None:
        raise OidcProtocolError("flow cookie: not signed by this server, or since its secret changed")
    return _read(claims)


def _read(claims: dict[str, Any]) -> Flow:
    try:
        flow = Flow(**claims["flow"])
    except (KeyError, TypeError) as exc:
        raise OidcProtocolError("flow cookie: written by another version") from exc
    if flow.kind not in get_args(FlowKind):
        raise OidcProtocolError("flow cookie: a kind of round this version does not know")
    return flow


def safe_landing(value: str | None, default: str = DEFAULT_LANDING) -> str:
    """``value`` when it is a page of this app, else ``default``: the rule of the frontend's ``safeInternalPath``.

    One leading ``/``, no ``\\``, no control character: a browser reads ``/\\host`` and ``/<tab>/host`` as another site.
    """
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value or any(ord(character) < 0x20 or ord(character) == 0x7F for character in value):
        return default
    return value if len(json.dumps(value)) <= _LANDING_MAX_LENGTH else default
