"""Scheduler job log — the entry builders and the append/rotate/read round trip.

Companion to ``test_scheduler_jobs.py``: that file drives the two job bodies end to
end, this one pins the *shape* of what they write and the log file's own lifecycle.

Everything here is pure: no database, no server. The only side effect is the JSONL
file, redirected into a per-test sandbox directory through ``joblog.get_data_dir``
(same pattern as ``test_scheduler_joblog_misc.py``, distinct suffix), so the eight
parallel workers never share a log. Because that file is owned entirely by the test
that wrote it, asserting on its exact number of lines is asserting on the test's own
data.

Lot Z7b: an item whose ``error_code`` is ``"RATE_LIMITED"`` is deferred, whatever its
status or value — neither ok nor failed. Each builder marks it ``"deferred": true``, with
``"retry_after"`` when known, counts it apart in its summary (``deferred``, or
``assets_deferred`` and ``fx_deferred``) and out of the ``ok``/``err`` counters, and writes
the ``retry_at`` it is given at the top level, None when not given. The shape tests pin
the zeros and the None of a run with nothing deferred; one case per builder pins a run
with deferred items.

Lot B6 (project 68): the weekly read of the enrichers writes one entry per run, ``job: "profile_read"``, built by
``joblog.build_profile_read_entry``; a ``SchedulerLogProfileReadEntry`` joins the ``SchedulerLogEntry`` union, which
stays discriminated by ``job``. The builder's arguments are not pinned here: ``test_scheduler_profile_read.py`` pins
the entry the job writes through it. These cases pin the union: a profile-read entry validates into its own model, the
two entries of before still validate into theirs, and an unknown job is refused.

PV-I3 (Privacy): the log keeps an asset's icon as it is stored; the answer that shows the log serves it. A signature written
in the file would die with the instance key.
"""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from backend.app.config import DEFAULT_TEST_DATA_DIR
from backend.app.schemas.prices import FACurrentPriceItem
from backend.app.schemas.refresh import FARefreshResult, FXSyncPairResult, SyncStatus
from backend.app.schemas.settings import SchedulerLogResponse
from backend.app.services.enrichers.refresh import AssetRefreshResult
from backend.app.services.platform.scheduler import joblog
from backend.test_scripts.icon_addresses import icon_key_of_the_test, stored_icon  # noqa: F401 - the fixture is used by name


@pytest.fixture
def isolated_joblog_dir(monkeypatch):
    """Use a repo-local sandbox for the scheduler log file."""
    root = DEFAULT_TEST_DATA_DIR / f"joblog_builders_{uuid4().hex}"
    root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(joblog, "get_data_dir", lambda: root)
    yield root
    shutil.rmtree(root, ignore_errors=True)


def _log_file(root):
    return root / "logs" / "scheduler_jobs.jsonl"


def _pick(items: list[dict], key: str, value) -> dict:
    """Pick the one item identified by ``key == value`` — never by position."""
    matches = [item for item in items if item.get(key) == value]
    assert len(matches) == 1, f"expected one item with {key}={value!r}, got {len(matches)}"
    return matches[0]


#: Lot Z7b, the literals of the contract, never read from the module under test: the ``error_code`` of an item a
#: provider's pause refused, and a ``retry_at`` as the jobs pass it, ISO-8601 in UTC.
RATE_LIMITED = "RATE_LIMITED"
RETRY_AT = datetime(2026, 6, 8, 10, 0, 45, tzinfo=UTC).isoformat()


# ============================================================================
# append_entry / read_entries round trip
# ============================================================================


def test_append_entry_creates_the_log_and_reads_back_newest_first(isolated_joblog_dir):
    """append_entry creates logs/ on demand; read_entries returns newest first."""
    assert not _log_file(isolated_joblog_dir).exists()

    joblog.append_entry({"ts": datetime(2026, 3, 1, 9, 0, tzinfo=UTC).isoformat(), "job": "first"})
    joblog.append_entry({"ts": datetime(2026, 3, 1, 10, 0, tzinfo=UTC).isoformat(), "job": "second"})

    assert _log_file(isolated_joblog_dir).exists()
    entries = joblog.read_entries()
    # This log holds only what this test appended, so the ordering is the subject.
    assert [entry["job"] for entry in entries] == ["second", "first"]


