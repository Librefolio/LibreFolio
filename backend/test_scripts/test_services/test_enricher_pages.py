# ruff: noqa: PLC0415 — the module under test is imported inside each test on purpose: red on HEAD, every test fails for its own reason
"""The source's page of each enricher of an asset (lane 82, lot ENR-LINK): ``services/enrichers/pages.py``.

The contract pinned here, ``async def page_urls(configs) -> dict[owner, dict[code, url]]``:

1. **Every owner of the input is in the output**: ``configs`` maps an owner (an asset id) to that asset's
   ``asset_enrichers.config`` (code → stored binding); an owner whose config is empty, or whose codes give no URL,
   answers ``{}``.
2. **A code is present only when** the registry serves the enricher (installed; a test-only one only in test mode;
   listed by ``LIBREFOLIO_ENRICHERS_ENABLED`` when it is set) **and** its ``page_url`` answers a non-empty URL (``None``
   and ``""`` give no key).
3. **The binding passed** is ``EnricherBinding(identifier_type, identifier, params=<the other keys of the stored
   object>)``.
4. **One plugin per code per call** (``usable.configured_enricher(code)``), never one per asset: the synthetic
   enrichers count the instances built, whatever path built them (the registry builds a new one on every lookup).
5. **A ``page_url`` that raises** gives no key for that code, the call does not fail, the other codes still answer, and
   a warning or error line names the code (wording not pinned).
6. **A URL showing a secret** of the plugin's settings (``plugin.settings.secret_values()``) is withheld, no key — as
   ``assets/core.py:public_asset_url`` does for the price providers; the same plugin with a URL that shows none answers
   it (presence barrier).

The synthetic enrichers are ``MockEnricher`` subclasses (test-only, no settings fields: ``configure_instance`` returns
them untouched, so no database is read) registered in the process's own ``EnricherRegistry`` under unique ``pg_*``
codes and removed at teardown. The real ``mockenrich`` is read once, in test mode, for the URL it declares.

Red on HEAD 331f1b6f3: ``backend/app/services/enrichers/pages.py`` does not exist; every test imports it in its body,
so each one fails on the missing module, never at collection.

Pure: no database, no server, no network.
"""

from __future__ import annotations

import threading
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from structlog.testing import capture_logs

from backend.app.config import is_test_mode
from backend.app.services.enricher_providers.mockenrich.plugin import MockEnricher
from backend.app.services.enrichers.base import EnricherBinding
from backend.app.services.enrichers.registry import EnricherRegistry
from backend.app.services.platform import provider_registry
from backend.app.services.plugin_settings.contract import BoundSettings

VARIABLE = "LIBREFOLIO_ENRICHERS_ENABLED"
MOCK_CODE = "mockenrich"
CODE_PREFIX = "pg_"
CLASS_PREFIX = "PagesEnricher_"
SECRET = "pg-secret-token-7f3a9c"
LOG_CANARY = "enricher pages test: the capture reaches the pages logger"


def _ident(tag: str) -> str:
    """An identifier no other test uses."""
    return f"PG{tag}{uuid.uuid4().hex[:10].upper()}"


def _entry(identifier: str, **params: Any) -> dict[str, Any]:
    """A binding as ``asset_enrichers.config`` stores it: the two fixed keys, then the plugin's free ones."""
    return {"identifier_type": "ISIN", "identifier": identifier, **params}


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture(autouse=True)
def pages_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Test mode (the synthetic enrichers and ``mockenrich`` are test-only), a data directory of this test, no allow-list
    inherited; the once-only report of unknown codes starts over."""
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv(VARIABLE, raising=False)
    assert is_test_mode() is True, "barrier: LIBREFOLIO_TEST_MODE=1 puts the process in test mode"
    provider_registry._report_unknown_enabled.cache_clear()
    yield
    provider_registry._report_unknown_enabled.cache_clear()


@dataclass
class Fake:
    """A registered ``MockEnricher`` subclass: its code, the instances built of it and the bindings it was asked for."""

    code: str
    built: list[int] = field(default_factory=list)
    asked: list[EnricherBinding] = field(default_factory=list)

    def url(self, identifier: str) -> str:
        """The URL it answers for ``identifier`` (mode ``url``)."""
        return f"https://{self.code}.invalid/page/{identifier}"


def _answer(handle: Fake, mode: str, identifier: str) -> str | None:
    """What a synthetic enricher's ``page_url`` answers in ``mode`` (see ``fake``)."""
    if mode == "none":
        return None
    if mode == "empty":
        return ""
    if mode == "raise":
        raise RuntimeError(f"{handle.code}: page_url fails on purpose")
    if mode == "secret" and identifier.endswith("S"):
        return f"{handle.url(identifier)}?token={SECRET}"
    return handle.url(identifier)


