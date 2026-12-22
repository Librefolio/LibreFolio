"""The check for a newer release, made by the server (PV-U1): the setting, the lookup and the two routes.

(a) The global setting ``update_check_enabled`` is a ``bool``, on by default. In the managed profile it is off whatever
    the row says, and a save is refused: the hosting provider updates the instance.
(b) ``latest_release()`` asks GitHub's fixed address, without the version of the app nor anything of the instance, and
    answers ``released``, ``none`` or ``error``. A release counts only when it is a stable one whose page is on the
    project's GitHub. An answer is kept one hour; a failure, and an explicit check, ask again after one minute at most.
    In test mode nothing is asked.
(c) ``GET /system/latest-release``: with the setting off, only an administrator's explicit check asks GitHub; in the
    managed profile the route, and the container image's, do not exist.
(d) ``GET /system/instance`` says whether the check is on.

How: a private SQLite file (the fixtures of ``test_backup_cleanup_settings.py``), ``httpx.MockTransport`` in place of
GitHub and a clock moved by hand. Isolation: pure. No lane database, no server, no network.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

import backend.app.api.v1.system as system_api
import backend.app.api.v1.system.container_image as container_image_api
import backend.app.api.v1.system.latest_release as latest_release_api
from backend.app.api.v1.auth import get_current_user
from backend.app.db.session import get_session_generator
from backend.app.schemas.settings import GLOBAL_SETTINGS_DEFAULTS, SETTINGS_REGISTRY
from backend.app.schemas.system import ContainerImageStatusResponse, LatestReleaseResponse
from backend.app.services.accounts.settings_service import GlobalSettingLockedError
from backend.app.services.platform import release_check
from backend.test_scripts.test_services import test_backup_cleanup_settings as sibling

# The fixtures and helpers of the sibling suite (a private database with the seeded settings).
database = sibling.database
engine = sibling.engine
_effective = sibling._effective
_listed = sibling._listed
_row = sibling._row
_save = sibling._save

KEY = "update_check_enabled"
OTHER_KEY = "backup_cleanup_max_days"
PROFILE_VARIABLE = "LIBREFOLIO_PROFILE"
RELEASE_PAGE = "https://github.com/Librefolio/LibreFolio/releases/tag/v9.8.7"
PAYLOAD = {"tag_name": "v9.8.7", "html_url": RELEASE_PAGE, "name": "Release 9.8.7", "draft": False, "prerelease": False}
RELEASED = LatestReleaseResponse(status="released", version="9.8.7", tag="v9.8.7", url=RELEASE_PAGE, name="Release 9.8.7")
HOUR = 3600
MINUTE = 60


@pytest.fixture(autouse=True)
def _self_hosted_and_no_kept_answer(monkeypatch: pytest.MonkeyPatch, tmp_path):
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")  # get_settings() reads no .env, only this environment
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))  # and never looks at the lane's data
    monkeypatch.setenv(PROFILE_VARIABLE, "selfhosted")
    # The lookup itself asks nothing in test mode: every case below, but the one that says so, runs as a real server.
    monkeypatch.setattr(release_check, "is_test_mode", lambda: False)
    release_check.reset_release_cache()
    yield
    release_check.reset_release_cache()


class GitHub:
    """A stand-in for GitHub's API: what it answers, what it was asked, and the clock of the server."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.reply = lambda: httpx.Response(200, json=PAYLOAD)
        self.now = 1_000.0

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.reply()

    async def ask(self, *, manual: bool = False) -> LatestReleaseResponse:
        async with httpx.AsyncClient(transport=httpx.MockTransport(self.handler)) as client:
            return await release_check.latest_release(manual=manual, client=client, clock=lambda: self.now)


@pytest.fixture
def github() -> GitHub:
    return GitHub()


# =============================================================================
# (a) the setting
# =============================================================================


def test_the_setting_is_a_switch_on_by_default():
    entry = GLOBAL_SETTINGS_DEFAULTS.get(KEY)
    assert entry is not None, f"red until PV-U1: GLOBAL_SETTINGS_DEFAULTS has no {KEY}"
    assert (entry["value"], entry["type"]) == ("true", "bool"), f"{KEY} is a bool, on by default: {entry}"
    assert entry["description"], "and it says what it is"
    assert SETTINGS_REGISTRY.global_.UPDATE_CHECK_ENABLED.key == KEY


@pytest.mark.asyncio
async def test_self_hosted_the_owner_switches_it_off(engine):
    assert await _effective(engine, KEY) is True, "seeded: on"
    await _save(engine, (KEY, "false"))
    assert await _effective(engine, KEY) is False
    assert (await _listed(engine))[KEY] == "false"


