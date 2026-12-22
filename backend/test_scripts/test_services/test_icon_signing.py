"""
PV-I2 · the signed address of an icon the instance serves (LibreFolio 1.5, Privacy).

Under test: ``backend/app/services/icons/signing.py`` (new). ``served_icon_url(address)`` turns the address of another site
into ``/api/v1/icons/<base64url of the address>.<signature>``, HMAC-SHA256 with ``derive_key("icons.v1")``: only the instance
chooses what it fetches. ``original_icon_url`` is the way back and checks no signature; ``address_of_token`` gives the
address only when the signature is right. How the signature itself is written is free.

- ICS-001: what is not another site's address passes unchanged: nothing, ``data:``, a path of the instance, one served already.
- ICS-002: everything else is signed and comes back whole: non-ASCII, half a surrogate pair (no UTF-8 text), texts that are no address, and the paths a browser
  reads as another site (``//site/x``, ``/\\site/x``, a control character).
- ICS-003: ``address_of_token`` refuses another address, another signature, another instance's key, and any other text.
- ICS-004: ``original_icon_url`` reads a wrong signature and the absolute form, and leaves alone what it cannot read. An
  address served more than once comes back to the first one (PV-I3): what it gives is never a served address. What follows a served address, a query or a
  fragment, is the page's own and is dropped.
- ICS-005: the key is the instance's, read once per process; ``signing_key.cache_clear()`` forgets it.
- ICS-006: with an instance key that cannot be used, addresses are signed all the same, with a random key of the process:
  one log line, without the address.

How. Pure: a data directory of the test under ``tmp_path``; no network, no server, no database.

Red until PV-I2: ``signing.py`` does not exist.
"""

import base64
import hashlib
import hmac
import importlib.util
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest
from structlog.testing import capture_logs

from backend.app.services.platform.instance_key import derive_key, instance_key_path
from backend.test_scripts.test_services._icon_lab import _module, own_instance

PREFIX = "/api/v1/icons/"
ADDRESS = "https://site.example/icon.png?size=64&v=2"
#: Too short to be an instance key: ``derive_key`` raises ``InstanceKeyError``.
BAD_KEY = "too-short"


@pytest.fixture
def data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    return own_instance(monkeypatch, tmp_path)


@pytest.fixture
def signing(data_dir: Path) -> Iterator[ModuleType]:
    """The module, with no key of another test in memory, nor of this one afterwards."""
    module = _module("signing")
    module.signing_key.cache_clear()
    yield module
    module.signing_key.cache_clear()


def _token(served: str | None) -> str:
    assert served is not None
    assert served.startswith(PREFIX), served
    return served.removeprefix(PREFIX)


def _flipped(text: str) -> str:
    """``text`` with its first character changed: the first, because the last one of a base64 text may hold unused bits."""
    return ("A" if text[0] != "A" else "B") + text[1:]


# =============================================================================
# ICS-001 · 002 · WHAT PASSES, WHAT IS SIGNED
# =============================================================================


@pytest.mark.parametrize("value", [None, "", "data:image/png;base64,AAAA", "DATA:image/svg+xml,<svg/>", "/", "/api/v1/uploads/file/3", "/icons/asset-types/other.png", "/icons/caffè.png"])
def test_what_is_not_another_site_passes_unchanged(signing: ModuleType, value: str | None) -> None:
    """ICS-001: and so does the way back."""
    assert signing.served_icon_url(value) == value
    assert signing.original_icon_url(value) == value


def test_an_address_already_served_is_not_signed_again(signing: ModuleType) -> None:
    """ICS-001."""
    assert signing.SERVED_ICON_PREFIX == PREFIX
    served = signing.served_icon_url(ADDRESS)
    assert served != ADDRESS
    assert signing.served_icon_url(served) == served


SIGNED = {
    "https": ADDRESS,
    "http": "http://nas.home:8080/icon.png",
    "non-ascii": "https://bücher.example/caffè/图标.png?q=à#é",
    "emoji": "https://site.example/🍰.png",
    "credentials": "https://user:pw@site.example/x",
    "upper-case-scheme": "HTTPS://SITE.EXAMPLE/X",
    "another-scheme": "javascript:alert(1)",
    "starts-like-data": "database:icon",
    "no-address": "not an address",
    "relative": "icons/other.png",
    "other-site-by-two-slashes": "//site.example/x",
    "other-site-by-backslash": "/\\site.example/x",
    "other-site-by-tab": "/\t/site.example/x",
    "other-site-by-line-feed": "/\n/site.example/x",
    "control-character-later": "/icons/other.png\r\nX: 1",
    "nul": "/icons/\0",
    "lone-surrogate": "https://a.example/\ud800",
    "2048-characters": "https://site.example/" + "x" * 2027,
}


