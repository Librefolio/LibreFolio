"""JustETF provider — error and edge paths (no network, no DB, no server).

The live justETF happy path is covered by the network suite. Everything the
scraping library can throw at us on a bad day is covered here, by binding fakes
onto the module-level functions the provider imported (``load_live_quote``,
``load_raw_chart``, ``load_chart``, ``load_intraday_ohlc``, ``get_etf_overview``,
``load_overview``) and neutralising the live-feed thread. No socket is opened,
so every assertion is on an exact value.

Covered: library-unavailable, wrong identifier type, the EUR real-time quote
path, the USD chart-fallback path, price-not-found, fetch failures, history with
dividend events and intraday OHL enrichment, search (4 currency variants) and
its failure, param validation, and metadata assembly / failure. And «too many
requests» (X-RL X3): the library reports a 429 only in its ``RuntimeError``
text, and each of the four handlers turns it into ``AssetRateLimitedError``
while a 500 keeps its old handling. And the user's preferred currency (CP11a):
the declaration of the user select ``preferred_currency``, and search keeping
each fund's one row in that currency (👑 only on the fund's own), or the 4 rows
in ``SUPPORTED_CURRENCIES`` order without a preference, bound or not. And the sleep
of the computer: a live quote or a chart from before it is asked again.
"""

from __future__ import annotations

import threading
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pandas as pd
import pytest
from justetf_scraping.types import IntradayOhlc

from backend.app.db import IdentifierType
from backend.app.db.models import AssetType, ProviderInputType
from backend.app.services.asset_source_providers.justetf import plugin as je
from backend.app.services.asset_source_providers.justetf.plugin import JustETFProvider
from backend.app.services.assets.base import AssetRateLimitedError, AssetSourceError
from backend.app.services.plugin_settings.contract import BoundSettings
from backend.app.services.plugin_settings.fields import SettingScope, SettingType
from backend.app.utils.runtime import cache as cache_module

# Captured at import, before the autouse fixture swaps in the no-op stub, so the
# real function's early-return can be exercised directly.
_REAL_ENSURE_LIVE_FEED = je._ensure_live_feed


@pytest.fixture(autouse=True)
def _reset_caches_and_livefeed(monkeypatch):
    """Rebuild the module caches and stub the live-feed thread for every test."""
    je._overview_cache.clear()
    je._chart_cache.clear()
    je._etf_list_cache.clear()
    # Never start a real WebSocket thread from a unit test.
    monkeypatch.setattr(je, "_ensure_live_feed", lambda isin: None, raising=True)
    yield
    je._overview_cache.clear()
    je._chart_cache.clear()
    je._etf_list_cache.clear()


def _provider() -> JustETFProvider:
    return JustETFProvider()


# ── identity / pure helpers ─────────────────────────────────────────────────


def test_identity_and_url():
    p = _provider()
    assert p.provider_code == "justetf"
    assert p.provider_name == "JustETF"
    assert p.supports_history is True
    assert p.supports_meaningful_volume is False
    assert p.accepted_identifier_types == [ProviderInputType.ISIN]
    assert p.get_icon.startswith("https://")
    assert p.provider_help_url.startswith("/mkdocs/")
    assert p.get_asset_url("IE00B4L5Y983") == "https://www.justetf.com/en/etf-profile.html?isin=IE00B4L5Y983"
    # params_schema advertises the currency select; test_cases is non-empty
    assert p.params_schema[0]["key"] == "currency"
    assert p.test_cases
    assert p.test_search_query  # advertised query for the generic search test


def test_ensure_live_feed_early_return_when_unavailable(monkeypatch):
    # Library missing → the real feed starter returns without spawning a thread.
    monkeypatch.setattr(je, "JUSTETF_AVAILABLE", False)
    _REAL_ENSURE_LIVE_FEED("IE00B4L5Y983")  # must not raise, must not start a thread
    assert "IE00B4L5Y983" not in je._live_quote_threads