def test_append_entry_serialises_values_json_cannot_encode(isolated_joblog_dir):
    """default=str keeps a Decimal or a date from killing the scheduler run.

    Job entries are built from provider results, and those carry Decimals and dates.
    Without the fallback encoder append_entry would raise inside the job body and the
    run would be lost, not just its log line.
    """
    joblog.append_entry(
        {
            "ts": datetime(2026, 3, 2, 9, 0, tzinfo=UTC).isoformat(),
            "job": "encodable",
            "value": Decimal("12.34"),
            "when": datetime(2026, 3, 2, 9, 0, tzinfo=UTC).date(),
        }
    )

    entries = joblog.read_entries()
    assert len(entries) == 1
    written = _pick(entries, "job", "encodable")
    assert written["value"] == "12.34"
    assert written["when"] == "2026-03-02"


def test_append_entry_rotates_the_log_and_leaves_no_temp_file(isolated_joblog_dir):
    """Appending past MAX_ENTRIES drops the oldest lines through the public path."""
    path = _log_file(isolated_joblog_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        for index in range(joblog.MAX_ENTRIES):
            handle.write(json.dumps({"ts": datetime(2026, 3, 3, tzinfo=UTC).isoformat(), "job": f"seed-{index}"}) + "\n")

    joblog.append_entry({"ts": datetime(2026, 3, 4, tzinfo=UTC).isoformat(), "job": "appended"})

    entries = joblog.read_entries()
    assert len(entries) == joblog.MAX_ENTRIES
    jobs_seen = {entry["job"] for entry in entries}
    assert "appended" in jobs_seen
    assert "seed-0" not in jobs_seen, "the oldest line should have been rotated out"
    assert "seed-1" in jobs_seen, "rotation must drop exactly the overflow"
    # os.replace must not leave the intermediate file behind.
    assert not path.with_suffix(".tmp").exists()


def test_append_entry_below_the_cap_does_not_rotate(isolated_joblog_dir):
    """A short log is left alone — the rotation check has a "nothing to do" side."""
    joblog.append_entry({"ts": datetime(2026, 3, 5, tzinfo=UTC).isoformat(), "job": "short"})

    with open(_log_file(isolated_joblog_dir), encoding="utf-8") as handle:
        assert len([line for line in handle if line.strip()]) == 1


def test_read_entries_returns_empty_list_when_the_log_was_never_written(isolated_joblog_dir):
    """No file yet is a normal state (fresh install), not an error."""
    assert joblog.read_entries() == []


def test_read_entries_skips_blank_and_truncated_lines(isolated_joblog_dir):
    """A half-written line after a crash must cost one entry, not the whole log."""
    path = _log_file(isolated_joblog_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"ts": datetime(2026, 3, 6, 8, 0, tzinfo=UTC).isoformat(), "job": "good-1"}) + "\n")
        handle.write("\n")
        handle.write('{"ts": "2026-03-06T09:00:00+00:00", "job": "trun\n')
        handle.write(json.dumps({"ts": datetime(2026, 3, 6, 10, 0, tzinfo=UTC).isoformat(), "job": "good-2"}) + "\n")

    entries = joblog.read_entries()

    assert [entry["job"] for entry in entries] == ["good-2", "good-1"]


def test_read_entries_ignores_an_unparseable_since_value(isolated_joblog_dir):
    """A malformed `since` degrades to "no filter", it does not empty the response.

    `since` arrives from the API query string, so it is user input.
    """
    joblog.append_entry({"ts": datetime(2026, 3, 7, 8, 0, tzinfo=UTC).isoformat(), "job": "kept"})

    entries = joblog.read_entries(since="yesterday-ish")

    assert [entry["job"] for entry in entries] == ["kept"]


def test_read_entries_drops_entries_without_a_usable_ts_when_filtering(isolated_joblog_dir):
    """With `since` active, an entry whose ts is missing or invalid cannot qualify."""
    path = _log_file(isolated_joblog_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"job": "no-ts"}) + "\n")
        handle.write(json.dumps({"ts": "not-a-timestamp", "job": "bad-ts"}) + "\n")
        handle.write(json.dumps({"ts": datetime(2026, 3, 8, 12, 0, tzinfo=UTC).isoformat(), "job": "good"}) + "\n")

    entries = joblog.read_entries(since=datetime(2026, 3, 8, 0, 0, tzinfo=UTC).isoformat())

    assert [entry["job"] for entry in entries] == ["good"]
    # Without the filter the same three lines all come back.
    assert len(joblog.read_entries()) == 3


