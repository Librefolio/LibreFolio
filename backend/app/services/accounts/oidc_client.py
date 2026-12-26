"""The conversation with the configured sign-in provider (OpenID Connect; plan 06_oidcAccess of release 1.5).

``discover`` reads the provider's addresses, ``authorization_url`` is where the browser goes, and ``identify`` turns the
code it comes back with into an ``Identity``: who the provider says it is, after every check. Who may come in with that
identity is not decided here (``oidc_identity``).

What holds, whatever the provider answers:

- the addresses come from the issuer the operator configured, never from a request; they are ``https`` (``http`` only in a
  test lane); a private address is fine, a provider at home has one. No redirect is followed;
- every call ends within ``WAIT_SECONDS`` and ``MAX_ANSWER_BYTES``;
- the ticket (the ID token) is believed only when it is signed by a key of the provider with an algorithm of
  ``_KEY_TYPE_OF``, our own list of asymmetric ones, and says the issuer, the client and the nonce it must.

Two errors come out. ``OidcUnavailableError``: the provider did not answer, trying later may do. ``OidcProtocolError``: it
answered something that is not believed. Their text is for the log: it names what was wrong, never a claim, a token or a
code.

The discovery is kept for 30 seconds and a failure for 5, the keys for an hour, per process. ``httpx`` takes the
certificates of ``SSL_CERT_FILE``, when set, instead of the public ones.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import re
import secrets
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qsl, quote_plus, urlencode, urlsplit, urlunsplit

import httpx
import jwt

from backend.app.config import API_V1_PREFIX
from backend.app.config.accounts import public_url
from backend.app.config.oidc import OidcConfig
from backend.app.config.platform import in_test_lane

#: The path the provider sends people back to, on ``LIBREFOLIO_PUBLIC_URL``: what the operator registers there.
CALLBACK_PATH = f"{API_V1_PREFIX}/auth/oidc/callback"

#: The time of one call to the provider, connection and body included.
WAIT_SECONDS = 5.0
MAX_ANSWER_BYTES = 512 * 1024
_DISCOVERY_SECONDS = 30.0
_FAILURE_SECONDS = 5.0
_KEYS_SECONDS = 3600.0
#: How far the provider's clock may be from ours.
_LEEWAY_SECONDS = 60
#: The longest ``sub`` ``user_identities.subject`` holds, and the longest OpenID Connect allows.
_SUBJECT_MAX_LENGTH = 255

#: The algorithms a ticket may be signed with, each with the kind of key it needs. Never ``none`` nor an HMAC (``HS…``),
#: whose secret would be a key everybody can read; never the algorithm a ticket asks for because it asks.
_KEY_TYPE_OF: Mapping[str, str] = {
    **dict.fromkeys(("RS256", "RS384", "RS512", "PS256", "PS384", "PS512"), "RSA"),
    **dict.fromkeys(("ES256", "ES384", "ES512"), "EC"),
    "EdDSA": "OKP",
}
#: An error code of OAuth 2.0 as it may enter the log: a word, never a sentence of the provider.
_ERROR_WORD = re.compile(r"[a-z_]{1,64}")
#: The name of a signing algorithm as it may enter the log: short, with digits (``hs256``), never a sentence either.
_ALGORITHM_WORD = re.compile(r"[a-z0-9]{1,16}")

_clock = time.monotonic


class OidcError(Exception):
    """The provider could not say who somebody is. The text is for the log and holds nothing about a person."""


class OidcUnavailableError(OidcError):
    """The provider did not answer, or says that it cannot now."""


class OidcProtocolError(OidcError):
    """The provider's answer, or what came back through the browser, is not believed."""


@dataclass(frozen=True)
class Provider:
    """What the discovery says: the addresses to use and how the client presents itself."""

    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    userinfo_endpoint: str | None
    secret_in_body: bool
    #: The provider promises an ``iss`` with every return (RFC 9207): one without it is refused.
    names_itself: bool


@dataclass(frozen=True)
class Identity:
    """A person as the provider describes them, the ticket checked. ``email_verified``: the provider checked that address."""

    issuer: str
    subject: str = field(repr=False)
    email: str | None = field(repr=False)
    email_verified: bool
    username: str | None = field(repr=False)
    groups: tuple[str, ...] = field(repr=False)


