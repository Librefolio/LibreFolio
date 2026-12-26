"""Pydantic payload models for the FX non-technical/core AI Export components.

Covers exactly the five FX "core" components owned by this workstream:
`fx.pair_identity`, `fx.current_rate`, `fx.conversion_provenance`,
`fx.exposure_base_quote`, `fx.exposure_provenance` (see
`backend.app.services.ai_export.components.fx_core` for the matching
`ComponentSpec`/builder wiring). The FX *technical* components (`fx.rate_ohlc`,
`fx.returns_volatility`, `fx.indicators`, `fx.states_events`) belong to a sibling
workstream and are out of scope here.

Every model is deliberately `extra="forbid"` and Decimal/date-safe so it survives
`backend.app.services.ai_export.components.envelope.build_envelope`'s
`model_dump(mode="json")` round trip without leaking an untyped `Any`.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Self

from pydantic import Field, field_validator, model_validator

from backend.app.schemas.common import StrictModel
from backend.app.services.ai_export.components.types import normalize_currency_code


class FxRateDirection(StrEnum):
    """Direction of a resolved FX conversion relative to how the rate is stored.

    `FxRate` rows are always stored with `base < quote` alphabetically (see
    `backend.app.db.models.FxRate`): DIRECT means the requested (from, to)
    pair matches that storage order as-is, INVERSE means the stored row is
    the reverse of the requested pair (so the service divides instead of
    multiplying). There is deliberately no TRIANGULATED member: no backend
    service currently resolves a pair through a third currency at read time
    (`backend.app.services.fx.conversion.convert_bulk` only ever looks up a direct or
    inverse stored row and raises `RateNotFoundError` otherwise), so this
    runtime never fabricates that route.
    """

    DIRECT = "direct"
    INVERSE = "inverse"


def _validate_currency(value: str) -> str:
    return normalize_currency_code(value)


def validate_finite_positive_decimal(value: Decimal, *, field_name: str) -> Decimal:
    """Shared FX guard: the value must be a genuine, finite, strictly positive ``Decimal``.

    Public (not ``_``-prefixed) because ``fx_timing_context`` reuses it verbatim; it used
    to hold a byte-identical private copy, which is exactly how two sibling modules drift
    apart. Keep the wording of both messages stable: they are asserted by the FX payload
    tests as the validation contract of every rate-like field.
    """
    if not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal")
    if not value.is_finite() or value <= 0:
        raise ValueError(f"{field_name} must be a finite, positive Decimal")
    return value


def _validate_finite_decimal(value: Decimal, *, field_name: str) -> Decimal:
    if not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal")
    if not value.is_finite():
        raise ValueError(f"{field_name} must be a finite Decimal")
    return value


class FxPairIdentityPayload(StrictModel):
    """`fx.pair_identity`: explicit quote-per-base pair identity.

    `rate_semantics` documents the fixed convention (1 unit of `base_currency`
    is worth `rate` units of `quote_currency`); `stored_base_currency`/
    `stored_quote_currency` expose the alphabetical storage order backing
    `direction`, so callers never have to re-derive it themselves.
    """

    base_currency: str
    quote_currency: str
    rate_semantics: str = Field(default="quote_currency_per_base_currency", frozen=True)
    stored_base_currency: str
    stored_quote_currency: str
    direction: FxRateDirection

    @field_validator("base_currency", "quote_currency", "stored_base_currency", "stored_quote_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.base_currency == self.quote_currency:
            raise ValueError("base_currency and quote_currency must differ")
        if {self.stored_base_currency, self.stored_quote_currency} != {self.base_currency, self.quote_currency}:
            raise ValueError("stored_base_currency/stored_quote_currency must be the same pair as base_currency/quote_currency")
        if self.stored_base_currency >= self.stored_quote_currency:
            raise ValueError("stored_base_currency must be alphabetically before stored_quote_currency")
        expected_direction = FxRateDirection.DIRECT if self.base_currency == self.stored_base_currency else FxRateDirection.INVERSE
        if self.direction != expected_direction:
            raise ValueError("direction is inconsistent with stored_base_currency/stored_quote_currency ordering")
        return self


class FxCurrentRatePayload(StrictModel):
    """`fx.current_rate`: quote-per-base rate as of the snapshot instant.

    `requested_date` is always `BuildScope.snapshot_as_of`; `effective_date` is
    the actual stored rate date backing it (backward-filled when no exact
    match exists), never after `requested_date`.
    """

    base_currency: str
    quote_currency: str
    direction: FxRateDirection
    requested_date: date
    effective_date: date
    rate: Decimal = Field(..., description="Quote units per 1 base unit")
    is_backward_filled: bool
    staleness_days: int = Field(ge=0)

    @field_validator("base_currency", "quote_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @field_validator("rate")
    @classmethod
    def _validate_rate(cls, value: Decimal) -> Decimal:
        return validate_finite_positive_decimal(value, field_name="rate")

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.base_currency == self.quote_currency:
            raise ValueError("base_currency and quote_currency must differ")
        if self.effective_date > self.requested_date:
            raise ValueError("effective_date must not be after requested_date")
        expected_staleness = (self.requested_date - self.effective_date).days
        if self.staleness_days != expected_staleness:
            raise ValueError("staleness_days must equal (requested_date - effective_date).days")
        if self.is_backward_filled != (self.staleness_days > 0):
            raise ValueError("is_backward_filled must match staleness_days > 0")
        return self


class FxConversionProvenancePayload(StrictModel):
    """`fx.conversion_provenance`: methodology/provenance for the base/quote pair itself.

    Distinct from `fx.exposure_provenance` (which documents exposure currency
    conversions towards `target_currency`, possibly a third currency): this
    component only ever describes the `base_currency`/`quote_currency` pair.
    """

    base_currency: str
    quote_currency: str
    direction: FxRateDirection
    requested_date: date
    effective_date: date
    is_backward_filled: bool
    source: str = Field(min_length=1, description="Authoritative FxRate.source for the resolved row (e.g. 'ECB', 'MANUAL')")

    @field_validator("base_currency", "quote_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.base_currency == self.quote_currency:
            raise ValueError("base_currency and quote_currency must differ")
        if self.effective_date > self.requested_date:
            raise ValueError("effective_date must not be after requested_date")
        expected_backward_filled = self.effective_date != self.requested_date
        if self.is_backward_filled != expected_backward_filled:
            raise ValueError("is_backward_filled must match effective_date != requested_date")
        return self


class FxExposureKind(StrEnum):
    """Whether an exposure row originates from cash or from a valued position."""

    CASH = "cash"
    POSITION = "position"


class FxExposureLinkage(StrEnum):
    """Why a row's currency directly matches base/quote (no look-through inference)."""

    CASH_CURRENCY = "cash_currency"
    TRADING_CURRENCY = "trading_currency"
    VALUATION_CURRENCY = "valuation_currency"