# ============================================================================
# build_current_price_entry
# ============================================================================


def test_build_current_price_entry_shape():
    """Per-item flags, optional keys and the summary derived from them; nothing deferred: ``deferred`` 0, ``retry_at`` None."""
    results = [
        FACurrentPriceItem(asset_id=11, value=Decimal("10.5"), currency="EUR", source="provider:double"),
        FACurrentPriceItem(asset_id=12, value=Decimal("7.25"), currency="EUR", source="provider:double"),
        FACurrentPriceItem(asset_id=13, error="provider timeout"),
    ]
    names = {11: "With Icon", 12: "Without Icon"}  # 13 deliberately absent
    icons = {11: "https://example.invalid/11.png", 12: None}  # 13 deliberately absent

    entry = joblog.build_current_price_entry(results, names, 1.25, "partial", asset_icons=icons)

    assert entry["job"] == "current_price"
    assert entry["status"] == "partial"
    assert entry["duration_s"] == 1.25
    assert entry["summary"] == {"ok": 2, "err": 1, "deferred": 0}
    assert entry["retry_at"] is None
    assert datetime.fromisoformat(entry["ts"]).tzinfo is not None

    with_icon = _pick(entry["items"], "asset_id", 11)
    assert with_icon == {"asset_id": 11, "name": "With Icon", "ok": True, "icon_url": "https://example.invalid/11.png"}

    without_icon = _pick(entry["items"], "asset_id", 12)
    assert without_icon == {"asset_id": 12, "name": "Without Icon", "ok": True}

    failed = _pick(entry["items"], "asset_id", 13)
    # Unknown asset id falls back to "?" rather than raising inside the job.
    assert failed == {"asset_id": 13, "name": "?", "ok": False, "error": "provider timeout"}


def test_build_current_price_entry_without_icons_or_results():
    """The icons argument is optional and an empty run is still a well-formed entry."""
    entry = joblog.build_current_price_entry([], {}, 0.0, "ok")

    assert entry["items"] == []
    assert entry["summary"] == {"ok": 0, "err": 0, "deferred": 0}
    assert entry["retry_at"] is None

    single = joblog.build_current_price_entry([FACurrentPriceItem(asset_id=21, value=Decimal("1"))], {21: "Solo"}, 0.1, "ok")
    assert _pick(single["items"], "asset_id", 21) == {"asset_id": 21, "name": "Solo", "ok": True}


def test_build_current_price_entry_marks_rate_limited_items_deferred():
    """Lot Z7b: an item RATE_LIMITED is deferred whatever its value — the one that kept its last stored price is not ok —: ``"deferred": true``, ``"retry_after"`` when known and omitted otherwise, its error kept. The summary counts the two deferred apart, out of ``ok`` and ``err``; the ``retry_at`` passed is the entry's. The items not deferred keep the shape they had."""
    results = [
        FACurrentPriceItem(asset_id=81, value=Decimal("10.5"), currency="EUR", source="provider:double"),
        FACurrentPriceItem(asset_id=82, value=Decimal("9.75"), currency="EUR", source="db:last_known", error="too many requests", error_code=RATE_LIMITED, retry_after=120.0),
        FACurrentPriceItem(asset_id=83, error="too many requests", error_code=RATE_LIMITED),
        FACurrentPriceItem(asset_id=84, error="provider timeout"),
    ]
    names = {81: "Priced", 82: "Paused, Last Price Kept", 83: "Paused, No Retry-After", 84: "Timed Out"}
    icons = {82: "https://example.invalid/82.png"}

    entry = joblog.build_current_price_entry(results, names, 0.75, "partial", asset_icons=icons, retry_at=RETRY_AT)

    assert (entry["job"], entry["status"]) == ("current_price", "partial")
    assert entry["summary"] == {"ok": 1, "err": 1, "deferred": 2}
    assert entry["retry_at"] == RETRY_AT
    assert _pick(entry["items"], "asset_id", 81) == {"asset_id": 81, "name": "Priced", "ok": True}
    assert _pick(entry["items"], "asset_id", 82) == {"asset_id": 82, "name": "Paused, Last Price Kept", "ok": False, "deferred": True, "retry_after": 120.0, "icon_url": "https://example.invalid/82.png", "error": "too many requests"}
    assert _pick(entry["items"], "asset_id", 83) == {"asset_id": 83, "name": "Paused, No Retry-After", "ok": False, "deferred": True, "error": "too many requests"}
    assert _pick(entry["items"], "asset_id", 84) == {"asset_id": 84, "name": "Timed Out", "ok": False, "error": "provider timeout"}


