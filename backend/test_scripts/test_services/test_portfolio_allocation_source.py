"""Bounded contract matrix for the PAC/Rebalancer portfolio domain copy.

The suite is intentionally source-only: every database boundary is represented by
deterministic fakes, provider/network entry points are never used, and no shared
database row or process cache is mutated.
"""

from __future__ import annotations

import dataclasses
import inspect
import json
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import NamedTuple
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db import models as db_models
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import AssetType, TransactionType, UserRole
from backend.app.schemas.broker_profile import BrokerOperatingProfile, operating_profile_text
from backend.app.schemas.common import Currency, FxBackwardFillInfo
from backend.app.schemas.pac_allocator.request import PlannerBrokerInput
from backend.app.schemas.portfolio.planner_source import (
    PlannerSourceSection,
    PortfolioPlannerCurrentDistribution,
    PortfolioPlannerCurrentWeight,
    PortfolioPlannerSourceBroker,
    PortfolioPlannerSourceIssue,
    PortfolioPlannerSourceRequest,
    PortfolioPlannerSourceResponse,
    PortfolioPlannerSourceSnapshot,
    PortfolioPlannerWacContext,
)
from backend.app.schemas.wac import WACMissingPairInfo, WACPreviewResultItem, WACQualifyingTX
from backend.app.services.assets.profile.catalogue import normalize_value
from backend.app.services.financial_math import average_cost
from backend.app.services.financial_math.average_cost import CostEffect, CostMovement, CostMovementKind, CostPosition, _fold_average_costs
from backend.app.services.financial_math.portfolio import engine as portfolio_engine
from backend.app.services.financial_math.portfolio.models import DailyPositionState, ValuationSource
from backend.app.services.pac_allocator.source import classifications as source_classifications
from backend.app.services.pac_allocator.source import distribution as source_distribution
from backend.app.services.pac_allocator.source import entities as source_entities
from backend.app.services.pac_allocator.source import fx_quotes as source_fx_quotes
from backend.app.services.pac_allocator.source import loaders as source_loaders
from backend.app.services.pac_allocator.source import portfolio_allocation_source as source
from backend.app.services.pac_allocator.source import wac as source_wac
from backend.app.services.portfolio import engine_facts
from backend.app.services.portfolio import wac as wac_module
from backend.test_scripts.icon_addresses import icon_key_of_the_test, stored_icon  # noqa: F401 - the fixture is used by name

#: The icons in the answers' JSON are signed (PV-I3), with a key of the test.
pytestmark = pytest.mark.usefixtures("icon_key_of_the_test")

AS_OF = date(2026, 9, 15)
CAPTURED_AT = datetime(2026, 9, 15, 12, 30, tzinfo=UTC)


class _Scalars:
    def __init__(self, values):
        self._values = list(values)

    def __iter__(self):
        return iter(self._values)

    def all(self):
        return list(self._values)


class _Rows:
    def __init__(self, rows=(), *, scalar_values=None):
        self._rows = list(rows)
        self._scalar_values = list(rows if scalar_values is None else scalar_values)

    def all(self):
        return list(self._rows)

    def scalars(self):
        return _Scalars(self._scalar_values)


class _QueuedReadSession:
    """Minimal AsyncSession witness that can only execute queued SELECT results."""

    def __init__(self, *results: _Rows):
        self._results = list(results)
        self.statements = []
        self.write_calls: list[str] = []

    async def execute(self, statement):
        self.statements.append(statement)
        if not self._results:
            raise AssertionError(f"Unexpected database read: {statement}")
        return self._results.pop(0)

    def add(self, _value):
        self.write_calls.append("add")
        raise AssertionError("The planner source must not add rows")

    async def delete(self, _value):
        self.write_calls.append("delete")
        raise AssertionError("The planner source must not delete rows")

    async def flush(self):
        self.write_calls.append("flush")
        raise AssertionError("The planner source must not flush rows")

    async def commit(self):
        self.write_calls.append("commit")
        raise AssertionError("The planner source must not commit rows")

    @property
    def pending_results(self) -> int:
        return len(self._results)


def _asset(
    asset_id: int,
    *,
    name: str | None = None,
    currency: str = "EUR",
    active: bool = True,
    quote_base_quantity: int | None = 1,
    asset_type=AssetType.STOCK,
):
    return SimpleNamespace(
        id=asset_id,
        display_name=name or f"Asset {asset_id}",
        identifier_ticker=f"T{asset_id}",
        asset_type=asset_type,
        icon_url=f"https://example.test/assets/{asset_id}.svg",
        active=active,
        currency=currency,
        quote_base_quantity=quote_base_quantity,
    )


def _broker(
    broker_id: int,
    *,
    name: str | None = None,
    active: bool = True,
    operating_profile: str | None = None,
):
    return SimpleNamespace(
        id=broker_id,
        name=name or f"Broker {broker_id}",
        icon_url=f"https://example.test/brokers/{broker_id}.svg",
        portal_url=f"https://example.test/brokers/{broker_id}",
        default_import_plugin=f"broker-{broker_id}",
        is_active=active,
        allow_cash_overdraft=True,
        allow_asset_shorting=False,
        operating_profile=operating_profile,
    )


def _access(
    broker_id: int,
    *,
    user_id: int = 41,
    role: UserRole = UserRole.OWNER,
    share: str = "1",
):
    return SimpleNamespace(
        user_id=user_id,
        broker_id=broker_id,
        role=role,
        share_percentage=Decimal(share),
    )


def _price(
    asset_id: int,
    *,
    on: date = date(2026, 9, 10),
    close: str = "123.4500",
    currency: str = "EUR",
    source_name: str = "SAVED_PRICE",
):
    return SimpleNamespace(
        asset_id=asset_id,
        date=on,
        close=Decimal(close),
        currency=currency,
        source_plugin_key=source_name,
    )


def _fx(
    *,
    on: date = date(2026, 9, 10),
    base: str = "EUR",
    quote: str = "USD",
    rate: str = "1.25",
    source_name: str = "SAVED_FX",
):
    return SimpleNamespace(
        date=on,
        base=base,
        quote=quote,
        rate=Decimal(rate),
        source=source_name,
    )


class _HoldingLedgerRow(NamedTuple):
    """One ledger row of the custody-quantity read, readable by position and by column name like a SQLAlchemy Row."""

    broker_id: int
    asset_id: int | None
    quantity: Decimal | None
    date: date


class _CashLedgerRow(NamedTuple):
    """One ledger row of the cash read, readable by position and by column name like a SQLAlchemy Row."""

    id: int
    type: TransactionType
    date: date
    broker_id: int
    asset_id: int | None
    currency: str | None
    amount: Decimal | None


def _holding_ledger_row(
    broker_id: int,
    asset_id: int,
    quantity: str,
    *,
    on: date = date(2026, 1, 2),
) -> _HoldingLedgerRow:
    return _HoldingLedgerRow(
        broker_id=broker_id,
        asset_id=asset_id,
        quantity=Decimal(quantity),
        date=on,
    )


def _cash_ledger_row(
    row_id: int,
    broker_id: int,
    currency: str,
    amount: str | None,
    *,
    tx_type: TransactionType = TransactionType.DEPOSIT,
    asset_id: int | None = None,
    on: date = date(2026, 1, 2),
) -> _CashLedgerRow:
    return _CashLedgerRow(
        id=row_id,
        type=tx_type,
        date=on,
        broker_id=broker_id,
        asset_id=asset_id,
        currency=currency,
        amount=None if amount is None else Decimal(amount),
    )


def _request_payload() -> dict[str, object]:
    return {
        "as_of": AS_OF.isoformat(),
        "target_currency": "eur",
        "requested_sections": [
            "assets",
            "holdings",
            "fx_quotes",
        ],
        "broker_ids": [7, 9],
        "asset_ids": None,
        "fx_pairs": ["EUR/USD"],
    }


def _request(**changes) -> PortfolioPlannerSourceRequest:
    payload = _request_payload()
    payload.update(changes)
    return PortfolioPlannerSourceRequest.model_validate(payload)


def _no_holdings_distribution(asset_ids: list[int]) -> PortfolioPlannerCurrentDistribution:
    return PortfolioPlannerCurrentDistribution(
        status="no_holdings",
        method="portfolio_engine_market_value",
        rounding="largest_remainder",
        weight_quantum="0.0001",
        as_of=AS_OF,
        provenance_id="source:portfolio-engine",
        rows=[
            PortfolioPlannerCurrentWeight(
                weight_id=f"current:asset:{asset_id}",
                asset_id=f"asset:{asset_id}",
                held=False,
                weight=None,
                valuation_source=None,
                valuation_reference_date=None,
                valuation_days_before_requested=None,
                valuation_stale=False,
            )
            for asset_id in asset_ids
        ],
    )


@pytest.mark.parametrize(
    ("asset_ids", "expected"),
    [
        pytest.param(None, None, id="catalog"),
        pytest.param([], [], id="manual-only"),
    ],
)
def test_planner_request_preserves_nullable_asset_scope_and_exact_wire_shape(
    asset_ids,
    expected,
):
    request = _request(asset_ids=asset_ids)

    assert request.asset_ids == expected
    assert request.model_dump(mode="json") == {
        "as_of": "2026-09-15",
        "target_currency": "EUR",
        "requested_sections": [
            "assets",
            "holdings",
            "fx_quotes",
        ],
        "broker_ids": [7, 9],
        "asset_ids": expected,
        "fx_pairs": ["EUR/USD"],
    }


@pytest.mark.parametrize(
    "field",
    [
        pytest.param("as_of", id="as-of"),
        pytest.param("target_currency", id="target-currency"),
        pytest.param("requested_sections", id="requested-sections"),
        pytest.param("broker_ids", id="broker-ids"),
        pytest.param("asset_ids", id="asset-ids-nullable-but-required"),
        pytest.param("fx_pairs", id="fx-pairs"),
    ],
)
def test_planner_request_requires_every_root_shape_field(field):
    payload = _request_payload()
    payload.pop(field)

    with pytest.raises(ValidationError):
        PortfolioPlannerSourceRequest.model_validate(payload)


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"broker_ids": []}, id="empty-brokers"),
        pytest.param({"broker_ids": [7, 7]}, id="duplicate-brokers"),
        pytest.param({"broker_ids": [True]}, id="boolean-broker"),
        pytest.param({"asset_ids": [11, 11]}, id="duplicate-assets"),
        pytest.param({"asset_ids": [True]}, id="boolean-asset"),
        pytest.param({"requested_sections": []}, id="empty-sections"),
        pytest.param(
            {"requested_sections": ["assets", "assets"]},
            id="duplicate-sections",
        ),
        pytest.param(
            {"requested_sections": ["recommendations"]},
            id="unknown-section",
        ),
        pytest.param({"target_currency": "NOT_A_CURRENCY"}, id="non-iso-target"),
        # fx_pairs items are now plain canonical strings ("AAA/BBB"), not
        # {source_currency, destination_currency} objects: the malformed
        # cases below exercise the string validator directly instead of a
        # nested-object shape that no longer exists. Note: a non-string list
        # item (e.g. `[True]`) is deliberately NOT a case here — verified
        # against the frozen validator, it partitions the raw value before
        # any type check and raises an uncaught AttributeError rather than a
        # ValidationError, so it would not fit this shared
        # pytest.raises(ValidationError) body; "fx-pairs-not-a-list" below
        # covers the equivalent "wrong type" contract at the field level.
        pytest.param({"fx_pairs": ["USD-EUR"]}, id="malformed-fx-separator"),
        pytest.param({"fx_pairs": ["ZZZ/EUR"]}, id="non-iso-fx-currency"),
        pytest.param({"fx_pairs": "EUR/USD"}, id="fx-pairs-not-a-list"),
        pytest.param({"fx_pairs": ["USD/EUR"]}, id="wrong-order-fx-pair"),
        pytest.param({"fx_pairs": ["EUR/EUR"]}, id="identity-fx-pair"),
        pytest.param(
            {"fx_pairs": ["EUR/USD", "EUR/USD"]},
            id="duplicate-fx-pair",
        ),
        pytest.param({"as_of": "15/09/2026"}, id="non-iso-date"),
    ],
)
def test_planner_request_rejects_only_structurally_malformed_inputs(changes):
    payload = _request_payload()
    payload.update(changes)

    with pytest.raises(ValidationError):
        PortfolioPlannerSourceRequest.model_validate(payload)


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            {
                **_request_payload(),
                "user_id": 99,
            },
            id="user-id-extra",
        ),
        pytest.param(
            {
                **_request_payload(),
                "as_user": 99,
            },
            id="as-user-extra",
        ),
        # nested-fx-extra removed: fx_pairs items are now plain canonical
        # strings ("AAA/BBB"), not objects, so there is no nested key left
        # to pollute with an unexpected field.
    ],
)
def test_planner_request_rejects_unknown_fields_recursively(payload):
    with pytest.raises(ValidationError):
        PortfolioPlannerSourceRequest.model_validate(payload)


def test_planner_request_has_no_withdrawn_16_4_32_4_collection_caps():
    request = _request(
        requested_sections=[section.value for section in PlannerSourceSection],
        broker_ids=list(range(1, 18)),
        asset_ids=list(range(101, 134)),
        fx_pairs=["/".join(sorted((currency, "EUR"))) for currency in ("USD", "GBP", "CHF", "JPY", "KWD")],
    )

    assert len(request.broker_ids) == 17
    assert len(request.requested_sections) == len(PlannerSourceSection)
    assert len(request.asset_ids or []) == 33
    assert len(request.fx_pairs) == 5


class _OwnerAccessSession:
    def __init__(
        self,
        *,
        broker_exists: bool,
        broker_id: int = 7,
        access_row=None,
    ):
        self.broker_exists = broker_exists
        self.broker_id = broker_id
        self.access_row = access_row
        self.statements = []

    async def execute(self, statement):
        self.statements.append(statement)
        if len(self.statements) == 1:
            params = statement.compile().params.values()
            assert UserRole.OWNER in params or UserRole.OWNER.value in params
            return _Rows([self.access_row] if self.access_row is not None else [])
        raise AssertionError("Authorization must use exactly one non-enumerating preflight read")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        pytest.param(UserRole.OWNER, True, id="owner-zero-percent"),
        pytest.param(UserRole.EDITOR, False, id="editor"),
        pytest.param(UserRole.VIEWER, False, id="viewer"),
        pytest.param(None, False, id="nonmember"),
    ],
)
async def test_selected_broker_scope_requires_owner_and_accepts_owner_zero_percent(
    role,
    allowed,
):
    broker = _broker(7)
    row = (_access(7, role=role, share="0"), broker) if role == UserRole.OWNER else None
    session = _OwnerAccessSession(broker_exists=True, access_row=row)

    if not allowed:
        with pytest.raises(source.PortfolioPlannerSourceAccessError):
            await source._load_selected_owner_accesses(
                session,
                user_id=41,
                broker_ids=[7],
            )
        return

    rows, accesses = await source._load_selected_owner_accesses(
        session,
        user_id=41,
        broker_ids=[7],
    )
    assert rows == [row]
    owner_access, _owner_broker = accesses[7]
    assert owner_access.share_percentage == Decimal("0")