def test_get_currency_default_and_override():
    p = _provider()
    assert p._get_currency(None) == "EUR"
    assert p._get_currency({}) == "EUR"
    assert p._get_currency({"currency": "USD"}) == "USD"


# ── availability guard ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_unavailable_library_raises(monkeypatch):
    monkeypatch.setattr(je, "JUSTETF_AVAILABLE", False)
    with pytest.raises(AssetSourceError) as exc:
        await _provider().get_current_value("IE00B4L5Y983", IdentifierType.ISIN)
    assert exc.value.error_code == "NOT_AVAILABLE"


# ── get_current_value ───────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_current_value_invalid_identifier_type():
    with pytest.raises(AssetSourceError) as exc:
        await _provider().get_current_value("AAPL", IdentifierType.TICKER)
    assert exc.value.error_code == "INVALID_IDENTIFIER_TYPE"


@pytest.mark.asyncio
async def test_current_value_eur_live_quote(monkeypatch):
    quote = SimpleNamespace(mid=101.25, last=100.0, currency="EUR", timestamp=datetime(2026, 2, 11, 15, 30))
    monkeypatch.setattr(je, "load_live_quote", lambda isin: quote, raising=False)

    result = await _provider().get_current_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "EUR"})
    assert result.value == Decimal("101.25")  # mid preferred over last
    assert result.currency == "EUR"
    assert result.as_of_date == date(2026, 2, 11)
    assert result.source == "JustETF"


@pytest.mark.asyncio
async def test_current_value_usd_chart_fallback(monkeypatch):
    raw_chart = {"latestQuote": {"raw": 123.45}, "latestQuoteDate": "2026-02-10"}
    monkeypatch.setattr(je, "load_raw_chart", lambda isin, ccy: raw_chart, raising=False)

    result = await _provider().get_current_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "USD"})
    assert result.value == Decimal("123.45")
    assert result.currency == "USD"
    assert result.as_of_date == date(2026, 2, 10)


@pytest.mark.asyncio
async def test_current_value_not_found(monkeypatch):
    monkeypatch.setattr(je, "load_live_quote", lambda isin: None, raising=False)
    monkeypatch.setattr(je, "load_raw_chart", lambda isin, ccy: {}, raising=False)

    with pytest.raises(AssetSourceError) as exc:
        await _provider().get_current_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "EUR"})
    assert exc.value.error_code == "NOT_FOUND"


@pytest.mark.asyncio
async def test_current_value_fetch_error(monkeypatch):
    def boom(isin, ccy):
        raise RuntimeError("chart backend down")

    monkeypatch.setattr(je, "load_raw_chart", boom, raising=False)
    with pytest.raises(AssetSourceError) as exc:
        await _provider().get_current_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "USD"})
    assert exc.value.error_code == "FETCH_ERROR"
    assert exc.value.details and exc.value.details["identifier"] == "IE00B4L5Y983"


# ── get_history_value ───────────────────────────────────────────────────────


def _chart_df(rows: list[tuple[str, float, float]]) -> pd.DataFrame:
    """Build a chart DataFrame shaped like load_chart's output (date index)."""
    idx = pd.to_datetime([r[0] for r in rows])
    idx.name = "date"
    return pd.DataFrame({"quote": [r[1] for r in rows], "dividends": [r[2] for r in rows]}, index=idx)


@pytest.mark.asyncio
async def test_history_invalid_identifier_type():
    with pytest.raises(AssetSourceError) as exc:
        await _provider().get_history_value("AAPL", IdentifierType.TICKER, None, date(2026, 1, 1), date(2026, 1, 31))
    assert exc.value.error_code == "INVALID_IDENTIFIER_TYPE"


