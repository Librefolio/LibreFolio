"""What LibreFolio asks a sign-in provider and what it believes of the answer (lot OD-2, plan 06_oidcAccess of release 1.5).

The provider here is an ``httpx.MockTransport`` with keys made by the test: no server, no network, no database. Pinned:

1. **Discovery.** Read from the issuer's well-known address, for 30 seconds; its ``issuer`` is the configured one to the
   character. A redirect, an answer too long, an endpoint that is not https, a slow provider: refused, within 5 seconds.
2. **The address the browser goes to**: PKCE ``S256``, ``state``, ``nonce``, the return address from
   ``LIBREFOLIO_PUBLIC_URL`` alone.
3. **The code.** Exchanged with the PKCE secret and the client's way of presenting itself.
4. **The ticket (ID token).** Signature with the provider's keys and an algorithm of our own list, ``iss``, ``aud``,
   ``azp``, times, ``nonce``, ``sub``. Anything else is the same error, and its text holds no claim.
5. **What the ticket lacks** is read from ``userinfo``, of the same person or not at all.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa

from backend.app.config.oidc import OidcConfig
from backend.app.services.accounts import oidc_client
from backend.app.services.accounts.oidc_client import OidcProtocolError, OidcUnavailableError
from backend.app.utils.datetime_utils import utcnow

ISSUER = "https://auth.casa.example"
CLIENT = "librefolio"
SECRET = "s3cret:with/odd chars"
NONCE = "nonce-of-this-round"
SUBJECT = "7f3a-subject"
EMAIL = "carla@casa.example"

RSA_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_RSA_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
EC_KEY = ec.generate_private_key(ec.SECP256R1())
ED_KEY = ed25519.Ed25519PrivateKey.generate()


def _jwk(key: Any, algorithm: str, **extra: str) -> dict[str, Any]:
    data = json.loads(jwt.get_algorithm_by_name(algorithm).to_jwk(key.public_key()))
    return {key: value for key, value in data.items() if key != "key_ops"} | extra


@dataclass
class FakeProvider:
    """The provider's four answers, each a value a test replaces, and what it was asked."""

    document: dict[str, Any] = field(
        default_factory=lambda: {
            "issuer": ISSUER,
            "authorization_endpoint": f"{ISSUER}/authorize",
            "token_endpoint": f"{ISSUER}/token",
            "jwks_uri": f"{ISSUER}/jwks",
            "userinfo_endpoint": f"{ISSUER}/userinfo",
        }
    )
    keys: list[dict[str, Any]] = field(default_factory=lambda: [_jwk(RSA_KEY, "RS256", kid="k1", use="sig")])
    token: dict[str, Any] = field(default_factory=dict)
    userinfo: dict[str, Any] = field(default_factory=dict)
    overrides: dict[str, Callable[[httpx.Request], Any]] = field(default_factory=dict)
    asked: list[httpx.Request] = field(default_factory=list)

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        self.asked.append(request)
        path = request.url.path
        if path in self.overrides:
            answer = self.overrides[path](request)
            return await answer if asyncio.iscoroutine(answer) else answer
        body = {"/.well-known/openid-configuration": self.document, "/jwks": {"keys": self.keys}, "/token": self.token, "/userinfo": self.userinfo}[path]
        return httpx.Response(200, json=body)

    def count(self, path: str) -> int:
        return sum(request.url.path == path for request in self.asked)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.startswith("LIBREFOLIO_OIDC_") or name == "LIBREFOLIO_TEST_LANE_ID":
            monkeypatch.delenv(name)
    monkeypatch.setenv("LIBREFOLIO_PUBLIC_URL", "https://soldi.casa.example")
    oidc_client.forget_providers()


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> FakeProvider:
    fake = FakeProvider()
    monkeypatch.setattr(oidc_client, "http_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake)))
    return fake


def _config(**changes: Any) -> OidcConfig:
    values: dict[str, Any] = {"issuer": ISSUER, "client_id": CLIENT, "client_secret": None, "scopes": ("openid", "email", "profile"), "button_label": "SSO", "groups_claim": "groups", "allowed_group": None}
    return OidcConfig(**(values | changes))


def _claims(**changes: Any) -> dict[str, Any]:
    """The claims of a good ticket, changed; a ``timedelta`` is that long from now, read when the test runs and not when pytest collects the file."""
    now = utcnow()
    changes = {key: now + value if isinstance(value, timedelta) else value for key, value in changes.items()}
    claims = {"iss": ISSUER, "aud": CLIENT, "sub": SUBJECT, "iat": now, "exp": now + timedelta(minutes=5), "nonce": NONCE, "email": EMAIL, "email_verified": True, "preferred_username": "carla"}
    return {key: value for key, value in (claims | changes).items() if value is not None}


def _ticket(claims: dict[str, Any] | None = None, *, key: Any = RSA_KEY, algorithm: str = "RS256", kid: str | None = "k1") -> str:
    return jwt.encode(claims or _claims(), key, algorithm=algorithm, headers={"kid": kid} if kid else None)


async def _identify(config: OidcConfig | None = None) -> oidc_client.Identity:
    config = config or _config()
    return await oidc_client.identify(config, await oidc_client.discover(config), code="the-code", verifier="the-verifier", nonce=NONCE)


# =============================================================================
# 1. DISCOVERY
# =============================================================================


@pytest.mark.asyncio
async def test_the_discovery_is_read_once_in_thirty_seconds(provider: FakeProvider, monkeypatch: pytest.MonkeyPatch) -> None:
    now = 1000.0
    monkeypatch.setattr(oidc_client, "_clock", lambda: now)
    for _ in range(3):
        found = await oidc_client.discover(_config())
    assert (found.authorization_endpoint, provider.count("/.well-known/openid-configuration")) == (f"{ISSUER}/authorize", 1)
    now += 31
    await oidc_client.discover(_config())
    assert provider.count("/.well-known/openid-configuration") == 2


@pytest.mark.asyncio
async def test_a_trailing_slash_of_the_issuer_is_kept_in_the_comparison_and_not_doubled_in_the_address(provider: FakeProvider) -> None:
    with pytest.raises(OidcProtocolError):
        await oidc_client.discover(_config(issuer=ISSUER + "/"))
    provider.document["issuer"] = ISSUER + "/"
    oidc_client.forget_providers()
    await oidc_client.discover(_config(issuer=ISSUER + "/"))
    assert {request.url.path for request in provider.asked} == {"/.well-known/openid-configuration"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "document",
    [
        pytest.param({"issuer": "https://other.example"}, id="another-issuer"),
        pytest.param({"token_endpoint": "http://auth.casa.example/token"}, id="an-endpoint-in-clear"),
        pytest.param({"authorization_endpoint": "javascript:alert(1)"}, id="not-an-address"),
        pytest.param({"jwks_uri": None}, id="no-keys"),
        pytest.param({"token_endpoint": ["https://auth.casa.example/token"]}, id="not-text"),
    ],
)
async def test_a_discovery_that_cannot_be_trusted_is_refused(provider: FakeProvider, document: dict[str, Any]) -> None:
    provider.document |= document
    with pytest.raises(OidcProtocolError):
        await oidc_client.discover(_config())


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        pytest.param(lambda _: httpx.Response(302, headers={"Location": "http://169.254.169.254/"}), OidcProtocolError, id="redirect"),
        pytest.param(lambda _: httpx.Response(200, content=b"x" * (oidc_client.MAX_ANSWER_BYTES + 1)), OidcProtocolError, id="too-long"),
        pytest.param(lambda _: httpx.Response(200, content=b"<html>"), OidcProtocolError, id="not-json"),
        pytest.param(lambda _: httpx.Response(200, json=["a", "list"]), OidcProtocolError, id="not-an-object"),
        pytest.param(lambda _: httpx.Response(404), OidcProtocolError, id="not-found"),
        pytest.param(lambda _: httpx.Response(503), OidcUnavailableError, id="down"),
    ],
)
async def test_an_answer_that_is_not_one(provider: FakeProvider, answer: Callable[[httpx.Request], httpx.Response], expected: type[Exception]) -> None:
    provider.overrides["/.well-known/openid-configuration"] = answer
    with pytest.raises(expected):
        await oidc_client.discover(_config())
    assert len(provider.asked) == 1, "a redirect is not followed"