_discoveries: dict[str, tuple[float, Provider | OidcError]] = {}
_keys: dict[str, tuple[float, list[dict[str, Any]]]] = {}


def forget_providers() -> None:
    """Forget every discovery and key read so far (tests)."""
    _discoveries.clear()
    _keys.clear()


def http_client() -> httpx.AsyncClient:
    """The client of one call. Building it reads the certificates from the disk: off the event loop."""
    return httpx.AsyncClient(follow_redirects=False, timeout=WAIT_SECONDS, headers={"User-Agent": "LibreFolio", "Accept": "application/json"})


def new_secret() -> str:
    """A random value for ``state``, ``nonce`` or the PKCE secret: 43 characters, 256 bits."""
    return secrets.token_urlsafe(32)


def redirect_uri() -> str:
    """The return address, from ``LIBREFOLIO_PUBLIC_URL`` alone: a request's ``Host`` never decides it."""
    return f"{public_url()}{CALLBACK_PATH}"


def error_word(value: object) -> str:
    """An OAuth error code as the log shows it, ``unknown`` when it is anything but a word."""
    return value if isinstance(value, str) and _ERROR_WORD.fullmatch(value) else "unknown"


def _algorithm_word(value: object) -> str:
    """The algorithm a ticket names, as the log shows it, ``unknown`` when it is no name of one."""
    word = value.lower() if isinstance(value, str) else ""
    return word if _ALGORITHM_WORD.fullmatch(word) else "unknown"


async def _ask(what: str, method: str, address: str, **request: Any) -> tuple[int, dict[str, Any]]:
    """The status and the JSON object the provider answers. ``what`` names the call in the errors."""
    body = bytearray()
    try:
        async with asyncio.timeout(WAIT_SECONDS):
            async with await asyncio.to_thread(http_client) as client, client.stream(method, address, **request) as response:
                async for chunk in response.aiter_bytes():
                    body += chunk
                    if len(body) > MAX_ANSWER_BYTES:
                        raise OidcProtocolError(f"{what}: the answer is longer than {MAX_ANSWER_BYTES} bytes")
    except TimeoutError as exc:
        raise OidcUnavailableError(f"{what}: no answer in {WAIT_SECONDS:g} seconds") from exc
    except (httpx.HTTPError, httpx.InvalidURL, OSError) as exc:
        raise OidcUnavailableError(f"{what}: {type(exc).__name__}: {exc}") from exc
    if response.status_code >= 500:
        raise OidcUnavailableError(f"{what}: status {response.status_code}")
    if response.is_redirect:
        raise OidcProtocolError(f"{what}: a redirect, which is not followed")
    try:
        answer = json.loads(body)
    except ValueError as exc:
        raise OidcProtocolError(f"{what}: status {response.status_code}, not JSON") from exc
    if not isinstance(answer, dict):
        raise OidcProtocolError(f"{what}: status {response.status_code}, not a JSON object")
    return response.status_code, answer


def _endpoint(document: dict[str, Any], name: str, *, required: bool = True) -> str | None:
    """The address ``name`` of the discovery, refused unless it is an ``https`` one."""
    value = document.get(name)
    if value is None and not required:
        return None
    try:
        parts = urlsplit(value) if isinstance(value, str) else None
        valid = parts is not None and parts.scheme in (("https", "http") if in_test_lane() else ("https",)) and bool(parts.hostname) and "@" not in parts.netloc
    except ValueError:
        valid = False
    if not valid:
        raise OidcProtocolError(f"discovery: {name} is missing or is not an https address")
    return value


async def _read_discovery(config: OidcConfig) -> Provider:
    status, document = await _ask("discovery", "GET", f"{config.issuer.rstrip('/')}/.well-known/openid-configuration")
    if status != 200:
        raise OidcProtocolError(f"discovery: status {status}")
    if document.get("issuer") != config.issuer:
        raise OidcProtocolError("discovery: its issuer is not LIBREFOLIO_OIDC_ISSUER, character by character (look at a trailing slash)")
    methods = document.get("token_endpoint_auth_methods_supported")
    return Provider(
        authorization_endpoint=_endpoint(document, "authorization_endpoint") or "",
        token_endpoint=_endpoint(document, "token_endpoint") or "",
        jwks_uri=_endpoint(document, "jwks_uri") or "",
        userinfo_endpoint=_endpoint(document, "userinfo_endpoint", required=False),
        secret_in_body=isinstance(methods, list) and "client_secret_basic" not in methods and "client_secret_post" in methods,
        names_itself=document.get("authorization_response_iss_parameter_supported") is True,
    )


