"""Average cost of positions — the single implementation used across LibreFolio.

:func:`compute_average_costs` folds the movements that change a position's quantity into
a running pool and returns, for every position, the historical cost in the report
currency T and in the asset currency A, the pool state after each movement, and every
conversion it could not make.

The problem is described by plain data only:

* :class:`CostMovement` — an acquisition with the amount actually paid (or with no known
  cost), a reduction, or a split, in the order the caller recorded them;
* the currencies: T for the report, A for each position.

Each acquisition is converted at its own date through the FX service, with one batched
``convert_bulk`` per call: an amount already in T is taken as it is, so a purchase paid
in the report currency never needs a rate. The cost in A goes through T with the same
day's rate (``c_A = c_T × r(T→A, d)``), so the exchange effect is zero on the day of the
purchase. A missing rate never becomes a zero: the quantity is still added, the cost is
not, the pool is marked incomplete and the pair is reported with every date it was
needed on.

Pool rules:

* same-day movements: additions first, then reductions; within each group the caller's
  order is kept;
* a reduction removes ``C × q / Q`` on both legs (the whole cost when it empties the pool),
  so the cost is conserved exactly;
* the units a reduction takes beyond those held open a short, or extend it: the pool's quantity and cost go negative,
  and the size of the cost is the short's basis, what the sale of those units brought in, converted at its date;
* an acquisition first buys back an open short, releasing ``basis × q / Q``, and only the units left are held;
* a split changes the quantity and keeps the cost;
* an emptied pool starts again from zero and complete.

A step keeps the two apart: its cost changes are those of the units held, what it did to a short has its own fields
(:class:`ShortOpened`, :class:`ShortCovered`). So a buy-back is never read as a purchase, nor a short sale as a sale of
units held.
"""

from __future__ import annotations

import bisect
from collections.abc import Hashable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date as date_type
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from backend.app.schemas.common import Currency
from backend.app.services.financial_math.fx_rates import fx_days_back
from backend.app.services.financial_math.holding_window import arrivals_first
from backend.app.services.fx.conversion import convert_bulk
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD

_ZERO = Decimal("0")
_ONE = Decimal("1")

CostLeg = Literal["report", "asset"]


class CostMovementKind(StrEnum):
    """What a movement does to the pool."""

    ACQUISITION = "acquisition"
    REDUCTION = "reduction"
    SPLIT = "split"


class CostEffect(StrEnum):
    """How a movement changed the pool."""

    ADD = "add"
    ADD_ZERO_COST = "add_zero_cost"
    ADD_UNKNOWN_COST = "add_unknown_cost"
    ADD_MISSING_FX = "add_missing_fx"
    REDUCE = "reduce"
    SPLIT_RESCALE = "split_rescale"


@dataclass(frozen=True, slots=True)
class CostMovement:
    """One movement of a position's quantity.

    ``cost_amount`` is, in ``cost_currency``, the total actually paid for an acquisition, or what a reduction brought in
    (read only for the units it sells short); ``None`` means it is not known, ``0`` a free acquisition.
    """

    movement_id: int | None
    transaction_type: str
    date: date_type
    kind: CostMovementKind
    quantity: Decimal
    cost_amount: Decimal | None = None
    cost_currency: str | None = None

    def __post_init__(self) -> None:
        if self.quantity == 0:
            raise ValueError("a cost movement must move quantity")
        if self.kind == CostMovementKind.ACQUISITION and self.quantity < 0:
            raise ValueError("an acquisition adds quantity")
        if self.kind == CostMovementKind.REDUCTION and self.quantity > 0:
            raise ValueError("a reduction removes quantity")
        if self.kind == CostMovementKind.SPLIT and self.cost_amount is not None:
            raise ValueError("a split carries no cost")
        if self.cost_amount is not None and not self.cost_currency:
            raise ValueError("a cost needs its currency")