@pytest.mark.asyncio
async def test_history_prices_and_dividends(monkeypatch):
    df = _chart_df(
        [
            ("2026-01-05", 100.0, 0.0),
            ("2026-01-06", 101.0, 0.5),  # dividend event
            ("2026-01-07", 102.5, 0.0),
            ("2025-12-01", 90.0, 0.0),  # before range → filtered out
        ]
    )
    monkeypatch.setattr(je, "load_chart", lambda isin, ccy, add_current: df, raising=False)

    result = await _provider().get_history_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "USD"}, date(2026, 1, 1), date(2026, 1, 31))
    assert result.currency == "USD"
    assert [p.date for p in result.prices] == [date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 7)]
    assert result.prices[0].close == Decimal("100.0")
    # exactly one dividend event, on the row whose dividends > 0
    assert len(result.events) == 1
    ev = result.events[0]
    assert ev.type == "DIVIDEND"
    assert ev.date == date(2026, 1, 6)
    assert ev.value.amount == Decimal("0.5")
    assert ev.value.code == "USD"


@pytest.mark.asyncio
async def test_history_intraday_ohl_enrichment(monkeypatch):
    today = date.today()
    df = _chart_df([((today - timedelta(days=1)).isoformat(), 100.0, 0.0), (today.isoformat(), 101.0, 0.0)])
    monkeypatch.setattr(je, "load_chart", lambda isin, ccy, add_current: df, raising=False)
    monkeypatch.setattr(
        je,
        "load_intraday_ohlc",
        # IntradayOhlc dataclass of the library: attributes, `date` already a date.
        lambda isin: IntradayOhlc(date=today, open=99.0, high=103.0, low=98.5, last=101.0),
        raising=False,
    )

    result = await _provider().get_history_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "EUR"}, today - timedelta(days=5), today)
    todays = next(p for p in result.prices if p.date == today)
    assert todays.open == Decimal("99.0")
    assert todays.high == Decimal("103.0")
    assert todays.low == Decimal("98.5")
    assert todays.close == Decimal("101.0")


@pytest.mark.asyncio
async def test_history_intraday_ohl_none_leaves_prices_untouched(monkeypatch):
    today = date.today()
    df = _chart_df([(today.isoformat(), 101.0, 0.0)])
    monkeypatch.setattr(je, "load_chart", lambda isin, ccy, add_current: df, raising=False)
    monkeypatch.setattr(je, "load_intraday_ohlc", lambda isin: None, raising=False)

    result = await _provider().get_history_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "EUR"}, today - timedelta(days=5), today)
    todays = next(p for p in result.prices if p.date == today)
    assert (todays.open, todays.high, todays.low) == (None, None, None)
    assert todays.close == Decimal("101.0")


@pytest.mark.asyncio
async def test_current_value_live_quote_timeout_falls_back_to_raw_chart(monkeypatch):
    """The library raises the built-in TimeoutError when no gettex quote arrives: «no live price», not a failure."""

    def no_quote(isin):
        raise TimeoutError("no initial quote")

    raw_chart = {"latestQuote": {"raw": 99.5}, "latestQuoteDate": "2026-02-10"}
    monkeypatch.setattr(je, "load_live_quote", no_quote, raising=False)
    monkeypatch.setattr(je, "load_raw_chart", lambda isin, ccy: raw_chart, raising=False)

    result = await _provider().get_current_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "EUR"})
    assert result.value == Decimal("99.5")
    assert result.as_of_date == date(2026, 2, 10)


@pytest.mark.asyncio
async def test_history_fetch_error(monkeypatch):
    def boom(isin, ccy, add_current):
        raise RuntimeError("chart 500")

    monkeypatch.setattr(je, "load_chart", boom, raising=False)
    with pytest.raises(AssetSourceError) as exc:
        await _provider().get_history_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "USD"}, date(2026, 1, 1), date(2026, 1, 31))
    assert exc.value.error_code == "FETCH_ERROR"


# ── search ──────────────────────────────────────────────────────────────────


def _overview_df() -> pd.DataFrame:
    return pd.DataFrame(
        {"name": ["iShares Core S&P 500"], "ticker": ["CSPX"], "wkn": ["A0YEDG"], "currency": ["USD"]},
        index=["IE00B5BMR087"],
    )


