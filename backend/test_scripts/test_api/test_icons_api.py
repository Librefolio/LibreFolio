"""
Icons API (PV-I2): ``GET /api/v1/icons/{token}`` on the lane's server, in test mode, where the icons are drawn and nothing
leaves the machine. The rules of the route, the cache and the fallback are in ``test_services/test_icon_cache.py``.

- ICA-001: without a session, 401, whether the signature holds or not.
- ICA-002: a signed address gives a PNG, with its headers; the same one again, another one for another address.
- ICA-003: ``.invalid`` is a missing icon, 404; so is every address the test mode refuses. Never a 302.
- ICA-004: a forged signature, 404.
- ICA-005 (PV-I3, Privacy): the answers that show an icon or an avatar carry no address of another site: each one is served,
  and gives its original back; sent back in a form, it is the original that is kept. ``portal_url`` is a link, and stays.
- ICA-006 (PV-I3, Privacy): so do the catalogues of the plugins (price sources, exchange rates, imports, enrichers, plugin
  settings): each icon is the one its plugin declares, served when it is on another site.

The addresses are signed in this process with ``served_icon_url``. A test lane configures no instance key
(``configure_test_runtime`` removes them) and gives every process the same ``LIBREFOLIO_TEST_DATA_DIR``: this process and the
server derive from the same generated ``secrets/instance.key``. No test sets a key here.

Write-scoped: the user this module registers, deleted at the end by its own ``DELETE /auth/users/me``, and one broker and one
asset of ICA-005, deleted at its end.

Red until PV-I2: ``services/icons/signing.py`` does not exist. ICA-005 and ICA-006 red until PV-I3: the answers carry the originals.
"""

import io
import json
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import httpx
import pytest
from PIL import Image

from backend.app.config import get_settings
from backend.app.services.platform.instance_key import derive_key
from backend.app.services.plugin_settings.service import FAMILY_ICON_ATTRIBUTES, FAMILY_REGISTRIES
from backend.test_scripts.icon_addresses import is_external, stored_icon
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