@dataclass(frozen=True, slots=True)
class CostPosition:
    """The movements of one position, identified by a caller-chosen key."""

    key: Hashable
    asset_currency: str
    movements: tuple[CostMovement, ...]


@dataclass(frozen=True, slots=True)
class CostConversion:
    """Provenance of a movement's cost converted into the report currency; a step carries its acquisition's only."""

    original_amount: Decimal
    original_currency: str
    converted_amount: Decimal
    rate: Decimal
    rate_date: date_type
    days_back: int


@dataclass(frozen=True, slots=True)
class MissingConversion:
    """A pair that could not be converted, with every date it was needed on."""

    pair: str
    dates: tuple[date_type, ...]
    leg: CostLeg


def _share_of(cost: Decimal, part: Decimal, whole: Decimal) -> Decimal:
    """``cost`` of ``whole`` units scaled to ``part`` units; exactly ``cost`` for the whole pool."""
    if whole == 0:
        return _ZERO
    if part == whole:
        return cost
    return cost * part / whole


@dataclass(frozen=True, slots=True)
class ShortOpened:
    """The units a reduction sold beyond those held, and what they brought in: the basis they add to the short. None: not known."""

    quantity: Decimal
    proceeds_report: Decimal | None
    proceeds_asset: Decimal | None


@dataclass(frozen=True, slots=True)
class ShortCovered:
    """The units of a short an acquisition bought back: the basis they released (its known part) and what they cost, None
    when it is not known. ``complete`` is False when either lacks a part, and their gain cannot be told."""

    quantity: Decimal
    proceeds_report: Decimal
    cost_report: Decimal | None
    complete: bool


@dataclass(frozen=True, slots=True)
class CostStep:
    """The pool after one movement. With a short open its quantity and cost are negative.

    ``cost_report_change`` and ``cost_asset_change`` are of the units held only: what the movement did to a short is in
    ``short_opened`` and ``short_covered``.
    """

    movement: CostMovement
    effect: CostEffect
    quantity: Decimal
    cost_report: Decimal
    cost_asset: Decimal | None
    cost_report_change: Decimal
    cost_asset_change: Decimal | None
    report_complete: bool
    asset_complete: bool
    conversion: CostConversion | None = None
    short_opened: ShortOpened | None = None
    short_covered: ShortCovered | None = None

    @property
    def moved_cost_report(self) -> Decimal:
        """The whole known cost the movement brought in (positive) or took out (negative): the units that bought back a short
        or opened one included."""
        moved = self.cost_report_change
        if self.short_covered is not None and self.short_covered.cost_report is not None:
            moved += self.short_covered.cost_report
        if self.short_opened is not None and self.short_opened.proceeds_report is not None:
            moved -= self.short_opened.proceeds_report
        return moved

    @property
    def unit_cost_report(self) -> Decimal:
        """Average cost of the units held; 0 with none."""
        return self.cost_report / self.quantity if self.quantity > 0 else _ZERO

    @property
    def unit_cost_asset(self) -> Decimal | None:
        if self.cost_asset is None:
            return None
        return self.cost_asset / self.quantity if self.quantity > 0 else _ZERO

    @property
    def average_price_report(self) -> Decimal:
        """What the open units were bought at on average, or sold at when they are short; 0 with none open."""
        return abs(self.cost_report / self.quantity) if self.quantity else _ZERO

    @property
    def average_price_asset(self) -> Decimal | None:
        """:attr:`average_price_report` in the asset's currency; None when the leg is off."""
        if self.cost_asset is None:
            return None
        return abs(self.cost_asset / self.quantity) if self.quantity else _ZERO

    def cost_report_for(self, quantity: Decimal) -> Decimal:
        """Report-currency cost of ``quantity`` units of this pool."""
        return _share_of(self.cost_report, quantity, self.quantity)

    def cost_asset_for(self, quantity: Decimal) -> Decimal | None:
        """Asset-currency cost of ``quantity`` units of this pool; None when the leg is off."""
        if self.cost_asset is None:
            return None
        return _share_of(self.cost_asset, quantity, self.quantity)