@pytest.mark.asyncio
async def test_managed_it_is_off_whatever_the_row_says_and_a_save_is_refused(engine, monkeypatch):
    await _save(engine, (KEY, "true"))
    other = (await _row(engine, OTHER_KEY)).value
    monkeypatch.setenv(PROFILE_VARIABLE, "managed")

    assert await _effective(engine, KEY) is False
    assert (await _listed(engine))[KEY] == "false", "GET /settings/global says the value in force"
    with pytest.raises(GlobalSettingLockedError) as refused:
        await _save(engine, (OTHER_KEY, "7"), (KEY, "true"))
    assert (refused.value.key, refused.value.variable) == (KEY, PROFILE_VARIABLE)
    assert (await _row(engine, OTHER_KEY)).value == other != "7", "nothing of the same save was written either"


# =============================================================================
# (b) the lookup
# =============================================================================


@pytest.mark.asyncio
async def test_a_stable_release_is_read_from_the_fixed_address_and_nothing_is_sent_about_the_instance(github):
    assert await github.ask() == RELEASED

    (request,) = github.requests
    assert (request.method, str(request.url)) == ("GET", "https://api.github.com/repos/Librefolio/LibreFolio/releases/latest")
    assert request.headers["accept"] == "application/vnd.github+json"
    assert request.headers["user-agent"] == "LibreFolio", "no version of the app, nor of its libraries"
    assert not {"authorization", "cookie"} & set(request.headers), dict(request.headers)


@pytest.mark.asyncio
async def test_no_release_yet_is_none(github):
    github.reply = lambda: httpx.Response(404, json={"message": "Not Found"})
    assert await github.ask() == LatestReleaseResponse(status="none")


@pytest.mark.asyncio
async def test_a_release_without_a_name_is_still_one(github):
    github.reply = lambda: httpx.Response(200, json={**PAYLOAD, "name": None})
    assert await github.ask() == RELEASED.model_copy(update={"name": ""})


def _payload(**changes: object):
    return lambda: httpx.Response(200, json={**PAYLOAD, **changes})


def _unreachable():
    raise httpx.ConnectTimeout("offline install")


@pytest.mark.parametrize(
    "reply",
    [
        _unreachable,
        lambda: httpx.Response(500),
        lambda: httpx.Response(403, json={"message": "rate limit exceeded"}),
        lambda: httpx.Response(302, headers={"location": "https://example.com/elsewhere"}),
        lambda: httpx.Response(200, content=b"<html>not json"),
        lambda: httpx.Response(200, json=[PAYLOAD]),
        lambda: httpx.Response(200, json={"html_url": RELEASE_PAGE}),
        _payload(draft=True),
        _payload(prerelease=True),
        _payload(draft="false"),
        _payload(tag_name="v9.8.7-rc1"),
        _payload(tag_name="9.8"),
        _payload(tag_name=987),
        _payload(name=["Release"]),
        _payload(html_url=None),
        _payload(html_url="https://example.com/r"),
        _payload(html_url="http://github.com/Librefolio/LibreFolio/releases/tag/v9.8.7"),
        _payload(html_url="https://github.com/Librefolio-not/LibreFolio"),
        _payload(html_url="https://github.com/Librefolio/../someone/else"),
        _payload(html_url="https://github.com/Librefolio/%2e%2e/someone/else"),
        _payload(html_url="https://github.com/Librefolio/x\\..\\..\\someone"),
    ],
    ids=[
        "unreachable",
        "server-error",
        "rate-limited",
        "redirect",
        "not-json",
        "a-list",
        "no-tag",
        "draft",
        "prerelease",
        "draft-as-text",
        "candidate-tag",
        "short-tag",
        "tag-not-text",
        "name-not-text",
        "no-page",
        "foreign-page",
        "plain-http",
        "lookalike-owner",
        "dot-segments",
        "encoded-dots",
        "backslashes",
    ],
)
@pytest.mark.asyncio
async def test_anything_else_is_an_error_that_carries_nothing(github, reply):
    github.reply = reply
    assert await github.ask() == LatestReleaseResponse(status="error")


@pytest.mark.asyncio
async def test_two_calls_within_an_hour_ask_github_once(github):
    assert await github.ask() == RELEASED
    github.now += HOUR - 1
    assert await github.ask() == RELEASED
    assert len(github.requests) == 1

    github.now += 1
    await github.ask()
    assert len(github.requests) == 2


@pytest.mark.asyncio
async def test_an_explicit_check_skips_the_kept_answer_but_not_more_than_once_a_minute(github):
    await github.ask()
    github.now += MINUTE - 1
    await github.ask(manual=True)
    assert len(github.requests) == 1

    github.now += 1
    await github.ask(manual=True)
    assert len(github.requests) == 2


@pytest.mark.asyncio
async def test_a_failure_is_kept_one_minute_only(github):
    github.reply = _unreachable
    await github.ask()
    github.now += MINUTE - 1
    github.reply = _payload()
    assert (await github.ask()).status == "error", "not asked again at once"
    assert len(github.requests) == 1

    github.now += 1
    assert await github.ask() == RELEASED
    assert len(github.requests) == 2