@pytest.mark.asyncio
async def test_search_returns_four_currency_variants(monkeypatch):
    monkeypatch.setattr(je, "load_overview", lambda: _overview_df(), raising=False)

    items = await _provider().search("S&P 500")
    assert len(items) == len(JustETFProvider.SUPPORTED_CURRENCIES)
    assert {it["currency"] for it in items} == set(JustETFProvider.SUPPORTED_CURRENCIES)
    assert all(it["identifier"] == "IE00B5BMR087" for it in items)
    assert all(it["identifier_type"] == IdentifierType.ISIN for it in items)
    # Exactly one variant carries the crown — the fund's native currency (USD).
    crowned = [it for it in items if "👑" in it["display_name"]]
    assert len(crowned) == 1
    assert crowned[0]["currency"] == "USD"


@pytest.mark.asyncio
async def test_search_error(monkeypatch):
    def boom():
        raise RuntimeError("overview download failed")

    monkeypatch.setattr(je, "load_overview", boom, raising=False)
    with pytest.raises(AssetSourceError) as exc:
        await _provider().search("anything")
    assert exc.value.error_code == "SEARCH_ERROR"


# ── search: the user's preferred currency (CP11a) ───────────────────────────

#: Three funds of three native currencies, the first being _overview_df's: (ISIN, name, native currency).
_FUNDS = (
    ("IE00B5BMR087", "iShares Core S&P 500", "USD"),
    ("IE00B53L3W79", "iShares Core EURO STOXX 50", "EUR"),
    ("IE0005042456", "iShares Core FTSE 100", "GBP"),
)


def _funds_df() -> pd.DataFrame:
    """_overview_df's fund, then two more of other native currencies: all three match «iShares Core»."""
    others = pd.DataFrame(
        {"name": [name for _isin, name, _ccy in _FUNDS[1:]], "ticker": ["CSX5", "ISF"], "wkn": ["A0YEDH", "A0YEDF"], "currency": [ccy for _isin, _name, ccy in _FUNDS[1:]]},
        index=[isin for isin, _name, _ccy in _FUNDS[1:]],
    )
    return pd.concat([_overview_df(), others])


def _bound(**values) -> JustETFProvider:
    """A provider with these settings bound, as the core binds them before a search."""
    provider = JustETFProvider()
    provider.bind_settings(BoundSettings(JustETFProvider.settings_fields, values, {}))
    return provider


def _rows(currencies) -> list[tuple[str, str, str]]:
    """``(identifier, currency, display_name)`` of each fund in each currency, fund by fund: 👑 on the fund's own."""
    flags = JustETFProvider.CURRENCY_FLAGS
    return [(isin, ccy, f"{flags[ccy]}{'👑' if ccy == native else ''} {name}") for isin, name, native in _FUNDS for ccy in currencies]


def test_preferred_currency_is_one_user_select_of_all_and_the_four_currencies():
    # U4 (project 76): its own field, then the five call limits the core gives a provider that calls out
    declared, *limits = JustETFProvider.settings_fields
    assert [field.key for field in limits] == ["call_limit_minute", "call_limit_hour", "call_limit_day", "call_limit_week", "call_limit_month"]

    assert (declared.key, declared.type, declared.scope, declared.secret, declared.required, declared.default) == ("preferred_currency", SettingType.SELECT, SettingScope.USER, False, False, "all")
    assert declared.option_values == ("all", *JustETFProvider.SUPPORTED_CURRENCIES)
    assert (declared.label_key, declared.description_key) == ("pluginSettings.asset.justetf.label.preferred_currency", "pluginSettings.asset.justetf.description.preferred_currency")
    assert [option.label_key for option in declared.options] == ["pluginSettings.asset.justetf.option.preferred_currency.all", None, None, None, None], "a currency needs no translation"
    assert [option.label for option in declared.options[1:]] == [f"{JustETFProvider.CURRENCY_FLAGS[ccy]} {ccy}" for ccy in JustETFProvider.SUPPORTED_CURRENCIES]