@dataclass(frozen=True, slots=True)
class MovementUnitCost:
    """The unit cost one step's movement carried: in the report currency, and in its own currency when converted."""

    report: Decimal
    original: Decimal | None


def movement_unit_costs(steps: Sequence[CostStep]) -> tuple[MovementUnitCost, ...]:
    """The unit cost of each step's movement, in the order of ``steps`` (one position's timeline).

    An acquisition (ADD) brings its own cost per unit; a reduction (REDUCE) leaves at the average cost the
    pool had before it, which stays known even when the reduction closes the pool; a split
    (SPLIT_RESCALE) restates the pool's average; any other step carries no cost (0). A converted
    acquisition also gives its unit cost in the currency it was paid in.
    """
    unit_costs: list[MovementUnitCost] = []
    previous_average = _ZERO
    for step in steps:
        movement = step.movement
        average = step.unit_cost_report
        if step.effect == CostEffect.ADD:
            report = step.moved_cost_report / movement.quantity
        elif step.effect == CostEffect.REDUCE:
            report = previous_average
        elif step.effect == CostEffect.SPLIT_RESCALE:
            report = average
        else:
            report = _ZERO
        conversion = step.conversion
        unit_costs.append(MovementUnitCost(report=report, original=conversion.original_amount / movement.quantity if conversion else None))
        previous_average = average
    return tuple(unit_costs)


@dataclass(frozen=True, slots=True)
class AverageCost:
    """The average cost of one position: its timeline and what could not be computed."""

    key: Hashable
    report_currency: str
    asset_currency: str
    asset_leg: bool
    steps: tuple[CostStep, ...] = ()
    missing: tuple[MissingConversion, ...] = ()
    unknown_cost_movement_ids: tuple[int | None, ...] = ()
    _step_dates: tuple[date_type, ...] = field(init=False, repr=False, compare=False)
    _steps_by_id: dict[int, CostStep] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_step_dates", tuple(step.movement.date for step in self.steps))
        object.__setattr__(self, "_steps_by_id", {step.movement.movement_id: step for step in self.steps if step.movement.movement_id is not None})

    @property
    def quantity(self) -> Decimal:
        return self.steps[-1].quantity if self.steps else _ZERO

    @property
    def cost_report(self) -> Decimal:
        return self.steps[-1].cost_report if self.steps else _ZERO

    @property
    def cost_asset(self) -> Decimal | None:
        if self.steps:
            return self.steps[-1].cost_asset
        return _ZERO if self.asset_leg else None

    @property
    def report_complete(self) -> bool:
        return self.steps[-1].report_complete if self.steps else True

    @property
    def asset_complete(self) -> bool:
        return self.steps[-1].asset_complete if self.steps else self.asset_leg

    @property
    def unit_cost_report(self) -> Decimal:
        return self.steps[-1].unit_cost_report if self.steps else _ZERO

    @property
    def unit_cost_asset(self) -> Decimal | None:
        if self.steps:
            return self.steps[-1].unit_cost_asset
        return _ZERO if self.asset_leg else None

    @property
    def has_missing_report_fx(self) -> bool:
        return any(item.leg == "report" for item in self.missing)

    def state_at(self, day: date_type) -> CostStep | None:
        """The pool after the last movement dated on or before ``day``; None before the first one."""
        index = bisect.bisect_right(self._step_dates, day)
        return self.steps[index - 1] if index else None

    def step_for(self, movement_id: int) -> CostStep | None:
        return self._steps_by_id.get(movement_id)


@dataclass(frozen=True, slots=True)
class _ConversionRequest:
    source_currency: str
    target_currency: str
    date: date_type
    amount: Decimal


@dataclass(frozen=True, slots=True)
class _ResolvedConversion:
    amount: Decimal
    rate_date: date_type