@pytest.mark.parametrize("kind", list(SIGNED))
def test_everything_else_is_signed_and_comes_back_whole(signing: ModuleType, kind: str) -> None:
    """ICS-002: the served form is a plain ASCII path of the instance, the address readable in it; same address, same form."""
    address = SIGNED[kind]
    served = signing.served_icon_url(address)
    token = _token(served)
    encoded, separator, signature = token.partition(".")
    assert separator and signature
    assert token.isascii() and token.isprintable() and not set(token) & set(" /\\?#%")
    assert base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode("utf-8", "surrogatepass") == address
    assert signing.address_of_token(token) == address
    assert signing.original_icon_url(served) == address
    assert signing.served_icon_url(address) == served


# =============================================================================
# ICS-003 · THE SIGNATURE
# =============================================================================


def test_a_signature_holds_for_its_own_address_only(signing: ModuleType) -> None:
    """ICS-003: not for another address, not altered, cut, longer or missing."""
    encoded, _, signature = _token(signing.served_icon_url(ADDRESS)).partition(".")
    other = _token(signing.served_icon_url("https://other.example/x")).partition(".")
    assert signing.address_of_token(f"{encoded}.{signature}") == ADDRESS
    for token in (f"{other[0]}.{signature}", f"{encoded}.{other[2]}", f"{_flipped(encoded)}.{signature}", f"{encoded}.{_flipped(signature)}", f"{encoded}.{signature[:8]}", f"{encoded}.{signature}{signature}", f"{encoded}.", encoded):
        assert signing.address_of_token(token) is None, token


@pytest.mark.parametrize("token", ["", ".", "..", "abc", "a.b", "a.b.c", ".abc", "????.????", "è.è", "\0.\0", "=.=", "_w._w", pytest.param("A" * 100_000, id="100000-characters")])
def test_any_other_text_is_no_token(signing: ModuleType, token: str) -> None:
    """ICS-003: an answer, never an exception (``_w`` is a byte that is not UTF-8)."""
    assert signing.address_of_token(token) is None