@pytest.mark.parametrize("currency", ["EUR", "GBP"])
@pytest.mark.asyncio
async def test_search_with_a_preferred_currency_keeps_one_row_per_fund_in_it(monkeypatch, currency):
    """Each fund once, in the preferred currency; the 👑 only on the fund whose own currency it is."""
    monkeypatch.setattr(je, "load_overview", _funds_df, raising=False)

    items = await _bound(preferred_currency=currency).search("iShares Core")

    assert [(item["identifier"], item["currency"], item["display_name"]) for item in items] == _rows((currency,))
    assert [item["identifier"] for item in items if "👑" in item["display_name"]] == [isin for isin, _name, native in _FUNDS if native == currency], "barrier: one fund crowned, the others not"
    assert all(item["identifier_type"] == IdentifierType.ISIN and item["type"] == "ETF" for item in items)


@pytest.mark.parametrize("bound", [True, False], ids=["all-bound", "unbound"])
@pytest.mark.asyncio
async def test_search_without_a_preference_keeps_the_four_rows_of_each_fund(monkeypatch, bound):
    """``all`` bound, or an instance nobody configured (its default, ``all``): the 4 rows of each fund, in
    ``SUPPORTED_CURRENCIES`` order."""
    monkeypatch.setattr(je, "load_overview", _funds_df, raising=False)
    provider = _bound(preferred_currency="all") if bound else JustETFProvider()

    items = await provider.search("iShares Core")

    assert provider.settings.get("preferred_currency") == "all"
    assert [(item["identifier"], item["currency"], item["display_name"]) for item in items] == _rows(JustETFProvider.SUPPORTED_CURRENCIES)


# ── validate_params ─────────────────────────────────────────────────────────


def test_validate_params_accepts_none_and_supported():
    p = _provider()
    p.validate_params(None)  # no-op
    p.validate_params({"currency": "USD"})  # supported → no raise


def test_validate_params_rejects_unsupported():
    with pytest.raises(AssetSourceError) as exc:
        _provider().validate_params({"currency": "JPY"})
    assert exc.value.error_code == "INVALID_PARAMS"


# ── fetch_asset_metadata ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_metadata_non_isin_returns_none():
    result = await _provider().fetch_asset_metadata("AAPL", IdentifierType.TICKER)
    assert result is None


