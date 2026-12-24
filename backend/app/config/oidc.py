"""Sign-in through an external provider (OpenID Connect), section of the configuration.

Owner: accounts (plan 06_oidcAccess of release 1.5). Read from the process environment only, never from ``.env``, and at
every call. ``LIBREFOLIO_OIDC_ISSUER`` turns it on; without it the other variables are not even checked. No profile gives
these variables a value (``ENVIRONMENT_PROFILE_DEFAULTS`` lists none): a hosting provider sets them instance by instance,
and unset means the same everywhere, no provider.
"""

import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from backend.app.config import env_secret
from backend.app.config.accounts import public_url
from backend.app.config.platform import in_test_lane

ISSUER_VARIABLE = "LIBREFOLIO_OIDC_ISSUER"
CLIENT_ID_VARIABLE = "LIBREFOLIO_OIDC_CLIENT_ID"
CLIENT_SECRET_VARIABLE = "LIBREFOLIO_OIDC_CLIENT_SECRET"
SCOPES_VARIABLE = "LIBREFOLIO_OIDC_SCOPES"
BUTTON_LABEL_VARIABLE = "LIBREFOLIO_OIDC_BUTTON_LABEL"
GROUPS_CLAIM_VARIABLE = "LIBREFOLIO_OIDC_GROUPS_CLAIM"
ALLOWED_GROUP_VARIABLE = "LIBREFOLIO_OIDC_ALLOWED_GROUP"

#: The longest issuer ``user_identities.issuer`` holds.
ISSUER_MAX_LENGTH = 500
BUTTON_LABEL_MAX_LENGTH = 40
_TEXT_MAX_LENGTH = 255
#: A scope of OAuth 2.0 (RFC 6749, 3.3): visible ASCII but ``"`` and ``\\``.
_SCOPE = re.compile(r"[\x21\x23-\x5B\x5D-\x7E]+")


@dataclass(frozen=True)
class OidcConfig:
    """The configured provider. ``issuer`` is as the operator wrote it: the provider's tokens are compared with it."""

    issuer: str
    client_id: str
    client_secret: str | None = field(repr=False)
    scopes: tuple[str, ...]
    button_label: str
    groups_claim: str
    allowed_group: str | None


def _variable_text(name: str, max_length: int = _TEXT_MAX_LENGTH) -> str | None:
    """The variable ``name`` stripped, or None when unset or blank; one line of at most ``max_length`` characters."""
    value = os.environ.get(name, "").strip()
    if not value:
        return None
    if len(value) > max_length or not value.isprintable():
        raise ValueError(f"{name}: expected at most {max_length} characters on one line, without control characters")
    return value


def oidc_issuer() -> str | None:
    """``LIBREFOLIO_OIDC_ISSUER``: the provider's address, or None when unset or blank: no sign-in through a provider.

    Kept character by character, a trailing slash included (``env_url`` would remove it): the ``iss`` of a token is equal to
    it or refused. ``https://``, or ``http://`` inside a test lane; a host name, no user info, query, fragment or
    whitespace. Any other value raises ``ValueError``, quoting it only when it can hold no secret.
    """
    value = os.environ.get(ISSUER_VARIABLE, "").strip()
    if not value:
        return None
    schemes = ("https://", "http://") if in_test_lane() else ("https://",)
    if any(character in value for character in "@?#"):
        raise ValueError(f"{ISSUER_VARIABLE} (its value is not shown): expected an https:// address without a user name, a password, a query or a fragment")
    try:
        # urlsplit drops tabs and line breaks before parsing: the whitespace check reads the raw value
        valid = value.isprintable() and " " not in value and value.lower().startswith(schemes) and bool(urlsplit(value).hostname)
    except ValueError:  # a malformed address, such as an unclosed IPv6 bracket
        valid = False
    if not valid:
        raise ValueError(f"{ISSUER_VARIABLE}={value!r}: expected an https:// address with a host name")
    if len(value) > ISSUER_MAX_LENGTH:
        raise ValueError(f"{ISSUER_VARIABLE}: longer than {ISSUER_MAX_LENGTH} characters")
    return value


def _scopes() -> tuple[str, ...]:
    """``LIBREFOLIO_OIDC_SCOPES``, separated by spaces, each once, ``openid`` first whether written or not."""
    asked = os.environ.get(SCOPES_VARIABLE, "").split() or ["email", "profile"]
    for scope in asked:
        if not _SCOPE.fullmatch(scope):
            raise ValueError(f"{SCOPES_VARIABLE}: {scope!r} is not a scope")
    return tuple(dict.fromkeys(["openid", *asked]))


def oidc_config() -> OidcConfig | None:
    """The provider and how to talk to it, or None when ``LIBREFOLIO_OIDC_ISSUER`` is unset.

    A value that cannot be used raises ``ValueError`` naming its variable, a secret file that cannot be read
    ``SecretFileError``; never the secret. To know only whether a provider is configured, ``oidc_issuer()`` is enough.
    """
    issuer = oidc_issuer()
    if issuer is None:
        return None
    client_id = _variable_text(CLIENT_ID_VARIABLE)
    if client_id is None:
        raise ValueError(f"{CLIENT_ID_VARIABLE} is missing: {ISSUER_VARIABLE} needs it")
    if public_url() is None:
        raise ValueError(f"LIBREFOLIO_PUBLIC_URL is missing: {ISSUER_VARIABLE} needs it, for the address the provider sends people back to")
    return OidcConfig(
        issuer=issuer,
        client_id=client_id,
        client_secret=env_secret(CLIENT_SECRET_VARIABLE),
        scopes=_scopes(),
        button_label=_variable_text(BUTTON_LABEL_VARIABLE, BUTTON_LABEL_MAX_LENGTH) or "SSO",
        groups_claim=_variable_text(GROUPS_CLAIM_VARIABLE) or "groups",
        allowed_group=_variable_text(ALLOWED_GROUP_VARIABLE),
    )


def oidc_variables_without_issuer() -> list[str]:
    """The provider's variables set while ``LIBREFOLIO_OIDC_ISSUER`` is not, sorted: they do nothing, a likely slip."""
    if os.environ.get(ISSUER_VARIABLE, "").strip():
        return []
    return sorted(name for name, value in os.environ.items() if name.startswith("LIBREFOLIO_OIDC_") and value.strip())
