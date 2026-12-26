"""
CF-7c: the user and broker answers publish no field nobody reads, and keep the ones a view or a test reads as proof.

Fields off the wire (``Field(exclude=True)``): the process may still set them, the response does not carry them.
Removed fields: the response model has no such field.
Read from ``app.openapi()`` (what a client can meet) and from the serialised objects (what a response holds). No row,
no server, no network; every value is invented.
"""

from __future__ import annotations

import pytest

from backend.app.schemas.brokers import BRAccessItem, BRCreateResult, BRDeleteResult, BRUpdateResult
from backend.app.schemas.users import AccountDeletionPreviewRead, AccountLinkRead, InviteRead, OverLimitRead, OverLimitResolveResponse, UserSearchItem

OFF_THE_WIRE: dict[type, tuple[str, ...]] = {
    AccountDeletionPreviewRead: ("user_id",),
    BRDeleteResult: ("deleted_count",),
}
# Gone from the response model: the name beside each id already says who, and nothing read the count.
REMOVED: dict[type, tuple[str, ...]] = {
    AccountLinkRead: ("user_id", "created_by_user_id", "used_by_user_id"),
    OverLimitRead: ("waiting_accounts",),
}
# What the views show, or a test reads as proof of what the service did.
KEPT: dict[type, tuple[str, ...]] = {
    AccountLinkRead: ("username", "created_by_username", "used_by_username"),
    AccountDeletionPreviewRead: ("username",),
    InviteRead: ("created_by_user_id",),
    UserSearchItem: ("is_admin",),
    OverLimitResolveResponse: ("kept", "deactivated", "revoked_invites"),
    BRCreateResult: ("deposits_created",),
    BRUpdateResult: ("validation_triggered",),
    BRDeleteResult: ("id", "success", "transactions_deleted", "transaction_count"),
    # Developer decision: every signed-in user of a broker sees the addresses of the others.
    BRAccessItem: ("email",),
}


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


def test_the_fields_the_views_and_tests_read_stay_in_the_document(components):
    for model, fields in KEPT.items():
        assert set(fields) <= set(_published(components, model)), model.__name__


def test_a_broker_deletion_keeps_its_count_in_memory_and_off_the_wire():
    result = BRDeleteResult(id=1, success=True, deleted_count=1, transactions_deleted=3)
    assert result.deleted_count == 1
    wire = result.model_dump(mode="json")
    assert "deleted_count" not in wire
    assert wire["transactions_deleted"] == 3
    assert BRDeleteResult.model_validate(wire).deleted_count is None, "the answer reads back what it writes"


def test_a_deletion_preview_reads_back_without_the_account_s_id():
    preview = AccountDeletionPreviewRead(user_id=7, username="ada", brokers_deleted=[], brokers_left=[], transfers_unpaired=0)
    wire = preview.model_dump(mode="json")
    assert "user_id" not in wire
    assert wire["username"] == "ada"
    assert AccountDeletionPreviewRead.model_validate(wire).user_id is None