@pytest.mark.asyncio
async def test_metadata_happy(monkeypatch):
    overview = {
        "description": "Tracks the MSCI World index.",
        "ter": 0.2,
        "distribution_policy": "Accumulating",
        "ticker": "IWDA",
        "countries": [
            {"name": "United States", "percentage": 60},
            {"name": "Other", "percentage": 40},
        ],
        "sectors": [
            {"name": "Technology", "percentage": 30},
            {"name": "Technology", "percentage": 10},  # accumulate branch
            {"name": "Health Care", "percentage": 60},
        ],
    }
    monkeypatch.setattr(je, "get_etf_overview", lambda isin, include_gettex=False: overview, raising=False)

    result = await _provider().fetch_asset_metadata("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "CHF"})
    assert result is not None
    assert result.asset_type == AssetType.ETF
    assert result.currency == "CHF"  # user's chosen currency, not fund NAV currency
    assert result.identifier_isin == "IE00B4L5Y983"
    assert result.identifier_ticker == "IWDA"
    # Plan 68, D6: description, countries and sectors are the enrichers' (the profile), never the price provider's


@pytest.mark.asyncio
async def test_metadata_exception_returns_none(monkeypatch):
    def boom(isin, include_gettex=False):
        raise RuntimeError("overview parse error")

    monkeypatch.setattr(je, "get_etf_overview", boom, raising=False)
    result = await _provider().fetch_asset_metadata("IE00B4L5Y983", IdentifierType.ISIN)
    assert result is None


# ── cache-hit and remaining edge branches ───────────────────────────────────


@pytest.mark.asyncio
async def test_etf_list_and_overview_cache_hit(monkeypatch):
    """Second call to a cached path must not re-invoke the scraping library."""
    overview_calls = {"n": 0}

    def counting_overview():
        overview_calls["n"] += 1
        return _overview_df()

    monkeypatch.setattr(je, "load_overview", counting_overview, raising=False)
    await _provider().search("S&P 500")
    await _provider().search("S&P 500")
    assert overview_calls["n"] == 1  # second search hit the etf_list cache


@pytest.mark.asyncio
async def test_current_value_store_hit_then_chart_when_price_unusable(monkeypatch):
    """A live quote already in the store is used; if it has no usable price the
    provider falls through to the daily chart quote."""
    dead_quote = SimpleNamespace(mid=None, last=None, currency="EUR", timestamp=None)
    monkeypatch.setitem(je._live_quote_store, "IE00B4L5Y983", je._LiveQuote.now(dead_quote))

    def load_live_quote_should_not_run(isin):  # store hit → must not be called
        raise AssertionError("load_live_quote called despite store hit")

    monkeypatch.setattr(je, "load_live_quote", load_live_quote_should_not_run, raising=False)
    monkeypatch.setattr(je, "load_raw_chart", lambda isin, ccy: {"latestQuote": {"raw": 55.5}}, raising=False)

    result = await _provider().get_current_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "EUR"})
    # chart fallback supplied the price; with no latestQuoteDate, as_of stays today
    assert result.value == Decimal("55.5")
    assert result.as_of_date == date.today()


# ── after a sleep of the computer ───────────────────────────────────────────

ISIN = "IE00B4L5Y983"


class _Clocks:
    """The plugin's ``time``: ``awake`` moves both clocks, ``asleep`` the wall clock alone."""

    def __init__(self) -> None:
        self.awake = 1_000.0
        self.asleep = 1_800_000_000.0

    def time(self) -> float:
        return self.awake + self.asleep

    def monotonic(self) -> float:
        return self.awake


def _quote(mid: float) -> SimpleNamespace:
    return SimpleNamespace(mid=mid, last=None, currency="EUR", timestamp=datetime(2026, 2, 11, 15, 30))


@pytest.fixture
def live(monkeypatch):
    """A quote of 100 received by the feed's own worker, and the one-shot read answering 200: the clocks and its calls."""
    clocks = _Clocks()
    stop = threading.Event()
    loads: list[str] = []

    def feed(isin):
        stop.set()  # the worker ends after this quote
        yield _quote(100.0)

    def load(isin):
        loads.append(isin)
        return _quote(200.0)

    monkeypatch.setattr(je, "time", clocks)
    monkeypatch.setattr(je, "_live_quote_store", {})
    monkeypatch.setattr(je, "_live_quote_stop", stop)
    monkeypatch.setattr(je, "iterate_live_quote", feed)
    monkeypatch.setattr(je, "load_live_quote", load)
    je._live_quote_worker(ISIN)
    assert ISIN in je._live_quote_store, "barrier: the feed stored its quote"
    return SimpleNamespace(clocks=clocks, loads=loads)


async def _live_value() -> Decimal:
    return (await _provider().get_current_value(ISIN, IdentifierType.ISIN, {"currency": "EUR"})).value


@pytest.mark.asyncio
async def test_a_live_quote_from_before_a_sleep_is_asked_again_once(live):
    """The feed's connection died with the sleep and says nothing for a while: the quote it left is not today's price."""
    live.clocks.asleep += 8 * 3600
    assert await _live_value() == Decimal("200.0")
    assert await _live_value() == Decimal("200.0")
    assert live.loads == [ISIN], "the quote read after the sleep is kept, not asked at every call"


