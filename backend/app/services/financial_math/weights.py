"""Weights and concentration: a part's share of a total, the slices of an allocation, and how concentrated a set of
weights is.

Every share LibreFolio shows — a holding's weight on the net worth or on the invested value, an allocation slice, the
weights the risk analytics and the AI Export read — is a part divided by its total, and only these functions divide.
A share needs a positive total: on a total at or below zero (a net worth wiped out or negative) there is no
meaningful share, so the answer is None — never a percentage of an arbitrary divisor.

The total itself, when a part may be unknown, is :func:`sum_or_none`: a sum with an unknown part is unknown.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from decimal import Decimal

_ZERO = Decimal("0")
_HUNDRED = Decimal("100")
_ONE_POSITION_POINTS = Decimal("10000")


def sum_or_none(values: Iterable[Decimal | None]) -> Decimal | None:
    """Σ of the values; None as soon as one is None, since a partial sum would read as the total. Zero for no values.

    The one sum of parts that may be unknown: a group of holdings summed over its brokers, a lot's realized gain summed
    over its closures (a missing FX rate or price leaves a part None).
    """
    total = _ZERO
    for value in values:
        if value is None:
            return None
        total += value
    return total


def sum_absent_as_zero(values: Iterable[Decimal | None]) -> Decimal | None:
    """Σ of the values, a None counting as zero; None only when every value is None (or there is none).

    The sum of the parts a row leaves None when it has none of them — realized result, income, fees — where «absent»
    means zero, never «unknown»: a group over its brokers says None only when no broker has any, as each row says it.
    And the value of a group of holdings as the NAV counts it (F-5): a holding without a price adds nothing to the NAV
    (the data-quality report names it), so it adds nothing to its group either, and the group's share of the NAV stays
    a share of the same total. A part missing because it is not known, where a partial sum would read as the total,
    takes ``sum_or_none`` instead.
    """
    present = [value for value in values if value is not None]
    return sum(present, _ZERO) if present else None


def share_of[N](part: N, total: N) -> N | None:
    """``part / total``, unrounded; None when the total is zero or negative.

    The number type is the caller's (``Decimal``, the planner's ``ExactRatio``), so an exact caller gets an exact share."""
    if total <= 0:
        return None
    return part / total


def percent_of(part: Decimal, total: Decimal) -> Decimal | None:
    """:func:`share_of` as a percentage (× 100), unrounded; None when the total is zero or negative."""
    share = share_of(part, total)
    return share * _HUNDRED if share is not None else None


def amounts_by_group[K, G](amounts: Mapping[K, Decimal], group_of: Callable[[K], G]) -> dict[G, Decimal]:
    """The slices of an allocation summed by group (an asset type's family), the groups in the order they first appear.

    Every slice has an amount (an allocation never holds an unknown one), so each group's sum is complete; its share is
    :func:`slice_percents` of these sums, never the sum of its members' rounded shares.
    """
    grouped: dict[G, Decimal] = {}
    for key, amount in amounts.items():
        group = group_of(key)
        grouped[group] = grouped.get(group, _ZERO) + amount
    return grouped


def slice_percents[K](amounts: Mapping[K, Decimal], base: Decimal | None = None) -> dict[K, Decimal | None]:
    """The slices of an allocation as percentages of their sum, unrounded, in the mapping's order.

    ``base`` replaces the sum when the slices are not the whole: what is sold short is in no slice, and the shares divide by
    the slices plus the shorts (``portfolio.short_positions.base_with_shorts``).

    An allocation keeps signed slices — cash below zero is a slice below zero, and the others then add up to more than
    100 (see ``AllocationItem.value``) — so this divides by the signed sum. A sum at or below zero gives no share
    (MF-C2): every slice is None, its amount stays the caller's — never a percentage of an arbitrary divisor, as
    :func:`share_of`. An empty allocation has no slices.
    """
    total = sum(amounts.values(), _ZERO) if base is None else base
    if total <= 0:
        return dict.fromkeys(amounts)
    return {name: amount / total * _HUNDRED for name, amount in amounts.items()}


def sum_of_sizes(values: Iterable[Decimal | None]) -> Decimal | None:
    """Σ|x|, None as soon as one is unknown: the base of a ratio over parts of either sign.

    One asset owned at a broker and sold short at another is measured on both bases, 800 bought and 480 received: 1 280,
    never their difference.
    """
    return sum_or_none(None if value is None else abs(value) for value in values)


def gross_weights(values: Mapping[int, Decimal]) -> dict[int, Decimal]:
    """Each value's share of the gross total ``Σ |value|`` (short positions weigh by their size); {} on a zero total."""
    total = sum((abs(value) for value in values.values()), _ZERO)
    if total <= 0:
        return {}
    return {key: abs(value) / total for key, value in values.items()}


def largest_weight_deviation_at[N](items: Iterable[tuple[N, N]], total: N) -> tuple[N, int | None] | None:
    """The largest distance between an item's weight and its target weight, ``max |value / total − target|``, as a share
    of one, and the position, in ``items``, of the item that reaches it (the Rebalancer's «largest deviation from the
    target» and «which entry», X14 of project 67): the first one on a tie, ``None`` when no item is off its target (the
    deviation is zero, or there are no items).

    ``items`` are ``(value, target_weight)`` pairs; the number type is the caller's (``Decimal``, the PAC's ``ExactRatio``),
    so an exact caller gets an exact answer. None when the total is zero or negative: there is no share."""
    if total <= 0:
        return None
    largest, position = total * 0, None
    for index, (value, target) in enumerate(items):
        deviation = abs(value / total - target)
        if deviation > largest:
            largest, position = deviation, index
    return largest, position


def concentration(weights_percent: Iterable[Decimal]) -> tuple[Decimal | None, Decimal | None]:
    """The largest absolute weight and the Herfindahl–Hirschman index (Σ w², in points: 10 000 = one position), over
    every weight given — never a top-N subset. (None, None) without weights."""
    weights = list(weights_percent)
    if not weights:
        return None, None
    return max(abs(weight) for weight in weights), sum((weight * weight for weight in weights), _ZERO)


def effective_number_of_positions[K](weights: Mapping[K, Decimal]) -> Decimal | None:
    """N_eff, the equivalent count of equal positions: ``10 000 ÷`` the Herfindahl index of :func:`concentration`, in
    points, over the weights given **renormalized on their own sum** (RN-15, developer's Q8 a, 16/11/2026).

    The unit is positions: ``0.5, 0.3, 0.15, 0.05`` gives 2.74 — the set behaves like about two and three-quarter
    equal positions. The weights are re-taken over the part they measure, so what is not among them — cash, a position
    without a price — is not in the denominator, and N_eff never exceeds the number of weights given. Weights are a
    long holding's share (value or weight, any scale): a negative one is refused. None without a weight of value.
    """
    if any(weight < 0 for weight in weights.values()):
        raise ValueError("effective number of positions takes non-negative weights")
    slices = slice_percents(weights)
    if not slices or any(percent is None for percent in slices.values()):
        return None
    _, herfindahl_points = concentration(percent for percent in slices.values() if percent is not None)
    if herfindahl_points is None or herfindahl_points <= 0:
        return None
    return _ONE_POSITION_POINTS / herfindahl_points