@pytest.mark.asyncio
async def test_a_provider_that_does_not_answer_is_given_up_and_not_asked_again_at_once(provider: FakeProvider, monkeypatch: pytest.MonkeyPatch) -> None:
    assert oidc_client.WAIT_SECONDS == 5
    monkeypatch.setattr(oidc_client, "WAIT_SECONDS", 0.05)
    now = 1000.0
    monkeypatch.setattr(oidc_client, "_clock", lambda: now)
    provider.overrides["/.well-known/openid-configuration"] = lambda _: asyncio.sleep(30)
    for _ in range(2):
        with pytest.raises(OidcUnavailableError):
            await asyncio.wait_for(oidc_client.discover(_config()), 5)
    assert len(provider.asked) == 1, "the failure is remembered for a few seconds: nobody makes this server knock on it"
    provider.overrides.clear()
    now += 6
    await oidc_client.discover(_config())


@pytest.mark.asyncio
async def test_a_connection_that_fails_is_unavailable(provider: FakeProvider) -> None:
    def refuse(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] self-signed certificate")

    provider.overrides["/.well-known/openid-configuration"] = refuse
    with pytest.raises(OidcUnavailableError, match="CERTIFICATE_VERIFY_FAILED"):
        await oidc_client.discover(_config())


def test_the_real_client_follows_no_redirect() -> None:
    client = oidc_client.http_client()
    assert client.follow_redirects is False