@pytest.mark.asyncio
async def test_a_live_quote_stays_good_awake_however_old(live):
    """Outside trade hours no update comes for hours: with the computer awake, the last quote is still the price."""
    live.clocks.awake += 8 * 3600
    live.clocks.asleep += 30  # a clock corrected by some seconds is no sleep
    assert await _live_value() == Decimal("100.0")
    assert live.loads == []


@pytest.mark.asyncio
async def test_without_a_new_quote_after_a_sleep_the_daily_one_serves(live, monkeypatch):
    def no_quote(isin):
        raise TimeoutError("no gettex quote")

    monkeypatch.setattr(je, "load_live_quote", no_quote)
    monkeypatch.setattr(je, "load_raw_chart", lambda isin, ccy: {"latestQuote": {"raw": 150.0}, "latestQuoteDate": "2026-02-11"})
    live.clocks.asleep += 8 * 3600
    assert await _live_value() == Decimal("150.0"), "never the quote from before the sleep"


@pytest.mark.asyncio
async def test_the_chart_is_read_again_the_day_after_a_sleep(monkeypatch):
    """An instance that wakes for its daily sync alone, a few seconds a day, gets each new close."""
    clocks = _Clocks()
    monkeypatch.setattr(cache_module, "_wall_clock", clocks.time)
    closes = {"2026-02-10": 100.0}

    def chart(isin, ccy, add_current):
        return pd.DataFrame({"quote": list(closes.values())}, index=pd.DatetimeIndex(list(closes), name="date"))

    monkeypatch.setattr(je, "load_chart", chart)

    async def days() -> list[date]:
        history = await _provider().get_history_value(ISIN, IdentifierType.ISIN, {"currency": "EUR"}, date(2026, 2, 1), date(2026, 2, 12))
        return [point.date for point in history.prices]

    assert await days() == [date(2026, 2, 10)]
    closes["2026-02-11"] = 101.0
    clocks.asleep += 24 * 3600
    assert await days() == [date(2026, 2, 10), date(2026, 2, 11)]


@pytest.mark.asyncio
async def test_history_cache_hit_and_no_dividend_column(monkeypatch):
    idx = pd.to_datetime(["2026-01-05", "2026-01-06"])
    idx.name = "date"
    df = pd.DataFrame({"quote": [100.0, 101.0]}, index=idx)  # no 'dividends' column
    calls = {"n": 0}

    def counting_chart(isin, ccy, add_current):
        calls["n"] += 1
        return df

    monkeypatch.setattr(je, "load_chart", counting_chart, raising=False)
    p = _provider()
    r1 = await p.get_history_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "USD"}, date(2026, 1, 1), date(2026, 1, 31))
    r2 = await p.get_history_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "USD"}, date(2026, 1, 1), date(2026, 1, 31))
    assert calls["n"] == 1  # second call served from cache
    assert r1.events == [] and r2.events == []  # no dividend column → no events
    assert len(r1.prices) == 2


@pytest.mark.asyncio
async def test_history_intraday_error_is_swallowed(monkeypatch):
    today = date.today()
    df = _chart_df([(today.isoformat(), 101.0, 0.0)])
    monkeypatch.setattr(je, "load_chart", lambda isin, ccy, add_current: df, raising=False)

    def boom(isin):
        raise RuntimeError("intraday feed down")

    monkeypatch.setattr(je, "load_intraday_ohlc", boom, raising=False)
    # The intraday failure is logged and swallowed; the daily close survives.
    result = await _provider().get_history_value("IE00B4L5Y983", IdentifierType.ISIN, {"currency": "EUR"}, today - timedelta(days=3), today)
    pt = next(p for p in result.prices if p.date == today)
    assert pt.close == Decimal("101.0")
    assert pt.open is None  # enrichment did not happen