@pytest.mark.asyncio
async def test_missing_and_unauthorized_brokers_are_indistinguishable_before_private_reads():
    missing_session = _OwnerAccessSession(broker_exists=False)
    unauthorized_session = _OwnerAccessSession(
        broker_exists=True,
        access_row=None,
    )
    # Broker existence is out-of-band scenario truth; the access boundary must
    # expose the same error and read footprint for both cases.
    observable_errors = (
        source.PortfolioPlannerSourceAccessError,
        source.PortfolioPlannerSourceBrokerNotFoundError,
    )

    with pytest.raises(observable_errors) as missing_error:
        await source._load_selected_owner_accesses(
            missing_session,
            user_id=41,
            broker_ids=[7],
        )
    with pytest.raises(observable_errors) as unauthorized_error:
        await source._load_selected_owner_accesses(
            unauthorized_session,
            user_id=41,
            broker_ids=[7],
        )

    assert type(missing_error.value) is type(unauthorized_error.value)
    assert type(missing_error.value) is source.PortfolioPlannerSourceAccessError
    assert str(missing_error.value) == str(unauthorized_error.value)
    assert len(missing_session.statements) == len(unauthorized_session.statements)


@pytest.mark.asyncio
async def test_builder_authorizes_every_broker_before_all_private_reads(
    monkeypatch,
):
    events: list[str] = []
    broker = _broker(7)
    access = _access(7, share="0")
    asset = _asset(11)
    price = _price(11)

    async def authorize(*_args, **_kwargs):
        events.append("authorize")
        return [(access, broker)], {7: (access, broker)}

    async def holdings(*_args, **_kwargs):
        events.append("holdings")
        return [(7, 11, Decimal("2"))]

    async def assets(*_args, **_kwargs):
        events.append("assets")
        return [asset]

    async def cash(*_args, **_kwargs):
        events.append("cash")
        return {7: {"EUR": Decimal("5")}}

    async def prices(*_args, **_kwargs):
        events.append("prices")
        return {11: price}

    def classifications(*_args, **_kwargs):
        events.append("classifications")
        return []

    async def wac(*_args, **_kwargs):
        events.append("wac")
        return []

    async def fx(*_args, **_kwargs):
        events.append("fx")
        return []

    async def current_distribution(*_args, **kwargs):
        events.append("current_distribution")
        return _no_holdings_distribution(kwargs["scenario_asset_ids"])

    monkeypatch.setattr(source, "_load_selected_owner_accesses", authorize)
    monkeypatch.setattr(source, "load_holding_rows", holdings)
    monkeypatch.setattr(source, "_load_planner_assets", assets)
    monkeypatch.setattr(source, "load_cash_by_broker", cash)
    monkeypatch.setattr(source, "load_latest_prices", prices)
    monkeypatch.setattr(source, "load_profile_classifications", AsyncMock(return_value={}))
    monkeypatch.setattr(source, "build_planner_classifications", classifications)
    monkeypatch.setattr(source, "build_planner_wac_contexts", wac)
    monkeypatch.setattr(source, "build_planner_fx_quotes", fx)
    monkeypatch.setattr(source, "build_planner_current_distribution", current_distribution)
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)

    await source.build_portfolio_planner_source(
        object(),
        user_id=41,
        request=_request(
            broker_ids=[7],
            asset_ids=[11],
            requested_sections=[section.value for section in PlannerSourceSection],
        ),
    )

    assert events == [
        "authorize",
        "holdings",
        "assets",
        "cash",
        "prices",
        "classifications",
        "wac",
        "fx",
        "current_distribution",
    ]


@pytest.mark.asyncio
async def test_mixed_allowed_and_denied_broker_scope_is_atomic(
    monkeypatch,
):
    session = _QueuedReadSession(
        _Rows([(_access(7), _broker(7))]),
    )
    private_async = {
        name: AsyncMock(side_effect=AssertionError(f"{name} ran before auth"))
        for name in (
            "load_holding_rows",
            "_load_planner_assets",
            "load_cash_by_broker",
            "load_latest_prices",
            "build_planner_wac_contexts",
            "build_planner_fx_quotes",
            "build_planner_current_distribution",
        )
    }
    classifications = MagicMock(side_effect=AssertionError("classification read ran before auth"))
    for name, spy in private_async.items():
        monkeypatch.setattr(source, name, spy)
    monkeypatch.setattr(
        source,
        "build_planner_classifications",
        classifications,
    )

    with pytest.raises(source.PortfolioPlannerSourceAccessError):
        await source.build_portfolio_planner_source(
            session,
            user_id=41,
            request=_request(
                broker_ids=[7, 99],
                # current_distribution names its scenario explicitly.
                asset_ids=[11],
                requested_sections=[section.value for section in PlannerSourceSection],
            ),
        )

    assert len(session.statements) == 1
    for spy in private_async.values():
        spy.assert_not_awaited()
    classifications.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    (
        "requested_asset_ids",
        "held_asset_ids",
        "catalog_rows",
        "expected_ids",
        "expected_reads",
    ),
    [
        pytest.param(
            None,
            {2},
            [
                _asset(1, active=True),
                _asset(2, active=False),
                _asset(3, active=False),
            ],
            {1, 2},
            1,
            id="null-active-global-plus-inactive-held",
        ),
        pytest.param(
            [],
            {2},
            [],
            set(),
            0,
            id="empty-manual-only",
        ),
        pytest.param(
            [3],
            set(),
            [_asset(3, active=False)],
            {3},
            1,
            id="explicit-unheld-inactive-global",
        ),
    ],
)
async def test_asset_scope_selector_contract(
    requested_asset_ids,
    held_asset_ids,
    catalog_rows,
    expected_ids,
    expected_reads,
):
    results = [_Rows(scalar_values=catalog_rows)] if expected_reads else []
    session = _QueuedReadSession(*results)

    assets = await source._load_planner_assets(
        session,
        requested_asset_ids=requested_asset_ids,
        held_asset_ids=held_asset_ids,
        include_catalog=True,
    )

    assert {asset.id for asset in assets} == expected_ids
    assert len(session.statements) == expected_reads


@pytest.mark.asyncio
async def test_missing_explicit_asset_fails_atomically(monkeypatch):
    session = _QueuedReadSession(
        _Rows(scalar_values=[_asset(11)]),
    )

    with pytest.raises(source.PortfolioPlannerSourceAssetNotFoundError):
        await source._load_planner_assets(
            session,
            requested_asset_ids=[11, 12],
            held_asset_ids=set(),
            include_catalog=True,
        )

    broker = _broker(7)
    access = _access(7)
    monkeypatch.setattr(
        source,
        "_load_selected_owner_accesses",
        AsyncMock(return_value=([(access, broker)], {7: (access, broker)})),
    )
    monkeypatch.setattr(
        source,
        "load_holding_rows",
        AsyncMock(return_value=[]),
    )
    monkeypatch.setattr(
        source,
        "_load_planner_assets",
        AsyncMock(side_effect=source.PortfolioPlannerSourceAssetNotFoundError("Selected Asset scope contains a missing Asset")),
    )
    downstream = {
        name: AsyncMock(side_effect=AssertionError(f"{name} ran after missing Asset"))
        for name in (
            "load_cash_by_broker",
            "load_latest_prices",
            "build_planner_wac_contexts",
            "build_planner_fx_quotes",
            "build_planner_current_distribution",
        )
    }
    for name, spy in downstream.items():
        monkeypatch.setattr(source, name, spy)

    with pytest.raises(source.PortfolioPlannerSourceAssetNotFoundError):
        await source.build_portfolio_planner_source(
            object(),
            user_id=41,
            request=_request(
                broker_ids=[7],
                asset_ids=[11, 12],
                requested_sections=[section.value for section in PlannerSourceSection],
            ),
        )

    for spy in downstream.values():
        spy.assert_not_awaited()


@pytest.mark.asyncio
async def test_empty_asset_scope_emits_no_asset_holding_price_classification_or_wac_rows(
    monkeypatch,
):
    broker = _broker(7)
    access = _access(7)
    monkeypatch.setattr(
        source,
        "_load_selected_owner_accesses",
        AsyncMock(return_value=([(access, broker)], {7: (access, broker)})),
    )
    monkeypatch.setattr(
        source,
        "load_holding_rows",
        AsyncMock(return_value=[(7, 11, Decimal("9"))]),
    )
    monkeypatch.setattr(source, "load_profile_classifications", AsyncMock(return_value={}))

    response = await source.build_portfolio_planner_source(
        object(),
        user_id=41,
        request=_request(
            broker_ids=[7],
            asset_ids=[],
            requested_sections=[
                "assets",
                "holdings",
                "prices",
                "classifications",
                "wac_contexts",
            ],
            fx_pairs=[],
        ),
    )

    assert response.assets == []
    assert response.holdings == []
    assert response.prices == []
    assert response.classifications == []
    assert response.wac_contexts == []


@pytest.mark.asyncio
async def test_explicit_unheld_global_asset_keeps_identity_price_and_classification(
    monkeypatch,
):
    broker = _broker(7)
    access = _access(7)
    asset = _asset(
        11,
        currency="USD",
        quote_base_quantity=100,
    )
    price = _price(
        11,
        close="98.125000",
        currency="USD",
        source_name="MANUAL_SAVED",
    )
    monkeypatch.setattr(
        source,
        "_load_selected_owner_accesses",
        AsyncMock(return_value=([(access, broker)], {7: (access, broker)})),
    )
    monkeypatch.setattr(
        source,
        "load_holding_rows",
        AsyncMock(return_value=[]),
    )
    monkeypatch.setattr(
        source,
        "_load_planner_assets",
        AsyncMock(return_value=[asset]),
    )
    monkeypatch.setattr(
        source,
        "load_latest_prices",
        AsyncMock(return_value={11: price}),
    )
    monkeypatch.setattr(source, "load_profile_classifications", AsyncMock(return_value={11: _valid_profile()}))

    response = await source.build_portfolio_planner_source(
        object(),
        user_id=41,
        request=_request(
            broker_ids=[7],
            asset_ids=[11],
            requested_sections=[
                "assets",
                "holdings",
                "prices",
                "classifications",
            ],
            fx_pairs=[],
        ),
    )
    dumped = response.model_dump(mode="json")

    assert {row["asset_id"] for row in dumped["assets"]} == {"asset:11"}
    assert dumped["holdings"] == []
    price_by_asset = {row["asset_id"]: row for row in dumped["prices"]}
    assert price_by_asset["asset:11"] == {
        "price_id": "price:asset:11:2026-09-10",
        "asset_id": "asset:11",
        "amount": "98.125000",
        "currency": "USD",
        "quote_base_quantity": "100",
        "reference_date": "2026-09-10",
        "source": "MANUAL_SAVED",
        "days_before_requested": 5,
        "provenance_id": "source:market-data",
    }
    assert {(row["dimension"], row["category_id"]) for row in dumped["classifications"]} == {
        ("asset_type", "STOCK"),
        ("sector", "Financials"),
        ("sector", "Technology"),
        ("geography", "ITA"),
        ("geography", "USA"),
    }


def test_inactive_unheld_explicit_asset_stays_visible_with_typed_issue():
    issues = []
    inactive_asset = _asset(31, active=False)
    rows = source_entities.build_planner_assets(
        [inactive_asset],
        held_asset_ids=set(),
        explicit_asset_selection=True,
        issues=issues,
    )

    assert {row.asset_id for row in rows} == {"asset:31"}
    inactive = next(row for row in rows if row.asset_id == "asset:31")
    assert inactive.active is False
    assert [(issue.code, issue.kind, issue.path.entity_id, issue.path.field) for issue in issues] == [
        (
            "allocation.asset_inactive_not_buyable",
            "unsupported",
            "asset:31",
            "active",
        )
    ]

    held_issues = []
    held_rows = source_entities.build_planner_assets(
        [inactive_asset],
        held_asset_ids={31},
        explicit_asset_selection=False,
        issues=held_issues,
    )
    assert {row.asset_id for row in held_rows} == {"asset:31"}
    assert held_issues == []


@pytest.mark.asyncio
async def test_w2_inactive_broker_keeps_holdings_cash_and_typed_warning(
    monkeypatch,
):
    """W2: inactive custody remains factual, not inferred as executable."""
    broker = _broker(7, name="Inactive Custodian", active=False)
    scenario_broker_id = f"broker:{broker.id}"
    assert scenario_broker_id == "broker:7"
    access = _access(7, share="0.125000")
    asset = _asset(11)
    session = _QueuedReadSession(
        _Rows([(access, broker)]),
        _Rows([_holding_ledger_row(7, 11, "2.5000")]),
        _Rows(scalar_values=[asset]),
        _Rows([_cash_ledger_row(1, 7, "EUR", "9.8700")]),
    )
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)

    response = await source.build_portfolio_planner_source(
        session,
        user_id=41,
        request=_request(
            broker_ids=[7],
            asset_ids=[11],
            requested_sections=[
                "brokers",
                "holdings",
                "cash_balances",
            ],
            fx_pairs=[],
        ),
    )
    dumped = response.model_dump(mode="json")

    assert session.pending_results == 0
    assert session.write_calls == []
    brokers_by_id = {row["broker_id"]: row for row in dumped["brokers"]}
    # PV-I3 (Privacy): the two icons come served, and stand for these originals; the portal is a link, not an image.
    served = {broker_id: {**row, "icon_url": stored_icon(row["icon_url"]), "portal_icon_url": stored_icon(row.get("portal_icon_url", "<no such field>"))} for broker_id, row in brokers_by_id.items()}
    assert served == {
        "broker:7": {
            "broker_id": "broker:7",
            "source_broker_id": 7,
            "name": "Inactive Custodian",
            "icon_url": "https://example.test/brokers/7.svg",
            "portal_url": "https://example.test/brokers/7",
            "portal_icon_url": "https://example.test/favicon.ico",
            "default_import_plugin": "broker-7",
            "access_role": "OWNER",
            "ownership_share": "0.125000",
            "observed_currencies": ["EUR"],
            "active": False,
            "operating_profile_status": "not_available",
            "operating_profile": None,
            "provenance_id": "source:broker-domain",
        }
    }
    copied_broker = brokers_by_id[scenario_broker_id]
    inactive_broker_ids = {broker_id for broker_id, broker_payload in brokers_by_id.items() if broker_payload["active"] is False}
    assert inactive_broker_ids == {scenario_broker_id}
    assert {key for key in copied_broker if key == "opened_at" or any(fragment in key for fragment in ("filter", "route", "capabilit"))} == set()
    assert copied_broker["operating_profile_status"] == "not_available"
    assert {row["holding_id"]: row for row in dumped["holdings"]} == {
        "holding:asset:11:broker:7": {
            "holding_id": "holding:asset:11:broker:7",
            "asset_id": "asset:11",
            "broker_id": "broker:7",
            "custody_quantity": "2.5000",
            "ownership_share": "0.125000",
            "economic_quantity": "0.3125000000",
            "quantity_unit": "asset_unit",
            "provenance_id": "source:portfolio-ledger",
        }
    }
    assert {row["cash_id"]: row for row in dumped["cash_balances"]} == {
        "cash:broker:7:EUR": {
            "cash_id": "cash:broker:7:EUR",
            "broker_id": "broker:7",
            "currency": "EUR",
            "custody_amount": "9.8700",
            "ownership_share": "0.125000",
            "economic_amount": "1.2337500000",
            "provenance_id": "source:portfolio-ledger",
        }
    }
    issue_codes = {issue["code"] for issue in dumped["issues"]}
    assert issue_codes == {
        "allocation.broker_inactive",
        "allocation.broker_execution_profile_unsupported",
    }
    inactive_broker_issues = [issue for issue in dumped["issues"] if issue["code"] == "allocation.broker_inactive"]
    assert len(inactive_broker_issues) == len(inactive_broker_ids) == 1
    assert {issue["path"]["entity_id"]: issue for issue in inactive_broker_issues} == {
        scenario_broker_id: {
            "code": "allocation.broker_inactive",
            "kind": "unsupported",
            "severity": "warning",
            "path": {
                "kind": "field",
                "section": "brokers",
                "entity_kind": "broker",
                "entity_id": scenario_broker_id,
                "field": "active",
            },
            "params": [],
        }
    }
    execution_profile_issues = [issue for issue in dumped["issues"] if issue["code"] == "allocation.broker_execution_profile_unsupported"]
    assert execution_profile_issues == [
        {
            "code": "allocation.broker_execution_profile_unsupported",
            "kind": "unsupported",
            "severity": "error",
            "path": {
                "kind": "field",
                "section": "brokers",
                "entity_kind": "broker",
                "entity_id": scenario_broker_id,
                "field": "operating_profile_status",
            },
            "params": [],
        }
    ]
    assert inactive_broker_issues[0] != execution_profile_issues[0]