# ============================================================================
# build_history_sync_entry
# ============================================================================


def _asset_result(asset_id: int, *, ok: bool, provider: str | None, errors: list[str]) -> FARefreshResult:
    return FARefreshResult(
        asset_id=asset_id,
        status=SyncStatus.OK if ok else SyncStatus.FAILED,
        provider_used=provider,
        points_changed=3 if ok else 0,
        events_changed=1 if ok else 0,
        errors=errors,
    )


def _fx_result(pair: str, *, ok: bool, provider: str | None, errors: list[str]) -> FXSyncPairResult:
    return FXSyncPairResult(
        pair=pair,
        status=SyncStatus.OK if ok else SyncStatus.FAILED,
        provider_used=provider,
        points_changed=4 if ok else 0,
        errors=errors,
    )


def test_build_history_sync_entry_shape():
    """Assets and FX halves, their optional keys, and the six summary counters; nothing deferred: both deferred counters 0, ``retry_at`` None."""
    assets = [
        _asset_result(31, ok=True, provider="mockprov", errors=[]),
        _asset_result(32, ok=False, provider=None, errors=["boom"]),
    ]
    fx = [
        _fx_result("EUR-USD", ok=True, provider="MOCKFX", errors=[]),
        _fx_result("GBP-USD", ok=False, provider=None, errors=["no data"]),
    ]
    names = {31: "Alpha"}  # 32 deliberately absent
    icons = {31: "https://example.invalid/31.png", 32: None}

    entry = joblog.build_history_sync_entry(assets, fx, names, 4.5, "partial", asset_icons=icons)

    assert entry["job"] == "history_sync"
    assert entry["status"] == "partial"
    assert entry["duration_s"] == 4.5
    assert entry["summary"] == {"assets_ok": 1, "assets_err": 1, "assets_deferred": 0, "fx_ok": 1, "fx_err": 1, "fx_deferred": 0}
    assert entry["retry_at"] is None
    assert datetime.fromisoformat(entry["ts"]).tzinfo is not None

    ok_asset = _pick(entry["assets"], "asset_id", 31)
    assert ok_asset == {
        "asset_id": 31,
        "name": "Alpha",
        "status": "ok",
        "icon_url": "https://example.invalid/31.png",
        "provider": "mockprov",
        "prices_changed": 3,
        "events_changed": 1,
    }

    failed_asset = _pick(entry["assets"], "asset_id", 32)
    # No icon, no provider: both keys are omitted rather than emitted as null.
    assert failed_asset == {
        "asset_id": 32,
        "name": "?",
        "status": "failed",
        "errors": ["boom"],
        "prices_changed": 0,
        "events_changed": 0,
    }

    ok_pair = _pick(entry["fx"], "pair", "EUR-USD")
    assert ok_pair == {"pair": "EUR-USD", "status": "ok", "base": "EUR", "quote": "USD", "provider": "MOCKFX", "points_changed": 4}

    failed_pair = _pick(entry["fx"], "pair", "GBP-USD")
    assert failed_pair == {"pair": "GBP-USD", "status": "failed", "base": "GBP", "quote": "USD", "errors": ["no data"], "points_changed": 0}


def test_build_history_sync_entry_without_icons_or_results():
    """The icons argument is optional and an empty run is still a well-formed entry."""
    entry = joblog.build_history_sync_entry([], [], {}, 0.0, "ok")

    assert entry["assets"] == []
    assert entry["fx"] == []
    assert entry["summary"] == {"assets_ok": 0, "assets_err": 0, "assets_deferred": 0, "fx_ok": 0, "fx_err": 0, "fx_deferred": 0}
    assert entry["retry_at"] is None

    no_icons = joblog.build_history_sync_entry([_asset_result(41, ok=True, provider=None, errors=[])], [], {41: "Solo"}, 0.1, "ok")
    solo = _pick(no_icons["assets"], "asset_id", 41)
    assert "icon_url" not in solo
    assert "provider" not in solo