# =============================================================================
# 2. THE ADDRESS THE BROWSER GOES TO
# =============================================================================


@pytest.mark.asyncio
async def test_the_address_of_the_provider_page(provider: FakeProvider) -> None:
    provider.document["authorization_endpoint"] = f"{ISSUER}/authorize?tenant=casa"
    address = oidc_client.authorization_url(_config(), await oidc_client.discover(_config()), state="the-state", nonce=NONCE, verifier="the-verifier")
    parts, query = urlsplit(address), parse_qs(urlsplit(address).query)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(b"the-verifier").digest()).rstrip(b"=").decode()
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == f"{ISSUER}/authorize"
    assert query == {
        "tenant": ["casa"],
        "response_type": ["code"],
        "client_id": [CLIENT],
        "redirect_uri": ["https://soldi.casa.example/api/v1/auth/oidc/callback"],
        "scope": ["openid email profile"],
        "state": ["the-state"],
        "nonce": [NONCE],
        "code_challenge": [challenge],
        "code_challenge_method": ["S256"],
    }
    assert "the-verifier" not in address


# =============================================================================
# 3. THE CODE
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("secret", "methods", "expected"),
    [
        pytest.param(None, ["client_secret_basic"], "none", id="public-client"),
        pytest.param(SECRET, None, "basic", id="nothing-said"),
        pytest.param(SECRET, ["client_secret_post", "client_secret_basic"], "basic", id="both"),
        pytest.param(SECRET, ["client_secret_post"], "post", id="only-in-the-body"),
    ],
)
async def test_the_code_is_exchanged_with_the_pkce_secret_and_the_clients_own(provider: FakeProvider, secret: str | None, methods: list[str] | None, expected: str) -> None:
    if methods is not None:
        provider.document["token_endpoint_auth_methods_supported"] = methods
    provider.token = {"id_token": _ticket(), "access_token": "at", "token_type": "Bearer"}
    await _identify(_config(client_secret=secret))
    asked = next(request for request in provider.asked if request.url.path == "/token")
    body = {key: value[0] for key, value in parse_qs(asked.content.decode()).items()}
    assert (asked.method, body["grant_type"], body["code"], body["code_verifier"], body["redirect_uri"]) == ("POST", "authorization_code", "the-code", "the-verifier", "https://soldi.casa.example/api/v1/auth/oidc/callback")
    basic = asked.headers.get("Authorization")
    if expected == "basic":
        assert base64.b64decode(basic.removeprefix("Basic ")).decode() == "librefolio:s3cret%3Awith%2Fodd+chars", "each half form-encoded (RFC 6749, 2.3.1)"
        assert "client_secret" not in body
    else:
        assert (basic, body["client_id"], body.get("client_secret")) == (None, CLIENT, SECRET if expected == "post" else None)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        pytest.param(httpx.Response(400, json={"error": "invalid_grant", "error_description": "carla@casa.example"}), OidcProtocolError, id="code-refused"),
        pytest.param(httpx.Response(200, json={"access_token": "at"}), OidcProtocolError, id="no-ticket"),
        pytest.param(httpx.Response(502), OidcUnavailableError, id="down"),
    ],
)
async def test_a_code_that_gives_no_ticket(provider: FakeProvider, answer: httpx.Response, expected: type[Exception]) -> None:
    provider.overrides["/token"] = lambda _: answer
    with pytest.raises(expected) as caught:
        await _identify()
    assert "carla" not in str(caught.value), "what the provider writes about a person stays out of the log"


