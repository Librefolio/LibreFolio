"""The address an icon of another site is served at: a path of the instance that holds the original, signed (lot PV-I2).

``served_icon_url(address)`` gives ``/api/v1/icons/<address in base64url>.<signature>``. The signature (HMAC-SHA256, with
a key of this use derived from the instance key) is what stops a caller of the route from choosing an address: only one
the API handed out is fetched. Without a table: the address is read back from the token itself.

**A served address is never stored**: it works on this instance only, so a backup would take dead ones to another.
``original_icon_url`` gives back what to store. It does not check the signature: who sends a value to the API may write
any address anyway.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import re
import secrets
from functools import lru_cache

from backend.app.config import API_V1_PREFIX
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_key import InstanceKeyError, derive_key

logger = get_logger(__name__)

SERVED_ICON_PREFIX = f"{API_V1_PREFIX}/icons/"
_KEY_PURPOSE = "icons.v1"

#: A path of this instance, as a browser reads it: for a browser ``//site``, ``/\site`` and ``/<tab>/site`` are other sites.
_OWN_PATH = re.compile(r"/(?![/\\])[^\x00-\x1f\x7f]*")
#: A served address, also as a browser's «copy image address» gives it: the instance's origin before it, and after it the
#: query the page asked the picture with.
_SERVED_ADDRESS = re.compile(rf"(?:https?://[^/?#\\]+)?{re.escape(SERVED_ICON_PREFIX)}([A-Za-z0-9_-]+)\.[A-Za-z0-9_-]+(?:[?#].*)?", re.IGNORECASE)

#: Signs when the instance key cannot be used: the icons work until the process ends, and no read of the API fails for one.
_PROCESS_KEY = secrets.token_bytes(32)


def served_icon_url(url: str | None) -> str | None:
    """The address the instance serves the icon ``url`` at.

    What makes a browser ask nobody else comes back as it is: nothing, a ``data:`` image, a path of this instance (an
    upload, a file of the app, an address served already).
    """
    if not url or url[:5].lower() == "data:" or _OWN_PATH.fullmatch(url):
        return url
    address = url.encode("utf-8", "surrogatepass")
    return f"{SERVED_ICON_PREFIX}{_encode(address)}.{_encode(_signature(address))}"


def original_icon_url(value: str | None) -> str | None:
    """The address ``value`` was made from when it is a served address, whoever signed it; ``value`` otherwise.

    A served address made from another one is followed to the end: what comes out is never a served address.
    """
    while value and (served := _SERVED_ADDRESS.fullmatch(value)):
        address = _decode(served.group(1))
        original = _text(address, None) if address is not None else None
        if original is None:
            break
        value = original
    return value


def address_of_token(token: str) -> str | None:
    """The address of an icon's token; None when this instance did not sign it."""
    encoded, _, signature = token.partition(".")
    address, given = _decode(encoded), _decode(signature)
    if address is None or given is None or not hmac.compare_digest(given, _signature(address)):
        return None
    return _text(address, None)


def _signature(address: bytes) -> bytes:
    return hmac.digest(signing_key(), address, hashlib.sha256)


@lru_cache(maxsize=1)
def signing_key() -> bytes:
    """The key of the instance, read once and kept until the process ends: a list signs an address per row, and in test
    mode finding the data directory alone takes milliseconds. The data directory and the key of a process never change.
    """
    try:
        return derive_key(_KEY_PURPOSE)
    except InstanceKeyError as exc:
        logger.warning("The instance key cannot be used: the icons' addresses are signed with a key of this process", exc_info=exc)
        return _PROCESS_KEY


def _encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _decode(text: str) -> bytes | None:
    """The bytes of ``text`` in base64url without padding; None when it holds anything else."""
    try:
        return base64.b64decode(text.encode("ascii") + b"=" * (-len(text) % 4), altchars=b"-_", validate=True) or None
    except (UnicodeEncodeError, binascii.Error):
        return None


def _text(address: bytes, otherwise: str | None) -> str | None:
    try:
        return address.decode("utf-8", "surrogatepass")
    except UnicodeDecodeError:
        return otherwise