def cost_movement_from_transaction(tx: Any, *, asset_currency: str, split_linked: bool, share: Decimal = _ONE, paired_tx: Any | None = None) -> CostMovement | None:
    """The movement a transaction makes on its position, or None when it moves no quantity.

    ``share`` scales quantity and cost (the owner's share of a broker). A BUY costs the cash
    paid; another acquisition costs its ``cost_basis_override`` per unit, or nothing known.
    What units going out hand over, the basis of those not held: a SELL the cash received; an
    ADJUSTMENT 0, since it has no value (N78-1); a TRANSFER the cost its other leg (``paired_tx``)
    receives, not known without it.
    """
    raw_quantity = tx.quantity
    if raw_quantity is None or raw_quantity == 0:
        return None
    quantity = raw_quantity * share
    if quantity == 0:
        return None
    transaction_type = str(getattr(tx.type, "value", tx.type))
    if split_linked:
        return CostMovement(movement_id=tx.id, transaction_type=transaction_type, date=tx.date, kind=CostMovementKind.SPLIT, quantity=quantity)
    costed = tx if raw_quantity > 0 else paired_tx  # whose cost basis the units carry
    amount: Decimal | None = None
    currency: str | None = None
    if transaction_type in ("BUY", "SELL"):
        amount, currency = abs(tx.amount) * share if tx.amount else _ZERO, tx.currency
    elif raw_quantity < 0 and transaction_type == "ADJUSTMENT":
        amount = _ZERO
    elif costed is not None and costed.cost_basis_override is not None:
        amount, currency = costed.cost_basis_override * abs(quantity), costed.cost_basis_currency
    return CostMovement(
        movement_id=tx.id,
        transaction_type=transaction_type,
        date=tx.date,
        kind=CostMovementKind.REDUCTION if raw_quantity < 0 else CostMovementKind.ACQUISITION,
        quantity=quantity,
        cost_amount=amount,
        cost_currency=None if amount is None else currency or asset_currency,
    )


def acquisition_cost_unknown(tx: Any, *, asset_currency: str, split_linked: bool) -> bool:
    """Whether a transaction adds quantity at a cost nobody knows: an acquisition with no cash paid and no cost basis
    (a reward without a value, an adjustment in without a cost), the movements the replay lists in
    ``AverageCost.unknown_cost_movement_ids``. A known zero cost is a cost; a split's adjustment is never one."""
    movement = cost_movement_from_transaction(tx, asset_currency=asset_currency, split_linked=split_linked)
    return movement is not None and movement.kind == CostMovementKind.ACQUISITION and movement.cost_amount is None


def determine_target_currency(movements: Sequence[CostMovement], asset_currency: str) -> str:
    """Currency of the most recent movement adding quantity — deterministic; the asset currency otherwise.

    Among movements on the same latest date the first one in ``movements`` wins. A split or an
    acquisition with no known cost stands for the asset currency.
    """
    latest: CostMovement | None = None
    for movement in movements:
        if movement.quantity > 0 and (latest is None or movement.date > latest.date):
            latest = movement
    if latest is None or latest.kind != CostMovementKind.ACQUISITION or latest.cost_amount is None:
        return asset_currency
    return latest.cost_currency or asset_currency


async def compute_average_costs(
    session: Any,
    positions: Sequence[CostPosition],
    *,
    report_currency: str,
    asset_leg: bool = True,
) -> dict[Hashable, AverageCost]:
    """Average cost of every position, in the report currency and (with ``asset_leg``) in its asset currency.

    All the conversions of all the positions go to the FX service in one ``convert_bulk`` call,
    at each movement's date; none is made, and ``session`` is not used, when every amount is
    already in the currency it is needed in.
    """
    _check_unique_keys(positions)
    requests = _conversion_requests(positions, report_currency, asset_leg)
    resolved: dict[_ConversionRequest, _ResolvedConversion | None] = {}
    if requests:
        results, _errors = await convert_bulk(
            session,
            [(Currency(code=request.source_currency, amount=request.amount), request.target_currency, request.date) for request in requests],
            raise_on_error=False,
        )
        for index, request in enumerate(requests):
            result = results[index] if index < len(results) else None
            resolved[request] = None if result is None else _ResolvedConversion(amount=result[0].amount, rate_date=result[1])
    return _fold_average_costs(positions, report_currency=report_currency, asset_leg=asset_leg, resolved=resolved)