# =============================================================================
# 4. THE TICKET
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("key", "algorithm"),
    [(RSA_KEY, "RS256"), (RSA_KEY, "PS256"), (EC_KEY, "ES256"), (ED_KEY, "EdDSA")],
    ids=["RS256", "PS256", "ES256", "EdDSA"],
)
async def test_a_good_ticket_says_who_it_is(provider: FakeProvider, key: Any, algorithm: str) -> None:
    provider.keys = [_jwk(key, algorithm, kid="k1")]
    provider.token = {"id_token": _ticket(key=key, algorithm=algorithm), "access_token": "at"}
    identity = await _identify()
    assert identity == oidc_client.Identity(issuer=ISSUER, subject=SUBJECT, email=EMAIL, email_verified=True, username="carla", groups=())
    assert provider.count("/userinfo") == 0, "nothing is missing"
    for private in (SUBJECT, EMAIL, "carla"):
        assert private not in repr(identity), "a person never reaches the log through a repr"


def _unsigned() -> str:
    return jwt.encode(_claims(), None, algorithm="none", headers={"kid": "k1"})


def _signed_with_the_public_key() -> str:
    """The classic confusion: the provider's public key, which everybody has, used as an HMAC secret."""
    signed, _, _ = jwt.encode(_claims(), "x" * 32, algorithm="HS256", headers={"kid": "k1"}).rpartition(".")
    public_key = RSA_KEY.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    signature = hmac.new(public_key, signed.encode(), hashlib.sha256).digest()  # by hand: PyJWT refuses to do it
    return f"{signed}.{base64.urlsafe_b64encode(signature).rstrip(b'=').decode()}"


BAD_TICKETS = {
    "another-key": lambda: _ticket(key=OTHER_RSA_KEY),
    "alg-none": _unsigned,
    "hs256": _signed_with_the_public_key,
    "a-key-of-another-kind": lambda: _ticket(key=EC_KEY, algorithm="ES256"),
    "not-a-ticket": lambda: "abc.def",
    "issuer": lambda: _ticket(_claims(iss="https://other.example")),
    "issuer-with-a-slash": lambda: _ticket(_claims(iss=ISSUER + "/")),
    "audience": lambda: _ticket(_claims(aud="another-client")),
    "two-audiences-without-azp": lambda: _ticket(_claims(aud=[CLIENT, "another-client"])),
    "azp-of-another": lambda: _ticket(_claims(aud=[CLIENT, "another-client"], azp="another-client")),
    "expired": lambda: _ticket(_claims(exp=-timedelta(minutes=3))),
    "from-the-future": lambda: _ticket(_claims(iat=timedelta(minutes=10))),
    "no-expiry": lambda: _ticket(_claims(exp=None)),
    "no-issue-time": lambda: _ticket(_claims(iat=None)),
    "nonce": lambda: _ticket(_claims(nonce="of-another-round")),
    "no-nonce": lambda: _ticket(_claims(nonce=None)),
    "nonce-not-text": lambda: _ticket(_claims(nonce=7)),
    "no-subject": lambda: _ticket(_claims(sub=None)),
    "empty-subject": lambda: _ticket(_claims(sub="")),
    "subject-too-long": lambda: _ticket(_claims(sub="s" * 256)),
}
# The check that refuses a ticket for its times: another one would hide a clock read at the wrong moment
REFUSED_BY = {"expired": "ExpiredSignatureError", "from-the-future": "ImmatureSignatureError"}


