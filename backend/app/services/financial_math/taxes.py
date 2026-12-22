"""The tax on the sales of a plan, in three layers: what a foreign source withholds on a gain, the offset of gains and losses
inside a basket, the domestic rate (PN-C2 of release 1.5; REB specification §8 of project 67).

Generic on the number type the way ``fees.calculate_fee`` is: the same lines serve ``Decimal``, ``Fraction`` and the
planner's exact rational. Every amount is in one currency, the fiscal one, and nothing is rounded: posting a tax to a
Broker's cash is the caller's. The layer cannot import the planner, so a refused input is a plain ``ValueError``.

A basket is a set of gains and losses that offset each other, inside one tax scope: one Broker that withholds the tax, or
all the income the user declares. Which sales share a basket is the caller's; these formulas know no country.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from backend.app.services.financial_math.returns import realized_gain


def _require_nonnegative[N](value: N, name: str) -> None:
    if value < type(value)(0):
        raise ValueError(f"{name} must be nonnegative")


def _require_rate[N](value: N, name: str) -> None:
    kind = type(value)
    if value < kind(0) or value > kind(1):
        raise ValueError(f"{name} must be between zero and one")


@dataclass(frozen=True, slots=True)
class SaleTax[N]:
    """One sale before any offset. ``gain`` and ``loss`` are magnitudes, at most one above zero; ``taxed_gain`` is the gain
    less what was withheld abroad; the weights are the gain and the loss in euros of tax, at the rate of the sale's Asset."""

    gain: N
    loss: N
    foreign_withheld: N
    taxed_gain: N
    tax_rate: N
    gain_weight: N
    loss_weight: N


@dataclass(frozen=True, slots=True)
class BasketTax[N]:
    """One basket of one scope. All but ``tax`` are nominal amounts at the basket's reference rate: a loss at 12.5 % counts for
    12.5/26 of itself in a basket at 26 %. ``loss_left`` is what found no gain, carried losses and the sales' own together."""

    gains: N
    losses: N
    carried_used: N
    losses_used: N
    taxable: N
    tax: N
    loss_left: N


def sale_gain[N](*, proceeds: N, fee: N, cost: N) -> N:
    """The gain of a sale, or its loss when negative: the gross proceeds less the fee, less the cost of what was sold."""
    for name, value in (("proceeds", proceeds), ("fee", fee), ("cost", cost)):
        _require_nonnegative(value, name)
    return realized_gain(proceeds - fee, cost)


def tax_on_sale[N](*, gain: N, tax_rate: N, foreign_rate: N) -> SaleTax[N]:
    """The first layer, on a signed ``gain``: the foreign source withholds its rate on a gain, never on a loss, and only the
    rest is taxed at home."""
    _require_rate(tax_rate, "tax_rate")
    _require_rate(foreign_rate, "foreign_rate")
    zero = type(gain)(0)
    won, lost = (gain, zero) if gain > zero else (zero, -gain)
    withheld = foreign_rate * won
    return SaleTax(gain=won, loss=lost, foreign_withheld=withheld, taxed_gain=won - withheld, tax_rate=tax_rate, gain_weight=tax_rate * (won - withheld), loss_weight=tax_rate * lost)


def gain_tax[N](sale: SaleTax[N]) -> N:
    """The domestic tax of a gain that offsets nothing: its rate on what the foreign source left."""
    return sale.gain_weight


def basket_tax[N](*, gains: Sequence[SaleTax[N]], losses: Sequence[SaleTax[N]], carried: N, reference_rate: N) -> BasketTax[N]:
    """The tax of one basket in one scope: ``max(Σ rate × gain − Σ rate × loss − reference rate × carried, 0)``.

    ``gains`` and ``losses`` are the sales whose gain, or whose loss, belongs to the basket; ``carried`` the nominal losses of
    earlier years, used before the sales' own. With a reference rate of zero a carried loss offsets nothing and stays whole;
    the nominal amounts are then read at the highest rate of the basket's sales.
    """
    _require_nonnegative(carried, "carried")
    _require_rate(reference_rate, "reference_rate")
    zero, one = type(carried)(0), type(carried)(1)
    won = sum((sale.gain_weight for sale in gains), zero)
    lost = sum((sale.loss_weight for sale in losses), zero)
    carried_spent = min(reference_rate * carried, won)
    lost_spent = min(lost, won - carried_spent)
    tax = won - carried_spent - lost_spent
    # What turns euros of tax back into nominal euros; where every rate is zero nothing weighs anything, and one is as good.
    scale = reference_rate if reference_rate > zero else max((sale.tax_rate for sale in (*gains, *losses)), default=zero)
    scale = scale if scale > zero else one
    # A carried loss spent whole is itself, not the quotient of its own product: a type that rounds stays exact.
    carried_used = carried if zero < reference_rate and carried_spent == reference_rate * carried else carried_spent / scale
    return BasketTax(gains=won / scale, losses=lost / scale, carried_used=carried_used, losses_used=lost_spent / scale, taxable=tax / scale, tax=tax, loss_left=carried - carried_used + (lost - lost_spent) / scale)


def share_of_basket_tax[N](*, tax: N, weight: N, total_weight: N) -> N:
    """The part of a basket's ``tax`` that belongs to one of its gains: in proportion to the gain's weight."""
    zero = type(tax)(0)
    return zero if total_weight == zero else tax * weight / total_weight
