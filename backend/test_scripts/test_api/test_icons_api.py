"""
Icons API (PV-I2): ``GET /api/v1/icons/{token}`` on the lane's server, in test mode, where the icons are drawn and nothing
leaves the machine. The rules of the route, the cache and the fallback are in ``test_services/test_icon_cache.py``.

- ICA-001: without a session, 401, whether the signature holds or not.
- ICA-002: a signed address gives a PNG, with its headers; the same one again, another one for another address.
- ICA-003: ``.invalid`` is a missing icon, 404; so is every address the test mode refuses. Never a 302.
- ICA-004: a forged signature, 404.

The addresses are signed in this process with ``served_icon_url``. A test lane configures no instance key
(``configure_test_runtime`` removes them) and gives every process the same ``LIBREFOLIO_TEST_DATA_DIR``: this process and the
server derive from the same generated ``secrets/instance.key``. No test sets a key here.

Write-scoped: the one row is the user this module registers, deleted at the end by its own ``DELETE /auth/users/me``.

Red until PV-I2: ``services/icons/signing.py`` does not exist.
"""

import io
from collections.abc import Iterator
from uuid import uuid4

import httpx
import pytest
from PIL import Image

from backend.app.config import get_settings
from backend.app.services.platform.instance_key import derive_key
from backend.test_scripts.test_server_helper import _TestingServerManager
from backend.test_scripts.test_services._icon_lab import _module

settings = get_settings()
SERVER = f"http://localhost:{settings.TEST_PORT}"
API_BASE = f"{SERVER}/api/v1"
TIMEOUT = 30.0
#: How a browser asks for the ``src`` of an ``<img>``: what is sent to the original, when anything is.
IMAGE = {"Sec-Fetch-Dest": "image", "Accept": "image/avif,image/webp,*/*;q=0.8"}


@pytest.fixture(scope="module")
def test_server() -> Iterator[None]:
    """The lane's shared backend under the runner, else one of this module."""
    with _TestingServerManager() as manager:
        if not manager.start_server():
            pytest.fail("Failed to start test server")
        yield


@pytest.fixture(scope="module")
def signed_in(test_server: None) -> Iterator[httpx.Client]:
    """A client of a regular user of this module, which follows no redirect."""
    # Random, not unique_id(): that is a clock and a counter, the same in two processes that start together.
    name = f"icons_{uuid4().hex[:12]}"
    password = f"Initial-{uuid4().hex[:12]}1"
    with httpx.Client(timeout=TIMEOUT, follow_redirects=False) as client:
        registered = client.post(f"{API_BASE}/auth/register", json={"username": name, "email": f"{name}@example.com", "password": password})
        assert registered.status_code == 201, registered.text
        login = client.post(f"{API_BASE}/auth/login", json={"username": name, "password": password})
        assert login.status_code == 200, login.text
        try:
            yield client
        finally:
            deleted = client.delete(f"{API_BASE}/auth/users/me")
            assert deleted.status_code == 200, f"Cleanup: {deleted.text}"


def _url(address: str) -> str:
    """The full address the server gives for the icon at ``address``, signed here. Barrier: with the instance key and not with a
    random one of this process, which the server would refuse: ``derive_key`` raises when the key cannot be used."""
    derive_key("icons.v1")
    served = _module("signing").served_icon_url(address)
    assert served is not None and served.startswith("/api/v1/icons/")
    return f"{SERVER}{served}"


#: Fixed: in test mode an icon is drawn from its address and nothing is kept, so no other test can touch these; two addresses
#: at random could, once in a while, be given the same colour.
ADDRESS = "https://site.example/a/icon.png"
OTHER = "https://other.example/icon.png"


def _forged(url: str) -> str:
    """``url`` with the first character of its signature changed."""
    head, _, signature = url.rpartition(".")
    return f"{head}.{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"


def test_without_a_session_the_answer_is_401(test_server: None) -> None:
    """ICA-001."""
    url = _url(ADDRESS)
    for path in (url, _forged(url)):
        answer = httpx.get(path, headers=IMAGE, timeout=TIMEOUT, follow_redirects=False)
        assert answer.status_code == 401, answer.text


def test_a_signed_address_gives_a_png(signed_in: httpx.Client) -> None:
    """ICA-002."""
    first, second = _url(ADDRESS), _url(OTHER)
    answer = signed_in.get(first, headers=IMAGE)
    assert answer.status_code == 200, answer.text
    assert answer.headers.get_list("content-type") == ["image/png"]
    assert answer.headers.get_list("x-content-type-options") == ["nosniff"]
    assert {word.strip() for word in answer.headers["cache-control"].split(",")} == {"private", "max-age=86400"}
    with Image.open(io.BytesIO(answer.content)) as image:
        assert image.format == "PNG"
    assert signed_in.get(first, headers=IMAGE).content == answer.content
    assert signed_in.get(second, headers=IMAGE).content != answer.content


@pytest.mark.parametrize("address", ["https://logo.invalid/x.png", "https://user:pw@site.example/x.png", "//site.example/x.png", "not an address"])
def test_an_icon_the_test_mode_refuses_is_missing(signed_in: httpx.Client, address: str) -> None:
    """ICA-003."""
    answer = signed_in.get(_url(address), headers=IMAGE)
    assert (answer.status_code, answer.headers.get("location")) == (404, None)


def test_a_forged_signature_is_missing(signed_in: httpx.Client) -> None:
    """ICA-004: the same address, rightly signed, is there."""
    url = _url(ADDRESS)
    assert signed_in.get(url, headers=IMAGE).status_code == 200
    answer = signed_in.get(_forged(url), headers=IMAGE)
    assert (answer.status_code, answer.headers.get("location")) == (404, None)