def _icon_fields(node: Any, where: str = "") -> Iterator[tuple[str, Any]]:
    """Every icon or avatar field of an answer's JSON that holds something, with its place."""
    if isinstance(node, dict):
        for key, value in node.items():
            if value is not None and ("icon" in key or "avatar" in key):
                yield f"{where}.{key}", value
            yield from _icon_fields(value, f"{where}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _icon_fields(value, f"{where}[{index}]")


def _of_this_test(answer: Any, row_id: Any, key: str = "id") -> Any:
    """The one row of a list that is this test's: its neighbours' rows are in the shared lists too."""
    (row,) = [row for row in answer if row[key] == row_id]
    return row


def test_the_answers_carry_no_address_of_another_site(signed_in: httpx.Client) -> None:
    """ICA-005: one host of this test only, on the icon of a broker, on its portal, on the icon of an asset and on an avatar."""
    host = f"pvi3-{uuid4().hex[:12]}.invalid"
    broker_icon, portal, asset_icon, avatar = f"https://{host}/broker.png?size=64", f"https://{host}/login?next=/a", f"https://{host}/asset.png", f"https://{host}/me.png"
    broker_id = asset_id = None

    def answered(method: str, path: str, **sent: Any) -> Any:
        answer = signed_in.request(method, f"{API_BASE}{path}", **sent)
        assert answer.is_success, f"{method} {path}: {answer.status_code} {answer.text}"
        return answer.json()

    try:
        (made,) = answered("POST", "/brokers", json=[{"name": f"PV-I3 {uuid4().hex[:12]}", "icon_url": broker_icon, "portal_url": portal}])["results"]
        broker_id = made["broker_id"]
        assert broker_id is not None, made
        name = f"PV-I3 {uuid4().hex[:12]}"
        (made,) = answered("POST", "/assets", json=[{"display_name": name, "currency": "EUR", "icon_url": asset_icon}])["results"]
        asset_id = made["asset_id"]
        assert asset_id is not None, made
        user = answered("PUT", "/settings/user", json={"avatar_url": avatar})
        username = answered("GET", "/auth/me")["user"]["username"]

        def shown() -> dict[str, Any]:
            return {
                "broker": answered("GET", f"/brokers/{broker_id}"),
                "broker in the list": _of_this_test(answered("GET", "/brokers")["items"], broker_id),
                "access": answered("GET", f"/brokers/{broker_id}/access"),
                "asset": answered("GET", "/assets", params={"asset_ids": [asset_id]}),
                "asset in the list": _of_this_test(answered("GET", "/assets/query", params={"search": name}), asset_id),
                "settings": answered("GET", "/settings/user"),
                "user search": _of_this_test(answered("GET", "/users/search", params={"q": username})["items"], username, "username"),
            }

        answers = shown()
        brokers = {".icon_url": broker_icon, ".portal_icon_url": f"https://{host}/favicon.ico"}
        found = {where: {place: stored_icon(value) for place, value in _icon_fields(answer)} for where, answer in answers.items()}
        assert found.pop("access") == {".items[0].avatar_url": avatar}
        assert found == {
            "broker": brokers,
            "broker in the list": brokers,
            "asset": {"[0].icon_url": asset_icon},
            "asset in the list": {".icon_url": asset_icon},
            "settings": {".avatar_url": avatar},
            "user search": {".avatar_url": avatar},
        }
        assert stored_icon(user["avatar_url"]) == avatar, "the answer to the write, as well"
        for where, answer in answers.items():
            is_a_broker = where.startswith("broker")
            assert json.dumps(answer).count(host) == (1 if is_a_broker else 0), f"{where}: the host is in it, outside portal_url"
            assert not is_a_broker or answer["portal_url"] == portal

        # What a form does: it sends back what it was shown. The next answers are the same.
        answered("PATCH", f"/brokers/{broker_id}", json={"icon_url": answers["broker"]["icon_url"]})
        answered("PATCH", "/assets", json=[{"asset_id": asset_id, "icon_url": answers["asset in the list"]["icon_url"]}])
        answered("PUT", "/settings/user", json={"avatar_url": answers["settings"]["avatar_url"]})
        again = {where: {place: stored_icon(value) for place, value in _icon_fields(answer)} for where, answer in shown().items()}
        assert again == {**found, "access": {".items[0].avatar_url": avatar}}
    finally:
        # Both tried, whatever the first says; the user is the module's fixture's
        gone = [signed_in.delete(f"{API_BASE}{path}", params=params) for path, params, row_id in (("/brokers", {"ids": [broker_id], "force": True}, broker_id), ("/assets", {"asset_ids": [asset_id]}, asset_id)) if row_id is not None]
        signed_in.put(f"{API_BASE}/settings/user", json={"avatar_url": None}).raise_for_status()
        assert all(answer.is_success for answer in gone), [answer.text for answer in gone]


def _declared_icons(family: str) -> dict[str, str | None]:
    """The icon each plugin of ``family`` declares, by its code: read from the registry in this process, the test-only ones left out."""
    registry = FAMILY_REGISTRIES[family]
    plugins = {code: registry.get_plugin_instance(code) for code in registry.list_plugin_codes() if not getattr(registry.get_plugin(code), "test_only", False)}
    return {code: getattr(plugin, FAMILY_ICON_ATTRIBUTES[family], None) for code, plugin in plugins.items()}


@pytest.mark.parametrize(
    ("family", "path", "rows_at", "field"),
    [
        pytest.param("asset", "/assets/provider", None, "icon_url", id="price-sources"),
        pytest.param("fx", "/fx/providers", None, "icon_url", id="exchange-rates"),
        pytest.param("brim", "/brokers/import/plugins", None, "icon_url", id="imports"),
        pytest.param("enricher", "/assets/enrichers", "enrichers", "icon", id="enrichers"),
    ],
)
def test_the_catalogues_of_the_plugins_carry_no_address_of_another_site(signed_in: httpx.Client, family: str, path: str, rows_at: str | None, field: str) -> None:
    """ICA-006: the frontend shows these icons beside every plugin's name."""
    declared = _declared_icons(family)
    answer = signed_in.get(f"{API_BASE}{path}")
    assert answer.status_code == 200, answer.text
    rows = answer.json()[rows_at] if rows_at else answer.json()
    listed = {row["code"]: row[field] for row in rows if row["code"] in declared}
    assert {code: stored_icon(icon) for code, icon in listed.items()} == {code: declared[code] for code in listed}
    assert not [place for place, icon in _icon_fields(rows) if is_external(icon)], "an address of another site, in a plugin this test does not know"
    # A lane's server serves only the test enricher (LIBREFOLIO_ENRICHERS_ENABLED=mockenrich), so no real one is listed here:
    # their icons are proven in process by ICT-054 (test_schemas/test_icon_address.py).
    if family != "enricher" and any(is_external(icon) for icon in declared.values()):
        assert any(is_external(declared[code]) for code in listed), f"barrier: no plugin with an icon on another site is listed: {sorted(listed)}"


def test_the_catalogue_of_the_plugin_settings_carries_no_address_of_another_site(signed_in: httpx.Client) -> None:
    """ICA-006: every family in one list, and the groups, which show the icon of a plugin that reads them."""
    declared = {(family, code): icon for family in FAMILY_ICON_ATTRIBUTES for code, icon in _declared_icons(family).items()}
    answer = signed_in.get(f"{API_BASE}/settings/plugins")
    assert answer.status_code == 200, answer.text
    entries = {(entry["family"], entry["plugin_code"]): entry["icon_url"] for entry in answer.json()["plugins"]}
    plugins = {key: icon for key, icon in entries.items() if key in declared}
    assert {key: stored_icon(icon) for key, icon in plugins.items()} == {key: declared[key] for key in plugins}
    others = {key: icon for key, icon in entries.items() if key not in declared}
    assert {stored_icon(icon) for icon in others.values()} <= {None, *declared.values()}, f"the icon of a group is not a plugin's: {others}"
    with_settings = [key for key, icon in declared.items() if is_external(icon) and getattr(FAMILY_REGISTRIES[key[0]].get_plugin(key[1]), "settings_fields", ())]
    if with_settings:
        assert any(is_external(declared[key]) for key in plugins), f"barrier: no plugin with an icon on another site is listed: {sorted(plugins)}"