class FxExposureConversionBasis(StrEnum):
    """How a row's `target_amount` relates to its (possibly absent) `native_amount`.

    - IDENTITY: `linked_currency == target_currency`; no conversion applies,
      `native_amount == target_amount` by construction.
    - RESOLVED_RATE: a real FX rate resolved independently via
      `backend.app.services.fx.conversion.convert_bulk` reconciles (within an explicit
      tolerance) with the implied rate `target_amount / native_amount`; that
      resolved rate's `direction` is carried as provenance.
    - ENGINE_VALUATION: `target_amount` comes directly from the portfolio
      valuation engine (`PortfolioHolding.current_value`, already expressed in
      `target_currency`) and no honest `native_amount` could be derived (or an
      independently resolved rate did not reconcile with one that could) - no
      rate/direction is fabricated; `FxExposureRow.valuation_source` documents
      the engine's own valuation basis instead.
    """

    IDENTITY = "identity"
    RESOLVED_RATE = "resolved_rate"
    ENGINE_VALUATION = "engine_valuation"


class FxExposureConversion(StrictModel):
    """Per-row conversion facts from `linked_currency` towards `target_currency`.

    `direction` is only ever set for `basis=RESOLVED_RATE` (a genuine resolved
    FX rate applies); `IDENTITY` and `ENGINE_VALUATION` both carry
    `direction=None` - the former because no conversion is needed, the latter
    because none is honestly known.
    """

    basis: FxExposureConversionBasis
    direction: FxRateDirection | None = None
    requested_date: date
    effective_date: date
    is_backward_filled: bool

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.effective_date > self.requested_date:
            raise ValueError("effective_date must not be after requested_date")
        if self.basis is FxExposureConversionBasis.RESOLVED_RATE:
            if self.direction is None:
                raise ValueError("RESOLVED_RATE conversions require a resolved direction")
        elif self.direction is not None:
            raise ValueError(f"{self.basis.value} conversions must not carry a direction")
        if self.direction is None:
            if self.is_backward_filled:
                raise ValueError("identity/engine-valuation conversions (direction=None) cannot be backward-filled")
            if self.effective_date != self.requested_date:
                raise ValueError("identity/engine-valuation conversions (direction=None) must have effective_date == requested_date")
        return self