@pytest.mark.asyncio
async def test_the_icons_are_served_and_nothing_else_depends_on_them(monkeypatch):
    """PV-I3 (Privacy): in the JSON the icons of the assets and of the brokers are served; the answer read back, with the served
    addresses, is the answer: same ids, same issues, same everything. Another icon changes the icon, and no other field."""
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)

    async def answer(suffix: str = "") -> PortfolioPlannerSourceResponse:
        broker, asset = _broker(7), _asset(11)
        broker.icon_url += suffix
        asset.icon_url += suffix
        session = _QueuedReadSession(
            _Rows([(_access(7), broker)]),
            _Rows([_holding_ledger_row(7, 11, "2.5000")]),
            _Rows(scalar_values=[asset]),
            _Rows([_cash_ledger_row(1, 7, "EUR", "9.8700")]),
        )
        request = _request(broker_ids=[7], asset_ids=[11], requested_sections=["assets", "brokers", "holdings", "cash_balances"], fx_pairs=[])
        return await source.build_portfolio_planner_source(session, user_id=41, request=request)

    response = await answer()
    dumped = response.model_dump(mode="json")
    (asset_row,), (broker_row,) = dumped["assets"], dumped["brokers"]
    assert (stored_icon(asset_row["icon_url"]), stored_icon(broker_row["icon_url"])) == ("https://example.test/assets/11.svg", "https://example.test/brokers/7.svg")
    assert ".svg" not in json.dumps(dumped), "an original is still in the answer"

    again = PortfolioPlannerSourceResponse.model_validate(dumped)
    assert again == response
    assert again.model_dump(mode="json") == dumped

    other = (await answer("?v=2")).model_dump(mode="json")
    (other_asset,), (other_broker,) = other["assets"], other["brokers"]
    assert (stored_icon(other_asset.pop("icon_url")), stored_icon(other_broker.pop("icon_url"))) == ("https://example.test/assets/11.svg?v=2", "https://example.test/brokers/7.svg?v=2")
    del asset_row["icon_url"], broker_row["icon_url"]
    assert other == dumped


def test_holdings_preserve_exact_custody_economic_share_and_provenance():
    issues = []
    accesses = {
        7: (
            _access(7, share="0.250000"),
            _broker(7, name="Same Broker Name"),
        ),
        8: (
            _access(8, share="0"),
            _broker(8, name="Same Broker Name"),
        ),
    }
    rows = source_entities.build_planner_holdings(
        [
            (8, 20, Decimal("-3.5000")),
            (7, 20, Decimal("12.3400")),
            (8, 10, Decimal("4.1250")),
        ],
        accesses=accesses,
        selected_asset_ids={10, 20},
        issues=issues,
    )
    dumped = {row.holding_id: row.model_dump(mode="json") for row in rows}

    assert set(dumped) == {
        "holding:asset:10:broker:8",
        "holding:asset:20:broker:7",
        "holding:asset:20:broker:8",
    }
    assert dumped["holding:asset:20:broker:7"] == {
        "holding_id": "holding:asset:20:broker:7",
        "asset_id": "asset:20",
        "broker_id": "broker:7",
        "custody_quantity": "12.3400",
        "ownership_share": "0.250000",
        "economic_quantity": "3.0850000000",
        "quantity_unit": "asset_unit",
        "provenance_id": "source:portfolio-ledger",
    }
    assert dumped["holding:asset:10:broker:8"]["custody_quantity"] == "4.1250"
    assert dumped["holding:asset:10:broker:8"]["economic_quantity"] == "0.0000"
    assert dumped["holding:asset:20:broker:8"]["custody_quantity"] == "-3.5000"
    assert [issue.model_dump(mode="json") for issue in issues] == [
        {
            "code": "allocation.negative_inventory_unsupported",
            "kind": "unsupported",
            "severity": "error",
            "path": {
                "kind": "field",
                "section": "holdings",
                "entity_kind": "holding",
                "entity_id": "holding:asset:20:broker:8",
                "field": "custody_quantity",
            },
            "params": [],
        }
    ]


def test_cash_preserves_each_native_broker_currency_and_negative_issue():
    broker_7 = _broker(7, name="Same Broker Name")
    broker_8 = _broker(8, name="Same Broker Name")
    access_7 = _access(7, share="0.125000")
    access_8 = _access(8, share="0")
    issues = []

    rows = source_entities.build_planner_cash_balances(
        [(access_7, broker_7), (access_8, broker_8)],
        cash_by_broker={
            7: {
                "USD": Decimal("9.8700"),
                "EUR": Decimal("123.4500"),
            },
            8: {
                "JPY": Decimal("-2500"),
            },
        },
        issues=issues,
    )
    dumped = {row.cash_id: row.model_dump(mode="json") for row in rows}

    assert set(dumped) == {
        "cash:broker:7:EUR",
        "cash:broker:7:USD",
        "cash:broker:8:JPY",
    }
    assert dumped["cash:broker:7:EUR"] == {
        "cash_id": "cash:broker:7:EUR",
        "broker_id": "broker:7",
        "currency": "EUR",
        "custody_amount": "123.4500",
        "ownership_share": "0.125000",
        "economic_amount": "15.4312500000",
        "provenance_id": "source:portfolio-ledger",
    }
    assert dumped["cash:broker:8:JPY"]["custody_amount"] == "-2500"
    assert dumped["cash:broker:8:JPY"]["economic_amount"] == "-0"
    assert [issue.model_dump(mode="json") for issue in issues] == [
        {
            "code": "allocation.negative_cash_unsupported",
            "kind": "unsupported",
            "severity": "error",
            "path": {
                "kind": "field",
                "section": "cash_balances",
                "entity_kind": "cash_balance",
                "entity_id": "cash:broker:8:JPY",
                "field": "custody_amount",
            },
            "params": [],
        }
    ]


@pytest.mark.asyncio
async def test_latest_saved_price_query_is_bounded_by_as_of_and_never_refreshes():
    saved = _price(11, on=date(2026, 9, 14))
    session = _QueuedReadSession(_Rows(scalar_values=[saved]))

    prices = await source_loaders.load_latest_prices(
        session,
        candidate_asset_ids={11},
        as_of_date=AS_OF,
    )

    assert prices == {11: saved}
    assert len(session.statements) == 1
    (only_statement,) = session.statements
    sql = str(only_statement)
    assert "max(price_history.date)" in sql
    assert "price_history.date <=" in sql
    assert "price_history.close IS NOT NULL" in sql


# ---------------------------------------------------------------------------
# MF-G1 (C-97) — custody quantities and cash are summed in Python Decimal by the
# one home (ledger_totals.position_quantities, native_cash.native_balances), never
# with SUM in SQL: a Numeric on SQLite goes through a float. The fake session hands
# back the INDIVIDUAL ledger rows the new reads select, so the loader has to sum.
# ---------------------------------------------------------------------------


def _two_owner_accesses() -> dict[int, tuple[SimpleNamespace, SimpleNamespace]]:
    # A partial share on purpose: the loaders return custody (the whole broker); the
    # share is applied once, downstream, by build_planner_holdings / _cash_balances.
    return {
        7: (_access(7, share="0.25"), _broker(7)),
        9: (_access(9), _broker(9)),
    }


@pytest.mark.asyncio
async def test_holding_rows_sum_ledger_rows_exactly_drop_closed_positions_and_sort():
    """Red before: the old read returned SUM-aggregated rows as they came, so these ledger rows come back unsummed."""
    session = _QueuedReadSession(
        _Rows(
            [
                _holding_ledger_row(9, 3, "5", on=date(2026, 3, 1)),
                _holding_ledger_row(7, 12, "4", on=date(2026, 2, 1)),
                _holding_ledger_row(7, 11, "0.1", on=date(2026, 1, 1)),
                _holding_ledger_row(7, 12, "-4", on=date(2026, 2, 2)),
                _holding_ledger_row(7, 11, "0.2", on=date(2026, 1, 2)),
            ]
        )
    )

    rows = await source_loaders.load_holding_rows(
        session,
        accesses=_two_owner_accesses(),
        as_of_date=AS_OF,
    )

    # (7, 12) bought and sold out: no line. Sorted by (broker, asset) — not the
    # (asset, broker) order the holdings/WAC builders re-sort into.
    assert rows == [
        (7, 11, Decimal("0.3")),
        (9, 3, Decimal("5")),
    ]
    quantities = {(broker_id, asset_id): quantity for broker_id, asset_id, quantity in rows}
    assert type(quantities[(7, 11)]) is Decimal
    assert str(quantities[(7, 11)]) == "0.3"
    assert session.pending_results == 0
    assert len(session.statements) == 1


@pytest.mark.asyncio
async def test_cash_by_broker_sums_ledger_rows_exactly_and_keeps_a_cancelled_currency_at_zero():
    """Red before: the old loop unpacked each returned row as an aggregated (broker, currency, sum) triple."""
    session = _QueuedReadSession(
        _Rows(
            [
                _cash_ledger_row(1, 7, "EUR", "0.1", on=date(2026, 1, 1)),
                _cash_ledger_row(2, 7, "USD", "-40", tx_type=TransactionType.BUY, asset_id=11, on=date(2026, 1, 2)),
                _cash_ledger_row(3, 7, "EUR", "0.2", on=date(2026, 1, 3)),
                _cash_ledger_row(4, 7, "USD", "40", tx_type=TransactionType.SELL, asset_id=11, on=date(2026, 1, 4)),
                # No amount: no cash movement. Summed, it would raise or poison the EUR line.
                _cash_ledger_row(5, 7, "EUR", None, tx_type=TransactionType.ADJUSTMENT, asset_id=11, on=date(2026, 1, 5)),
                _cash_ledger_row(6, 9, "GBP", "12.50", on=date(2026, 1, 6)),
            ]
        )
    )

    cash = await source_loaders.load_cash_by_broker(
        session,
        accesses=_two_owner_accesses(),
        as_of_date=AS_OF,
    )

    # USD cancels out and keeps its zero line, as the SQL sum did.
    assert cash == {
        7: {"EUR": Decimal("0.3"), "USD": Decimal("0")},
        9: {"GBP": Decimal("12.50")},
    }
    assert all(type(amount) is Decimal for balances in cash.values() for amount in balances.values())
    assert str(cash[7]["EUR"]) == "0.3"
    assert session.pending_results == 0
    assert len(session.statements) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("loader_name", "not_null_filter"),
    [
        pytest.param("load_holding_rows", "transactions.asset_id is not null", id="holdings"),
        pytest.param("load_cash_by_broker", "transactions.currency is not null", id="cash"),
    ],
)
async def test_custody_reads_select_ledger_rows_up_to_as_of_without_an_sql_sum(
    loader_name,
    not_null_filter,
):
    """Red before: both reads aggregated in SQL (``sum(`` … ``GROUP BY``)."""
    session = _QueuedReadSession(_Rows([]))

    await getattr(source_loaders, loader_name)(
        session,
        accesses=_two_owner_accesses(),
        as_of_date=AS_OF,
    )

    (statement,) = session.statements
    sql = str(statement).lower()
    assert "sum(" not in sql
    assert "group by" not in sql
    assert "transactions.date <=" in sql
    assert "transactions.broker_id in" in sql
    assert not_null_filter in sql
    bound = list(statement.compile().params.values())
    assert AS_OF in bound
    assert [sorted(value) for value in bound if isinstance(value, list)] == [[7, 9]]


def test_saved_price_rows_preserve_quote_facts_and_make_missing_basis_explicit():
    priced = _asset(11, currency="KWD", quote_base_quantity=100)
    missing = _asset(12, currency="EUR", quote_base_quantity=None)
    issues = []

    rows = source_entities.build_planner_prices(
        [priced, missing],
        prices={
            11: _price(
                11,
                on=date(2026, 9, 12),
                close="7.123400",
                currency="KWD",
                source_name="SAVED_ONLY",
            )
        },
        as_of=AS_OF,
        issues=issues,
    )
    dumped = {row.asset_id: row.model_dump(mode="json") for row in rows}

    assert dumped["asset:11"] == {
        "price_id": "price:asset:11:2026-09-12",
        "asset_id": "asset:11",
        "amount": "7.123400",
        "currency": "KWD",
        "quote_base_quantity": "100",
        "reference_date": "2026-09-12",
        "source": "SAVED_ONLY",
        "days_before_requested": 3,
        "provenance_id": "source:market-data",
    }
    assert dumped["asset:12"] == {
        "price_id": "price:asset:12:2026-09-15",
        "asset_id": "asset:12",
        "amount": None,
        "currency": "EUR",
        "quote_base_quantity": None,
        "reference_date": None,
        "source": None,
        "days_before_requested": None,
        "provenance_id": "source:market-data",
    }
    assert {(issue.code, issue.path.entity_id, issue.path.field) for issue in issues} == {
        ("allocation.price_missing", "price:asset:12:2026-09-15", "amount"),
        (
            "allocation.quote_base_quantity_missing",
            "price:asset:12:2026-09-15",
            "quote_base_quantity",
        ),
    }


def test_valid_saved_classification_is_exact_sorted_and_does_not_leak_raw_json():
    # D4: the rows come from the asset profile (voice → stored map).
    asset = _asset(11)
    issues = []

    rows = _build_from_profile([asset], {11: _valid_profile()}, issues=issues)
    dumped = [row.model_dump(mode="json") for row in rows]
    by_dimension_category = {(row["dimension"], row["category_id"]): row for row in dumped}

    assert issues == []
    # The weight is the stored text, digit for digit: Decimal("0.4") == Decimal("0.4000") would hide a rewrite.
    assert by_dimension_category[("sector", "Financials")]["weight"] == "0.4000"
    assert by_dimension_category[("sector", "Technology")]["weight"] == "0.6000"
    assert by_dimension_category[("geography", "ITA")]["weight"] == "0.2500"
    assert by_dimension_category[("geography", "USA")]["weight"] == "0.7500"
    assert [row["category_id"] for row in dumped if row["dimension"] == "sector"] == ["Financials", "Technology"]
    assert [row["category_id"] for row in dumped if row["dimension"] == "geography"] == ["ITA", "USA"]
    assert all(row["label"] == row["category_id"] for row in dumped if row["dimension"] != "asset_type")
    serialized = json.dumps(dumped)
    assert "sector_area" not in serialized
    assert "geographic_area" not in serialized
    assert "distribution" not in serialized
    repeated = _build_from_profile([asset], {11: _valid_profile()}, issues=[])
    assert [row.classification_id for row in repeated] == [row.classification_id for row in rows]
    assert {row.provenance_id for row in repeated} == {"source:market-data"}


