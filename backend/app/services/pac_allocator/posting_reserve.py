"""The reserve a Rebalancer posting keeps back for its rounding (row 6 of lot CR, project 67; specification §16.6).

In the Rebalancer's model money is continuous: a purchase's cost, a sale's proceeds, their fees and a conversion's credit
enter their cash cells as exact amounts, with no rounding variable. The exact replay still rounds every posting once, against the plan (a debit up, a
credit down, ``ledger._PLAN_ROUNDING``). So that the rounding never leaves a cell short, each posting that happens keeps
back the worst case of its rounding: one minor unit of its currency, a debit taken out one unit higher, a credit coming in
one unit lower. Whatever the true rounding does not use stays in the cell.

A posting whose every possible amount is a whole number of minor units never rounds, and keeps nothing back: a buy by
amount in steps of one euro, a fixed fee of five euros. Its amounts are integer combinations of a few generators (a route's
step, a fee's parts, a conversion's rate times the source's minor unit); it rounds when one of them is not a multiple of the
minor unit. Without this, a plan that spends a cell to its last cent, as the hand-computed cases do (T4: 195 € of B and a
5 € fee out of 200 €), would look a cent or two short to the model.

The model (``constraints.cells``) and the replay's value «as the solver sees it» (``evaluation.solver_view``) read this one
table, keyed by the replay's posting ids, so they agree on every plan. The reserve is not a coefficient of ours (P5): it is
the currency's minor unit.

``RESERVE_ENABLED`` is on, in both Tools alike: the developer's decision of 02/12/2026 (project 67, SLIP), «devono essere
uniformi», since the PAC is a sub-problem of the Rebalancer. Without it the plan loses drafts it can pay to the cent: on
the consultant's 24 requests of specification §16.16 (02/12/2026, in memory), on: 11 plans; off: none, 20 «infeasible,
proven» and 4 «no plan», among them clean drafts such as EUR 30.00 of cash under a limit band of 0 to 0, falsely proven
infeasible. The switch stays only for tests that measure the model without it; off, the model spends cash to its last
fraction of a cent and the replay may leave a cell a few cents short, which the plan then publishes as a rounding top-up.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator
from math import gcd

from backend.app.services.pac_allocator.evaluation.reachability import fx_decision_specs
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex, build_scenario_index, fx_rate, order_prices, valuation_rate_of
from backend.app.services.pac_allocator.evaluation.tax_lines import TaxCharge, TaxedSale, TaxLines, tax_lines
from backend.app.services.pac_allocator.models import ExactFeeSchedule, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio, calculate_planning_fx_rate

RESERVE_ENABLED: bool = True

RESERVED_FAMILIES: frozenset[str] = frozenset({"buy_debit", "buy_fee", "fx_credit", "gross_sell_credit", "sell_fee", "foreign_withholding_tax", "broker_withheld_tax", "self_reserved_tax"})

_EXACT_ZERO = ExactRatio(0)


def _rounds(generators: tuple[ExactRatio, ...], quantum: ExactRatio) -> bool:
    """Whether an integer combination of ``generators`` can miss a multiple of ``quantum``: one of them is not a multiple."""
    for item in generators:
        ratio = item / quantum
        if ratio.denominator != 1:
            return True
    return False


def _gain_generators(index: ScenarioIndex, sale: TaxedSale) -> tuple[ExactRatio, ...]:
    """What the gain of a sale is a whole combination of, in the valuation currency: a step of its proceeds, the cost of a
    step, the parts of its fee."""
    route = index.order_routes[sale.route_id]
    capability = index.capabilities[(route.broker_id, route.capability_id)]
    price = order_prices(index, route).execution_native
    whole = capability.kind == "whole_quantity"
    gross, quantity = (capability.order_step * price, capability.order_step) if whole else (capability.order_step, capability.order_step / price)
    rate = valuation_rate_of(index, sale.currency)
    return (*(item * rate for item in (gross, *_fee_generators(index.fees[(route.broker_id, route.fee_schedule_id)], gross))), quantity * sale.unit_cost)


def _fee_generators(fee: ExactFeeSchedule, step: ExactRatio) -> tuple[ExactRatio, ...]:
    return (fee.fixed_fee.amount, fee.minimum_fee.amount, fee.proportional_rate * step, *((fee.maximum_fee.amount,) if fee.maximum_fee is not None else ()))


def _tax_generators(index: ScenarioIndex, lines: TaxLines) -> Iterator[tuple[str, str, tuple[ExactRatio, ...]]]:
    """Every tax posting whose amount is derived from the sales: its id, its currency, and what its amount is a whole
    combination of, in the valuation currency. The shares of a tax several cells can pay are whole minor units already."""
    for sale in lines.sales:
        if sale.can_gain and sale.foreign_rate > _EXACT_ZERO:
            yield sale.foreign_posting_id, sale.currency, tuple(sale.foreign_rate * item for item in _gain_generators(index, sale))
    for charge in lines.charges:
        if charge.cell is not None:
            yield charge.posting_id, charge.cell[1], _charge_generators(index, charge)


def _charge_generators(index: ScenarioIndex, charge: TaxCharge) -> tuple[ExactRatio, ...]:
    parts = [sale.gain_weight * item for sale in charge.gain_sales for item in _gain_generators(index, sale)]
    for basket in charge.baskets:
        parts += [basket.carried_weight, *(sale.loss_weight * item for sale in basket.losses for item in _gain_generators(index, sale))]
    return tuple(parts)


def shared_tax_steps(scenario: ExactPlannerScenario) -> dict[str, ExactRatio]:
    """For every tax several cells can pay, by ``TaxCharge.key``: the step, in the valuation currency, that both the tax and
    any sum of shares are whole multiples of. Shares short of the tax miss it by one step at least."""
    index = build_scenario_index(scenario)
    steps: dict[str, ExactRatio] = {}
    for charge in tax_lines(scenario, index).charges:
        if charge.shares:
            units = [index.currency_quantum[share.currency] * valuation_rate_of(index, share.currency) for share in charge.shares]
            steps[charge.key] = _common_step([*units, *_charge_generators(index, charge)])
    return steps


def _common_step(values: list[ExactRatio]) -> ExactRatio:
    """The greatest number every value is a whole multiple of; zeros say nothing."""
    numerator, denominator = 0, 1
    for value in values:
        numerator, denominator = gcd(numerator * value.denominator, value.numerator * denominator), denominator * value.denominator
        shared = gcd(numerator, denominator)
        numerator, denominator = numerator // shared, denominator // shared
    return ExactRatio(numerator, denominator)


def tax_postings_at_stake(lines: TaxLines, sold: Collection[str]) -> dict[str, tuple[str, str]]:
    """The tax postings a plan that uses the sale routes ``sold`` keeps a reserve for, with their cells: those a sale that can
    gain may cause, whether the tax ends above zero or not. The model knows which sales happen, not which taxes offset away."""
    stakes = {sale.foreign_posting_id: (sale.broker_id, sale.currency) for sale in lines.sales if sale.route_id in sold and sale.can_gain and sale.foreign_rate > _EXACT_ZERO}
    stakes |= {charge.posting_id: charge.cell for charge in lines.charges if charge.cell is not None and any(sale.route_id in sold for sale in charge.gain_sales)}
    return stakes


def posting_reserves(scenario: ExactPlannerScenario) -> dict[str, ExactRatio]:
    """The reserve of every rounded posting a scenario can make, by the replay's posting id (``buy-debit:<route>``,
    ``buy-fee:<route>``, ``gross-sell-credit:<route>``, ``sell-fee:<route>``, ``fx-credit:<key>``, and the taxes with one possible cell): one minor unit where the posting can round, zero where it cannot or when the
    reserve is off. Both Tools (the PAC since SLIP of project 67, specification §17.3)."""
    index = build_scenario_index(scenario)
    reserves: dict[str, ExactRatio] = {}

    def keep(posting_id: str, generators: tuple[ExactRatio, ...], quantum: ExactRatio) -> None:
        reserves[posting_id] = quantum if RESERVE_ENABLED and _rounds(generators, quantum) else _EXACT_ZERO

    for route in scenario.order_routes:
        cash, charge = ("buy-debit", "buy-fee") if route.side == "buy" else ("gross-sell-credit", "sell-fee")
        capability = index.capabilities[(route.broker_id, route.capability_id)]
        fee = index.fees[(route.broker_id, route.fee_schedule_id)]
        quantum = index.currency_quantum[index.assets[route.asset_id].quote.price.currency]
        step = capability.order_step if capability.kind == "monetary_amount" else capability.order_step * order_prices(index, route).execution_native
        keep(f"{cash}:{route.route_id}", (step,), quantum)
        keep(f"{charge}:{route.route_id}", _fee_generators(fee, step), quantum)
    for posting_id, currency, generators in _tax_generators(index, tax_lines(scenario, index)):
        keep(posting_id, tuple(item / valuation_rate_of(index, currency) for item in generators), index.currency_quantum[currency])
    for spec in fx_decision_specs(scenario, index, None):
        rate = calculate_planning_fx_rate(
            approved_rate=fx_rate(index.fx_rate_by_pair, spec.source_currency, spec.destination_currency),
            spread=scenario.fx_spread_rate,
            source_valuation_rate=valuation_rate_of(index, spec.source_currency),
            destination_valuation_rate=valuation_rate_of(index, spec.destination_currency),
        )
        keep(f"fx-credit:{spec.key}", (index.currency_quantum[spec.source_currency] * rate,), index.currency_quantum[spec.destination_currency])
    return reserves