class FxExposureRow(StrictModel):
    """One preserved exposure row: exactly one cash balance or one valued position.

    Every row produced by the builder is kept (no top-N truncation); ordering
    is imposed by the builder, not by this model.

    `native_amount` is `None` exactly when `conversion.basis is
    FxExposureConversionBasis.ENGINE_VALUATION`: no honest native-currency
    amount could be derived for that position (see `FxExposureConversionBasis`
    docstring); `target_amount` is always known (cash: converted from a real
    native balance; position: `PortfolioHolding.current_value`, already
    expressed in `target_currency` by the portfolio valuation engine - never
    re-derived from `native_amount`). `valuation_source` mirrors
    `PortfolioHolding.valuation_source` for POSITION rows only (`None` for
    CASH), so callers still get an honest basis for the value even when no
    native amount/rate is available.
    """

    kind: FxExposureKind
    linkage: FxExposureLinkage
    linked_currency: str
    native_amount: Decimal | None = None
    target_amount: Decimal
    conversion: FxExposureConversion
    valuation_source: str | None = None
    asset_id: int | None = None
    broker_id: int | None = None

    @field_validator("linked_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @field_validator("target_amount")
    @classmethod
    def _validate_target_amount(cls, value: Decimal) -> Decimal:
        return _validate_finite_decimal(value, field_name="target_amount")

    @field_validator("native_amount")
    @classmethod
    def _validate_native_amount(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        return _validate_finite_decimal(value, field_name="native_amount")

    @field_validator("asset_id", "broker_id", mode="before")
    @classmethod
    def _reject_bool_id(cls, value, info):
        # `True` *is* `1` in Python, and pydantic coerces it to `1` before any "after"
        # validator runs — so the bool check that used to live in the validator below
        # could never fire, and `asset_id=True` was quietly accepted as asset #1, a real
        # asset. This runs on the raw input, the only place where a bool is still a bool.
        if isinstance(value, bool):
            raise ValueError(f"{info.field_name} must be a positive int when present")
        return value

    @field_validator("asset_id", "broker_id")
    @classmethod
    def _validate_positive_id(cls, value: int | None, info) -> int | None:
        if value is not None and value < 1:
            raise ValueError(f"{info.field_name} must be a positive int when present")
        return value

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:  # noqa: C901 — flat invariant raises, no nested logic
        is_engine_valuation = self.conversion.basis is FxExposureConversionBasis.ENGINE_VALUATION
        if is_engine_valuation and self.native_amount is not None:
            raise ValueError("ENGINE_VALUATION rows must not carry a native_amount (none is honestly derivable)")
        if not is_engine_valuation and self.native_amount is None:
            raise ValueError("only ENGINE_VALUATION rows may omit native_amount")
        if self.conversion.basis is FxExposureConversionBasis.IDENTITY and self.native_amount != self.target_amount:
            raise ValueError("identity conversions must leave native_amount == target_amount")
        if self.kind is FxExposureKind.POSITION:
            if self.asset_id is None:
                raise ValueError("position exposure rows require asset_id")
            if self.linkage is FxExposureLinkage.CASH_CURRENCY:
                raise ValueError("position exposure rows cannot use CASH_CURRENCY linkage")
            if self.valuation_source is None:
                raise ValueError("position exposure rows must carry a valuation_source")
        else:  # CASH
            if self.asset_id is not None:
                raise ValueError("cash exposure rows cannot reference asset_id")
            if self.linkage is not FxExposureLinkage.CASH_CURRENCY:
                raise ValueError("cash exposure rows must use CASH_CURRENCY linkage")
            if is_engine_valuation:
                raise ValueError("cash exposure rows cannot use ENGINE_VALUATION basis (cash is always native-then-converted)")
            if self.valuation_source is not None:
                raise ValueError("cash exposure rows cannot carry a valuation_source")
        return self


UNVALUED_POSITIONS_SEMANTICS = (
    "Positions linked to this pair whose value in the valuation currency is not known are listed in unvalued_positions and are in no total and no row count. " "The totals of their currency are null for this reason: name these positions, and do not present the other rows as the whole exposure."
)
"""`unvalued_positions_semantics`: beside the exposure of a pair with a position nobody can value."""

MISSING_RATE_SEMANTICS = (
    "LibreFolio had no exchange rate to the valuation currency for the cash balances in unconverted_cash and for the positions in unvalued_positions that "
    "have a native_amount. They are in no total and no row count, and the totals of their currency are null for this reason. Tell the user that this rate was "
    "not available in LibreFolio, and give the native amounts. You may look the rate up on the web for the as_of date: search for the rate alone, never for "
    "the user's amounts, give its source and its date, and keep any figure you convert with it apart from LibreFolio's own totals, which stay unknown. If you "
    "find no source, do not convert: never use a rate from memory."
)
"""`missing_rate_semantics`: beside an amount known in its own currency, with no rate towards the target currency."""


class FxUnvaluedPosition(StrictModel):
    """One position linked to the pair whose value in the target currency is not known: it is no `FxExposureRow`.

    `native_amount` is its value in `linked_currency` when only the rate is missing,
    `None` when the price is.
    """

    linkage: FxExposureLinkage
    linked_currency: str
    native_amount: Decimal | None = None
    asset_id: int = Field(..., ge=1, strict=True)
    broker_id: int | None = Field(None, ge=1, strict=True)

    @field_validator("linked_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @model_validator(mode="after")
    def _check_linkage(self) -> Self:
        if self.linkage is FxExposureLinkage.CASH_CURRENCY:
            raise ValueError("an unvalued position cannot use CASH_CURRENCY linkage")
        return self

    @field_validator("native_amount")
    @classmethod
    def _validate_native_amount(cls, value: Decimal | None) -> Decimal | None:
        return None if value is None else _validate_finite_decimal(value, field_name="native_amount")


class FxUnconvertedCash(StrictModel):
    """One cash balance in a currency of the pair with no rate towards the target currency: it is no `FxExposureRow`."""

    linked_currency: str
    native_amount: Decimal
    broker_id: int | None = Field(None, ge=1, strict=True)

    @field_validator("linked_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @field_validator("native_amount")
    @classmethod
    def _validate_native_amount(cls, value: Decimal) -> Decimal:
        value = _validate_finite_decimal(value, field_name="native_amount")
        if value == 0:
            raise ValueError("an unconverted cash balance must not be zero")
        return value


class FxExposureRole(StrEnum):
    """Which leg of the pair an exposure row's currency matches."""

    BASE = "base"
    QUOTE = "quote"


class FxExposureRoleSummary(StrictModel):
    """Deterministic per-leg (base or quote) rollup of the preserved exposure rows.

    Every count/total is derived purely from the preserved ``rows`` (no row is
    dropped to produce it) and from the positions without a known value and the
    cash without a rate beside them. ``has_direct_exposure`` is the explicit
    boolean zero-state: ``False`` here means a genuinely *computed* absence of any
    direct exposure in that currency, never "data missing" - the exposure builder
    always resolves the real portfolio report, and what has no known value counts
    as exposure too.
    ``net_target_amount`` sums the signed ``target_amount``s (a net figure that
    can be negative, e.g. a net short/negative-cash leg); ``gross_target_amount``
    sums their absolute values, so a reader can tell an offsetting net-flat leg
    from a truly empty one.

    ``unvalued_position_count`` is how many positions in this currency have no
    known value, ``unconverted_cash_count`` how many cash balances have no rate:
    ``None``, never 0, when there is none. The two totals are ``None`` exactly when
    one of them is set, because the sum of the other rows would read as the whole
    leg.
    """

    currency: str
    role: FxExposureRole
    row_count: int = Field(..., ge=0)
    cash_row_count: int = Field(..., ge=0)
    position_row_count: int = Field(..., ge=0)
    unvalued_position_count: int | None = Field(None, ge=1)
    unconverted_cash_count: int | None = Field(None, ge=1)
    net_target_amount: Decimal | None
    gross_target_amount: Decimal | None
    has_direct_exposure: bool

    @field_validator("currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @field_validator("net_target_amount")
    @classmethod
    def _validate_net(cls, value: Decimal | None) -> Decimal | None:
        return None if value is None else _validate_finite_decimal(value, field_name="net_target_amount")

    @field_validator("gross_target_amount")
    @classmethod
    def _validate_gross(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        value = _validate_finite_decimal(value, field_name="gross_target_amount")
        if value < 0:
            raise ValueError("gross_target_amount must not be negative")
        return value

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.cash_row_count + self.position_row_count != self.row_count:
            raise ValueError("row_count must equal cash_row_count + position_row_count")
        has_unknown = self.unvalued_position_count is not None or self.unconverted_cash_count is not None
        if self.has_direct_exposure != (self.row_count > 0 or has_unknown):
            raise ValueError("has_direct_exposure must match row_count > 0, an unvalued position or unconverted cash")
        if (self.net_target_amount is None) != has_unknown or (self.gross_target_amount is None) != has_unknown:
            raise ValueError("the net/gross totals must be None exactly when a position or a cash balance has no known value")
        if self.net_target_amount is None or self.gross_target_amount is None:
            return self
        if self.row_count == 0:
            if self.net_target_amount != 0 or self.gross_target_amount != 0:
                raise ValueError("a zero-row leg must carry zero net/gross totals")
        elif abs(self.net_target_amount) > self.gross_target_amount:
            raise ValueError("abs(net_target_amount) must not exceed gross_target_amount")
        return self


def _role_summary(rows: Sequence[FxExposureRow], unvalued: Sequence[FxUnvaluedPosition], unconverted: Sequence[FxUnconvertedCash], *, currency: str, role: FxExposureRole) -> FxExposureRoleSummary:
    normalized = normalize_currency_code(currency)
    matching = [row for row in rows if row.linked_currency == normalized]
    cash_count = sum(row.kind is FxExposureKind.CASH for row in matching)
    position_count = sum(row.kind is FxExposureKind.POSITION for row in matching)
    unvalued_count = sum(position.linked_currency == normalized for position in unvalued) or None
    unconverted_count = sum(balance.linked_currency == normalized for balance in unconverted) or None
    has_unknown = unvalued_count is not None or unconverted_count is not None
    net = sum((row.target_amount for row in matching), Decimal(0))
    gross = sum((abs(row.target_amount) for row in matching), Decimal(0))
    return FxExposureRoleSummary(
        currency=normalized,
        role=role,
        row_count=len(matching),
        cash_row_count=cash_count,
        position_row_count=position_count,
        unvalued_position_count=unvalued_count,
        unconverted_cash_count=unconverted_count,
        net_target_amount=None if has_unknown else net,
        gross_target_amount=None if has_unknown else gross,
        has_direct_exposure=len(matching) > 0 or has_unknown,
    )


class FxExposureSummary(StrictModel):
    """Explicit base/quote exposure rollup + zero-state for ``fx.exposure_base_quote``.

    Fully derived from the preserved rows and from what has no known value (see
    ``FxExposureBaseQuotePayload`` - the rows themselves are never removed to
    build this). ``has_direct_quote_exposure``
    / ``has_direct_base_exposure`` make the direct-exposure zero-state explicit so
    an analysis never has to infer "no exposure" from an empty row list.
    """

    base_currency: str
    quote_currency: str
    target_currency: str
    total_row_count: int = Field(..., ge=0)
    base: FxExposureRoleSummary
    quote: FxExposureRoleSummary
    has_direct_base_exposure: bool
    has_direct_quote_exposure: bool
    has_any_direct_exposure: bool

    @field_validator("base_currency", "quote_currency", "target_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.base_currency == self.quote_currency:
            raise ValueError("base_currency and quote_currency must differ")
        if self.base.role is not FxExposureRole.BASE or self.base.currency != self.base_currency:
            raise ValueError("base summary must describe the base_currency with role BASE")
        if self.quote.role is not FxExposureRole.QUOTE or self.quote.currency != self.quote_currency:
            raise ValueError("quote summary must describe the quote_currency with role QUOTE")
        if self.total_row_count != self.base.row_count + self.quote.row_count:
            raise ValueError("total_row_count must equal base.row_count + quote.row_count")
        if self.has_direct_base_exposure != self.base.has_direct_exposure:
            raise ValueError("has_direct_base_exposure must match base.has_direct_exposure")
        if self.has_direct_quote_exposure != self.quote.has_direct_exposure:
            raise ValueError("has_direct_quote_exposure must match quote.has_direct_exposure")
        if self.has_any_direct_exposure != (self.has_direct_base_exposure or self.has_direct_quote_exposure):
            raise ValueError("has_any_direct_exposure must match base/quote exposure booleans")
        return self

    @classmethod
    def from_rows(
        cls,
        rows: Sequence[FxExposureRow],
        *,
        base_currency: str,
        quote_currency: str,
        target_currency: str,
        unvalued_positions: Sequence[FxUnvaluedPosition] = (),
        unconverted_cash: Sequence[FxUnconvertedCash] = (),
    ) -> FxExposureSummary:
        base = _role_summary(rows, unvalued_positions, unconverted_cash, currency=base_currency, role=FxExposureRole.BASE)
        quote = _role_summary(rows, unvalued_positions, unconverted_cash, currency=quote_currency, role=FxExposureRole.QUOTE)
        return cls(
            base_currency=base_currency,
            quote_currency=quote_currency,
            target_currency=target_currency,
            total_row_count=base.row_count + quote.row_count,
            base=base,
            quote=quote,
            has_direct_base_exposure=base.has_direct_exposure,
            has_direct_quote_exposure=quote.has_direct_exposure,
            has_any_direct_exposure=base.has_direct_exposure or quote.has_direct_exposure,
        )


class FxExposureBaseQuotePayload(StrictModel):
    """`fx.exposure_base_quote`: every direct base/quote exposure row, preserved.

    `rows` deliberately preserves every candidate row across all detail
    levels (no top-N sampling): applicability/summarization is a higher-level
    concern outside this runtime. An empty `rows` tuple is a valid, successful
    "no direct exposure" result, not an error. A position linked to the pair whose
    value is not known is in no row: `unvalued_positions` lists it, and
    `unvalued_positions_semantics` explains the list, `None` while it is empty. A
    cash balance with no rate towards `target_currency` is in no row either:
    `unconverted_cash` lists it, and `missing_rate_semantics` says what to do about
    a rate the app does not have, for the cash and for the positions that miss only
    that. The prompt says nothing of what is empty or `None` here
    (`NULL_MEANS_NONE_FIELDS` of `snapshot/tables.ts`). `summary` is an explicit,
    fully-derived base/quote rollup (totals, counts, and an explicit
    `has_direct_quote_exposure`/`has_direct_base_exposure` zero-state) computed
    from those rows and lists - it never removes or overrides any row, and is
    recomputed on validation, as the texts are, so it can never drift from them.
    """

    base_currency: str
    quote_currency: str
    target_currency: str
    as_of: date
    broker_scope: tuple[int, ...] = ()
    rows: tuple[FxExposureRow, ...] = ()
    unvalued_positions: tuple[FxUnvaluedPosition, ...] = ()
    unvalued_positions_semantics: str | None = None
    unconverted_cash: tuple[FxUnconvertedCash, ...] = ()
    missing_rate_semantics: str | None = None
    summary: FxExposureSummary | None = None

    @field_validator("base_currency", "quote_currency", "target_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.base_currency == self.quote_currency:
            raise ValueError("base_currency and quote_currency must differ")
        pair = {self.base_currency, self.quote_currency}
        for row in self.rows:
            if row.linked_currency not in pair:
                raise ValueError(f"exposure row linked_currency {row.linked_currency!r} is not base_currency/quote_currency")
            # `FxExposureRow` itself already enforces native_amount == target_amount for
            # IDENTITY conversions and native_amount is None for ENGINE_VALUATION ones.
        for position in self.unvalued_positions:
            if position.linked_currency not in pair:
                raise ValueError(f"unvalued position linked_currency {position.linked_currency!r} is not base_currency/quote_currency")
        for balance in self.unconverted_cash:
            if balance.linked_currency not in pair:
                raise ValueError(f"unconverted cash linked_currency {balance.linked_currency!r} is not base_currency/quote_currency")
        self.unvalued_positions_semantics = UNVALUED_POSITIONS_SEMANTICS if self.unvalued_positions else None
        misses_a_rate = bool(self.unconverted_cash) or any(position.native_amount is not None for position in self.unvalued_positions)
        self.missing_rate_semantics = MISSING_RATE_SEMANTICS if misses_a_rate else None
        # Always (re)derive the explicit summary from the preserved rows and the two lists
        # beside them so the zero-state/totals can never diverge from them, whether this
        # payload was built fresh or re-validated from a serialized envelope.
        self.summary = FxExposureSummary.from_rows(
            self.rows,
            unvalued_positions=self.unvalued_positions,
            unconverted_cash=self.unconverted_cash,
            base_currency=self.base_currency,
            quote_currency=self.quote_currency,
            target_currency=self.target_currency,
        )
        return self


class FxExposureConversionSummary(StrictModel):
    """One deduplicated exposure-currency conversion entry (`fx.exposure_provenance`).

    `source=None` is only valid for identity conversions (`direction=None`);
    every real conversion must carry the authoritative `FxRate.source`.
    """

    linked_currency: str
    target_currency: str
    direction: FxRateDirection | None
    requested_date: date
    effective_date: date
    is_backward_filled: bool
    source: str | None = None

    @field_validator("linked_currency", "target_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.effective_date > self.requested_date:
            raise ValueError("effective_date must not be after requested_date")
        if self.direction is None:
            if self.source is not None:
                raise ValueError("identity conversions (direction=None) must not carry a source")
        elif not self.source:
            raise ValueError("non-identity conversions must carry a non-empty source")
        return self


class FxExposureProvenancePayload(StrictModel):
    """`fx.exposure_provenance`: deduplicated conversion provenance for `fx.exposure_base_quote`.

    One entry per distinct `linked_currency` that has at least one sibling
    `fx.exposure_base_quote` row whose `conversion.basis` is not
    `ENGINE_VALUATION` (i.e. at least one row in that currency actually used a
    resolved/identity conversion), never per-row (rows can repeat the same
    linked currency across many brokers/assets). A currency whose *only* rows
    fell back to `ENGINE_VALUATION` (no honest native amount was derivable, so
    no rate was ever applied/reconciled - see `FxExposureRow.valuation_source`
    on those rows instead) is deliberately omitted here: this component never
    claims a conversion as provenance for a row that did not actually use it.
    """

    base_currency: str
    quote_currency: str
    target_currency: str
    conversions: tuple[FxExposureConversionSummary, ...] = ()

    @field_validator("base_currency", "quote_currency", "target_currency")
    @classmethod
    def _normalize(cls, value: str) -> str:
        return _validate_currency(value)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.base_currency == self.quote_currency:
            raise ValueError("base_currency and quote_currency must differ")
        currencies = [entry.linked_currency for entry in self.conversions]
        if len(currencies) != len(set(currencies)):
            raise ValueError("conversions must have unique linked_currency entries")
        return self


__all__ = [
    "FxConversionProvenancePayload",
    "FxCurrentRatePayload",
    "FxExposureBaseQuotePayload",
    "FxExposureConversion",
    "FxExposureConversionSummary",
    "FxExposureKind",
    "FxExposureLinkage",
    "FxExposureProvenancePayload",
    "FxExposureRole",
    "FxExposureRoleSummary",
    "FxExposureRow",
    "FxExposureSummary",
    "FxPairIdentityPayload",
    "FxRateDirection",
    "FxUnconvertedCash",
    "FxUnvaluedPosition",
]