@pytest.mark.parametrize(
    ("profile", "expected_code", "expected_field"),
    [
        pytest.param(
            {},
            "allocation.classification_sector_missing",
            "sector",
            id="missing",
        ),
        pytest.param(
            {11: {"sector": {"Technology": "1.0000"}, "geography": [["USA", "1.0000"]]}},
            "allocation.classification_invalid",
            "geography",
            id="not-a-map",
        ),
        pytest.param(
            {11: {"sector": {"Technology": "0.9000"}, "geography": {"USA": "1.0000"}}},
            "allocation.classification_invalid",
            "sector",
            id="invalid-sum",
        ),
        pytest.param(
            {11: {"sector": {"Invented Sector": "1.0000"}, "geography": {"USA": "1.0000"}}},
            "allocation.classification_invalid",
            "sector",
            id="invalid-sector-key",
        ),
        pytest.param(
            {11: {"sector": {"Technology": "1.0000"}, "geography": {"US": "1.0000"}}},
            "allocation.classification_invalid",
            "geography",
            id="invalid-geography-key",
        ),
    ],
)
def test_missing_and_invalid_saved_classifications_emit_typed_placeholders(
    profile,
    expected_code,
    expected_field,
):
    issues = []
    rows = _build_from_profile([_asset(11)], profile, issues=issues)

    assert any(issue.code == expected_code and issue.path.field == expected_field for issue in issues)
    if expected_field in {"sector", "geography"}:
        placeholder = next(row for row in rows if row.dimension == expected_field and row.category_id is None)
        assert placeholder.weight is None
        assert placeholder.provenance_id == "source:market-data"


# ---------------------------------------------------------------------------
# Project 68, lot D4 — the planner source reads each asset's sector and geography
# from the asset profile on the analysis day.
#
# - load_profile_classifications(session, asset_ids, day): store.read_steps over
#   ("sector", "geography") with carry_back, the value of the step holding ``day``
#   per voice (None for a voice emptied on purpose); an asset with no row is absent;
#   [] answers {} without a query.
# - build_planner_classifications(candidate_assets, *, profile, issues): an absent
#   voice or a None value is the missing placeholder; a value that is not a valid
#   distribution is the invalid placeholder of that dimension; a valid map gives one
#   row per category, sorted, the weight exactly as stored.
# - build_portfolio_planner_source calls the loader with the candidate ids and
#   request.as_of, only when "classifications" is requested.
#
# RED until D4 lands: the builder has no ``profile`` keyword (TypeError), the loader
# does not exist (AttributeError / failed lookup). The loader cases run on a private
# SQLite file (create_all, NullPool, disposed): PURE with respect to the lane.
# ---------------------------------------------------------------------------


def _valid_profile() -> dict[str, dict[str, str]]:
    """The stored form of the profile voices (catalogue.normalize_value): four decimals, summing to 1."""
    return {
        "sector": {"Financials": "0.4000", "Technology": "0.6000"},
        "geography": {"ITA": "0.2500", "USA": "0.7500"},
    }


def _build_from_profile(assets, profile, *, issues):
    return source_classifications.build_planner_classifications(assets, profile=profile, issues=issues)


def _placeholder(asset_id: int, dimension: str) -> dict[str, object]:
    return {
        "classification_id": f"class:asset:{asset_id}:{dimension}:none",
        "asset_id": f"asset:{asset_id}",
        "dimension": dimension,
        "category_id": None,
        "label": None,
        "weight": None,
        "provenance_id": "source:market-data",
    }


def _issue_triples(issues) -> set[tuple[str, str, str | None]]:
    return {(issue.code, issue.path.entity_id, issue.path.field) for issue in issues}


def _dimension_rows(rows, asset_id: int, dimension: str) -> list[dict[str, object]]:
    return [row.model_dump(mode="json") for row in rows if row.asset_id == f"asset:{asset_id}" and row.dimension == dimension]


def test_profile_missing_asset_missing_voice_and_emptied_value_are_missing_placeholders():
    # 11: absent from the profile. 12: only a sector voice. 13: a geography emptied on purpose (None).
    profile = {
        12: {"sector": {"Technology": "1.0000"}},
        13: {"sector": {"Financials": "1.0000"}, "geography": None},
    }
    issues = []

    rows = _build_from_profile([_asset(11), _asset(12), _asset(13)], profile, issues=issues)

    assert _issue_triples(issues) == {
        ("allocation.classification_sector_missing", "asset:11", "sector"),
        ("allocation.classification_geography_missing", "asset:11", "geography"),
        ("allocation.classification_geography_missing", "asset:12", "geography"),
        ("allocation.classification_geography_missing", "asset:13", "geography"),
    }
    assert all(issue.kind == "missing" and issue.path.section == "classifications" for issue in issues)
    assert _dimension_rows(rows, 11, "sector") == [_placeholder(11, "sector")]
    assert _dimension_rows(rows, 11, "geography") == [_placeholder(11, "geography")]
    assert _dimension_rows(rows, 12, "geography") == [_placeholder(12, "geography")]
    assert _dimension_rows(rows, 13, "geography") == [_placeholder(13, "geography")]
    # The voice that is there keeps its rows: one dimension missing never empties the other.
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(rows, 12, "sector")] == [("Technology", "1.0000")]
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(rows, 13, "sector")] == [("Financials", "1.0000")]
    # The asset_type row does not depend on the profile.
    assert {(row.asset_id, row.category_id) for row in rows if row.dimension == "asset_type"} == {
        ("asset:11", "STOCK"),
        ("asset:12", "STOCK"),
        ("asset:13", "STOCK"),
    }


def test_profile_builder_reads_the_profile_only():
    # 11: no profile → missing in both dimensions. 12: a valid profile → clean rows. (Plan 68 D7b: the asset has no
    # other place for a classification; the old column is gone.)
    issues = []

    rows = _build_from_profile(
        [_asset(11), _asset(12)],
        {12: _valid_profile()},
        issues=issues,
    )

    assert _issue_triples(issues) == {
        ("allocation.classification_sector_missing", "asset:11", "sector"),
        ("allocation.classification_geography_missing", "asset:11", "geography"),
    }
    assert _dimension_rows(rows, 11, "sector") == [_placeholder(11, "sector")]
    assert _dimension_rows(rows, 11, "geography") == [_placeholder(11, "geography")]
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(rows, 12, "sector")] == [("Financials", "0.4000"), ("Technology", "0.6000")]
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(rows, 12, "geography")] == [("ITA", "0.2500"), ("USA", "0.7500")]


@pytest.mark.parametrize(
    ("dimension", "value"),
    [
        pytest.param("sector", [["Technology", "1.0000"]], id="sector-list-not-map"),
        pytest.param("sector", {"Invented Sector": "1.0000"}, id="sector-invented-key"),
        pytest.param("sector", {"Technology": "0.6000", "Financials": "0.3000"}, id="sector-sum-below-one"),
        pytest.param("sector", {"Technology": "abc"}, id="sector-weight-not-decimal"),
        pytest.param("sector", {"Technology": "1.5000", "Financials": "-0.5000"}, id="sector-negative-weight"),
        pytest.param("sector", {}, id="sector-empty-map"),
        pytest.param("geography", [["USA", "1.0000"]], id="geography-list-not-map"),
        pytest.param("geography", {"US": "1.0000"}, id="geography-alpha2-key"),
        pytest.param("geography", {"usa": "1.0000"}, id="geography-lowercase-key"),
        pytest.param("geography", {"XYZ": "1.0000"}, id="geography-unknown-alpha3"),
        pytest.param("geography", {"USA": "0.7500", "ITA": "0.5000"}, id="geography-sum-above-one"),
        pytest.param("geography", {"USA": "NaN"}, id="geography-weight-not-finite"),
        pytest.param("geography", "USA", id="geography-text-not-map"),
    ],
)
def test_profile_invalid_distribution_is_an_invalid_placeholder_of_that_dimension(dimension, value):
    other = "geography" if dimension == "sector" else "sector"
    profile = {11: {**_valid_profile(), dimension: value}}
    issues = []

    rows = _build_from_profile([_asset(11)], profile, issues=issues)

    assert [(issue.code, issue.kind, issue.path.entity_id, issue.path.field) for issue in issues] == [
        ("allocation.classification_invalid", "invalid", "asset:11", dimension),
    ]
    assert [(param.name, param.value) for param in issues[0].params] == [("dimension", dimension)]
    assert _dimension_rows(rows, 11, dimension) == [_placeholder(11, dimension)]
    # The other dimension is read on its own and stays exact.
    expected_other = sorted(_valid_profile()[other].items())
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(rows, 11, other)] == expected_other


def test_profile_other_key_is_a_valid_geography_category():
    issues = []

    rows = _build_from_profile(
        [_asset(11)],
        {11: {"sector": {"Technology": "1.0000"}, "geography": {"Other": "0.1000", "USA": "0.9000"}}},
        issues=issues,
    )

    assert issues == []
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(rows, 11, "geography")] == [("Other", "0.1000"), ("USA", "0.9000")]


def _profile_loader():
    loader = getattr(source_classifications, "load_profile_classifications", None)
    assert loader is not None, "classifications.load_profile_classifications(session, asset_ids, day) is missing"
    return loader


PROFILE_BEFORE, PROFILE_EMPTIED, PROFILE_DAY, PROFILE_AFTER = (
    date(2026, 9, 1),
    date(2026, 9, 8),
    date(2026, 9, 15),
    date(2026, 9, 20),
)


class _ProfileBook(NamedTuple):
    engine: object
    a_id: int
    b_id: int
    c_id: int
    n_id: int


def _profile_update(asset_id: int, key: str, value, read_on: date):
    stored = None if value is None else json.dumps(normalize_value(key, value))
    return db_models.AssetProfileUpdate(asset_id=asset_id, key=key, value=stored, source="justetf", read_on=read_on)