def _check_unique_keys(positions: Sequence[CostPosition]) -> None:
    seen: set[Hashable] = set()
    for position in positions:
        if position.key in seen:
            raise ValueError(f"duplicate cost position key: {position.key!r}")
        seen.add(position.key)


def _ordered(movements: Sequence[CostMovement]) -> list[CostMovement]:
    return sorted(movements, key=lambda movement: (movement.date, arrivals_first(movement.quantity)))


@dataclass(frozen=True, slots=True)
class _UnitsMoved:
    """What one movement does to the units of a pool, whatever they cost: the quantity ``before`` and ``after`` it, how many
    units held it added or removed (``held``), how many of a short it bought back (``covered``) and how many it sold beyond
    those held (``shorted``). The last three are sizes."""

    movement: CostMovement
    before: Decimal
    after: Decimal
    held: Decimal = _ZERO
    covered: Decimal = _ZERO
    shorted: Decimal = _ZERO


def _units_moved(movements: Sequence[CostMovement]) -> Iterator[_UnitsMoved]:
    """The movements in pool order, each with the units it moves: the one place that says which units are held and which
    are short. A sale that goes past the units held by dust alone (``QUANTITY_DUST_THRESHOLD``) closes them, it opens nothing."""
    quantity = _ZERO
    for movement in _ordered(movements):
        before = quantity
        size = abs(movement.quantity)
        if movement.kind == CostMovementKind.SPLIT:
            rescaled = before + movement.quantity
            # A split keeps the side it finds; past zero, or with no unit to shrink, nothing is left
            quantity = rescaled if (rescaled < 0 if before < 0 else rescaled > 0) else _ZERO
            moved = _UnitsMoved(movement, before, quantity)
        elif movement.kind == CostMovementKind.REDUCTION:
            held = min(size, max(before, _ZERO))
            shorted = size - held
            if before >= 0 and shorted <= QUANTITY_DUST_THRESHOLD:
                shorted = _ZERO
            quantity = before - held - shorted if shorted else before - held
            moved = _UnitsMoved(movement, before, quantity, held=held, shorted=shorted)
        else:
            covered = min(size, max(-before, _ZERO))
            quantity = before + movement.quantity
            moved = _UnitsMoved(movement, before, quantity, held=size - covered if covered else size, covered=covered)
        yield moved


def _conversion_requests(positions: Sequence[CostPosition], report_currency: str, asset_leg: bool) -> list[_ConversionRequest]:
    """Every conversion the fold needs, once each, in first-use order: the acquisitions', and those of the sales that open a
    short (a sale of units held needs none here)."""
    requests: dict[_ConversionRequest, None] = {}
    for position in positions:
        asset_currency = position.asset_currency
        short_sales = {id(moved.movement) for moved in _units_moved(position.movements) if moved.shorted}
        for movement in position.movements:
            if not movement.cost_amount or (movement.kind != CostMovementKind.ACQUISITION and id(movement) not in short_sales):
                continue
            paid_currency = movement.cost_currency or asset_currency
            if paid_currency != report_currency:
                requests.setdefault(_ConversionRequest(paid_currency, report_currency, movement.date, movement.cost_amount), None)
            if asset_leg and asset_currency != report_currency and paid_currency != asset_currency:
                requests.setdefault(_ConversionRequest(report_currency, asset_currency, movement.date, _ONE), None)
    return list(requests)