@pytest.mark.asyncio
async def test_calls_that_arrive_together_share_one_request(github):
    answer = asyncio.Event()
    asked = []

    async def handler(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        await answer.wait()
        return httpx.Response(200, json=PAYLOAD)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        calls = [asyncio.create_task(release_check.latest_release(client=client, clock=lambda: github.now)) for _ in range(3)]
        for _ in range(20):
            await asyncio.sleep(0)
        answer.set()
        assert await asyncio.gather(*calls) == [RELEASED] * 3
    assert len(asked) == 1


@pytest.mark.asyncio
async def test_the_servers_own_client_waits_five_seconds_and_follows_no_redirect(github, monkeypatch):
    options: list[dict[str, object]] = []
    real_client = httpx.AsyncClient

    def client(**kwargs):
        options.append(kwargs)
        return real_client(transport=httpx.MockTransport(github.handler), **kwargs)

    monkeypatch.setattr(release_check.httpx, "AsyncClient", client)

    assert await release_check.latest_release() == RELEASED
    assert options == [{"timeout": 5.0, "follow_redirects": False}]


@pytest.mark.asyncio
async def test_in_test_mode_nothing_is_asked(monkeypatch):
    def no_network(**_kwargs):
        raise AssertionError("a test lane reached for the network")

    monkeypatch.setattr(release_check, "is_test_mode", lambda: True)
    monkeypatch.setattr(release_check.httpx, "AsyncClient", no_network)

    assert await release_check.latest_release(manual=True) == LatestReleaseResponse(status="none")


# =============================================================================
# (c) the routes
# =============================================================================


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    """Every lookup the route starts, as its ``manual`` flag; none reaches GitHub."""
    calls: list[bool] = []

    async def lookup(*, manual: bool = False) -> LatestReleaseResponse:
        calls.append(manual)
        return RELEASED

    async def image(_tag: str) -> ContainerImageStatusResponse:
        return ContainerImageStatusResponse(status="published")

    monkeypatch.setattr(latest_release_api, "latest_release", lookup)
    monkeypatch.setattr(container_image_api, "probe_container_image", image)
    return calls


@pytest_asyncio.fixture
async def get(engine):
    """``await get(url, as_user=…)``: the system router on a private database; ``as_user`` is ``admin``, ``user`` or none."""
    app = FastAPI()
    app.include_router(system_api.router, prefix="/api/v1")
    who: dict[str, str | None] = {"as_user": None}

    async def current_user() -> SimpleNamespace:
        if who["as_user"] is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        return SimpleNamespace(id=41, is_superuser=who["as_user"] == "admin")

    async def session():
        async with AsyncSession(engine) as private:
            yield private

    app.dependency_overrides[get_current_user] = current_user
    app.dependency_overrides[get_session_generator] = session

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:

        async def request(url: str, *, as_user: str | None = "user", **params: str) -> httpx.Response:
            who["as_user"] = as_user
            return await client.get(f"/api/v1/system/{url}", params=params)

        yield request


@pytest.mark.asyncio
async def test_the_release_route_needs_a_session(get, asked):
    assert (await get("latest-release", as_user=None)).status_code == 401
    assert asked == []


@pytest.mark.asyncio
@pytest.mark.parametrize("as_user", ["admin", "user"])
async def test_with_the_check_on_everyone_gets_the_release(get, asked, as_user):
    assert (await get("latest-release", as_user=as_user)).json() == RELEASED.model_dump()
    assert (await get("latest-release", as_user=as_user, manual="true")).status_code == 200
    assert asked == [False, True]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("as_user", "manual", "lookups"),
    [("admin", "false", []), ("user", "false", []), ("user", "true", []), ("admin", "true", [True])],
    ids=["admin-automatic", "user-automatic", "user-by-hand", "admin-by-hand"],
)
async def test_with_the_check_off_only_an_administrator_asking_by_hand_reaches_github(engine, get, asked, as_user, manual, lookups):
    await _save(engine, (KEY, "false"))

    body = (await get("latest-release", as_user=as_user, manual=manual)).json()

    assert asked == lookups
    assert body["status"] == ("released" if lookups else "disabled"), body


@pytest.mark.asyncio
@pytest.mark.parametrize(("url", "params"), [("latest-release", {"manual": "true"}), ("container-image-status", {"tag": "1.2.3"})], ids=["release", "image"])
async def test_a_managed_instance_has_neither_route(get, asked, monkeypatch, url, params):
    assert (await get(url, as_user="admin", **params)).status_code == 200, "the control: self-hosted, the route answers"
    asked.clear()
    monkeypatch.setenv(PROFILE_VARIABLE, "managed")

    response = await get(url, as_user="admin", **params)

    assert (response.status_code, response.json()) == (404, {"detail": "Not Found"})
    assert asked == []


# =============================================================================
# (d) the public configuration
# =============================================================================


@pytest.mark.asyncio
async def test_the_public_configuration_says_whether_the_check_is_on(engine, get, monkeypatch):
    async def says() -> bool:
        response = await get("instance", as_user=None)
        assert response.status_code == 200, response.text
        return response.json()["update_check_enabled"]

    assert await says() is True
    await _save(engine, (KEY, "false"))
    assert await says() is False
    await _save(engine, (KEY, "true"))
    monkeypatch.setenv(PROFILE_VARIABLE, "managed")
    assert await says() is False