@pytest.fixture
def fake() -> Iterator[Callable[..., Fake]]:
    """``fake(tag, mode=…, secret=…)`` registers a MockEnricher subclass under a unique ``pg_<tag>_…`` code.

    ``mode``: ``url`` answers ``Fake.url(identifier)``; ``none`` answers ``None``; ``empty`` answers ``""``; ``raise``
    raises ``RuntimeError``; ``secret`` answers ``Fake.url`` with ``SECRET`` in its query when the identifier ends with
    ``S``, ``Fake.url`` alone otherwise. ``secret=True`` gives the instance a bound secret ``SECRET`` (no field, so no
    setting is missing). Every instance built and every binding asked are recorded. Removed at teardown.
    """
    made: list[Fake] = []

    def register(tag: str, *, mode: str = "url", secret: bool = False) -> Fake:
        code = f"{CODE_PREFIX}{tag}_{uuid.uuid4().hex[:8]}"
        handle = Fake(code=code)
        lock = threading.Lock()

        def init(self, *args: Any, **kwargs: Any) -> None:
            with lock:
                handle.built.append(id(self))

        def page_url(self, binding: EnricherBinding) -> str | None:
            with lock:
                handle.asked.append(binding)
            return _answer(handle, mode, binding.identifier)

        attributes: dict[str, Any] = {"code": code, "name": f"Pages {tag} (testing)", "__init__": init, "page_url": page_url}
        if secret:
            bound = BoundSettings((), {}, {"token": SECRET})
            attributes["settings"] = property(lambda self: bound)
        EnricherRegistry.register(type(f"{CLASS_PREFIX}{tag}_{code}", (MockEnricher,), attributes))
        made.append(handle)
        assert EnricherRegistry.get_plugin(code) is not None, f"barrier: {code} is served after its registration"
        handle.built.clear()  # the barrier's lookup builds nothing, but the count starts from the test's own call
        return handle

    yield register
    storage = EnricherRegistry._get_storage()
    for handle in made:
        stored = storage.get(handle.code)
        if stored is not None and getattr(stored, "__name__", "").startswith(CLASS_PREFIX):
            storage.pop(handle.code, None)


# =============================================================================
# 1–3. every owner answered, a code only when served and with a URL, the binding passed
# =============================================================================


@pytest.mark.asyncio
async def test_every_owner_is_answered_and_an_empty_config_is_an_empty_dict(fake: Callable[..., Fake]) -> None:
    from backend.app.services.enrichers.pages import page_urls

    one = fake("own")
    bound = _ident("A")
    configs: dict[int, dict[str, dict[str, Any]]] = {101: {one.code: _entry(bound)}, 102: {}}

    result = await page_urls(configs)

    assert set(result) == set(configs), f"every owner of the input is answered: {sorted(result)}"
    assert result[101] == {one.code: one.url(bound)}, f"barrier: the owner with a binding gets its URL: {result[101]}"
    assert result[102] == {}, f"an owner with an empty config answers {{}}: {result[102]}"


@pytest.mark.asyncio
async def test_an_empty_input_answers_an_empty_output() -> None:
    from backend.app.services.enrichers.pages import page_urls

    assert await page_urls({}) == {}


@pytest.mark.asyncio
async def test_the_real_mockenrich_answers_the_url_it_declares() -> None:
    from backend.app.services.enrichers.pages import page_urls

    identifier = _ident("M")

    result = await page_urls({7: {MOCK_CODE: _entry(identifier)}})

    assert result == {7: {MOCK_CODE: f"https://mockenrich.invalid/{identifier}"}}, result


@pytest.mark.asyncio
async def test_a_code_not_served_or_without_a_url_has_no_key(fake: Callable[..., Fake], monkeypatch: pytest.MonkeyPatch) -> None:
    """Not installed, switched off by the allow-list, ``None``, ``""``: no key. The served one with a URL, beside them in
    the same config, answers it (presence barrier)."""
    from backend.app.services.enrichers.pages import page_urls

    good, off, none, empty = fake("good"), fake("off"), fake("none", mode="none"), fake("empty", mode="empty")
    monkeypatch.setenv(VARIABLE, ",".join([MOCK_CODE, good.code, none.code, empty.code]))
    assert EnricherRegistry.get_plugin(off.code) is None, f"barrier: {off.code} is switched off by {VARIABLE}"
    identifier = _ident("B")
    config = {
        "nosuchenricher": _entry(identifier),
        off.code: _entry(identifier),
        none.code: _entry(identifier),
        empty.code: _entry(identifier),
        good.code: _entry(identifier),
    }

    result = await page_urls({5: config})

    assert result == {5: {good.code: good.url(identifier)}}, f"only the served code with a URL: {result}"
    assert off.asked == [], f"a switched-off enricher is never asked: {off.asked}"