def _fold_average_costs(
    positions: Sequence[CostPosition],
    *,
    report_currency: str,
    asset_leg: bool,
    resolved: Mapping[_ConversionRequest, _ResolvedConversion | None],
) -> dict[Hashable, AverageCost]:
    """Pure fold of every position over already-resolved conversions; no I/O."""
    _check_unique_keys(positions)
    return {position.key: _fold_position(position, report_currency, asset_leg, resolved) for position in positions}


@dataclass(frozen=True, slots=True)
class _Converted:
    """A movement's amount on both legs, None where a rate is missing (or the asset leg is off)."""

    report: Decimal | None
    asset: Decimal | None
    conversion: CostConversion | None = None


def _converted(
    movement: CostMovement,
    amount: Decimal,
    asset_currency: str,
    report_currency: str,
    asset_leg: bool,
    resolved: Mapping[_ConversionRequest, _ResolvedConversion | None],
    missing_dates: dict[tuple[str, CostLeg], set[date_type]],
) -> _Converted:
    """``amount``, the movement's, in the report and the asset currency at its date; a rate that is missing goes to ``missing_dates``."""
    paid_currency = movement.cost_currency or asset_currency
    conversion: CostConversion | None = None
    report: Decimal | None
    if paid_currency == report_currency:
        report = amount
    else:
        found = resolved.get(_ConversionRequest(paid_currency, report_currency, movement.date, amount))
        if found is None:
            report = None
            missing_dates.setdefault((f"{paid_currency}/{report_currency}", "report"), set()).add(movement.date)
        else:
            report = found.amount
            conversion = CostConversion(
                original_amount=amount,
                original_currency=paid_currency,
                converted_amount=found.amount,
                rate=found.amount / amount,
                rate_date=found.rate_date,
                days_back=fx_days_back(movement.date, found.rate_date),
            )

    asset: Decimal | None = None
    if asset_leg:
        if paid_currency == asset_currency:
            asset = amount
        elif asset_currency == report_currency:
            asset = report
        elif report is not None:
            unit_rate = resolved.get(_ConversionRequest(report_currency, asset_currency, movement.date, _ONE))
            if unit_rate is None:
                missing_dates.setdefault((f"{asset_currency}/{report_currency}", "asset"), set()).add(movement.date)
            else:
                asset = report * unit_rate.amount
    return _Converted(report, asset, conversion)


@dataclass(slots=True)
class _Pool:
    """The running cost of a position on both legs: positive for units held, negative (the basis) for a short."""

    cost_report: Decimal = _ZERO
    cost_asset: Decimal = _ZERO
    report_complete: bool = True
    asset_complete: bool = True

    def add(self, report: Decimal | None, asset: Decimal | None) -> None:
        """Add a signed cost; a leg that is not known leaves the pool incomplete there."""
        if report is None:
            self.report_complete = False
        elif report != 0:
            self.cost_report += report
        if asset is None:
            self.asset_complete = False
        elif asset != 0:
            self.cost_asset += asset

    def take(self, units: Decimal, quantity: Decimal) -> tuple[Decimal, Decimal]:
        """Remove the cost ``units`` of the pool's ``quantity`` carry, both signed alike, and return it."""
        report, asset = _share_of(self.cost_report, units, quantity), _share_of(self.cost_asset, units, quantity)
        self.cost_report -= report
        self.cost_asset -= asset
        return report, asset

    def empty(self) -> None:
        self.cost_report = self.cost_asset = _ZERO
        self.report_complete = self.asset_complete = True


def _part_of(amount: Decimal | None, units: Decimal, size: Decimal) -> Decimal | None:
    return None if amount is None else _share_of(amount, units, size)


def _rest_of(amount: Decimal | None, part: Decimal | None) -> Decimal | None:
    """What a part taken out of ``amount`` leaves: by difference, so the two add up to it exactly."""
    return amount if amount is None or part is None else amount - part


