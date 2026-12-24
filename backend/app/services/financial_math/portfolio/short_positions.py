"""Owned or sold short: the one rule, and what each reader takes from it.

A position is an asset at one broker. It is open when its quantity is past the dust threshold either way, and short when
it is below zero: the same asset can be owned at one broker and short at another. The replay decides it position by
position and keeps the short part of each asset apart (``DailyPortfolioState.short_by_asset``); a reader that groups
assets (types, sectors, countries, classes, an asset's slice) takes the owned part from :func:`owned_by_asset` and
never judges again on an asset's net.

A short never makes a group smaller: it stands apart, under the reserved name :data:`SHORT`. The shares keep dividing by
the net value, the slices plus the shorts (:func:`base_with_shorts`), as they do with cash below zero.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from backend.app.services.financial_math.portfolio.models import DailyPortfolioState, DailyPositionState
from backend.app.services.financial_math.weights import sum_or_none
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD

#: The reserved name of what is sold short in an allocation history, next to «Liquidity» and «Unknown».
SHORT = "Short"

_ZERO = Decimal("0")

#: The words the lots use for the two directions (``schemas/portfolio/lots.py``).
Direction = Literal["LONG", "SHORT"]


def is_open(quantity: Decimal) -> bool:
    """A position is open past the dust threshold, owned or short (MF-A6): a residual of ``QUANTITY_DUST_THRESHOLD`` units or
    fewer has no value, cost, slice, frame, snapshot or row of its own, and its cost leaves the open cost basis, so it ends in
    the period's other effects."""
    return abs(quantity) > QUANTITY_DUST_THRESHOLD


def is_short(quantity: Decimal) -> bool:
    """Whether a position is open below zero."""
    return quantity < -QUANTITY_DUST_THRESHOLD


def direction_of(quantity: Decimal) -> Direction:
    """The direction of a quantity: ``SHORT`` below zero past the dust, ``LONG`` otherwise, zero included."""
    return "SHORT" if is_short(quantity) else "LONG"


def owned_by_asset(state: DailyPortfolioState) -> Mapping[int, Decimal]:
    """The value of what is owned of each asset on a day, every broker: ``by_asset`` less its short part. An asset only sold
    short is not there."""
    shorts = state.short_by_asset
    if not shorts:
        return state.by_asset
    owned: dict[int, Decimal] = {}
    for asset_id, net in state.by_asset.items():
        short = shorts.get(asset_id)
        if short is None:
            owned[asset_id] = net
        elif net != short:
            owned[asset_id] = net - short
    return owned


def base_with_shorts(slices: Iterable[Decimal], shorts: Mapping[int, Decimal]) -> Decimal | None:
    """What the shares of an allocation divide by when something is sold short: its slices plus the shorts, which are below
    zero. None without shorts: the shares then divide by the sum of the slices, as ever (``weights.slice_percents``)."""
    if not shorts:
        return None
    return sum(slices, _ZERO) + sum(shorts.values(), _ZERO)


@dataclass(frozen=True, slots=True)
class ShortAmount:
    """What is sold short of one asset, its brokers summed; None when one of its short positions has no value."""

    asset_id: int
    value: Decimal | None


@dataclass(frozen=True, slots=True)
class ShortPositions:
    """The assets sold short, the largest first, and their total: None as soon as one is not known, never a partial sum."""

    total: Decimal | None
    items: tuple[ShortAmount, ...]


def short_positions(values: Mapping[int, Decimal], unvalued: Collection[int] = ()) -> ShortPositions | None:
    """The short part of each asset (``short_by_asset``, or a selection of it) as items and total; None without a short.

    ``unvalued`` are the assets with a short position nobody can value: theirs is unknown, whatever their others say.
    """
    asset_ids = set(values) | set(unvalued)
    if not asset_ids:
        return None
    amounts = [ShortAmount(asset_id, None if asset_id in unvalued else values[asset_id]) for asset_id in asset_ids]
    amounts.sort(key=lambda item: (item.value is None, item.value or _ZERO, item.asset_id))
    return ShortPositions(total=sum_or_none(item.value for item in amounts), items=tuple(amounts))


def unvalued_shorts(positions: Iterable[DailyPositionState]) -> set[int]:
    """The assets with a short position without a value among ``positions``."""
    return {position.asset_id for position in positions if is_short(position.quantity) and position.market_value is None}