@pytest.mark.asyncio
@pytest.mark.parametrize("case", BAD_TICKETS)
async def test_a_ticket_that_is_not_good_is_refused_without_quoting_it(provider: FakeProvider, case: str) -> None:
    provider.token = {"id_token": BAD_TICKETS[case](), "access_token": "at"}
    with pytest.raises(OidcProtocolError) as caught:
        await _identify()
    assert REFUSED_BY.get(case, "") in str(caught.value)
    for private in (SUBJECT, EMAIL, "carla", "another-client"):
        assert private not in str(caught.value)


def _saying_it_is_signed_with(algorithm: object) -> str:
    """A ticket whose header names ``algorithm``, whatever it is: PyJWT writes only the ones it knows."""
    parts = ({"alg": algorithm, "kid": "k1"}, {"sub": SUBJECT})
    return ".".join([*(base64.urlsafe_b64encode(json.dumps(part).encode()).rstrip(b"=").decode() for part in parts), "AAAA"])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("ticket", "word"),
    [
        (_signed_with_the_public_key, "hs256"),
        (_unsigned, "none"),
        (lambda: _saying_it_is_signed_with("ES256K"), "es256k"),
        (lambda: _saying_it_is_signed_with("h" * 17), "unknown"),
        (lambda: _saying_it_is_signed_with("carla rossi"), "unknown"),
        (lambda: _saying_it_is_signed_with("hs256\n"), "unknown"),
        (lambda: _saying_it_is_signed_with(256), "unknown"),
        (lambda: _saying_it_is_signed_with(["RS256"]), "unknown"),
        (lambda: _saying_it_is_signed_with(None), "unknown"),
    ],
    ids=["hs256", "none", "es256k", "too-long", "a-sentence", "a-line", "a-number", "a-list", "absent"],
)
async def test_the_log_names_the_algorithm_of_a_refused_ticket(provider: FakeProvider, ticket: Callable[[], str], word: str) -> None:
    """The name says what the client lacks at the provider, a signing key; anything that is no name stays out of the log."""
    provider.token = {"id_token": ticket(), "access_token": "at"}
    with pytest.raises(OidcProtocolError) as caught:
        await _identify()
    assert str(caught.value) == f"ticket: signed with {word}, not with an algorithm of a public key"


@pytest.mark.asyncio
@pytest.mark.parametrize("claims", [{"aud": [CLIENT]}, {"aud": [CLIENT, "x"], "azp": CLIENT}, {"exp": -timedelta(seconds=30)}, {"iat": timedelta(seconds=30)}], ids=["one-in-a-list", "azp", "expired-by-30-s", "early-by-30-s"])
async def test_what_a_good_ticket_may_look_like(provider: FakeProvider, claims: dict[str, Any]) -> None:
    provider.token = {"id_token": _ticket(_claims(**claims)), "access_token": "at"}
    assert (await _identify()).subject == SUBJECT


@pytest.mark.asyncio
async def test_a_new_key_is_read_once_and_the_known_ones_are_kept_for_an_hour(provider: FakeProvider, monkeypatch: pytest.MonkeyPatch) -> None:
    now = 1000.0
    monkeypatch.setattr(oidc_client, "_clock", lambda: now)
    provider.token = {"id_token": _ticket(), "access_token": "at"}
    for _ in range(2):
        await _identify()
    assert provider.count("/jwks") == 1

    provider.keys = [_jwk(OTHER_RSA_KEY, "RS256", kid="k2")]
    provider.token["id_token"] = _ticket(key=OTHER_RSA_KEY, kid="k2")
    await _identify()
    assert provider.count("/jwks") == 2, "an unknown key: read again"

    provider.token["id_token"] = _ticket(key=RSA_KEY, kid="k3")
    with pytest.raises(OidcProtocolError):
        await _identify()
    assert provider.count("/jwks") == 3, "once, not until it is found"

    now += 3601
    provider.token["id_token"] = _ticket(key=OTHER_RSA_KEY, kid="k2")
    await _identify()
    assert provider.count("/jwks") == 4