@pytest.mark.asyncio
async def test_metadata_minimal_overview(monkeypatch):
    """An overview with no optional fields yields a patch with no ticker and no classification.

    Also exercises the overview cache: the second call must not re-scrape.
    """
    calls = {"n": 0}

    def counting_overview(isin, include_gettex=False):
        calls["n"] += 1
        return {}

    monkeypatch.setattr(je, "get_etf_overview", counting_overview, raising=False)
    p = _provider()
    result = await p.fetch_asset_metadata("IE00B4L5Y983", IdentifierType.ISIN)
    await p.fetch_asset_metadata("IE00B4L5Y983", IdentifierType.ISIN)  # cache hit
    assert calls["n"] == 1
    assert result is not None
    assert result.identifier_ticker is None


# ── «too many requests» (X-RL X3): the library says it only in its message ──

ISIN = "IE00B4L5Y983"
#: The two texts justetf_scraping raises for a status that is not 200 (helpers.assert_response_status_ok, etf_profile).
_HELPERS_TEXT = "Got status {status} when requesting {name}.\nError page saved to '{name}-error-page.html'."
_PROFILE_TEXT = "Failed to fetch ETF page for {isin}: status {status}"

#: handler → (the library function it calls, the call, what a non-429 failure gives: an error code, or None returned)
_HANDLERS = {
    "current": ("load_raw_chart", lambda p: p.get_current_value(ISIN, IdentifierType.ISIN, {"currency": "USD"}), "FETCH_ERROR"),
    "history": ("load_chart", lambda p: p.get_history_value(ISIN, IdentifierType.ISIN, {"currency": "USD"}, date(2026, 1, 1), date(2026, 1, 31)), "FETCH_ERROR"),
    "search": ("load_overview", lambda p: p.search("S&P 500"), "SEARCH_ERROR"),
    "metadata": ("get_etf_overview", lambda p: p.fetch_asset_metadata(ISIN, IdentifierType.ISIN, {"currency": "EUR"}), None),
}


def _failing(error: Exception, calls: list[int]):
    """A library function that fails with ``error`` whatever its arguments, counting its calls."""

    def fail(*_args, **_kwargs):
        calls.append(1)
        raise error

    return fail


def _library_text(handler: str, status: int) -> str:
    """The text the library raises for ``status`` on the path ``handler`` takes."""
    if handler == "metadata":
        return _PROFILE_TEXT.format(isin=ISIN, status=status)
    return _HELPERS_TEXT.format(status=status, name="chart" if handler in ("current", "history") else "overview")


@pytest.mark.parametrize("handler", list(_HANDLERS))
@pytest.mark.asyncio
async def test_a_429_from_the_library_is_a_refusal_in_every_handler(monkeypatch, handler):
    """Each of the four handlers raises ``AssetRateLimitedError`` from the library's ``RuntimeError``: no ``FETCH_ERROR``, no ``None``."""
    function, call, _other = _HANDLERS[handler]
    calls: list[int] = []
    library_error = RuntimeError(_library_text(handler, 429))
    monkeypatch.setattr(je, function, _failing(library_error, calls), raising=False)

    with pytest.raises(AssetRateLimitedError) as refused:
        await call(_provider())

    assert (refused.value.error_code, refused.value.retry_after) == ("RATE_LIMITED", None)
    assert refused.value.__cause__ is library_error
    assert len(calls) == 1, "a refusal is never retried by the plugin"


@pytest.mark.parametrize("handler", list(_HANDLERS))
@pytest.mark.asyncio
async def test_another_status_from_the_library_keeps_its_old_handling(monkeypatch, handler):
    """The same text with status 500: the handler's own error code, or ``None`` for metadata — never ``RATE_LIMITED``."""
    function, call, other = _HANDLERS[handler]
    monkeypatch.setattr(je, function, _failing(RuntimeError(_library_text(handler, 500)), []), raising=False)

    if other is None:
        assert await call(_provider()) is None
        return
    with pytest.raises(AssetSourceError) as failed:
        await call(_provider())
    assert not isinstance(failed.value, AssetRateLimitedError)
    assert failed.value.error_code == other


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