def _acquisition_effect(movement: CostMovement, cost: _Converted) -> CostEffect:
    if movement.cost_amount is None:
        return CostEffect.ADD_UNKNOWN_COST
    if movement.cost_amount == 0:
        return CostEffect.ADD_ZERO_COST
    return CostEffect.ADD if cost.report is not None else CostEffect.ADD_MISSING_FX


def _fold_position(  # noqa: C901 — one flat branch per movement kind
    position: CostPosition,
    report_currency: str,
    asset_leg: bool,
    resolved: Mapping[_ConversionRequest, _ResolvedConversion | None],
) -> AverageCost:
    pool = _Pool()
    steps: list[CostStep] = []
    missing_dates: dict[tuple[str, CostLeg], set[date_type]] = {}
    unknown: list[int | None] = []

    for moved in _units_moved(position.movements):
        movement = moved.movement
        size = abs(movement.quantity)
        report_change = asset_change = _ZERO
        opened: ShortOpened | None = None
        covered: ShortCovered | None = None
        amount = _Converted(None, None)
        if movement.cost_amount == 0:
            amount = _Converted(_ZERO, _ZERO)
        elif movement.cost_amount is not None and (moved.shorted or movement.kind == CostMovementKind.ACQUISITION):
            amount = _converted(movement, movement.cost_amount, position.asset_currency, report_currency, asset_leg, resolved, missing_dates)

        if movement.kind == CostMovementKind.SPLIT:
            effect = CostEffect.SPLIT_RESCALE
            if moved.after == 0:
                pool.empty()

        elif movement.kind == CostMovementKind.REDUCTION:
            effect = CostEffect.REDUCE
            if moved.held > 0:
                removed_report, removed_asset = pool.take(moved.held, moved.before)
                report_change, asset_change = -removed_report, -removed_asset
            if moved.held == moved.before:
                pool.empty()
            if moved.shorted:
                opened = ShortOpened(moved.shorted, _part_of(amount.report, moved.shorted, size), _part_of(amount.asset, moved.shorted, size))
                pool.add(*(None if part is None else -part for part in (opened.proceeds_report, opened.proceeds_asset)))

        else:
            effect = _acquisition_effect(movement, amount)
            if movement.cost_amount is None:
                unknown.append(movement.movement_id)
            paid = paid_asset = None
            if moved.covered:
                paid, paid_asset = _part_of(amount.report, moved.covered, size), _part_of(amount.asset, moved.covered, size)
                complete = pool.report_complete and paid is not None
                released, _ = pool.take(-moved.covered, moved.before)
                covered = ShortCovered(moved.covered, -released, paid, complete)
                if moved.covered == -moved.before:
                    pool.empty()
            if moved.held:
                added_report, added_asset = _rest_of(amount.report, paid), _rest_of(amount.asset, paid_asset)
                pool.add(added_report, added_asset)
                report_change, asset_change = added_report or _ZERO, added_asset or _ZERO

        steps.append(
            CostStep(
                movement=movement,
                effect=effect,
                quantity=moved.after,
                cost_report=pool.cost_report,
                cost_asset=pool.cost_asset if asset_leg else None,
                cost_report_change=report_change,
                cost_asset_change=asset_change if asset_leg else None,
                report_complete=pool.report_complete,
                asset_complete=pool.asset_complete and asset_leg,
                conversion=amount.conversion if movement.kind == CostMovementKind.ACQUISITION else None,
                short_opened=opened,
                short_covered=covered,
            )
        )

    return AverageCost(
        key=position.key,
        report_currency=report_currency,
        asset_currency=position.asset_currency,
        asset_leg=asset_leg,
        steps=tuple(steps),
        missing=tuple(MissingConversion(pair=pair, dates=tuple(sorted(dates)), leg=leg) for (pair, leg), dates in missing_dates.items()),
        unknown_cost_movement_ids=tuple(unknown),
    )