def test_build_history_sync_entry_counts_partial_and_skipped_as_not_ok():
    """Only SyncStatus.OK feeds the *_ok counters; partial and skipped do not."""
    assets = [
        FARefreshResult(asset_id=51, status=SyncStatus.PARTIAL),
        FARefreshResult(asset_id=52, status=SyncStatus.SKIPPED),
        FARefreshResult(asset_id=53, status=SyncStatus.OK),
    ]
    fx = [
        FXSyncPairResult(pair="EUR-CHF", status=SyncStatus.PARTIAL),
        FXSyncPairResult(pair="EUR-SEK", status=SyncStatus.SKIPPED),
    ]

    entry = joblog.build_history_sync_entry(assets, fx, {}, 0.5, "partial")

    assert entry["summary"] == {"assets_ok": 1, "assets_err": 2, "assets_deferred": 0, "fx_ok": 0, "fx_err": 2, "fx_deferred": 0}
    assert entry["retry_at"] is None
    assert _pick(entry["assets"], "asset_id", 51)["status"] == "partial"
    assert _pick(entry["fx"], "pair", "EUR-SEK")["status"] == "skipped"


def test_build_history_sync_entry_marks_rate_limited_items_deferred_whatever_their_status():
    """Lot Z7b: an asset or a pair RATE_LIMITED is deferred whatever its status — FAILED, or OK with part of the data saved —: ``"deferred": true``, ``"retry_after"`` when known and omitted otherwise, the rest of the item as it was. ``assets_deferred`` and ``fx_deferred`` count them apart, out of the ``*_ok`` and ``*_err`` counters; the ``retry_at`` passed is the entry's. The items not deferred keep the shape they had."""
    assets = [
        _asset_result(91, ok=True, provider="mockprov", errors=[]),
        FARefreshResult(asset_id=92, status=SyncStatus.FAILED, errors=["too many requests"], error_code=RATE_LIMITED, retry_after=300.0),
        FARefreshResult(asset_id=93, status=SyncStatus.OK, provider_used="mockprov", points_changed=2, errors=["too many requests"], error_code=RATE_LIMITED),
        _asset_result(94, ok=False, provider=None, errors=["boom"]),
    ]
    fx = [
        _fx_result("EUR-USD", ok=True, provider="MOCKFX", errors=[]),
        FXSyncPairResult(pair="GBP-USD", status=SyncStatus.FAILED, errors=["too many requests"], error_code=RATE_LIMITED, retry_after=45.0),
        _fx_result("CHF-EUR", ok=False, provider=None, errors=["no data"]),
    ]
    names = {91: "Synced", 92: "Refused", 93: "Partly Saved, Refused", 94: "Failed"}

    entry = joblog.build_history_sync_entry(assets, fx, names, 2.5, "partial", retry_at=RETRY_AT)

    assert (entry["job"], entry["status"]) == ("history_sync", "partial")
    assert entry["summary"] == {"assets_ok": 1, "assets_err": 1, "assets_deferred": 2, "fx_ok": 1, "fx_err": 1, "fx_deferred": 1}
    assert entry["retry_at"] == RETRY_AT
    assert _pick(entry["assets"], "asset_id", 91) == {"asset_id": 91, "name": "Synced", "status": "ok", "provider": "mockprov", "prices_changed": 3, "events_changed": 1}
    assert _pick(entry["assets"], "asset_id", 92) == {"asset_id": 92, "name": "Refused", "status": "failed", "deferred": True, "retry_after": 300.0, "errors": ["too many requests"], "prices_changed": 0, "events_changed": 0}
    assert _pick(entry["assets"], "asset_id", 93) == {"asset_id": 93, "name": "Partly Saved, Refused", "status": "ok", "deferred": True, "errors": ["too many requests"], "provider": "mockprov", "prices_changed": 2, "events_changed": 0}
    assert _pick(entry["assets"], "asset_id", 94) == {"asset_id": 94, "name": "Failed", "status": "failed", "errors": ["boom"], "prices_changed": 0, "events_changed": 0}
    assert _pick(entry["fx"], "pair", "EUR-USD") == {"pair": "EUR-USD", "status": "ok", "base": "EUR", "quote": "USD", "provider": "MOCKFX", "points_changed": 4}
    assert _pick(entry["fx"], "pair", "GBP-USD") == {"pair": "GBP-USD", "status": "failed", "deferred": True, "retry_after": 45.0, "base": "GBP", "quote": "USD", "errors": ["too many requests"], "points_changed": 0}
    assert _pick(entry["fx"], "pair", "CHF-EUR") == {"pair": "CHF-EUR", "status": "failed", "base": "CHF", "quote": "EUR", "errors": ["no data"], "points_changed": 0}