def test_a_token_of_another_instance_is_refused(signing: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICS-003: the same data directory, another key."""
    monkeypatch.setenv("LIBREFOLIO_INSTANCE_KEY", "a" * 40)
    token = _token(signing.served_icon_url(ADDRESS))
    assert signing.address_of_token(token) == ADDRESS
    monkeypatch.setenv("LIBREFOLIO_INSTANCE_KEY", "b" * 40)
    signing.signing_key.cache_clear()
    assert signing.address_of_token(token) is None


def test_the_signature_is_not_made_with_a_key_of_another_use(signing: ModuleType) -> None:
    """ICS-003: changing the purpose of the key changes every address: ``icons.v1`` is part of the contract."""
    encoded, _, signature = _token(signing.served_icon_url(ADDRESS)).partition(".")
    digests = [hmac.new(derive_key("icons.v1"), message, hashlib.sha256).digest() for message in (ADDRESS.encode(), encoded.encode())]
    written = {form for digest in digests for form in (digest.hex(), base64.urlsafe_b64encode(digest).decode().rstrip("="))}
    assert len(signature) >= 22, "fewer than 128 bits"
    assert any(form.startswith(signature) for form in written), "not HMAC-SHA256 of the address (or of its base64url) with derive_key('icons.v1')"


# =============================================================================
# ICS-004 · THE WAY BACK
# =============================================================================


def test_the_way_back_checks_no_signature_and_reads_the_absolute_form(signing: ModuleType) -> None:
    """ICS-004: «copy image address» of a browser gives the absolute form."""
    served = signing.served_icon_url(ADDRESS)
    encoded = _token(served).partition(".")[0]
    for value in (f"{PREFIX}{encoded}.wrong", f"https://folio.example{served}", f"http://192.168.1.5:6040{served}"):
        assert signing.original_icon_url(value) == ADDRESS, value


@pytest.mark.parametrize("value", [ADDRESS, "not an address", PREFIX, f"{PREFIX}!!!.x", f"{PREFIX}_w.x", f"{PREFIX}è.x", f"https://folio.example{PREFIX}!!!.x", "https://[bad/x"])
def test_the_way_back_leaves_alone_what_it_cannot_read(signing: ModuleType, value: str) -> None:
    """ICS-004."""
    assert signing.original_icon_url(value) == value


def test_an_address_served_more_than_once_comes_back_to_the_first(signing: ModuleType) -> None:
    """ICS-004 (PV-I3): an absolute served address is another site's address for ``served_icon_url``, so it can be signed
    again: pasted in a form, saved, shown and copied once more. The way back does not stop half way."""
    value = ADDRESS
    for origin in ("https://folio.example", "http://192.168.1.5:6040", "https://folio.example"):
        value = f"{origin}{signing.served_icon_url(value)}"
        assert signing.original_icon_url(value) == ADDRESS
        assert signing.original_icon_url(signing.served_icon_url(value)) == ADDRESS


@pytest.mark.parametrize("inner", [f"{PREFIX}!!!.x", f"{PREFIX}_w.x"])
def test_a_served_address_of_something_unreadable_gives_that(signing: ModuleType, inner: str) -> None:
    """ICS-004 (PV-I3): the way back ends, and with what was signed: no exception, no loop."""
    value = f"https://folio.example{inner}"
    assert signing.original_icon_url(signing.served_icon_url(value)) == value


@pytest.mark.parametrize("tail", ["?", "?img_preview=48x48", "?img_preview=48x48&x=/a?b", "#top", "?a=1#top"])
def test_what_the_page_adds_after_a_served_address_is_dropped(signing: ModuleType, tail: str) -> None:
    """ICS-004 (PV-I3): a component of the app adds ``?img_preview=48x48`` to an image's address. The query of the original is in
    the token, and stays. An address that is not a served one keeps all it has."""
    served = signing.served_icon_url(ADDRESS)
    for value in (f"{served}{tail}", f"https://folio.example{served}{tail}"):
        assert signing.original_icon_url(value) == ADDRESS, value
        assert signing.original_icon_url(f"https://folio.example{signing.served_icon_url(value)}{tail}") == ADDRESS, "served twice"
    for value in (f"https://bank.test/a.png{tail}", f"https://bank.test/a.png?x=1{tail}", f"/api/v1/uploads/file/3{tail}", f"{PREFIX}!!!.x{tail}"):
        assert signing.original_icon_url(value) == value


def test_an_address_that_only_mentions_a_served_one_is_left_alone(signing: ModuleType) -> None:
    """ICS-004: the served path in the query of another site is not the served form."""
    value = f"https://site.example/x?next={signing.served_icon_url(ADDRESS)}"
    assert signing.original_icon_url(value) == value


# =============================================================================
# ICS-005 · 006 · THE KEY
# =============================================================================


def test_the_key_is_read_once_per_process(signing: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """ICS-005: with the key file gone, or the data directory moved, the address is signed as before and no new key is made,
    until the key is forgotten. Neither is even looked for: in test mode validating the directory takes milliseconds, and
    a list of a thousand assets would wait for seconds."""
    served = signing.served_icon_url(ADDRESS)
    key_file = instance_key_path()
    assert key_file.is_file()
    key_file.unlink()
    assert signing.served_icon_url(ADDRESS) == served
    assert not key_file.exists()

    second = tmp_path / "second"
    second.mkdir(mode=0o700)
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(second))
    assert signing.address_of_token(_token(served)) == ADDRESS
    assert signing.served_icon_url(ADDRESS) == served
    assert not instance_key_path().exists()

    signing.signing_key.cache_clear()
    assert signing.address_of_token(_token(served)) is None
    assert signing.served_icon_url(ADDRESS) != served
    assert instance_key_path().is_file() and not key_file.exists()


def _another_process(module: ModuleType) -> ModuleType:
    """The same source loaded a second time: what another process would have in memory."""
    spec = importlib.util.spec_from_file_location("icon_signing_of_another_process", module.__file__)
    assert spec is not None and spec.loader is not None
    twin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(twin)
    return twin


def test_without_a_usable_instance_key_a_random_one_signs(signing: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICS-006: a broker list must not fall for an icon. One line for all the addresses, and none of them in it."""
    twin = _another_process(signing)
    monkeypatch.setenv("LIBREFOLIO_INSTANCE_KEY", BAD_KEY)
    with capture_logs() as events:
        tokens = [_token(signing.served_icon_url(f"https://site.example/canary{number}")) for number in range(5)]
        assert [signing.address_of_token(token) for token in tokens] == [f"https://site.example/canary{number}" for number in range(5)]
        assert signing.address_of_token(f"{tokens[0].partition('.')[0]}.{tokens[1].partition('.')[2]}") is None
    assert len(events) == 1, events
    assert events[0]["log_level"] in ("warning", "error")
    assert not any(text in repr(events) for text in ("canary", "site.example", BAD_KEY)), events

    twin.signing_key.cache_clear()
    assert twin.address_of_token(tokens[0]) is None, "the key is the same in every process: anyone who reads the source can sign"