@pytest.mark.asyncio
async def test_a_ticket_without_a_key_id_is_checked_with_every_key_that_fits(provider: FakeProvider) -> None:
    provider.keys = [_jwk(EC_KEY, "ES256"), _jwk(OTHER_RSA_KEY, "RS256"), {"kty": "oct", "k": "AAAA"}, "not a key", _jwk(RSA_KEY, "RS256", use="enc"), _jwk(RSA_KEY, "RS256")]
    provider.token = {"id_token": _ticket(kid=None), "access_token": "at"}
    assert (await _identify()).subject == SUBJECT


# =============================================================================
# 5. WHAT THE TICKET LACKS
# =============================================================================


@pytest.mark.asyncio
async def test_an_email_missing_from_the_ticket_is_read_from_userinfo_with_its_verification(provider: FakeProvider) -> None:
    provider.token = {"id_token": _ticket(_claims(email=None, email_verified=True, preferred_username=None)), "access_token": "the-access-token"}
    provider.userinfo = {"sub": SUBJECT, "email": EMAIL, "preferred_username": "carla"}
    identity = await _identify()
    assert (identity.email, identity.email_verified, identity.username) == (EMAIL, False, "carla"), "the ticket's «verified» was not about this address"
    asked = next(request for request in provider.asked if request.url.path == "/userinfo")
    assert asked.headers["Authorization"] == "Bearer the-access-token"


@pytest.mark.asyncio
@pytest.mark.parametrize("userinfo", [{"sub": "somebody-else", "email": EMAIL}, {"email": EMAIL}], ids=["another-person", "nobody"])
async def test_userinfo_of_another_person_is_refused(provider: FakeProvider, userinfo: dict[str, Any]) -> None:
    provider.token = {"id_token": _ticket(_claims(email=None)), "access_token": "at"}
    provider.userinfo = userinfo
    with pytest.raises(OidcProtocolError):
        await _identify()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("ticket", "userinfo", "expected", "asked"),
    [
        pytest.param(["librefolio", "casa"], None, ("librefolio", "casa"), 0, id="a-list"),
        pytest.param("librefolio", None, ("librefolio",), 0, id="one-word"),
        pytest.param([], None, (), 0, id="none-said"),
        pytest.param(["librefolio", 7, None], None, ("librefolio",), 0, id="only-text-counts"),
        pytest.param(None, ["librefolio"], ("librefolio",), 1, id="from-userinfo"),
        pytest.param(None, None, (), 1, id="nowhere"),
    ],
)
async def test_the_groups_when_one_is_required(provider: FakeProvider, ticket: Any, userinfo: Any, expected: tuple[str, ...], asked: int) -> None:
    provider.token = {"id_token": _ticket(_claims(roles=ticket)), "access_token": "at"}
    provider.userinfo = {"sub": SUBJECT} | ({"roles": userinfo} if userinfo is not None else {})
    identity = await _identify(_config(allowed_group="librefolio", groups_claim="roles"))
    assert (identity.groups, provider.count("/userinfo")) == (expected, asked)


@pytest.mark.asyncio
async def test_without_a_userinfo_address_what_is_missing_stays_missing(provider: FakeProvider) -> None:
    del provider.document["userinfo_endpoint"]
    provider.token = {"id_token": _ticket(_claims(email=None, preferred_username=None)), "access_token": "at"}
    identity = await _identify()
    assert (identity.email, identity.email_verified, identity.username) == (None, False, None)


@pytest.mark.asyncio
@pytest.mark.parametrize(("said", "verified"), [(True, True), ("true", True), (False, False), ("false", False), (None, False), (1, False)])
async def test_an_address_is_verified_only_when_the_provider_says_so(provider: FakeProvider, said: Any, verified: bool) -> None:
    provider.token = {"id_token": _ticket(_claims(email_verified=said)), "access_token": "at"}
    assert (await _identify()).email_verified is verified