@asynccontextmanager
async def _private_profile_book(directory):
    """A private SQLite file with the app schema. A: geography before and after the day, a sector before it, a TER the
    loader must not return. B: a first geography after the day. C: a geography emptied before the day. N: no rows."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / 'd4_profile_classifications.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            a, b, c, n = (db_models.Asset(display_name=f"D4 {label}", currency="EUR", asset_type=AssetType.ETF) for label in "ABCN")
            session.add_all([a, b, c, n])
            await session.flush()
            session.add_all(
                [
                    _profile_update(a.id, "geography", {"USA": "1"}, PROFILE_BEFORE),
                    _profile_update(a.id, "geography", {"USA": "0.6", "JPN": "0.4"}, PROFILE_AFTER),
                    _profile_update(a.id, "sector", {"Technology": "1"}, PROFILE_BEFORE),
                    _profile_update(a.id, "ter", "0.0022", PROFILE_BEFORE),
                    _profile_update(b.id, "geography", {"ITA": "1"}, PROFILE_AFTER),
                    _profile_update(c.id, "geography", {"DEU": "1"}, PROFILE_BEFORE),
                    _profile_update(c.id, "geography", None, PROFILE_EMPTIED),
                ]
            )
            await session.commit()
            book = _ProfileBook(engine=engine, a_id=a.id, b_id=b.id, c_id=c.id, n_id=n.id)
        yield book
    finally:
        await engine.dispose()


async def _load_profile(book: _ProfileBook, day: date):
    loader = _profile_loader()
    async with AsyncSession(book.engine, expire_on_commit=False) as session:
        return await loader(session, [book.a_id, book.b_id, book.c_id, book.n_id], day)


@pytest.mark.asyncio
async def test_profile_loader_answers_the_step_holding_the_day_carried_back_and_emptied(tmp_path):
    async with _private_profile_book(tmp_path) as book:
        on_day = await _load_profile(book, PROFILE_DAY)
        after = await _load_profile(book, PROFILE_AFTER)

    # A: the step holding the day (not the newest row); B: its first row, after the day, carried back; C: emptied on
    # purpose, read as None; N: no rows, absent. The TER is not a classification voice.
    assert on_day == {
        book.a_id: {"geography": {"USA": "1.0000"}, "sector": {"Technology": "1.0000"}},
        book.b_id: {"geography": {"ITA": "1.0000"}},
        book.c_id: {"geography": None},
    }
    assert after == {
        book.a_id: {"geography": {"JPN": "0.4000", "USA": "0.6000"}, "sector": {"Technology": "1.0000"}},
        book.b_id: {"geography": {"ITA": "1.0000"}},
        book.c_id: {"geography": None},
    }


@pytest.mark.asyncio
async def test_profile_loader_of_no_assets_answers_empty_without_a_query():
    loader = _profile_loader()
    session = _QueuedReadSession()  # any execute raises "Unexpected database read"

    assert await loader(session, [], AS_OF) == {}
    assert session.statements == []


@pytest.mark.asyncio
async def test_builder_reads_the_profile_on_as_of_for_the_candidates_only_when_classifications_are_requested(
    monkeypatch,
):
    broker = _broker(7)
    access = _access(7)
    # 12 has no profile: it gets no classification rows.
    candidates = [_asset(11), _asset(12)]
    loader_calls: list[tuple[object, list[int], date]] = []

    async def load_profile_classifications(session, asset_ids, day):
        loader_calls.append((session, list(asset_ids), day))
        return {11: _valid_profile()}

    monkeypatch.setattr(
        source,
        "_load_selected_owner_accesses",
        AsyncMock(return_value=([(access, broker)], {7: (access, broker)})),
    )
    monkeypatch.setattr(source, "load_holding_rows", AsyncMock(return_value=[]))
    monkeypatch.setattr(source, "_load_planner_assets", AsyncMock(return_value=candidates))
    monkeypatch.setattr(source, "load_profile_classifications", load_profile_classifications)
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)
    session = object()

    without = await source.build_portfolio_planner_source(
        session,
        user_id=41,
        request=_request(broker_ids=[7], asset_ids=[11, 12], requested_sections=["assets"], fx_pairs=[]),
    )

    assert loader_calls == []
    assert without.classifications == []

    response = await source.build_portfolio_planner_source(
        session,
        user_id=41,
        request=_request(broker_ids=[7], asset_ids=[11, 12], requested_sections=["assets", "classifications"], fx_pairs=[]),
    )

    assert len(loader_calls) == 1
    called_session, called_ids, called_day = loader_calls[0]
    assert called_session is session
    assert sorted(called_ids) == [11, 12]
    assert called_day == AS_OF
    # The loader's answer reaches the rows: 11 from its profile, 12 missing in both dimensions.
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(response.classifications, 11, "sector")] == [("Financials", "0.4000"), ("Technology", "0.6000")]
    assert [(row["category_id"], row["weight"]) for row in _dimension_rows(response.classifications, 11, "geography")] == [("ITA", "0.2500"), ("USA", "0.7500")]
    assert _dimension_rows(response.classifications, 12, "sector") == [_placeholder(12, "sector")]
    assert _dimension_rows(response.classifications, 12, "geography") == [_placeholder(12, "geography")]
    assert {
        ("allocation.classification_sector_missing", "asset:12", "sector"),
        ("allocation.classification_geography_missing", "asset:12", "geography"),
    } <= _issue_triples(response.issues)


def test_planner_source_request_rejects_a_currency_specs_input():
    # The quantum is babel's, derived by the planner; the copy never asked for it.
    payload = _request_payload()
    payload["currency_specs"] = [{"currency": "EUR", "minor_unit": "0.01"}]

    with pytest.raises(ValidationError) as error:
        PortfolioPlannerSourceRequest.model_validate(payload)

    assert [(item["type"], item["loc"]) for item in error.value.errors()] == [("extra_forbidden", ("currency_specs",))]


@pytest.mark.asyncio
async def test_planner_source_response_has_no_currency_specs_section(
    monkeypatch,
):
    # C0b.1: the copy stopped publishing currency quanta; they come from babel.
    session = _QueuedReadSession(
        _Rows([(_access(7), _broker(7))]),
        _Rows([_holding_ledger_row(7, 11, "2")]),
        _Rows(scalar_values=[_asset(11, currency="JPY")]),
        _Rows([_cash_ledger_row(1, 7, "KWD", "5")]),
    )
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)

    response = await source.build_portfolio_planner_source(
        session,
        user_id=41,
        request=_request(
            broker_ids=[7],
            asset_ids=[11],
            requested_sections=["assets", "holdings", "cash_balances"],
            fx_pairs=[],
        ),
    )
    dumped = response.model_dump(mode="json")

    assert "currency_specs" not in PortfolioPlannerSourceResponse.model_fields
    assert "currency_specs" not in dumped
    assert "minor_unit" not in json.dumps(dumped)
    assert session.pending_results == 0


@pytest.mark.asyncio
async def test_wac_context_of_an_asset_with_an_invalid_currency_is_a_typed_copy_issue(
    monkeypatch,
):
    compute = AsyncMock(side_effect=AssertionError("An invalid Asset currency must not reach the WAC runtime"))
    monkeypatch.setattr(wac_module, "compute_wac_iterative", compute)
    issues = []

    rows = await source_wac.build_planner_wac_contexts(
        _QueuedReadSession(),
        holding_rows=[(7, 11, Decimal("3"))],
        selected_asset_ids={11},
        assets_by_id={11: _asset(11, currency="XX1")},
        as_of=AS_OF,
        target_currency="EUR",
        issues=issues,
    )

    (row,) = rows
    assert row.unit_cost is None
    currency_issue = next(issue for issue in issues if issue.code == "allocation.currency_spec_missing")
    assert currency_issue.model_dump(mode="json") == {
        "code": "allocation.currency_spec_missing",
        "kind": "missing",
        "severity": "error",
        "path": {
            "kind": "field",
            "section": "wac_contexts",
            "entity_kind": "wac_context",
            "entity_id": "wac:asset:11:broker:7:2026-09-15:EUR",
            "field": "unit_cost",
        },
        "params": [],
    }
    assert [issue.code for issue in issues].count("allocation.currency_spec_missing") == 1
    compute.assert_not_awaited()


@pytest.mark.asyncio
async def test_saved_fx_prefill_returns_the_direct_saved_rate_for_a_canonical_pair(
    monkeypatch,
):
    saved = _fx(on=date(2026, 9, 10), rate="1.25", source_name="MANUAL_FX")
    loader = AsyncMock(return_value={("EUR", "USD"): saved})
    monkeypatch.setattr(source_fx_quotes, "_load_latest_planner_fx_rows", loader)
    issues = []

    rows = await source_fx_quotes.build_planner_fx_quotes(
        object(),
        request_pairs=["EUR/USD"],
        as_of=AS_OF,
        issues=issues,
    )
    (row,) = rows
    dumped = row.model_dump(mode="json")

    assert dumped["pair"] == "EUR/USD"
    assert dumped["rate"] == "1.25"
    assert dumped["reference_date"] == "2026-09-10"
    assert dumped["source"] == "MANUAL_FX"
    assert dumped["days_before_requested"] == 5
    assert issues == []


#: X-R45b's look-back, ``fx_quotes._previous_usable_row(session, base, quote, before)``: its parameters, to read a call
#: whether its arguments were passed by position or by name.
PREVIOUS_USABLE_ROW_SIGNATURE = inspect.Signature([inspect.Parameter(name, inspect.Parameter.POSITIONAL_OR_KEYWORD) for name in ("session", "base", "quote", "before")])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("saved_rows", "expected_code", "looks_back"),
    [
        pytest.param({}, "allocation.saved_fx_missing", False, id="missing"),
        # RED until X-R45b (the look-back): fx_quotes has no _previous_usable_row to replace yet.
        pytest.param(
            {("EUR", "JPY"): _fx(quote="JPY", rate="0")},
            "allocation.saved_fx_invalid",
            True,
            id="invalid-nonpositive",
        ),
        pytest.param(
            {
                ("EUR", "USD"): _fx(),
                ("JPY", "USD"): _fx(base="JPY", quote="USD"),
            },
            "allocation.saved_fx_missing",
            False,
            id="no-chaining",
        ),
    ],
)
async def test_saved_fx_missing_invalid_and_no_chaining_are_explicit(
    monkeypatch,
    saved_rows,
    expected_code,
    looks_back,
):
    """A pair with no saved row, or with rows of other pairs only (no chaining), is ``allocation.saved_fx_missing``; a
    saved row whose rate is not usable, with no usable row before it, is ``allocation.saved_fx_invalid``. Either way the
    quote has no rate and the one issue names the pair.

    ``invalid-nonpositive`` — RED until X-R45b (the look-back). A saved rate that is not usable — 0 here; a negative or a
    non-finite one alike, ``keys.usable_rate`` being finite and > 0 — sends the builder back to the pair's previous usable
    row, ``fx_quotes._previous_usable_row``, which does not exist before the cure, so ``monkeypatch`` cannot replace it.
    Replaced to find nothing, it is awaited once, on the builder's session, with the pair's base and quote and the 0
    row's date; finding nothing, the error stands. The other two cases never look back: they have no row of the pair.
    """
    monkeypatch.setattr(
        source_fx_quotes,
        "_load_latest_planner_fx_rows",
        AsyncMock(return_value=saved_rows),
    )
    look_back = AsyncMock(return_value=None)
    if looks_back:
        monkeypatch.setattr(source_fx_quotes, "_previous_usable_row", look_back)
    session = object()
    issues = []

    rows = await source_fx_quotes.build_planner_fx_quotes(
        session,
        request_pairs=["EUR/JPY"],
        as_of=AS_OF,
        issues=issues,
    )
    (quote,) = rows

    assert quote.rate is None
    assert quote.pair == "EUR/JPY"
    assert {issue.code for issue in issues} == {expected_code}
    (only_issue,) = issues
    (only_param,) = only_issue.params
    assert only_param.model_dump(mode="json") == {
        "kind": "text",
        "name": "pair",
        "value": "EUR/JPY",
    }
    if looks_back:
        look_back.assert_awaited_once()
        passed = PREVIOUS_USABLE_ROW_SIGNATURE.bind(*look_back.await_args.args, **look_back.await_args.kwargs).arguments
        expected = {"session": session, "base": "EUR", "quote": "JPY", "before": saved_rows[("EUR", "JPY")].date}
        assert passed == expected, f"the look-back was awaited with {passed}: expected {expected}, the pair and the 0 row's date (X-R45b)"


@pytest.mark.asyncio
async def test_no_fx_prefill_rows_or_database_read_when_no_pairs_requested():
    session = _QueuedReadSession()
    issues = []

    rows = await source_fx_quotes.build_planner_fx_quotes(
        session,
        request_pairs=[],
        as_of=AS_OF,
        issues=issues,
    )

    assert rows == []
    assert session.statements == []
    assert issues == []


def test_canonical_runtime_wac_buy_sell_and_fresh_pool_sequence():
    def acquired(movement_id: int, day: int, quantity: str, paid: str) -> CostMovement:
        return CostMovement(
            movement_id=movement_id,
            transaction_type="BUY",
            date=date(2026, 1, day),
            kind=CostMovementKind.ACQUISITION,
            quantity=Decimal(quantity),
            cost_amount=Decimal(paid),
            cost_currency="EUR",
        )

    def sold(movement_id: int, day: int, quantity: str) -> CostMovement:
        return CostMovement(
            movement_id=movement_id,
            transaction_type="SELL",
            date=date(2026, 1, day),
            kind=CostMovementKind.REDUCTION,
            quantity=Decimal(quantity),
        )

    # 10 @ 100, 10 @ 300, sell 5, sell the remaining 15, then 4 @ 50 — every amount already in
    # EUR, the report currency, so the pure fold needs no resolved conversion.
    position = CostPosition(
        key="canonical",
        asset_currency="EUR",
        movements=(
            acquired(1, 1, "10", "1000"),
            acquired(2, 2, "10", "3000"),
            sold(3, 3, "-5"),
            sold(4, 4, "-15"),
            acquired(5, 5, "4", "200"),
        ),
    )
    result = _fold_average_costs([position], report_currency="EUR", asset_leg=False, resolved={})["canonical"]
    by_tx = {step.movement.movement_id: step for step in result.steps}

    assert by_tx[1].unit_cost_report == Decimal("100")
    assert by_tx[2].unit_cost_report == Decimal("200")
    assert by_tx[3].effect == CostEffect.REDUCE
    assert by_tx[3].unit_cost_report == Decimal("200")
    assert by_tx[4].unit_cost_report == Decimal("0")
    assert by_tx[5].unit_cost_report == Decimal("50")
    assert result.quantity == Decimal("4")
    assert result.unit_cost_report == Decimal("50")


@pytest.mark.asyncio
async def test_legacy_wac_cache_default_reuses_warm_result(
    monkeypatch,
):
    transaction = SimpleNamespace(
        id=101,
        updated_at=CAPTURED_AT,
        asset_event_id=None,
        type="BUY",
        date=date(2026, 1, 2),
        quantity=Decimal("2"),
        amount=Decimal("-20"),
        currency="EUR",
        cost_basis_override=None,
        cost_basis_currency=None,
    )
    session = _QueuedReadSession(
        _Rows(scalar_values=[transaction]),
        _Rows(scalar_values=[transaction]),
    )

    class _CacheProbe:
        def __init__(self):
            self.values: dict[object, WACPreviewResultItem] = {}
            self.events: list[str] = []
            self.get_calls: list[object] = []
            self.set_calls: list[tuple[object, WACPreviewResultItem]] = []

        def get(self, key):
            self.events.append("get")
            self.get_calls.append(key)
            if key in self.values:
                return self.values[key], True
            return None, False

        def set(self, key, value):
            self.events.append("set")
            self.set_calls.append((key, value))
            self.values[key] = value

    cache = _CacheProbe()
    provider_probe = AsyncMock(side_effect=AssertionError("Same-currency WAC must not request FX"))
    monkeypatch.setattr(wac_module, "_wac_cache", cache)
    monkeypatch.setattr(average_cost, "convert_bulk", provider_probe)  # the module that converts (compute_average_costs)

    cold_result = await wac_module.compute_wac_iterative(
        session=session,
        broker_id=7,
        asset_id=11,
        as_of_date=AS_OF,
        asset_currency="EUR",
    )
    warm_result = await wac_module.compute_wac_iterative(
        session=session,
        broker_id=7,
        asset_id=11,
        as_of_date=AS_OF,
        asset_currency="EUR",
    )

    expected = WACPreviewResultItem(
        wac=Currency(code="EUR", amount=Decimal("10")),
        wac_qualifying_txs=[
            WACQualifyingTX(
                tx_id=101,
                type="BUY",
                date=date(2026, 1, 2),
                quantity=Decimal("2"),
                unit_cost=Decimal("10"),
                currency="EUR",
                effect="add",
                running_wac=Decimal("10"),
            )
        ],
        wac_missing_pairs=[],
    )
    assert cold_result == expected
    assert warm_result == expected
    assert warm_result is cold_result
    assert cache.events == ["get", "set", "get"]
    assert len(cache.get_calls) == 2
    assert len(cache.set_calls) == 1
    first_get_key, second_get_key = cache.get_calls
    set_key, set_value = cache.set_calls[0]
    assert first_get_key == second_get_key == set_key
    assert set_value is cold_result
    assert len(session.statements) == 2
    assert all(getattr(statement, "is_select", False) for statement in session.statements)
    assert session.pending_results == 0
    assert session.write_calls == []
    provider_probe.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("cache_hit", [False, True], ids=["cold", "warm"])
async def test_wac_context_does_not_read_or_mutate_process_cache(
    monkeypatch,
    cache_hit,
):
    broker = _broker(7)
    access = _access(7)
    asset = _asset(11, currency="EUR")
    transaction = SimpleNamespace(
        id=101,
        updated_at=CAPTURED_AT,
        asset_event_id=None,
        type="BUY",
        date=date(2026, 1, 2),
        quantity=Decimal("2"),
        amount=Decimal("-20"),
        currency="EUR",
        cost_basis_override=None,
        cost_basis_currency=None,
    )
    session = _QueuedReadSession(
        _Rows([(access, broker)]),
        _Rows([_holding_ledger_row(7, 11, "2", on=date(2026, 1, 2))]),
        _Rows(scalar_values=[asset]),
        _Rows(scalar_values=[transaction]),
    )

    cached_wac = (
        WACPreviewResultItem(
            wac=Currency(code="EUR", amount=Decimal("9999")),
            wac_qualifying_txs=[],
            wac_missing_pairs=[],
        )
        if cache_hit
        else None
    )

    class _CacheProbe:
        def __init__(self, value, hit):
            self.value = value
            self.hit = hit
            self.get_calls: list[object] = []
            self.set_calls: list[tuple[object, object]] = []

        def get(self, key):
            self.get_calls.append(key)
            return self.value, self.hit

        def set(self, key, value):
            self.set_calls.append((key, value))

    cache = _CacheProbe(cached_wac, cache_hit)
    provider_probe = AsyncMock(side_effect=AssertionError("Same-currency WAC must not request FX"))
    monkeypatch.setattr(wac_module, "_wac_cache", cache)
    monkeypatch.setattr(average_cost, "convert_bulk", provider_probe)  # the module that converts (compute_average_costs)
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)

    response = await source.build_portfolio_planner_source(
        session,
        user_id=41,
        request=_request(
            broker_ids=[7],
            asset_ids=[11],
            requested_sections=["wac_contexts"],
            fx_pairs=[],
        ),
    )
    dumped = response.model_dump(mode="json")
    wac = next(row for row in dumped["wac_contexts"] if (row["asset_id"], row["broker_id"]) == ("asset:11", "broker:7"))

    assert wac["unit_cost"] == "10"
    assert session.pending_results == 0
    assert session.write_calls == []
    assert all(getattr(statement, "is_select", False) for statement in session.statements)
    assert cache.get_calls == []
    assert cache.set_calls == []
    provider_probe.assert_not_awaited()


@pytest.mark.asyncio
async def test_wac_contexts_call_canonical_runtime_sequentially_without_a_fiscal_warning(
    monkeypatch,
):
    calls: list[tuple[int, int, bool]] = []

    async def compute(**kwargs):
        calls.append(
            (
                kwargs["broker_id"],
                kwargs["asset_id"],
                kwargs["use_cache"],
            )
        )
        return WACPreviewResultItem(
            wac=Currency(
                code="EUR",
                amount=Decimal(str(kwargs["asset_id"]) + ".1250"),
            ),
            wac_qualifying_txs=[],
            wac_missing_pairs=[],
        )

    monkeypatch.setattr(wac_module, "compute_wac_iterative", compute)
    issues = []
    rows = await source_wac.build_planner_wac_contexts(
        object(),
        holding_rows=[
            (8, 20, Decimal("2")),
            (7, 10, Decimal("1")),
        ],
        selected_asset_ids={10, 20},
        assets_by_id={
            10: _asset(10, currency="EUR"),
            20: _asset(20, currency="EUR"),
        },
        as_of=AS_OF,
        target_currency="EUR",
        issues=issues,
    )
    by_asset = {row.asset_id: row.model_dump(mode="json") for row in rows}

    assert calls == [(7, 10, False), (8, 20, False)]
    assert by_asset["asset:10"]["unit_cost"] == "10.1250"
    assert by_asset["asset:20"]["unit_cost"] == "20.1250"
    assert all(
        set(row)
        == {
            "holding_id",
            "asset_id",
            "broker_id",
            "method",
            "unit_cost",
            "target_currency",
            "as_of",
            "provenance_id",
        }
        for row in by_asset.values()
    )
    assert all(row["target_currency"] == "EUR" for row in by_asset.values())
    # A copied position with its cost has nothing to warn about (PN-V of release 1.5).
    assert issues == []


def _converted_wac_result(
    *,
    rate: str = "0.8",
    original_currency: str = "USD",
    currency: str = "EUR",
    unit_cost: str = "80",
    wac: str = "80.0000",
) -> WACPreviewResultItem:
    """Two buys of 2 at 100 ``original_currency``, both converted into ``currency`` at ``rate``, the 2026-01-01 rate.

    The defaults are the inverted pair, USD→EUR at 0.8; ``rate="1.25", original_currency="EUR", currency="USD",
    unit_cost="125", wac="125.0000"`` is the direct one.
    """
    shared = {
        "type": "BUY",
        "quantity": Decimal("2"),
        "unit_cost": Decimal(unit_cost),
        "currency": currency,
        "effect": "add",
        "running_wac": Decimal(wac),
        "original_unit_cost": Decimal("100"),
        "original_currency": original_currency,
        "fx_rate_used": Decimal(rate),
        "fx_info": FxBackwardFillInfo(
            fx_rate_date=date(2026, 1, 1),
            fx_days_back=2,
        ),
    }
    return WACPreviewResultItem(
        wac=Currency(code=currency, amount=Decimal(wac)),
        wac_qualifying_txs=[
            WACQualifyingTX(
                tx_id=1,
                date=date(2026, 1, 3),
                **shared,
            ),
            WACQualifyingTX(
                tx_id=2,
                date=date(2026, 1, 4),
                **shared,
            ),
        ],
        wac_missing_pairs=[],
    )


def _wac_fx_missing_issue(target_currency: str = "EUR") -> dict[str, object]:
    """The one issue of a cost whose saved rate changed or is gone: on the cost it leaves empty."""
    return {
        "code": "allocation.wac_fx_missing",
        "kind": "missing",
        "severity": "error",
        "path": {
            "kind": "field",
            "section": "wac_contexts",
            "entity_kind": "wac_context",
            "entity_id": f"wac:asset:11:broker:7:2026-09-15:{target_currency}",
            "field": "unit_cost",
        },
        "params": [],
    }


@pytest.mark.asyncio
async def test_the_saved_rate_of_a_cost_is_checked_once_at_the_date_the_cost_used(
    monkeypatch,
):
    """MF-M: the saved row is asked for by (pair, rate date), the date ``convert_bulk`` chose for the cost.

    Both transactions (2026-01-03 and 2026-01-04) used the 2026-01-01 rate, so the saved row is asked for once, at
    that date; it carries the cost's rate, so the cost is copied with nothing to report.
    """
    result = _converted_wac_result()
    monkeypatch.setattr(
        wac_module,
        "compute_wac_iterative",
        AsyncMock(return_value=result),
    )
    saved = _fx(
        on=date(2026, 1, 1),
        rate="1.25",
        source_name="MANUAL_WAC_FX",
    )
    load_saved_rows = AsyncMock(return_value={("EUR", "USD", date(2026, 1, 1)): saved})
    monkeypatch.setattr(source_wac, "_load_wac_fx_rows", load_saved_rows)
    issues = []

    rows = await source_wac.build_planner_wac_contexts(
        object(),
        holding_rows=[(7, 11, Decimal("4"))],
        selected_asset_ids={11},
        assets_by_id={11: _asset(11, currency="USD")},
        as_of=AS_OF,
        target_currency="EUR",
        issues=issues,
    )
    row = next(row for row in rows if row.asset_id == "asset:11")
    dumped = row.model_dump(mode="json")

    load_saved_rows.assert_awaited_once()
    assert load_saved_rows.await_args.kwargs["keys"] == {("EUR", "USD", date(2026, 1, 1))}
    assert dumped["unit_cost"] == "80.0000"
    assert issues == []


@pytest.mark.asyncio
async def test_wac_fx_rows_are_read_at_exactly_the_rate_date_the_cost_used():
    """MF-M: one SELECT, an equality on each key's date — no window, no backward fill of its own.

    Older and newer rows of a pair are not evidence for a cost converted at another date, even when the fake hands
    them back; and no key means no read. Red before: ``_load_wac_fx_rows`` does not exist.
    """
    usd_older = _fx(on=date(2025, 12, 31), rate="1.30", source_name="OLDER")
    usd_exact = _fx(on=date(2026, 1, 1), rate="1.25", source_name="EXACT")
    # Same date as the GBP key: only its own pair's key may pick it up.
    usd_newer = _fx(on=date(2026, 1, 2), rate="1.20", source_name="NEWER")
    gbp_exact = _fx(on=date(2026, 1, 2), base="EUR", quote="GBP", rate="0.85", source_name="EXACT_GBP")
    session = _QueuedReadSession(
        _Rows(scalar_values=[usd_older, usd_newer, gbp_exact, usd_exact]),
    )
    usd_key = ("EUR", "USD", date(2026, 1, 1))
    gbp_key = ("EUR", "GBP", date(2026, 1, 2))

    rows = await source_wac._load_wac_fx_rows(session, keys={usd_key, gbp_key})

    assert set(rows) == {usd_key, gbp_key}
    assert rows[usd_key] is usd_exact
    assert rows[gbp_key] is gbp_exact
    assert session.pending_results == 0
    (only_statement,) = session.statements
    sql = str(only_statement)
    assert "fx_rates.date =" in sql
    assert "fx_rates.date >" not in sql
    assert "fx_rates.date <" not in sql
    assert "max(" not in sql.lower()
    bound = list(only_statement.compile().params.values())
    assert date(2026, 1, 1) in bound
    assert date(2026, 1, 2) in bound

    idle_session = _QueuedReadSession()
    assert await source_wac._load_wac_fx_rows(idle_session, keys=set()) == {}
    assert idle_session.statements == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "saved_rows",
    [
        pytest.param(
            {
                ("EUR", "USD", date(2026, 1, 1)): _fx(
                    on=date(2026, 1, 1),
                    rate="1.20",
                    source_name="CHANGED_AFTER_CACHE",
                )
            },
            id="changed",
        ),
        pytest.param({}, id="deleted"),
    ],
)
async def test_warm_wac_result_with_changed_saved_fx_fails_closed(
    monkeypatch,
    saved_rows,
):
    """MF-M: the row at the cost's rate date changed (1.20, not 1/0.8) or is gone since the cost: fail closed.

    Red before: ``_load_wac_fx_rows`` does not exist.
    """
    stale_cached_result = _converted_wac_result()
    compute = AsyncMock(return_value=stale_cached_result)
    monkeypatch.setattr(
        wac_module,
        "compute_wac_iterative",
        compute,
    )
    monkeypatch.setattr(
        source_wac,
        "_load_wac_fx_rows",
        AsyncMock(return_value=saved_rows),
    )
    issues = []

    rows = await source_wac.build_planner_wac_contexts(
        object(),
        holding_rows=[(7, 11, Decimal("4"))],
        selected_asset_ids={11},
        assets_by_id={11: _asset(11, currency="USD")},
        as_of=AS_OF,
        target_currency="EUR",
        issues=issues,
    )
    row = next(row for row in rows if row.asset_id == "asset:11")

    assert row.unit_cost is None
    assert [issue.model_dump(mode="json") for issue in issues] == [_wac_fx_missing_issue()]
    compute.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rate_used", "copied"),
    [
        # 1e-25 off the saved 1/1.25 = 0.8: Decimal round-off, inside _rates_match's 1e-24.
        pytest.param("0.8000000000000000000000001", True, id="within-tolerance"),
        # 1e-20 off: the cost did not use this saved rate.
        pytest.param("0.80000000000000000001", False, id="beyond-tolerance"),
    ],
)
async def test_wac_fx_row_at_the_rate_date_must_carry_the_rate_the_cost_used(
    monkeypatch,
    rate_used,
    copied,
):
    """MF-M: a saved row at the rate date confirms the cost only if its directed rate is the cost's ``fx_rate_used``.

    Driven through the real FX read on a fake session, so it runs the old loader before the change and the new one
    after. Green before and after: a regression guard that the change keeps the fail-closed comparison, with the
    within-tolerance case as the positive barrier that gives the missing case its teeth.
    """
    monkeypatch.setattr(
        wac_module,
        "compute_wac_iterative",
        AsyncMock(return_value=_converted_wac_result(rate=rate_used)),
    )
    saved = _fx(on=date(2026, 1, 1), rate="1.25", source_name="SAVED_AT_RATE_DATE")
    session = _QueuedReadSession(_Rows(scalar_values=[saved]))
    issues = []

    rows = await source_wac.build_planner_wac_contexts(
        session,
        holding_rows=[(7, 11, Decimal("4"))],
        selected_asset_ids={11},
        assets_by_id={11: _asset(11, currency="USD")},
        as_of=AS_OF,
        target_currency="EUR",
        issues=issues,
    )
    row = next(row for row in rows if row.asset_id == "asset:11")

    assert session.pending_results == 0
    assert len(session.statements) == 1
    if copied:
        assert row.unit_cost == Decimal("80.0000")
        assert issues == []
    else:
        assert row.unit_cost is None
        assert [issue.model_dump(mode="json") for issue in issues] == [_wac_fx_missing_issue()]


@pytest.mark.asyncio
async def test_wac_fx_without_a_saved_row_at_the_rate_date_fails_closed_even_if_a_newer_row_matches(
    monkeypatch,
):
    """MF-M: only a newer row of the pair exists (2026-01-02, after the 2026-01-01 rate date, before both trades).

    Same rate as the cost, so only the date decides: it is not the row the cost was converted with, and the WAC
    must fail closed rather than borrow it. Driven through the real FX read on a fake session.

    Green before and after. Before: the window read picked it as the latest row on or before each trade, then
    rejected it because its date is not ``fx_info.fx_rate_date``. After: nothing is saved at the requested
    (pair, rate date) key — the exact-date read never selects it, and a row handed back anyway is not that key.
    """
    monkeypatch.setattr(
        wac_module,
        "compute_wac_iterative",
        AsyncMock(return_value=_converted_wac_result()),
    )
    newer = _fx(on=date(2026, 1, 2), rate="1.25", source_name="NEWER_ONLY")
    session = _QueuedReadSession(_Rows(scalar_values=[newer]))
    issues = []

    rows = await source_wac.build_planner_wac_contexts(
        session,
        holding_rows=[(7, 11, Decimal("4"))],
        selected_asset_ids={11},
        assets_by_id={11: _asset(11, currency="USD")},
        as_of=AS_OF,
        target_currency="EUR",
        issues=issues,
    )
    row = next(row for row in rows if row.asset_id == "asset:11")

    assert session.pending_results == 0
    assert len(session.statements) == 1
    assert row.unit_cost is None
    assert [issue.model_dump(mode="json") for issue in issues] == [_wac_fx_missing_issue()]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("direct", "saved_rate", "copied"),
    [
        # GUARD, green before and after: the positive barrier — on the same direct shape, a usable row confirms the cost.
        pytest.param(True, "1.25", True, id="direct-usable"),
        # On a direct pair oriented_rate keeps the infinity, and _rates_match would take it for the cost's 1.25 (its scale
        # is infinite): only the check on the rate itself refuses it.
        pytest.param(True, "Infinity", False, id="direct-inf"),
        # GUARD: ``rate > 0`` already refuses a 0.
        pytest.param(True, "0", False, id="direct-zero"),
        # GUARD: 1/Infinity is 0E-1000026, which never matches the cost's 0.8 — refused already, by accident.
        pytest.param(False, "Infinity", False, id="inverted-inf"),
    ],
)
async def test_wac_fx_row_at_the_rate_date_with_an_unusable_rate_fails_closed(
    monkeypatch,
    direct,
    saved_rate,
    copied,
):
    """X-R45b, MF's review of the X-R45 revert: one rule for every saved rate the planner reads — finite and above 0.

    The saved row at the cost's rate date confirms the cost only if its rate is usable: an unusable one fails closed like a
    changed or deleted row (``allocation.wac_fx_missing``, no unit cost). ``convert_bulk`` skips such a rate, so only a
    table changed between the two reads gets here.
    """
    if direct:
        # Bought in EUR, costed in USD: EUR sorts before USD, so the cost's directed rate is the saved EUR/USD rate itself.
        result = _converted_wac_result(
            rate="1.25",
            original_currency="EUR",
            currency="USD",
            unit_cost="125",
            wac="125.0000",
        )
        source_currency, target_currency = "EUR", "USD"
    else:
        # Bought in USD, costed in EUR at 0.8: the cost's directed rate is the inverse of the saved EUR/USD rate.
        result = _converted_wac_result()
        source_currency, target_currency = "USD", "EUR"
    monkeypatch.setattr(
        wac_module,
        "compute_wac_iterative",
        AsyncMock(return_value=result),
    )
    saved_key = ("EUR", "USD", date(2026, 1, 1))
    saved = _fx(
        on=date(2026, 1, 1),
        base="EUR",
        quote="USD",
        rate=saved_rate,
        source_name="SAVED_AT_RATE_DATE",
    )
    load_saved_rows = AsyncMock(return_value={saved_key: saved})
    monkeypatch.setattr(source_wac, "_load_wac_fx_rows", load_saved_rows)
    issues = []

    rows = await source_wac.build_planner_wac_contexts(
        object(),
        holding_rows=[(7, 11, Decimal("4"))],
        selected_asset_ids={11},
        assets_by_id={11: _asset(11, currency=source_currency)},
        as_of=AS_OF,
        target_currency=target_currency,
        issues=issues,
    )
    row = next(row for row in rows if row.asset_id == "asset:11")

    # The planner asked for the very row the fake holds: a cost refused below is about its rate, not its key.
    load_saved_rows.assert_awaited_once()
    assert load_saved_rows.await_args.kwargs["keys"] == {saved_key}
    if copied:
        assert row.unit_cost == Decimal("125.0000")
        assert issues == []
    else:
        assert row.unit_cost is None
        assert [issue.model_dump(mode="json") for issue in issues] == [_wac_fx_missing_issue(target_currency)]


@pytest.mark.asyncio
async def test_a_cost_that_found_no_rate_reports_the_missing_rate_and_not_a_missing_cost(monkeypatch):
    """A purchase in dollars with no saved rate on its day: no cost, and the issue says why. ``allocation.wac_missing`` is for
    a position with no cost at all."""
    result = WACPreviewResultItem(wac=None, wac_qualifying_txs=[], wac_missing_pairs=[WACMissingPairInfo(pair="USD/EUR", dates=[date(2026, 1, 3)])])
    monkeypatch.setattr(wac_module, "compute_wac_iterative", AsyncMock(return_value=result))
    issues = []

    (row,) = await source_wac.build_planner_wac_contexts(
        _QueuedReadSession(),
        holding_rows=[(7, 11, Decimal("4"))],
        selected_asset_ids={11},
        assets_by_id={11: _asset(11, currency="USD")},
        as_of=AS_OF,
        target_currency="EUR",
        issues=issues,
    )

    assert row.unit_cost is None
    assert [issue.model_dump(mode="json") for issue in issues] == [_wac_fx_missing_issue()]


@pytest.mark.asyncio
async def test_complete_saved_domain_copy_is_select_only_private_and_stable(
    monkeypatch,
):
    broker = _broker(7, name="Private Broker Name")
    access = _access(7, share="0.125000")
    asset = _asset(
        11,
        name="Private Asset Name",
        currency="USD",
        quote_base_quantity=100,
    )
    price = _price(
        11,
        close="123.4500",
        currency="USD",
        source_name="SAVED_PRICE",
    )
    fx = _fx(
        rate="1.25",
        source_name="SAVED_FX",
    )
    session = _QueuedReadSession(
        _Rows([(access, broker)]),
        _Rows([_holding_ledger_row(7, 11, "2.5000")]),
        _Rows(scalar_values=[asset]),
        _Rows([_cash_ledger_row(1, 7, "EUR", "9.8700")]),
        _Rows(scalar_values=[price]),
        _Rows([]),  # plan 68 D4: the asset profile read (sector, geography)
        _Rows(scalar_values=[fx]),
    )
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)

    class _ForbiddenCache:
        def get(self, _key):
            raise AssertionError("Planner source must not read a response cache")

        def set(self, _key, _value):
            raise AssertionError("Planner source must not mutate a response cache")

    monkeypatch.setattr(wac_module, "_wac_cache", _ForbiddenCache())

    response = await source.build_portfolio_planner_source(
        session,
        user_id=41,
        request=_request(
            broker_ids=[7],
            asset_ids=[11],
            requested_sections=[
                "assets",
                "brokers",
                "holdings",
                "cash_balances",
                "prices",
                "classifications",
                "fx_quotes",
            ],
            fx_pairs=["EUR/USD"],
        ),
    )
    dumped = response.model_dump(mode="json")

    assert set(dumped) == {
        "snapshot",
        "provenance",
        "assets",
        "brokers",
        "holdings",
        "cash_balances",
        "prices",
        "classifications",
        "wac_contexts",
        "fx_quotes",
        "current_distribution",
        "issues",
    }
    # Not requested, so absent as a value — the key stays, serialized as null.
    assert dumped["current_distribution"] is None
    assert session.pending_results == 0
    assert session.write_calls == []
    assert all(getattr(statement, "is_select", False) for statement in session.statements)
    fx_statement = next(statement for statement in session.statements if "FROM fx_rates" in str(statement))
    fx_sql = str(fx_statement)
    assert "max(fx_rates.date)" in fx_sql
    assert "fx_rates.date <=" in fx_sql
    assert dumped["snapshot"] == {
        "as_of": "2026-09-15",
        "target_currency": "EUR",
        "generated_at": "2026-09-15T12:30:00Z",
    }
    assert [row["provenance_id"] for row in dumped["provenance"]] == [
        "source:portfolio-ledger",
        "source:market-data",
        "source:broker-domain",
        "source:saved-fx",
    ]
    assert all(row["captured_at"] == dumped["snapshot"]["generated_at"] for row in dumped["provenance"])
    holding = next(row for row in dumped["holdings"] if row["holding_id"] == "holding:asset:11:broker:7")
    cash = next(row for row in dumped["cash_balances"] if row["cash_id"] == "cash:broker:7:EUR")
    saved_price = next(row for row in dumped["prices"] if row["asset_id"] == "asset:11")
    copied_asset = next(row for row in dumped["assets"] if row["asset_id"] == "asset:11")
    assert holding["custody_quantity"] == "2.5000"
    assert holding["economic_quantity"] == "0.3125000000"
    assert cash["custody_amount"] == "9.8700"
    assert cash["economic_amount"] == "1.2337500000"
    assert saved_price["amount"] == "123.4500"
    assert "usage_scope" not in copied_asset
    assert "user_id" not in json.dumps(dumped)

    private_metadata_json = json.dumps(
        {
            "issues": dumped["issues"],
            "provenance": dumped["provenance"],
        }
    )
    for private_value in (
        "Private Broker Name",
        "Private Asset Name",
        "123.4500",
        "9.8700",
        "2.5000",
        "0.125000",
    ):
        assert private_value not in private_metadata_json


# ---------------------------------------------------------------------------
# C0b.4 — current_distribution: portfolio-engine market-value weights over the
# scenario Assets. The engine is replaced at its module attribute, which is where
# the builder's lazy import resolves it; its positions are real engine rows.
# ---------------------------------------------------------------------------

CURRENT_WEIGHT_FIELDS = {
    "weight_id",
    "asset_id",
    "held",
    "weight",
    "valuation_source",
    "valuation_reference_date",
    "valuation_days_before_requested",
    "valuation_stale",
}
VALUED_ON = date(2026, 9, 14)


def _position(
    asset_id: int,
    *,
    broker_id: int = 7,
    quantity: str = "1",
    market_value: str | None = "100",
    unit_price: str = "100",
    valuation_source: ValuationSource = ValuationSource.MARKET_PRICE,
    reference_date: date | None = VALUED_ON,
    stale: bool = False,
    missing_fx_pair: str | None = None,
    wac: str = "90",
    cost_basis: str = "90",
) -> DailyPositionState:
    value = None if market_value is None else Decimal(market_value)
    return DailyPositionState(
        date=AS_OF,
        broker_id=broker_id,
        asset_id=asset_id,
        quantity=Decimal(quantity),
        valuation_effective_unit_price=Decimal(unit_price),
        valuation_effective_currency="EUR",
        valuation_reference_date=reference_date,
        valuation_reference_unit_price=Decimal(unit_price),
        valuation_reference_currency="EUR",
        valuation_source=valuation_source,
        valuation_split_adjusted=False,
        valuation_stale=stale,
        missing_fx_pair=missing_fx_pair,
        market_value=value,
        wac=Decimal(wac),
        wac_currency="EUR",
        cost_basis=Decimal(cost_basis),
        unrealized_pnl=None if value is None else value - Decimal(cost_basis),
    )


def _install_engine(monkeypatch, *positions: DailyPositionState) -> list[dict[str, object]]:
    calls: list[dict[str, object]] = []

    class _RecordingEngine:
        def __init__(self, session):
            self._session = session

        async def calculate(self, **kwargs):
            calls.append({"session": self._session, **kwargs})
            return SimpleNamespace(position_states_end=list(positions))

    monkeypatch.setattr(portfolio_engine, "PortfolioCalculationEngine", _RecordingEngine)
    return calls


async def _current_distribution_copy(
    monkeypatch,
    *,
    assets: list,
    positions: tuple[DailyPositionState, ...] = (),
    broker_ids: tuple[int, ...] = (7,),
):
    """Build a copy that requests only current_distribution, through the public builder.

    ``assets`` is the candidate order, as the explicit-scope read returns it
    (``display_name``, then id).
    """
    calls = _install_engine(monkeypatch, *positions)
    monkeypatch.setattr(source, "utcnow", lambda: CAPTURED_AT)
    session = _QueuedReadSession(
        _Rows([(_access(broker_id), _broker(broker_id)) for broker_id in broker_ids]),
        *([_Rows(scalar_values=assets)] if assets else []),
    )
    response = await source.build_portfolio_planner_source(
        session,
        user_id=41,
        request=_request(
            broker_ids=list(broker_ids),
            asset_ids=[asset.id for asset in assets],
            requested_sections=["current_distribution"],
            fx_pairs=[],
        ),
    )
    assert session.pending_results == 0
    assert session.write_calls == []
    return response, calls, session


def _weights(response) -> dict[str, Decimal | None]:
    return {row.asset_id: row.weight for row in response.current_distribution.rows}


def _current_weight_issue(asset_id: int, code: str, kind: str, params: list | None = None) -> dict[str, object]:
    return {
        "code": code,
        "kind": kind,
        "severity": "error",
        "path": {
            "kind": "field",
            "section": "current_distribution",
            "entity_kind": "current_weight",
            "entity_id": f"current:asset:{asset_id}",
            "field": "weight",
        },
        "params": params or [],
    }


@pytest.mark.parametrize(
    "requested_sections",
    [
        pytest.param(["current_distribution"], id="alone"),
        pytest.param(["assets", "current_distribution"], id="with-assets"),
    ],
)
def test_current_distribution_requires_an_explicit_asset_scenario(requested_sections):
    with pytest.raises(ValidationError, match="current_distribution requires an explicit asset_ids scenario"):
        _request(asset_ids=None, requested_sections=requested_sections, fx_pairs=[])

    assert _request(asset_ids=[], requested_sections=requested_sections, fx_pairs=[]).asset_ids == []


@pytest.mark.asyncio
async def test_current_distribution_splits_equal_thirds_by_largest_remainder_lowest_id_first(
    monkeypatch,
):
    # Candidate order is display_name order, deliberately not id order.
    assets = [_asset(13, name="Alpha"), _asset(11, name="Bravo"), _asset(12, name="Charlie")]
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=assets,
        positions=(_position(11), _position(12), _position(13)),
    )
    dumped = response.model_dump(mode="json")
    section = dumped["current_distribution"]

    assert {key: section[key] for key in ("status", "method", "rounding", "weight_quantum", "as_of", "provenance_id")} == {
        "status": "complete",
        "method": "portfolio_engine_market_value",
        "rounding": "largest_remainder",
        "weight_quantum": "0.0001",
        "as_of": "2026-09-15",
        "provenance_id": "source:portfolio-engine",
    }
    assert [(row["asset_id"], row["weight_id"], row["weight"]) for row in section["rows"]] == [
        ("asset:13", "current:asset:13", "0.3333"),
        ("asset:11", "current:asset:11", "0.3334"),
        ("asset:12", "current:asset:12", "0.3333"),
    ]
    assert sum(_weights(response).values(), Decimal("0")) == 1
    engine_provenance = next(row for row in dumped["provenance"] if row["provenance_id"] == "source:portfolio-engine")
    assert engine_provenance == {
        "provenance_id": "source:portfolio-engine",
        "kind": "domain_copy",
        "domain": "portfolio",
        "source_ref": "portfolio_engine.PortfolioCalculationEngine",
        "source_label": None,
        "captured_at": "2026-09-15T12:30:00Z",
    }
    assert dumped["issues"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("values", "expected"),
    [
        pytest.param(
            {11: "4", 12: "2", 13: "1"},
            # Floors 5714/2857/1428 leave one unit; the largest remainder (4/7 on
            # asset 13) takes it even though asset 11 has the lowest id.
            {11: "0.5714", 12: "0.2857", 13: "0.1429"},
            id="one-two-four-sevenths",
        ),
        pytest.param(
            dict.fromkeys(range(11, 18), "1"),
            # Seven equal remainders: the four missing units go to the lowest ids.
            {11: "0.1429", 12: "0.1429", 13: "0.1429", 14: "0.1429", 15: "0.1428", 16: "0.1428", 17: "0.1428"},
            id="seven-equal-sevenths",
        ),
    ],
)
async def test_current_distribution_sevenths_sum_to_exactly_one(
    monkeypatch,
    values,
    expected,
):
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=[_asset(asset_id, name=f"Asset {asset_id}") for asset_id in values],
        positions=tuple(_position(asset_id, market_value=value) for asset_id, value in values.items()),
    )

    assert response.current_distribution.status == "complete"
    assert _weights(response) == {f"asset:{asset_id}": Decimal(weight) for asset_id, weight in expected.items()}
    assert sum(_weights(response).values(), Decimal("0")) == 1


@pytest.mark.asyncio
async def test_current_distribution_sums_values_per_asset_across_owner_brokers(
    monkeypatch,
):
    response, calls, session = await _current_distribution_copy(
        monkeypatch,
        broker_ids=(7, 9),
        assets=[_asset(11), _asset(12)],
        positions=(
            _position(11, broker_id=9, market_value="10"),
            _position(12, broker_id=9, market_value="60"),
            _position(11, broker_id=7, market_value="30"),
        ),
    )

    assert _weights(response) == {"asset:11": Decimal("0.4"), "asset:12": Decimal("0.6")}
    # Same call as the portfolio summary: whole history up to as_of, request currency.
    assert calls == [
        {
            "session": session,
            "user_id": 41,
            "broker_ids": [7, 9],
            "date_from": None,
            "date_to": AS_OF,
            "target_currency": "EUR",
        }
    ]


@pytest.mark.asyncio
async def test_current_distribution_engine_scope_is_the_sorted_owner_broker_set(
    monkeypatch,
):
    calls = _install_engine(monkeypatch, _position(11, broker_id=9))
    session = object()
    issues = []

    distribution = await source_distribution.build_planner_current_distribution(
        session,
        user_id=41,
        broker_ids=[9, 7],
        scenario_asset_ids=[11],
        as_of=AS_OF,
        target_currency="USD",
        issues=issues,
    )

    assert calls == [
        {
            "session": session,
            "user_id": 41,
            "broker_ids": [7, 9],
            "date_from": None,
            "date_to": AS_OF,
            "target_currency": "USD",
        }
    ]
    assert distribution.status == "complete"
    assert issues == []


@pytest.mark.asyncio
async def test_current_distribution_excludes_dust_unselected_assets_and_weights_unheld_at_zero(
    monkeypatch,
):
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=[_asset(11), _asset(12), _asset(13)],
        positions=(
            _position(11, market_value="50"),
            # At the dust threshold the summary counts the position as closed.
            _position(12, quantity=str(engine_facts._QUANTITY_DUST_THRESHOLD), market_value="1000"),
            # Held but outside the scenario: never part of the denominator.
            _position(99, market_value="5000"),
        ),
    )
    rows = {row["asset_id"]: row for row in response.model_dump(mode="json")["current_distribution"]["rows"]}

    assert response.current_distribution.status == "complete"
    assert _weights(response) == {"asset:11": Decimal("1"), "asset:12": Decimal("0"), "asset:13": Decimal("0")}
    assert set(rows) == {"asset:11", "asset:12", "asset:13"}
    for unheld in ("asset:12", "asset:13"):
        assert rows[unheld]["held"] is False
        assert rows[unheld]["valuation_source"] is None
        assert rows[unheld]["valuation_reference_date"] is None
        assert rows[unheld]["valuation_days_before_requested"] is None
        assert rows[unheld]["valuation_stale"] is False
    assert rows["asset:11"]["held"] is True


@pytest.mark.asyncio
async def test_current_distribution_ignores_what_is_sold_short(monkeypatch):
    """A position sold short is no holding to plan from: an asset only sold short reads as not held, at weight 0, and one owned
    at another broker weighs by its owned units alone. Never an invalid price, though its value is below zero."""
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        broker_ids=(7, 9),
        assets=[_asset(11), _asset(12), _asset(13)],
        positions=(
            _position(11, broker_id=7, quantity="10", market_value="300"),
            _position(11, broker_id=9, quantity="-5", market_value="-150"),
            _position(12, broker_id=7, quantity="-10", market_value="-500", cost_basis="-480"),
            _position(13, broker_id=7, quantity="1", market_value="100"),
        ),
    )
    dumped = response.model_dump(mode="json")

    assert response.current_distribution.status == "complete"
    assert _weights(response) == {"asset:11": Decimal("0.75"), "asset:12": Decimal("0"), "asset:13": Decimal("0.25")}
    assert {row["asset_id"]: row["held"] for row in dumped["current_distribution"]["rows"]} == {"asset:11": True, "asset:12": False, "asset:13": True}
    assert dumped["issues"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("unvalued", "expected_code", "expected_params"),
    [
        pytest.param(
            (_position(12, market_value=None, valuation_source=ValuationSource.MISSING, reference_date=None),),
            "allocation.price_missing",
            [],
            id="no-price",
        ),
        pytest.param(
            (_position(12, market_value=None, valuation_source=ValuationSource.MISSING, reference_date=None, missing_fx_pair="USD/EUR"),),
            "allocation.price_missing",
            [],
            id="no-price-with-a-pair-is-still-a-price-gap",
        ),
        pytest.param(
            (_position(12, market_value=None, missing_fx_pair="USD/EUR"),),
            "allocation.saved_fx_missing",
            [{"kind": "text", "name": "pair", "value": "EUR/USD"}],
            id="fx-gap-inverted-pair-is-canonical",
        ),
        pytest.param(
            (_position(12, market_value=None, valuation_source=ValuationSource.LAST_TRADE_PRICE, missing_fx_pair="EUR/JPY"),),
            "allocation.saved_fx_missing",
            [{"kind": "text", "name": "pair", "value": "EUR/JPY"}],
            id="fx-gap-on-last-trade-price",
        ),
        pytest.param(
            (
                _position(12, broker_id=7, market_value="25"),
                _position(12, broker_id=9, market_value=None, valuation_source=ValuationSource.MISSING, reference_date=None),
            ),
            "allocation.price_missing",
            [],
            id="one-unvalued-broker-row",
        ),
    ],
)
async def test_current_distribution_unvalued_held_asset_withholds_every_weight(
    monkeypatch,
    unvalued,
    expected_code,
    expected_params,
):
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        broker_ids=(7, 9),
        assets=[_asset(11), _asset(12)],
        positions=(_position(11, market_value="75"), *unvalued),
    )
    dumped = response.model_dump(mode="json")

    assert response.current_distribution.status == "incomplete"
    assert _weights(response) == {"asset:11": None, "asset:12": None}
    assert all(row["held"] is True for row in dumped["current_distribution"]["rows"])
    assert dumped["issues"] == [_current_weight_issue(12, expected_code, "missing", expected_params)]


@pytest.mark.asyncio
async def test_current_distribution_negative_value_is_an_invalid_price(
    monkeypatch,
):
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=[_asset(11), _asset(12)],
        positions=(_position(11, market_value="75"), _position(12, market_value="-5")),
    )
    dumped = response.model_dump(mode="json")

    assert response.current_distribution.status == "incomplete"
    assert _weights(response) == {"asset:11": None, "asset:12": None}
    assert dumped["issues"] == [_current_weight_issue(12, "allocation.nonpositive_price", "invalid")]


@pytest.mark.asyncio
async def test_current_distribution_accepts_a_zero_valued_held_asset(
    monkeypatch,
):
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=[_asset(11), _asset(12)],
        positions=(_position(11, market_value="0"), _position(12, market_value="80")),
    )

    assert response.current_distribution.status == "complete"
    assert _weights(response) == {"asset:11": Decimal("0"), "asset:12": Decimal("1")}
    assert [row.held for row in response.current_distribution.rows] == [True, True]
    assert response.issues == []


@pytest.mark.asyncio
async def test_current_distribution_with_no_positive_value_is_no_holdings(
    monkeypatch,
):
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=[_asset(11), _asset(12)],
        positions=(_position(11, market_value="0"),),
    )

    assert response.current_distribution.status == "no_holdings"
    assert _weights(response) == {"asset:11": None, "asset:12": None}
    assert [row.held for row in response.current_distribution.rows] == [True, False]
    assert response.issues == []


@pytest.mark.asyncio
async def test_current_distribution_of_an_empty_scenario_is_no_holdings_without_rows(
    monkeypatch,
):
    response, _calls, session = await _current_distribution_copy(
        monkeypatch,
        assets=[],
        positions=(_position(11, market_value="500"),),
    )

    assert response.current_distribution.status == "no_holdings"
    assert response.current_distribution.rows == []
    assert response.issues == []
    # Only the Broker authorization read: an empty scenario reads no Asset row.
    assert len(session.statements) == 1


@pytest.mark.asyncio
async def test_current_distribution_passes_valuation_facts_through(
    monkeypatch,
):
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        broker_ids=(7, 9),
        assets=[_asset(11), _asset(12)],
        positions=(
            _position(11, broker_id=9, valuation_source=ValuationSource.LAST_TRADE_PRICE, reference_date=date(2026, 9, 12), stale=True),
            _position(11, broker_id=7, valuation_source=ValuationSource.LAST_TRADE_PRICE, reference_date=date(2026, 9, 12), stale=False),
            _position(12, broker_id=7, reference_date=AS_OF),
        ),
    )
    rows = {row["asset_id"]: row for row in response.model_dump(mode="json")["current_distribution"]["rows"]}

    assert {key: rows["asset:11"][key] for key in CURRENT_WEIGHT_FIELDS - {"weight"}} == {
        "weight_id": "current:asset:11",
        "asset_id": "asset:11",
        "held": True,
        "valuation_source": "LAST_TRADE_PRICE",
        "valuation_reference_date": "2026-09-12",
        "valuation_days_before_requested": 3,
        # Stale when any Broker row is stale.
        "valuation_stale": True,
    }
    assert {key: rows["asset:12"][key] for key in CURRENT_WEIGHT_FIELDS - {"weight"}} == {
        "weight_id": "current:asset:12",
        "asset_id": "asset:12",
        "held": True,
        "valuation_source": "MARKET_PRICE",
        "valuation_reference_date": "2026-09-15",
        "valuation_days_before_requested": 0,
        "valuation_stale": False,
    }


@pytest.mark.asyncio
async def test_current_distribution_weights_an_at_cost_holding_at_its_cost(
    monkeypatch,
):
    """J-17 (option A): a holding with no price observation, valued by the engine at its book cost
    (ESTIMATED_AT_COST, market value = cost, no price), weighs its cost like any valued holding and
    passes its valuation code through, with no reference date. Asset 11 at the market (100), asset 12
    at cost (300): 0.25 / 0.75, complete, no issue.

    Before J-17: AttributeError — ValuationSource had no ESTIMATED_AT_COST; the engine valued such a
    holding LAST_TRADE_PRICE at its adjustment's cost, or MISSING (withholding every weight).
    """
    at_cost = dataclasses.replace(
        _position(12, market_value="300", valuation_source=ValuationSource.ESTIMATED_AT_COST, reference_date=None, wac="100", cost_basis="300"),
        valuation_effective_unit_price=None,
        valuation_effective_currency=None,
        valuation_reference_unit_price=None,
        valuation_reference_currency=None,
        unrealized_pnl=Decimal("0"),
    )
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=[_asset(11), _asset(12)],
        positions=(_position(11, market_value="100"), at_cost),
    )
    rows = {row["asset_id"]: row for row in response.model_dump(mode="json")["current_distribution"]["rows"]}

    assert response.current_distribution.status == "complete"
    assert _weights(response) == {"asset:11": Decimal("0.25"), "asset:12": Decimal("0.75")}
    assert {key: rows["asset:12"][key] for key in CURRENT_WEIGHT_FIELDS - {"weight"}} == {
        "weight_id": "current:asset:12",
        "asset_id": "asset:12",
        "held": True,
        "valuation_source": "ESTIMATED_AT_COST",
        "valuation_reference_date": None,
        "valuation_days_before_requested": None,
        "valuation_stale": False,
    }
    assert response.issues == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "second_asset_value",
    [
        pytest.param("2468.135790", id="complete"),
        pytest.param(None, id="incomplete-with-issue"),
    ],
)
async def test_current_distribution_publishes_weights_never_amounts(
    monkeypatch,
    second_asset_value,
):
    crafted = {
        "market_value": "12345.678901",
        "quantity": "7.654321",
        "unit_price": "1612.917373",
        "wac": "987.654321",
        "cost_basis": "7559.012345",
    }
    response, _calls, _session = await _current_distribution_copy(
        monkeypatch,
        assets=[_asset(11), _asset(12)],
        positions=(
            _position(11, **crafted),
            _position(12, quantity="3.141593", market_value=second_asset_value, unit_price="785.643210", missing_fx_pair=None if second_asset_value else "USD/EUR"),
        ),
    )
    dumped = response.model_dump(mode="json")
    section = dumped["current_distribution"]

    assert set(section) == {"status", "method", "rounding", "weight_quantum", "as_of", "provenance_id", "rows"}
    assert all(set(row) == CURRENT_WEIGHT_FIELDS for row in section["rows"])
    published = json.dumps({"current_distribution": section, "issues": dumped["issues"]})
    for amount in (*crafted.values(), "4786.666556", "3.141593", "785.643210", "2468.135790"):
        assert amount not in published


# ============================================================================
# THE BROKER'S OPERATING PROFILE IN THE SOURCE (P3 of project 67, revision 1.1.0)
#
# A Broker with a readable profile is copied with it (`operating_profile_status = "available"`) and raises no
# `allocation.broker_execution_profile_unsupported`; one without, or with a text that cannot be read, is copied as before:
# `not_available`, `operating_profile: null`, and the issue (same code, kind and severity: D10), whose field now names
# `operating_profile_status`. A readable profile with no order mode is copied (`available`) and still raises the issue
# (Q-P3b, from D11: the planner then falls back on its default zero-fee modes). Only an OWNER receives brokers at all
# (unchanged).
# ============================================================================

_PROFILE_DOCUMENT = {
    "profile_version": 1,
    "order_modes": [
        {
            "currency": "EUR",
            "capability": {"kind": "whole_quantity", "capability_id": "mode:EUR", "quantity_unit": "asset_unit", "quantity_step": "1"},
            "fees": [
                {"fee_schedule_id": "fee:EUR:buy", "capability_id": "mode:EUR", "side": "buy", "rate": "0.0019", "variable_floor": {"amount": "1.5", "currency": "EUR"}},
                {"fee_schedule_id": "fee:EUR:sell", "capability_id": "mode:EUR", "side": "sell", "fixed_fee": {"amount": "5", "currency": "EUR"}},
            ],
        },
        {
            "currency": "USD",
            "capability": {"kind": "monetary_amount", "capability_id": "mode:USD", "order_amount_step": {"amount": "0.01", "currency": "USD"}},
            "fees": [],
        },
    ],
    "conversion_mode": "automatic",
    "tax_regime": "administered",
}


def _profile_text() -> str:
    return operating_profile_text(BrokerOperatingProfile.model_validate(_PROFILE_DOCUMENT))


def _built_brokers(*brokers):
    issues: list = []
    rows = source_entities.build_planner_brokers([(_access(broker.id), broker) for broker in brokers], observed_currencies={}, issues=issues)
    return {row.broker_id: row for row in rows}, issues


def _profile_issues(issues) -> list:
    return [issue for issue in issues if issue.code == "allocation.broker_execution_profile_unsupported"]


def test_a_broker_with_a_profile_is_copied_with_it_and_raises_no_profile_issue():
    rows, issues = _built_brokers(_broker(7, operating_profile=_profile_text()))

    row = rows["broker:7"]
    assert row.operating_profile_status == "available"
    assert row.operating_profile == BrokerOperatingProfile.model_validate(_PROFILE_DOCUMENT)
    assert _profile_issues(issues) == []


def test_only_the_broker_without_a_profile_raises_the_profile_issue():
    rows, issues = _built_brokers(_broker(7, operating_profile=_profile_text()), _broker(8))

    assert (rows["broker:7"].operating_profile_status, rows["broker:8"].operating_profile_status) == ("available", "not_available")
    assert rows["broker:8"].operating_profile is None
    profile_issues = _profile_issues(issues)
    assert [(issue.path.entity_id, issue.path.field, issue.kind, issue.severity) for issue in profile_issues] == [("broker:8", "operating_profile_status", "unsupported", "error")]


def test_a_profile_without_order_modes_is_copied_and_still_raises_the_profile_issue():
    """Q-P3b (a), from D11: a profile with no order mode leaves the planner on its default zero-fee modes, so it says so."""
    document = {"profile_version": 1, "order_modes": [], "conversion_mode": "automatic", "tax_regime": "administered"}
    stored = operating_profile_text(BrokerOperatingProfile.model_validate(document))
    rows, issues = _built_brokers(_broker(7, operating_profile=stored), _broker(8, operating_profile=_profile_text()))

    row = rows["broker:7"]
    assert row.operating_profile_status == "available"
    assert row.operating_profile == BrokerOperatingProfile.model_validate(document)
    assert [(issue.path.entity_id, issue.path.field, issue.kind, issue.severity) for issue in _profile_issues(issues)] == [("broker:7", "operating_profile_status", "unsupported", "error")]


@pytest.mark.parametrize("stored", ["{not json", '{"profile_version": 9}', "[]", ""])
def test_an_unreadable_stored_profile_counts_as_not_available(stored):
    rows, issues = _built_brokers(_broker(7, operating_profile=stored))

    assert (rows["broker:7"].operating_profile_status, rows["broker:7"].operating_profile) == ("not_available", None)
    assert len(_profile_issues(issues)) == 1


def test_the_profile_row_validates_as_planner_broker_input_parts():
    """The copy translates nothing: the row's modes and fees, dumped, are a request broker's `capabilities` and `fee_schedules`."""
    rows, _issues = _built_brokers(_broker(7, operating_profile=_profile_text()))
    profile = rows["broker:7"].model_dump(mode="json")["operating_profile"]

    PlannerBrokerInput.model_validate(
        {
            "broker_id": "broker:7",
            "identity": {"kind": "manual_broker", "name": "Probe"},
            "provenance_id": "manual:broker:7",
            "capabilities": [row["capability"] for row in profile["order_modes"]],
            "fee_schedules": [fee for row in profile["order_modes"] for fee in row["fees"]],
            "conversion_mode": profile["conversion_mode"],
        }
    )


def test_available_status_needs_a_profile_and_the_reverse():
    base = {
        "broker_id": "broker:7",
        "source_broker_id": 7,
        "name": "Probe",
        "icon_url": None,
        "portal_url": None,
        "default_import_plugin": None,
        "access_role": "OWNER",
        "ownership_share": "1",
        "observed_currencies": [],
        "active": True,
        "provenance_id": "source:broker-domain",
    }
    profile = BrokerOperatingProfile.model_validate(_PROFILE_DOCUMENT)
    PortfolioPlannerSourceBroker.model_validate({**base, "operating_profile_status": "available", "operating_profile": profile})
    PortfolioPlannerSourceBroker.model_validate({**base, "operating_profile_status": "not_available", "operating_profile": None})
    with pytest.raises(ValidationError):
        PortfolioPlannerSourceBroker.model_validate({**base, "operating_profile_status": "available", "operating_profile": None})
    with pytest.raises(ValidationError):
        PortfolioPlannerSourceBroker.model_validate({**base, "operating_profile_status": "not_available", "operating_profile": profile})


_COPY_ROWS = {
    "snapshot": (PortfolioPlannerSourceSnapshot, {"as_of": "2026-09-15", "target_currency": "EUR", "generated_at": "2026-09-15T12:30:00Z"}),
    "broker": (
        PortfolioPlannerSourceBroker,
        {
            "broker_id": "broker:7",
            "source_broker_id": 7,
            "name": "Probe",
            "icon_url": None,
            "portal_url": None,
            "default_import_plugin": None,
            "access_role": "OWNER",
            "ownership_share": "1",
            "observed_currencies": [],
            "active": True,
            "operating_profile_status": "not_available",
            "provenance_id": "source:broker-domain",
        },
    ),
    "wac": (
        PortfolioPlannerWacContext,
        {
            "holding_id": "holding:asset:11:broker:7",
            "asset_id": "asset:11",
            "broker_id": "broker:7",
            "method": "runtime_wac",
            "unit_cost": "80",
            "target_currency": "EUR",
            "as_of": "2026-09-15",
            "provenance_id": "source:portfolio-ledger",
        },
    ),
    "issue": (PortfolioPlannerSourceIssue, _wac_fx_missing_issue()),
}


@pytest.mark.parametrize(
    ("row", "field", "value"),
    [
        pytest.param("snapshot", "requested_sections", ["assets"], id="snapshot-sections"),
        pytest.param("snapshot", "source_revision", "1.1.0", id="snapshot-revision"),
        pytest.param("broker", "allow_cash_overdraft", False, id="broker-overdraft"),
        pytest.param("broker", "allow_asset_shorting", False, id="broker-shorting"),
        pytest.param("wac", "wac_id", "wac:asset:11:broker:7:2026-09-15:EUR", id="cost-id"),
        pytest.param("wac", "fx_evidence", [], id="cost-rates"),
        pytest.param("issue", "message_key", "allocation.wac_fx_missing", id="issue-message-key"),
    ],
)
def test_the_copy_refuses_a_field_no_reader_has(row: str, field: str, value: object) -> None:
    """The copy publishes what the planner reads: a field nobody reads is refused as any unknown one."""
    model, payload = _COPY_ROWS[row]
    model.model_validate(payload)
    with pytest.raises(ValidationError) as error:
        model.model_validate({**payload, field: value})
    assert [(item["type"], item["loc"]) for item in error.value.errors()] == [("extra_forbidden", (field,))]