async def discover(config: OidcConfig) -> Provider:
    """The provider's addresses. A failure is remembered for a few seconds: opening the page does not make this server
    knock on a provider that is down at every request."""
    known = _discoveries.get(config.issuer)
    if known is None or known[0] <= _clock():
        try:
            found: Provider | OidcError = await _read_discovery(config)
        except OidcError as exc:
            found = exc
        known = (_clock() + (_FAILURE_SECONDS if isinstance(found, OidcError) else _DISCOVERY_SECONDS), found)
        _discoveries[config.issuer] = known
    if isinstance(known[1], OidcError):
        raise type(known[1])(str(known[1])) from known[1]
    return known[1]


def authorization_url(config: OidcConfig, provider: Provider, *, state: str, nonce: str, verifier: str) -> str:
    """The provider's page the browser is sent to; the parameters its address already has are kept."""
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    parts = urlsplit(provider.authorization_endpoint)
    ours = {
        "response_type": "code",
        "client_id": config.client_id,
        "redirect_uri": redirect_uri(),
        "scope": " ".join(config.scopes),
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    kept = [(name, value) for name, value in parse_qsl(parts.query, keep_blank_values=True) if name not in ours]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode([*kept, *ours.items()]), ""))


async def identify(config: OidcConfig, provider: Provider, *, code: str, verifier: str, nonce: str) -> Identity:
    """Who the provider says came back with ``code``: the code exchanged, the ticket checked, and what it lacks read from
    ``userinfo``."""
    ticket, access_token = await _exchange(config, provider, code, verifier)
    claims = await _checked_claims(config, provider, ticket, nonce)
    about_email = claims
    groups = claims.get(config.groups_claim)
    username = _text(claims.get("preferred_username"))
    no_email, no_groups = _text(claims.get("email")) is None, config.allowed_group is not None and groups is None
    if (no_email or no_groups) and provider.userinfo_endpoint is not None and access_token is not None:
        more = await _userinfo(provider.userinfo_endpoint, access_token, claims["sub"])
        about_email = more if no_email else claims
        groups = more.get(config.groups_claim) if no_groups else groups
        username = username or _text(more.get("preferred_username"))
    email = _text(about_email.get("email"))
    return Identity(
        issuer=config.issuer,
        subject=claims["sub"],
        email=email,
        email_verified=email is not None and _says_yes(about_email.get("email_verified")),
        username=username,
        groups=_words(groups),
    )


def _text(value: object) -> str | None:
    """``value`` stripped when it is text that says something, else None."""
    return (value.strip() or None) if isinstance(value, str) else None


def _says_yes(value: object) -> bool:
    """``true``, or the word, as some providers write it."""
    return value is True or value == "true"


def _words(value: object) -> tuple[str, ...]:
    """The groups of a claim: a list, or one alone."""
    listed = value if isinstance(value, list) else [value]
    return tuple(word for word in listed if isinstance(word, str) and word)


async def _exchange(config: OidcConfig, provider: Provider, code: str, verifier: str) -> tuple[str, str | None]:
    """The ticket, and the token that opens ``userinfo``, for the code the browser brought back."""
    form = {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri(), "code_verifier": verifier}
    headers = {}
    if config.client_secret is not None and not provider.secret_in_body:
        # Each half form-encoded first (RFC 6749, 2.3.1)
        pair = f"{quote_plus(config.client_id)}:{quote_plus(config.client_secret)}"
        headers["Authorization"] = f"Basic {base64.b64encode(pair.encode()).decode()}"
    else:
        form["client_id"] = config.client_id
        if config.client_secret is not None:
            form["client_secret"] = config.client_secret
    status, answer = await _ask("token endpoint", "POST", provider.token_endpoint, data=form, headers=headers)
    if status != 200:
        raise OidcProtocolError(f"token endpoint: status {status}, error {error_word(answer.get('error'))}")
    ticket, access_token = answer.get("id_token"), answer.get("access_token")
    if not isinstance(ticket, str):
        raise OidcProtocolError("token endpoint: no id_token")
    return ticket, access_token if isinstance(access_token, str) else None