@pytest.mark.asyncio
async def test_the_binding_passed_is_the_two_fixed_keys_and_the_free_ones_as_params(fake: Callable[..., Fake]) -> None:
    from backend.app.services.enrichers.pages import page_urls

    one = fake("params")
    identifier = _ident("P")
    stored = {"identifier_type": "TICKER", "identifier": identifier, "mic": "MTA", "platform": "ETF"}

    result = await page_urls({9: {one.code: stored}})

    assert result == {9: {one.code: one.url(identifier)}}, f"barrier: the URL is answered: {result}"
    assert one.asked == [EnricherBinding(identifier_type="TICKER", identifier=identifier, params={"mic": "MTA", "platform": "ETF"})], one.asked


# =============================================================================
# 4. one plugin per code per call
# =============================================================================


@pytest.mark.asyncio
async def test_each_code_is_bound_once_per_call_whatever_the_number_of_owners(fake: Callable[..., Fake]) -> None:
    """Three owners bound to ``first``, two of them to ``second`` too: one instance of each built, every binding asked."""
    from backend.app.services.enrichers.pages import page_urls

    first, second = fake("first"), fake("second")
    ids = {owner: _ident(f"O{owner}") for owner in (11, 12, 13)}
    configs = {
        11: {first.code: _entry(ids[11]), second.code: _entry(ids[11])},
        12: {first.code: _entry(ids[12])},
        13: {second.code: _entry(ids[13]), first.code: _entry(ids[13])},
    }

    result = await page_urls(configs)

    assert result == {
        11: {first.code: first.url(ids[11]), second.code: second.url(ids[11])},
        12: {first.code: first.url(ids[12])},
        13: {second.code: second.url(ids[13]), first.code: first.url(ids[13])},
    }, f"barrier: every binding answered: {result}"
    assert sorted(binding.identifier for binding in first.asked) == sorted(ids.values()), first.asked
    assert len(first.built) == 1, f"{first.code} taken once for the call, not once per asset: {len(first.built)} instances"
    assert len(second.built) == 1, f"{second.code} taken once for the call, not once per asset: {len(second.built)} instances"


# =============================================================================
# 5. a page_url that raises
# =============================================================================


@pytest.mark.asyncio
async def test_a_page_url_that_raises_gives_no_key_and_never_fails_the_read(fake: Callable[..., Fake]) -> None:
    from backend.app.services.enrichers import pages

    broken, healthy = fake("broken", mode="raise"), fake("healthy")
    identifier = _ident("R")
    configs = {21: {broken.code: _entry(identifier), healthy.code: _entry(identifier)}, 22: {broken.code: _entry(identifier)}}

    with capture_logs() as events:
        pages.logger.info(LOG_CANARY)
        result = await pages.page_urls(configs)

    assert any(event.get("event") == LOG_CANARY for event in events), f"barrier: the pages logger reaches capture_logs: {events}"
    assert broken.asked, "barrier: the broken enricher was asked"
    assert result == {21: {healthy.code: healthy.url(identifier)}, 22: {}}, f"no key for the code that raised, the others answer: {result}"
    logged = [event for event in events if event.get("log_level") in {"warning", "error", "exception"} and broken.code in {str(value) for value in event.values()}]
    assert logged, f"a warning or error line names {broken.code}: {events}"


# =============================================================================
# 6. a URL showing a secret
# =============================================================================


@pytest.mark.asyncio
async def test_a_url_showing_a_secret_of_the_plugin_is_withheld(fake: Callable[..., Fake]) -> None:
    """The same keyed plugin: its URL without the secret is answered (presence barrier), the one with it has no key."""
    from backend.app.services.enrichers.pages import page_urls

    keyed = fake("keyed", mode="secret", secret=True)
    clean, leaking = _ident("C"), f"{_ident('L')}S"
    configs = {31: {keyed.code: _entry(clean)}, 32: {keyed.code: _entry(leaking)}}

    result = await page_urls(configs)

    assert result[31] == {keyed.code: keyed.url(clean)}, f"barrier: a URL without the secret is answered: {result}"
    assert result[32] == {}, f"a URL showing a secret is withheld whole: {result}"
    assert SECRET not in repr(result), "the secret never appears in the answer"