def test_sync_status_must_stay_a_strenum_or_every_summary_counter_silently_zeroes():
    """Non-regression guard on `str(r.status) == "ok"` in build_history_sync_entry.

    The builder serialises each result's status with `str(...)` and then counts the
    literal string "ok". That works only because `SyncStatus` is a `StrEnum`
    (backend/app/schemas/refresh.py). If it were ever moved back to `(str, Enum)`,
    `str(SyncStatus.OK)` would become "SyncStatus.OK": the comparison would never
    match, `assets_ok`/`fx_ok` would report 0 for a perfectly successful run, and the
    per-item `status` written into the JSONL would change shape for every frontend
    reader — all without a single exception being raised. This test exists to turn
    that silent regression into a red line.
    """
    assert str(SyncStatus.OK) == "ok"
    assert str(SyncStatus.FAILED) == "failed"
    assert str(SyncStatus.PARTIAL) == "partial"
    assert str(SyncStatus.SKIPPED) == "skipped"

    # And the consequence, asserted through the builder itself rather than inferred.
    entry = joblog.build_history_sync_entry(
        [FARefreshResult(asset_id=61, status=SyncStatus.OK)],
        [FXSyncPairResult(pair="EUR-USD", status=SyncStatus.OK)],
        {61: "Alpha"},
        0.2,
        "ok",
    )
    assert entry["summary"]["assets_ok"] == 1
    assert entry["summary"]["fx_ok"] == 1
    assert _pick(entry["assets"], "asset_id", 61)["status"] == "ok"
    assert _pick(entry["fx"], "pair", "EUR-USD")["status"] == "ok"


# ============================================================================
# Lot B6: the profile-read entry in the SchedulerLogEntry union
# ============================================================================

#: An entry as the contract of lot B6 shapes it: one item per asset read, ok, error or deferred.
PROFILE_READ_ENTRY = {
    "ts": "2026-11-14T03:00:09+00:00",
    "job": "profile_read",
    "duration_s": 9.5,
    "status": "partial",
    "summary": {"ok": 1, "err": 1, "deferred": 1},
    "retry_at": "2026-11-14T03:01:00+00:00",
    "items": [
        {"asset_id": 51, "name": "Read", "status": "ok", "voices_written": 3, "error": None},
        {"asset_id": 52, "name": "Broken", "status": "error", "voices_written": 0, "error": "LAB_ERROR"},
        {"asset_id": 53, "name": "Refused", "status": "deferred", "voices_written": 1, "error": None},
    ],
}


def _entry_adapter():
    from pydantic import TypeAdapter  # noqa: PLC0415 — test-local

    from backend.app.schemas.settings import SchedulerLogEntry  # noqa: PLC0415 — read at call: the union under test

    return TypeAdapter(SchedulerLogEntry)


def test_the_job_log_has_a_profile_read_builder():
    """Lot B6: ``joblog.build_profile_read_entry`` exists and is callable (its entry: ``test_scheduler_profile_read.py``)."""
    assert callable(getattr(joblog, "build_profile_read_entry", None)), "joblog.build_profile_read_entry is missing"