async def _userinfo(address: str, access_token: str, subject: str) -> dict[str, Any]:
    status, answer = await _ask("userinfo", "GET", address, headers={"Authorization": f"Bearer {access_token}"})
    if status != 200:
        raise OidcProtocolError(f"userinfo: status {status}")
    if answer.get("sub") != subject:
        raise OidcProtocolError("userinfo: it is about another person than the ticket")
    return answer


async def _provider_keys(address: str, *, again: bool = False) -> tuple[list[dict[str, Any]], bool]:
    """The provider's keys, and whether they were read now."""
    known = _keys.get(address)
    if known is not None and known[0] > _clock() and not again:
        return known[1], False
    status, answer = await _ask("keys", "GET", address)
    listed = answer.get("keys")
    if status != 200 or not isinstance(listed, list):
        raise OidcProtocolError(f"keys: status {status}, or no list of keys")
    keys = [key for key in listed if isinstance(key, dict)]
    _keys[address] = (_clock() + _KEYS_SECONDS, keys)
    return keys, True


def _fitting(keys: list[dict[str, Any]], algorithm: str, key_id: object) -> list[dict[str, Any]]:
    """The keys that may have signed a ticket: of the algorithm's kind, for signatures, and with its key id if it has one."""
    return [key for key in keys if key.get("kty") == _KEY_TYPE_OF[algorithm] and key.get("use", "sig") == "sig" and key.get("alg", algorithm) == algorithm and (key_id is None or key.get("kid") == key_id)]


def _verified(ticket: str, key: dict[str, Any], algorithm: str, config: OidcConfig) -> dict[str, Any] | None:
    """The claims of a ticket ``key`` signed, None when another key did. Any other fault raises."""
    try:
        return jwt.decode(
            ticket,
            jwt.PyJWK(key, algorithm=algorithm),
            algorithms=[algorithm],
            audience=config.client_id,
            issuer=config.issuer,
            leeway=_LEEWAY_SECONDS,
            options={"require": ["iss", "sub", "aud", "exp", "iat"]},
        )
    except (jwt.InvalidSignatureError, jwt.InvalidKeyError, jwt.PyJWKError):
        return None
    except jwt.PyJWTError as exc:
        # The class says which check failed; the text may quote a claim
        raise OidcProtocolError(f"ticket: {type(exc).__name__}") from None


async def _checked_claims(config: OidcConfig, provider: Provider, ticket: str, nonce: str) -> dict[str, Any]:
    """The claims of the ticket, every check passed; the keys are read again, once, when none of the known ones signed it."""
    try:
        header = jwt.get_unverified_header(ticket)
    except jwt.PyJWTError:
        raise OidcProtocolError("ticket: it cannot be read") from None
    algorithm = header.get("alg")
    if not isinstance(algorithm, str) or algorithm not in _KEY_TYPE_OF:
        raise OidcProtocolError(f"ticket: signed with {_algorithm_word(algorithm)}, not with an algorithm of a public key")
    keys, fresh = await _provider_keys(provider.jwks_uri)
    claims = _first_verified(ticket, keys, algorithm, header.get("kid"), config)
    if claims is None and not fresh:
        keys, _ = await _provider_keys(provider.jwks_uri, again=True)
        claims = _first_verified(ticket, keys, algorithm, header.get("kid"), config)
    if claims is None:
        raise OidcProtocolError("ticket: no key of the provider signed it")
    audience, party = claims["aud"], claims.get("azp")
    if (isinstance(audience, list) and len(audience) > 1 and party is None) or (party is not None and party != config.client_id):
        raise OidcProtocolError("ticket: it was issued to another client")
    said = claims.get("nonce")
    if not isinstance(said, str) or not secrets.compare_digest(said.encode(), nonce.encode()):
        raise OidcProtocolError("ticket: its nonce is not the one of this round")
    if not claims["sub"].strip() or len(claims["sub"]) > _SUBJECT_MAX_LENGTH:
        raise OidcProtocolError(f"ticket: its subject is empty or longer than {_SUBJECT_MAX_LENGTH} characters")
    return claims


def _first_verified(ticket: str, keys: list[dict[str, Any]], algorithm: str, key_id: object, config: OidcConfig) -> dict[str, Any] | None:
    return next((claims for key in _fitting(keys, algorithm, key_id) if (claims := _verified(ticket, key, algorithm, config)) is not None), None)
