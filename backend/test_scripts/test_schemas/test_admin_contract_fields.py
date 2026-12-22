"""
CF-7b: the settings, scheduler, backup, link and other answers publish no field nobody reads, and keep the ones the
views show.

Fields off the wire (``Field(exclude=True)``): the process keeps them on the objects, the response does not carry them.
The hosting panel's restore views still show the backup's origin and revisions and ``confirmed_via``: they read them
from the objects, not from the administrator's dump. Read from ``app.openapi()`` (what a client can meet) and from the
serialised objects (what a response holds). No row, no server, no network; every value is invented.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from backend.app.schemas.backup import InstanceBackupEntry, InstanceBackupJob, RestoreOwnerChoice, RestoreRestartAccepted, RestoreSecretCounts, RestoreStageReport, RestoreStatus, RestoreTableRows
from backend.app.schemas.email import EmailInstanceConfig
from backend.app.schemas.hosting_panel import PanelRestoreStageReport, PanelRestoreStatus
from backend.app.schemas.settings import (
    GlobalSettingRead,
    OnboardingProgressItem,
    OnboardingStepProgressItem,
    SchedulerJobStateInfo,
    SchedulerLogCurrentPriceItem,
    SchedulerLogHistoryAssetItem,
    SchedulerLogHistoryFxItem,
    SchedulerLogProfileReadItem,
    SchedulerStateResponse,
)
from backend.app.schemas.sleep_wake import PriceRefreshResponse
from backend.app.schemas.uploads import FilePreviewResponse
from backend.app.schemas.utilities import CurrencyListResponse

OFF_THE_WIRE: dict[type, tuple[str, ...]] = {
    RestoreOwnerChoice: ("required",),
    RestoreStageReport: ("backup_origin", "backup_revision", "head_revision", "foreign_key_violations_before", "foreign_key_violations_after"),
    RestoreStatus: ("confirmed_via",),
    RestoreRestartAccepted: ("confirmed_via",),
    OnboardingStepProgressItem: ("completed_at", "skipped_at"),
    OnboardingProgressItem: ("completed_at", "skipped_at"),
    GlobalSettingRead: ("updated_by",),
    SchedulerJobStateInfo: ("last_duration_s", "last_items_ok", "last_items_err", "last_items_deferred"),
    SchedulerLogCurrentPriceItem: ("asset_id",),
    SchedulerLogHistoryAssetItem: ("asset_id",),
    SchedulerLogProfileReadItem: ("asset_id",),
    EmailInstanceConfig: ("available",),
    PriceRefreshResponse: ("reason", "job", "since", "last_finished_at"),
    FilePreviewResponse: ("csv_delimiter",),
}
# CF-7a-bis: off the wire since CF-7b, and nothing in the process read it: it left the model.
REMOVED: dict[type, tuple[str, ...]] = {
    CurrencyListResponse: ("language",),
}
KEPT: dict[type, tuple[str, ...]] = {
    PanelRestoreStageReport: ("backup_origin", "backup_revision", "head_revision"),
    PanelRestoreStatus: ("confirmed_via",),
    SchedulerJobStateInfo: ("consecutive_failures", "retry_at", "next_attempt_at"),
    SchedulerLogCurrentPriceItem: ("retry_after",),
    SchedulerLogHistoryAssetItem: ("retry_after",),
    SchedulerLogHistoryFxItem: ("retry_after",),
    InstanceBackupJob: ("sealed_recipients",),
    InstanceBackupEntry: ("sealed_recipients",),
    EmailInstanceConfig: ("links",),
    PriceRefreshResponse: ("state", "last_refreshed"),
}

CREATED = datetime(2026, 3, 2, 9, 30, tzinfo=UTC)


@pytest.fixture(scope="module")
def components() -> dict:
    from backend.app.main import app  # noqa: PLC0415 - the real document, read as api sync reads it; imported when first needed

    document = app.openapi()
    reachable: set[str] = set()
    pending: list = [document["paths"]]
    schemas = document["components"]["schemas"]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                name = ref.rsplit("/", 1)[1]
                if name not in reachable:
                    reachable.add(name)
                    pending.append(schemas[name])
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
    return {name: schemas[name] for name in reachable}


def _published(components: dict, model: type) -> dict:
    assert model.__name__ in components, f"{model.__name__} is not reachable from any route"
    return components[model.__name__].get("properties", {})


def test_the_fields_nobody_reads_are_not_in_the_document(components):
    for model, fields in OFF_THE_WIRE.items():
        published = _published(components, model)
        for field in fields:
            assert field in model.model_fields, (model.__name__, field)
            assert field not in published, (model.__name__, field)


def test_the_removed_fields_are_neither_in_the_model_nor_in_the_document(components):
    for model, fields in REMOVED.items():
        published = _published(components, model)
        for field in fields:
            assert field not in model.model_fields, (model.__name__, field)
            assert field not in published, (model.__name__, field)


def test_the_fields_the_views_show_stay_in_the_document(components):
    for model, fields in KEPT.items():
        assert set(fields) <= set(_published(components, model)), model.__name__


def _report(**changes: Any) -> RestoreStageReport:
    """A valid report: an invented backup at the head, nothing changed, one administrator; ``changes`` on top."""
    fields: dict[str, Any] = {
        "backup_created_at": CREATED,
        "backup_app_version": "9.9.9",
        "backup_origin": "panel",
        "backup_revision": "rev_backup",
        "app_version": "9.9.9",
        "head_revision": "rev_head",
        "action": "same",
        "migrations": [],
        "post_migration_fixes": [],
        "tables": {"users": RestoreTableRows(before=3, after=3)},
        "foreign_key_violations_before": 2,
        "foreign_key_violations_after": 4,
        "files": 0,
        "files_size": 0,
        "database_size": 8192,
        "instance_key_included": False,
        "encrypted": False,
        "secrets_rekeyed": 0,
        "secrets_unreadable": RestoreSecretCounts(system=0, user=0),
        "administrators": ["ada_admin", "bo_admin"],
        "warnings": ["foreign_key_violations_added"],
        "blockers": [],
        "control_totals": "absent",
        "control_totals_differences": [],
        "control_totals_differences_count": 0,
        "restorable": True,
        "expires_at": CREATED + timedelta(hours=24),
    }
    fields.update(changes)
    return RestoreStageReport(**fields)


def test_the_restore_report_drops_the_revisions_and_the_violation_counts_but_keeps_them_in_memory():
    report = _report()
    wire = report.model_dump(mode="json")
    for field in OFF_THE_WIRE[RestoreStageReport]:
        assert field not in wire, field
    assert (report.backup_origin, report.head_revision, report.foreign_key_violations_after) == ("panel", "rev_head", 4)
    # The warning that says it is still sent: only the count went.
    assert wire["warnings"] == ["foreign_key_violations_added"]


def test_the_panel_report_still_shows_the_backup_s_origin_and_revisions():
    panel = PanelRestoreStageReport.of(_report()).model_dump(mode="json")
    assert (panel["backup_origin"], panel["backup_revision"], panel["head_revision"]) == ("panel", "rev_backup", "rev_head")
    assert panel["administrators_count"] == 2
    assert "foreign_key_violations_before" not in panel


STORAGE_FIELDS = ("storage_reason", "storage_required_bytes", "storage_disk_missing_bytes")


def test_the_panel_report_says_nothing_of_the_administrators_avatars():
    """PV-I3 (Privacy): the hosting panel sees neither the addresses of the avatars nor the ones the instance serves them at:
    the panel has no session to ask them with, and they are data of a person."""
    report = _report(administrator_avatar_addresses={"ada_admin": "https://avatars.example/ada.png"})
    assert report.administrator_avatar_addresses == {"ada_admin": "https://avatars.example/ada.png"}, "barrier: the administrator's report holds one"
    panel = PanelRestoreStageReport.of(report)
    assert not [name for name in PanelRestoreStageReport.model_fields if "avatar" in name or "icon" in name]
    text = panel.model_dump_json()
    assert not [leaked for leaked in ("avatars.example", "/api/v1/icons/", "ada_admin", "avatar") if leaked in text]


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        pytest.param({}, (None, None, 0), id="no-blocker"),
        pytest.param({"blockers": ["storage_limit"], "storage_reason": "disk", "storage_required_bytes": 9_000, "storage_disk_missing_bytes": 4_000}, ("disk", 9_000, 4_000), id="disk"),
        pytest.param({"blockers": ["storage_limit"], "storage_reason": "limit", "storage_limit_mb": 5, "storage_required_bytes": 9_000}, ("limit", 9_000, 0), id="limit"),
    ],
)
def test_the_panel_report_says_why_the_room_blocks_a_restore_and_how_much_is_missing(changes, expected):
    """Release 1.5, asked by the cloud: the three fields as the administrator's report holds them, of the same types; the
    limit itself stays out (the hosting provider set it)."""
    panel = PanelRestoreStageReport.of(_report(**changes)).model_dump(mode="json")
    assert tuple(panel.get(name, "<missing>") for name in STORAGE_FIELDS) == expected
    assert "storage_limit_mb" not in panel
    for name in STORAGE_FIELDS:
        assert PanelRestoreStageReport.model_fields[name].annotation == RestoreStageReport.model_fields[name].annotation, name


def test_the_panel_status_still_says_how_the_restore_was_confirmed():
    status = RestoreStatus(state="pending", stage_id="stage_a", confirmed_by="cli", confirmed_via="panel")
    assert "confirmed_via" not in status.model_dump(mode="json")
    panel = PanelRestoreStatus.of(status).model_dump(mode="json")
    assert panel["confirmed_via"] == "panel"
    assert "confirmed_by" not in panel


def test_the_panel_status_shows_a_restore_waiting_for_space_and_one_put_back_from_its_safety_backup():
    """CLD-3c, approved by the cloud on 21/12/2026: ``waiting`` ``no_space`` and ``safety_backup_restored`` reach the
    panel as they are."""
    waiting = PanelRestoreStatus.of(RestoreStatus(state="pending", stage_id="stage_a", waiting="no_space")).model_dump(mode="json")
    assert (waiting["waiting"], waiting["safety_backup_restored"]) == ("no_space", False)
    rolled_back = RestoreStatus(state="rolled_back", stage_id="stage_a", reason="swap_interrupted", safety_backup_restored=True)
    panel = PanelRestoreStatus.of(rolled_back).model_dump(mode="json")
    assert (panel["state"], panel["reason"], panel["safety_backup_restored"]) == ("rolled_back", "swap_interrupted", True)


def test_the_scheduler_state_keeps_the_failures_in_a_row_and_drops_the_last_run_s_counts():
    job = {
        "last_run_at": CREATED.isoformat(),
        "last_duration_s": 12.5,
        "last_status": "error",
        "last_items_ok": 7,
        "last_items_err": 1,
        "last_items_deferred": 2,
        "retry_at": None,
        "consecutive_failures": 3,
        "next_attempt_at": (CREATED + timedelta(minutes=20)).isoformat(),
    }
    answer = SchedulerStateResponse.model_validate({"current_price": job, "history_sync": job, "profile_read": job, "server_tz": "UTC", "server_now_utc": "09:30", "scheduler_timezone": "UTC"}).model_dump(mode="json")
    current = answer["current_price"]
    assert current["consecutive_failures"] == 3
    for field in OFF_THE_WIRE[SchedulerJobStateInfo]:
        assert field not in current, field


def test_a_deferred_log_item_keeps_its_pause_and_drops_its_asset_id():
    item = SchedulerLogCurrentPriceItem.model_validate({"asset_id": 41, "name": "Invented Fund", "ok": False, "deferred": True, "retry_after": 90.0})
    wire = item.model_dump(mode="json")
    assert wire["retry_after"] == 90.0 and wire["name"] == "Invented Fund"
    assert "asset_id" not in wire and item.asset_id == 41


def test_the_instance_email_says_whether_links_go_out_and_not_whether_it_can_send():
    config = EmailInstanceConfig(available=True, links=True)
    wire = config.model_dump(mode="json")
    assert wire["links"] is True
    assert "available" not in wire and config.available is True