def test_a_profile_read_entry_validates_into_its_own_model_and_keeps_every_key():
    """Lot B6: the union reads a ``job: "profile_read"`` entry as ``SchedulerLogProfileReadEntry``, every key kept;
    CF-7b: an item's ``asset_id`` stays on the object, off the answer (the log shows the name)."""
    from backend.app.schemas import settings as settings_schemas  # noqa: PLC0415 — read at call

    model = getattr(settings_schemas, "SchedulerLogProfileReadEntry", None)
    assert model is not None, "SchedulerLogProfileReadEntry is missing from backend.app.schemas.settings"
    parsed = _entry_adapter().validate_python(PROFILE_READ_ENTRY)

    assert isinstance(parsed, model), f"the union must pick SchedulerLogProfileReadEntry for job=profile_read, got {type(parsed).__name__}"
    dumped = parsed.model_dump(mode="json")
    assert {key: dumped.get(key) for key in ("ts", "job", "duration_s", "status", "summary", "retry_at")} == {key: PROFILE_READ_ENTRY[key] for key in ("ts", "job", "duration_s", "status", "summary", "retry_at")}
    assert [{key: item.get(key) for key in ("name", "status", "voices_written", "error")} for item in dumped["items"]] == [{key: value for key, value in item.items() if key != "asset_id"} for item in PROFILE_READ_ENTRY["items"]]
    assert all("asset_id" not in item for item in dumped["items"]), "CF-7b: off the answer"
    assert [item.asset_id for item in parsed.items] == [item["asset_id"] for item in PROFILE_READ_ENTRY["items"]], "kept on the objects"


def test_the_entries_of_the_two_price_jobs_still_validate_into_theirs():
    """Lot B6 guard: a current-price and a history-sync entry, as their builders write them, still validate into their models."""
    from backend.app.schemas.settings import SchedulerLogCurrentPriceEntry, SchedulerLogHistorySyncEntry  # noqa: PLC0415 — read at call

    adapter = _entry_adapter()
    price = joblog.build_current_price_entry([FACurrentPriceItem(asset_id=1, value=Decimal("1.5"), currency="EUR")], {1: "Alpha"}, 0.1, "ok")
    history = joblog.build_history_sync_entry([FARefreshResult(asset_id=2, status=SyncStatus.OK)], [], {2: "Beta"}, 0.2, "ok")

    assert isinstance(adapter.validate_python(json.loads(json.dumps(price, default=str))), SchedulerLogCurrentPriceEntry)
    assert isinstance(adapter.validate_python(json.loads(json.dumps(history, default=str))), SchedulerLogHistorySyncEntry)


def test_an_entry_of_an_unknown_job_is_refused():
    """Lot B6 guard: the union stays discriminated by ``job``: an unknown job is a validation error."""
    from pydantic import ValidationError  # noqa: PLC0415 — test-local

    with pytest.raises(ValidationError):
        _entry_adapter().validate_python({**PROFILE_READ_ENTRY, "job": "notifications"})


# ============================================================================
# PV-I3: the icon in the log and in the answer that shows it
# ============================================================================


@pytest.mark.usefixtures("icon_key_of_the_test")
def test_the_log_keeps_the_original_icon_and_the_answer_serves_it(isolated_joblog_dir):
    """The three kinds of entry, as their builders write them. An icon of the app stays as it is, in both."""
    of_the_app = "/icons/asset-types/etf.png"
    icons = {71: "https://site.example/a.png", 72: "https://site.example/b.png?v=1&size=64", 73: "https://site.example/c.png", 74: of_the_app}
    names = dict.fromkeys(icons, "Alpha")
    for entry in (
        joblog.build_current_price_entry([FACurrentPriceItem(asset_id=71, value=Decimal("1.5"), currency="EUR"), FACurrentPriceItem(asset_id=74, value=Decimal("1.5"), currency="EUR")], names, 0.1, "ok", asset_icons=icons),
        joblog.build_history_sync_entry([FARefreshResult(asset_id=72, status=SyncStatus.OK)], [], names, 0.2, "ok", asset_icons=icons),
        joblog.build_profile_read_entry([AssetRefreshResult(asset_id=73)], names, 0.3, "ok", asset_icons=icons),
    ):
        joblog.append_entry(entry)

    on_disk = [json.loads(line) for line in _log_file(isolated_joblog_dir).read_text(encoding="utf-8").splitlines()]
    kept = {item["asset_id"]: item["icon_url"] for entry in on_disk for item in entry.get("items") or entry["assets"]}
    assert kept == icons

    entries = joblog.read_entries()
    answer = SchedulerLogResponse.model_validate({"entries": entries}).model_dump(mode="json")
    shown = {entry["job"]: [stored_icon(item["icon_url"]) for item in entry.get("items") or entry["assets"]] for entry in answer["entries"]}
    assert shown == {"current_price": [icons[71], of_the_app], "history_sync": [icons[72]], "profile_read": [icons[73]]}
    assert joblog.read_entries() == entries, "showing the log changes nothing in it"
