"""Constraint facts and objective values of a replayed candidate: the value, the bounds and the outcome of every rule, and the score of every objective."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from backend.app.services.pac_allocator.evaluation.economics import EconomicState, final_cash_by_cell
from backend.app.services.pac_allocator.evaluation.errors import ExactPolicyContractError
from backend.app.services.pac_allocator.evaluation.idle_cash import idle_groups
from backend.app.services.pac_allocator.evaluation.keys import asset_broker_key, exact_decision_id, is_quantum_multiple
from backend.app.services.pac_allocator.evaluation.limits import plan_costs, plan_reference, resolve_scenario_limits, uninvested_reference
from backend.app.services.pac_allocator.evaluation.reachability import fx_decision_specs, fx_relay_groups, opposite_lane_key, opposite_lane_pairs, transfer_relay_groups
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex, fx_rate, ledger_keys, order_prices, source_broker, to_valuation, valuation_rate_of
from backend.app.services.pac_allocator.evaluation.tax_lines import tax_lines
from backend.app.services.pac_allocator.evaluation.taxes import own_gains_limit, plan_taxes, reserve_outside_sales, share_limits
from backend.app.services.pac_allocator.ledger import (
    rounded_money_posting,
)
from backend.app.services.pac_allocator.models import (
    Checkpoint,
    DecisionFamily,
    ExactAccountingEvaluation,
    ExactAssetEvaluation,
    ExactBrokerLedgerEvaluation,
    ExactCashTargetEvaluation,
    ExactObjectiveCode,
    ExactOrderRoute,
    ExactOtherCashEvaluation,
    ExactPlannerScenario,
    ExactPolicyView,
    ExactTargetFidelity,
    check_budget,
)
from backend.app.services.pac_allocator.numeric import (
    ExactRatio,
    calculate_fx_credit,
)

_EXACT_ZERO = ExactRatio(0)
_EXACT_ONE = ExactRatio(1)


@dataclass(frozen=True, slots=True)
class _ConstraintFact:
    value: ExactRatio
    lower_bound: ExactRatio | None
    upper_bound: ExactRatio | None
    satisfied: bool


def _bool_fact(satisfied: bool) -> _ConstraintFact:
    return _ConstraintFact(
        value=_EXACT_ONE if satisfied else _EXACT_ZERO,
        lower_bound=_EXACT_ONE,
        upper_bound=_EXACT_ONE,
        satisfied=satisfied,
    )


def _constraint_id(code: str, key: str) -> str:
    return f"constraint:{code.lower()}:{key}"


def _minimum_value(route: ExactOrderRoute, field: str) -> ExactRatio:
    minimum = getattr(route, field)
    return minimum.value


def _funding_constraint_facts(
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    quanta: Mapping[str, int],
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    facts: dict[str, _ConstraintFact] = {}
    for cash in scenario.existing_cash:
        check_budget(checkpoint)
        facts[
            _constraint_id(
                "SELECTED_WITHIN_AVAILABLE",
                f"existing_cash:{cash.cash_id}",
            )
        ] = _ConstraintFact(
            value=cash.selected.amount,
            lower_bound=_EXACT_ZERO,
            upper_bound=cash.available.amount,
            satisfied=cash.selected.amount <= cash.available.amount,
        )
    for source in state.funding_sources:
        check_budget(checkpoint)
        key = f"{source.source_kind}:{source.source_id}"
        facts[_constraint_id("FUNDING_WITHIN_SELECTED", key)] = _ConstraintFact(
            value=source.transferred,
            lower_bound=_EXACT_ZERO,
            upper_bound=source.selected,
            satisfied=source.transferred <= source.selected,
        )
        conservation_delta = source.selected - source.transferred - source.remaining
        facts[_constraint_id("FUNDING_SOURCE_CONSERVATION", key)] = _ConstraintFact(
            value=conservation_delta,
            lower_bound=_EXACT_ZERO,
            upper_bound=_EXACT_ZERO,
            satisfied=conservation_delta == _EXACT_ZERO,
        )
    for route in scenario.funding_routes:
        check_budget(checkpoint)
        decision_id = exact_decision_id(
            "funding_transfer",
            route.route_id,
        )
        amount = index.currency_quantum[route.currency] * quanta[decision_id]
        source_broker_id = source_broker(
            index,
            route.source_kind,
            route.source_id,
        )
        self_transfer = source_broker_id is not None and source_broker_id == route.broker_id
        facts[_constraint_id("NO_SELF_TRANSFER", route.route_id)] = _ConstraintFact(
            value=amount if self_transfer else _EXACT_ZERO,
            lower_bound=_EXACT_ZERO,
            upper_bound=_EXACT_ZERO,
            satisfied=not self_transfer or amount == _EXACT_ZERO,
        )
    source_conservation = all(item.selected == item.transferred + item.remaining for item in state.funding_sources)
    facts[_constraint_id("NO_DOUBLE_COUNT", "global")] = _bool_fact(source_conservation)
    return facts


def _fx_constraint_facts(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    state: EconomicState,
    ledger_rows: Mapping[
        tuple[str, str],
        ExactBrokerLedgerEvaluation,
    ],
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    facts: dict[str, _ConstraintFact] = {}
    fx_actions = {item.decision_id: item for item in state.fx}
    for spec in fx_decision_specs(scenario, index, checkpoint):
        check_budget(checkpoint)
        currency, quote_currency, key = spec.source_currency, spec.destination_currency, spec.key
        action = fx_actions.get(spec.decision_id)
        source_debit = action.source_debit if action is not None else _EXACT_ZERO
        exact_credit = action.exact_destination_credit if action is not None else _EXACT_ZERO
        posted_credit = action.posted_destination_credit if action is not None else _EXACT_ZERO
        approved_rate = fx_rate(index.fx_rate_by_pair, currency, quote_currency)
        expected_exact = calculate_fx_credit(
            source_debit=source_debit,
            approved_rate=approved_rate,
            spread=scenario.fx_spread_rate,
            source_valuation_rate=valuation_rate_of(index, currency),
            destination_valuation_rate=valuation_rate_of(index, quote_currency),
        )
        expected_posted = (
            rounded_money_posting(
                posting_id="constraint-only",
                family="fx_credit",
                broker_id=spec.broker_id,
                currency=quote_currency,
                exact_amount=expected_exact,
                quantum=index.currency_quantum[quote_currency],
            ).posted_amount
            if expected_exact != _EXACT_ZERO
            else _EXACT_ZERO
        )
        coupling_delta = posted_credit - expected_posted
        facts[_constraint_id("FX_DEBIT_CREDIT_COUPLED", key)] = _ConstraintFact(
            value=coupling_delta,
            lower_bound=_EXACT_ZERO,
            upper_bound=_EXACT_ZERO,
            satisfied=(exact_credit == expected_exact and coupling_delta == _EXACT_ZERO),
        )
        facts[_constraint_id("FX_CREDIT_POSITIVE", key)] = _ConstraintFact(
            value=posted_credit,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=(action is None or posted_credit > _EXACT_ZERO),
        )
        native_quantized = is_quantum_multiple(
            source_debit,
            index.currency_quantum[currency],
        )
        facts[_constraint_id("FX_NATIVE_QUANTUM", key)] = _ConstraintFact(
            value=source_debit,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=native_quantized,
        )
        source_ledger = ledger_rows[(spec.broker_id, currency)]
        facts[_constraint_id("FX_SOURCE_CASH", key)] = _ConstraintFact(
            value=source_ledger.final_spendable,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=source_ledger.final_spendable >= _EXACT_ZERO,
        )
    return facts


def _fx_relay_constraint_facts(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    """V7: on a Broker a currency that receives a conversion does not give one (``FX_NO_RELAY``).

    The fact counts the sides in use, 0 to 2: some conversion into the currency, some conversion out of it. A relay, one of each,
    burns cash and no optimum needs it: the planning rate never beats the triangle, credits are floored, and a buy is never paid
    through a chain. Converting back and forth in one pair is the shortest relay.
    """
    active = {item.decision_id for item in state.fx if item.quanta > 0}
    facts: dict[str, _ConstraintFact] = {}
    for group in fx_relay_groups(fx_decision_specs(scenario, index, checkpoint)):
        check_budget(checkpoint)
        sides = ExactRatio(sum(1 for side in (group.receiving, group.giving) if any(spec.decision_id in active for spec in side)))
        facts[_constraint_id("FX_NO_RELAY", group.key)] = _ConstraintFact(value=sides, lower_bound=_EXACT_ZERO, upper_bound=ExactRatio(1), satisfied=sides <= ExactRatio(1))
    return facts


def _transfer_relay_constraint_facts(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    quanta: Mapping[str, int],
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    """The Rebalancer's cash rule (lot CR of project 67): in one currency, a Broker that receives a conversion or a transfer
    sends no transfer (``TRANSFER_NO_RELAY``, ``reachability.TransferRelayGroup``).

    The fact counts the sides in use, 0 to 2, as ``FX_NO_RELAY``'s. A plan that breaks it may still end with every balance
    positive, but cash goes round: on G5, Broker 1 changed more euros than it held and sent the dollars away, Broker 2 changed
    them back and returned the euros, and no order of the steps could pay it.
    """
    facts: dict[str, _ConstraintFact] = {}
    if scenario.product != "rebalancer":
        return facts
    for group in transfer_relay_groups(scenario, fx_decision_specs(scenario, index, checkpoint)):
        check_budget(checkpoint)
        sides = ExactRatio(sum(1 for side in (group.receiving, group.giving) if any(quanta[decision_id] > 0 for decision_id in side)))
        facts[_constraint_id("TRANSFER_NO_RELAY", group.key)] = _ConstraintFact(value=sides, lower_bound=_EXACT_ZERO, upper_bound=ExactRatio(1), satisfied=sides <= ExactRatio(1))
    return facts


def _opposite_lane_constraint_facts(*, scenario: ExactPlannerScenario, quanta: Mapping[str, int], checkpoint: Checkpoint | None) -> dict[str, _ConstraintFact]:
    """C3 of SLIP (project 67, SLIP-0 §4.5): of two opposite routes between the same two Brokers in one currency, a plan uses
    one at most (``FUNDING_NO_OPPOSITE_LANES``, ``reachability.opposite_lane_pairs``). The fact counts the routes of the pair
    in use, 0 to 2, as ``TRANSFER_NO_RELAY``'s counts sides."""
    facts: dict[str, _ConstraintFact] = {}
    for pair in opposite_lane_pairs(scenario):
        check_budget(checkpoint)
        used = ExactRatio(sum(1 for route_id in pair if quanta[exact_decision_id("funding_transfer", route_id)] > 0))
        facts[_constraint_id("FUNDING_NO_OPPOSITE_LANES", opposite_lane_key(pair))] = _ConstraintFact(value=used, lower_bound=_EXACT_ZERO, upper_bound=ExactRatio(1), satisfied=used <= ExactRatio(1))
    return facts


def _limit_constraint_facts(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    """V5 for every limited entry (A3), on limits resolved against ``fixed_reference``.

    The final value of an Asset is ``ExactAssetEvaluation.final_value``; of a cash cell, its final spendable cash valued in
    the valuation currency; of «all the cash», the cash with no target of its own. A violation is never a rounding deficit: the code is not among the four ``evaluator`` accepts for a
    top-up (D9). There is no cap on «uninvested» cash: fees a plan has to pay are not uninvested, and a cash maximum on a
    cell already says how much may be left in it.
    """
    facts: dict[str, _ConstraintFact] = {}
    resolved = resolve_scenario_limits(scenario, plan_reference(scenario, state.accounting))
    final_value = {item.asset_id: item.final_value for item in state.assets}
    final_cash = final_cash_by_cell(index, state.ledgers)
    for entry, bounds in resolved.by_entry.items():
        check_budget(checkpoint)
        value = state.other_cash.final_value if entry.kind == "other_cash" else final_value[entry.asset_id] if entry.kind == "asset" else final_cash[(entry.broker_id, entry.currency)]
        satisfied = (bounds.minimum is None or value >= bounds.minimum) and (bounds.maximum is None or value <= bounds.maximum)
        contradictory = bounds.minimum is not None and bounds.maximum is not None and bounds.minimum > bounds.maximum
        # A minimum above its maximum is refused before the calculation (``limits.check_minimum_above_maximum``); a replay that
        # meets one anyway reports it unsatisfiable, and publishes the minimum alone: a fact's bounds must be ordered.
        facts[_constraint_id("ENTRY_VALUE_WITHIN_LIMITS", entry.key)] = _ConstraintFact(
            value=value,
            lower_bound=bounds.minimum,
            upper_bound=None if contradictory else bounds.maximum,
            satisfied=satisfied and not contradictory,
        )
    return facts


def _idle_cash_constraint_facts(*, scenario: ExactPlannerScenario, index: ScenarioIndex, state: EconomicState, checkpoint: Checkpoint | None) -> dict[str, _ConstraintFact]:
    """``IDLE_CASH_KEPT``: what is left of the plan's money beside each group of idle cash, on the posted amounts, never below
    zero (``idle_cash``). Below, that much of a purchase was paid with cash that is not the plan's."""
    facts: dict[str, _ConstraintFact] = {}
    moved: dict[str, ExactRatio] = defaultdict(lambda: _EXACT_ZERO) | {item.route_id: item.amount for item in state.funding_transfers}
    paid = {item.route_id: item.posted_cash_amount + item.posted_fee for item in state.orders if item.side == "buy"}
    converted = {item.decision_id: item for item in state.fx}
    for group in idle_groups(scenario, index, checkpoint):
        check_budget(checkpoint)
        flows = [*group.own]
        flows += [(route.currency, moved[route.route_id]) for route in group.funding_in]
        flows += [(route.currency, -moved[route.route_id]) for route in group.funding_out]
        flows += [(item.currency, max(_EXACT_ZERO, sum((moved[route_id] for route_id in item.route_ids), _EXACT_ZERO) - item.idle)) for item in group.split]
        flows += [(index.assets[route.asset_id].quote.price.currency, -paid[route.route_id]) for route in group.buys if route.route_id in paid]
        flows += [(spec.destination_currency, converted[spec.decision_id].posted_destination_credit) for spec in group.fx_in if spec.decision_id in converted]
        flows += [(spec.source_currency, -converted[spec.decision_id].source_debit) for spec in group.fx_out if spec.decision_id in converted]
        left = sum((to_valuation(index, amount, currency) for currency, amount in flows), _EXACT_ZERO)
        facts[_constraint_id("IDLE_CASH_KEPT", group.key)] = _ConstraintFact(value=left, lower_bound=_EXACT_ZERO, upper_bound=None, satisfied=left >= _EXACT_ZERO)
    return facts


def _order_route_constraint_facts(
    *,
    route: ExactOrderRoute,
    index: ScenarioIndex,
    quanta: Mapping[str, int],
) -> dict[str, _ConstraintFact]:
    capability = index.capabilities[(route.broker_id, route.capability_id)]
    family: DecisionFamily = "buy_quantum" if route.side == "buy" else "sell_quantum"
    decision_quanta = quanta[exact_decision_id(family, route.route_id)]
    measure = capability.order_step * decision_quanta
    active = decision_quanta > 0
    active_floor = max(
        capability.order_step,
        _minimum_value(route, "minimum_if_active"),
    )
    prices = order_prices(index, route)
    price_order_safe = prices.mid_native <= prices.execution_native if route.side == "buy" else prices.execution_native <= prices.mid_native
    return {
        _constraint_id(
            "ORDER_QUANTIZED",
            route.route_id,
        ): _ConstraintFact(
            value=measure,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=is_quantum_multiple(
                measure,
                capability.order_step,
            ),
        ),
        _constraint_id(
            "ORDER_MIN_IF_ACTIVE",
            route.route_id,
        ): _ConstraintFact(
            value=measure,
            lower_bound=active_floor if active else _EXACT_ZERO,
            upper_bound=None,
            satisfied=not active or measure >= active_floor,
        ),
        _constraint_id("ORDER_CAP", route.route_id): _ConstraintFact(
            value=measure,
            lower_bound=_EXACT_ZERO,
            upper_bound=route.cap.value if route.cap is not None else None,
            satisfied=route.cap is None or measure <= route.cap.value,
        ),
        _constraint_id(
            "ORDER_SIDE_ALLOWED",
            route.route_id,
        ): _bool_fact((route.side == "buy" and family == "buy_quantum") or (route.side == "sell" and family == "sell_quantum")),
        _constraint_id(
            "NO_IMPLICIT_ROUTE",
            route.route_id,
        ): _bool_fact(True),
        _constraint_id(
            "FX_RATE_ORDER_SAFE",
            route.route_id,
        ): _bool_fact(price_order_safe),
    }


def _order_constraint_facts(
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    quanta: Mapping[str, int],
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    facts = {}
    actions = {item.route_id: item for item in state.orders}
    for route in scenario.order_routes:
        check_budget(checkpoint)
        facts.update(
            _order_route_constraint_facts(
                route=route,
                index=index,
                quanta=quanta,
            )
        )
        # An order that happens moves at least one minor unit: a purchase never comes for free, a sale never gives an Asset away.
        action = actions.get(route.route_id)
        posted_cash = action.posted_cash_amount if action is not None else _EXACT_ZERO
        facts[_constraint_id("BUY_DEBIT_POSITIVE" if route.side == "buy" else "SELL_CREDIT_POSITIVE", route.route_id)] = _ConstraintFact(
            value=posted_cash,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=(action is None or posted_cash > _EXACT_ZERO),
        )
    return facts


def _position_constraint_facts(
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    facts = {}
    ledger_rows = {(item.broker_id, item.currency): item for item in state.ledgers}
    for broker_id, currency in ledger_keys(scenario, index):
        check_budget(checkpoint)
        row = ledger_rows[(broker_id, currency)]
        key = f"{broker_id}:{currency}"
        facts[_constraint_id("SPENDABLE_CASH_NONNEGATIVE", key)] = _ConstraintFact(
            value=row.final_spendable,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=row.final_spendable >= _EXACT_ZERO,
        )
        physical_delta = row.final_physical - row.final_spendable - row.self_reserved_tax
        facts[_constraint_id("PHYSICAL_CASH_RECONCILED", key)] = _ConstraintFact(
            value=physical_delta,
            lower_bound=_EXACT_ZERO,
            upper_bound=_EXACT_ZERO,
            satisfied=physical_delta == _EXACT_ZERO,
        )
    for holding in state.holdings:
        check_budget(checkpoint)
        constraint_key = asset_broker_key(holding.asset_id, holding.broker_id)
        facts[
            _constraint_id(
                "FINAL_QUANTITY_NONNEGATIVE",
                constraint_key,
            )
        ] = _ConstraintFact(
            value=holding.final_quantity,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=holding.final_quantity >= _EXACT_ZERO,
        )
        facts[_constraint_id("SELL_WITHIN_INVENTORY", constraint_key)] = _ConstraintFact(
            value=holding.sell_quantity,
            lower_bound=_EXACT_ZERO,
            upper_bound=holding.initial_quantity,
            satisfied=holding.sell_quantity <= holding.initial_quantity,
        )
    asset_rows = {item.asset_id: item for item in state.assets}
    for asset in scenario.assets:
        check_budget(checkpoint)
        result = asset_rows[asset.asset_id]
        buy_active = any(order.asset_id == asset.asset_id and order.side == "buy" for order in state.orders)
        sell_active = any(order.asset_id == asset.asset_id and order.side == "sell" for order in state.orders)
        facts[
            _constraint_id(
                "FINAL_VALUE_NONNEGATIVE",
                asset.asset_id,
            )
        ] = _ConstraintFact(
            value=result.final_value,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=result.final_value >= _EXACT_ZERO,
        )
        facts[
            _constraint_id(
                "NO_ASSET_BUY_AND_SELL",
                asset.asset_id,
            )
        ] = _bool_fact(not (buy_active and sell_active))
    return facts


def _tax_constraint_facts(*, scenario: ExactPlannerScenario, index: ScenarioIndex, quanta: Mapping[str, int], state: EconomicState, checkpoint: Checkpoint | None) -> dict[str, _ConstraintFact]:
    """The two rules of a tax several cells can pay (``references._tax_constraint_refs``), on the plan's own sales."""
    facts: dict[str, _ConstraintFact] = {}
    lines = tax_lines(scenario, index)
    shared = [charge for charge in lines.charges if charge.shares]
    if not shared:
        return facts
    taxes = plan_taxes(index, lines, state.orders)
    for charge in shared:
        check_budget(checkpoint)
        paid = {share.decision_id: to_valuation(index, index.currency_quantum[share.currency] * quanta[share.decision_id], share.currency) for share in charge.shares}
        least, most = share_limits(index, charge, taxes)
        total = sum(paid.values(), _EXACT_ZERO)
        facts[_constraint_id("TAX_SHARES_COVER", charge.key)] = _ConstraintFact(value=total, lower_bound=least, upper_bound=most, satisfied=least <= total <= most)
        if charge.withheld:
            for share in charge.shares:
                limit = own_gains_limit(index, charge, share, taxes)
                value = paid[share.decision_id]
                facts[_constraint_id("TAX_SHARE_WITHIN_GAINS", share.decision_id)] = _ConstraintFact(value=value, lower_bound=_EXACT_ZERO, upper_bound=limit, satisfied=value <= limit)
    return facts


def _global_constraint_facts(  # noqa: C901 — flat sequential global facts, each scan threaded with an explicit checkpoint budget check
    scenario: ExactPlannerScenario,
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    facts = {
        _constraint_id(
            "ROUTE_DECLARED",
            "global",
        ): _bool_fact(True)
    }
    asset_reconciliation = True
    for item in state.assets:
        check_budget(checkpoint)
        if item.final_value != item.current_value + item.buy_mid_value - item.sell_mid_value:
            asset_reconciliation = False
    facts[_constraint_id("COST_NOT_INVESTMENT", "global")] = _bool_fact(asset_reconciliation)
    expected_sell_postings: set[str] = set()
    for order in state.orders:
        check_budget(checkpoint)
        if order.side == "sell" and order.exact_cash_amount != _EXACT_ZERO:
            expected_sell_postings.add(f"gross-sell-credit:{order.route_id}")
    posting_ids: list[str] = []
    actual_sell_postings: set[str] = set()
    for item in state.postings:
        check_budget(checkpoint)
        posting_ids.append(item.posting_id)
        if item.family == "gross_sell_credit":
            actual_sell_postings.add(item.posting_id)
    sell_posted_once = len(posting_ids) == len(set(posting_ids)) and expected_sell_postings == actual_sell_postings
    facts[_constraint_id("SELL_POSTED_ONCE", "global")] = _bool_fact(sell_posted_once)
    rounding_within = abs(state.accounting.rounding_adjustment) <= state.accounting.rounding_bound and uninvested_reference(scenario, state.accounting) >= -state.accounting.rounding_bound
    facts[_constraint_id("ROUNDING_BOUND", "global")] = _ConstraintFact(
        value=abs(state.accounting.rounding_adjustment),
        lower_bound=_EXACT_ZERO,
        upper_bound=state.accounting.rounding_bound,
        satisfied=rounding_within,
    )
    facts[_constraint_id("ACCOUNTING_IDENTITY", "global")] = _ConstraintFact(
        value=state.accounting.identity_delta,
        lower_bound=_EXACT_ZERO,
        upper_bound=_EXACT_ZERO,
        satisfied=(state.accounting.identity_delta == _EXACT_ZERO),
    )
    no_short_or_leverage = True
    for row in state.ledgers:
        check_budget(checkpoint)
        if row.final_spendable < _EXACT_ZERO:
            no_short_or_leverage = False
    for row in state.holdings:
        check_budget(checkpoint)
        if row.final_quantity < _EXACT_ZERO:
            no_short_or_leverage = False
    facts[_constraint_id("NO_SHORT_OR_LEVERAGE", "global")] = _bool_fact(no_short_or_leverage)
    if scenario.product == "rebalancer":
        # Only a portfolio to rebalance is required (specifica §15 n. 14): with a target on cash a plan may end all in cash.
        facts[_constraint_id("REBALANCER_NONEMPTY", "global")] = _ConstraintFact(
            value=state.accounting.current_invested,
            lower_bound=_EXACT_ZERO,
            upper_bound=None,
            satisfied=state.accounting.current_invested > _EXACT_ZERO,
        )
    return facts


def constraint_facts(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    quanta: Mapping[str, int],
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[str, _ConstraintFact]:
    facts = _funding_constraint_facts(
        scenario,
        index,
        quanta,
        state,
        checkpoint,
    )
    ledger_rows = {(item.broker_id, item.currency): item for item in state.ledgers}
    facts.update(
        _fx_constraint_facts(
            scenario=scenario,
            index=index,
            state=state,
            ledger_rows=ledger_rows,
            checkpoint=checkpoint,
        )
    )
    facts.update(_fx_relay_constraint_facts(scenario=scenario, index=index, state=state, checkpoint=checkpoint))
    facts.update(_transfer_relay_constraint_facts(scenario=scenario, index=index, quanta=quanta, checkpoint=checkpoint))
    facts.update(_opposite_lane_constraint_facts(scenario=scenario, quanta=quanta, checkpoint=checkpoint))
    facts.update(_limit_constraint_facts(scenario=scenario, index=index, state=state, checkpoint=checkpoint))
    facts.update(_idle_cash_constraint_facts(scenario=scenario, index=index, state=state, checkpoint=checkpoint))
    facts.update(
        _order_constraint_facts(
            scenario,
            index,
            quanta,
            state,
            checkpoint,
        )
    )
    facts.update(
        _position_constraint_facts(
            scenario,
            index,
            state,
            checkpoint,
        )
    )
    facts.update(_tax_constraint_facts(scenario=scenario, index=index, quanta=quanta, state=state, checkpoint=checkpoint))
    facts.update(_global_constraint_facts(scenario, state, checkpoint))
    return facts


def rebalancer_score(
    fidelity: ExactTargetFidelity | None,
    assets: tuple[ExactAssetEvaluation, ...],
    cash_targets: tuple[ExactCashTargetEvaluation, ...],
    accounting: ExactAccountingEvaluation,
    *,
    costs: ExactRatio,
    reference: ExactRatio,
    other_cash: ExactOtherCashEvaluation | None = None,
) -> dict[ExactObjectiveCode, ExactRatio]:
    """The Rebalancer's objectives (specifica §6), in exact arithmetic: the one place they are computed, read by the replay's
    objectives and by the report's score (B3 of project 67).

    ``D``: the squared distance of the final portfolio from the targets ``w · F``, over every Asset, every cash cell with a
    target, and the uninvested ``N`` (target zero), which holds the money lost: wasting it never shortens ``D``
    (``rebalancer_score_of``).
    ``C = F − W``, the money lost. ``J = λ·D/F + C`` for a weighted fidelity. A scenario worth nothing (``F = 0``) has no
    distance to scale: ``J = C``, and ``REBALANCER_NONEMPTY`` refuses the plan anyway.

    Lot SLIP: ``D`` is scaled by ``reference``, ``R`` (``limits.plan_reference``), which is ``F`` in the Rebalancer; ``costs``
    is the part of the money lost the base paid (``limits.plan_costs``). ``other_cash`` is «all the cash», whose target the
    cash left is measured from.
    """
    return rebalancer_score_of(
        fidelity,
        tuple(item.residual for item in assets),
        tuple(row.residual for row in cash_targets),
        uninvested=accounting.uninvested,
        costs=costs,
        wealth_loss=accounting.wealth_loss,
        reference=reference,
        other_target=_EXACT_ZERO if other_cash is None else other_cash.target_value,
    )


def rebalancer_score_of(
    fidelity: ExactTargetFidelity | None,
    asset_residuals: tuple[ExactRatio, ...],
    cash_residuals: tuple[ExactRatio, ...],
    *,
    uninvested: ExactRatio,
    costs: ExactRatio,
    wealth_loss: ExactRatio,
    reference: ExactRatio,
    other_target: ExactRatio = _EXACT_ZERO,
) -> dict[ExactObjectiveCode, ExactRatio]:
    """``rebalancer_score``'s formula on its plain parts: the residuals of the items, ``N``, ``C``, ``F − W``, ``R`` and the target of «all the cash». Also
    read by the value «as the solver sees it» (``evaluation.solver_view``, row 6 of lot CR), on the same parts with continuous
    cash."""
    distance = sum((item.square() for item in asset_residuals), _EXACT_ZERO) + _cash_distance(cash_residuals, uninvested, costs, other_target)
    score = wealth_loss
    if fidelity is not None and fidelity.kind == "weighted" and reference > _EXACT_ZERO:
        score += fidelity.distance_weight * distance / reference
    return {"target_distance": distance, "wealth_loss": wealth_loss, "plan_score": score}


def _cash_distance(cash_residuals: tuple[ExactRatio, ...], uninvested: ExactRatio, costs: ExactRatio, other_target: ExactRatio = _EXACT_ZERO) -> ExactRatio:
    """The cash part of ``D`` (release 1.5, plan §9.60): the money lost counts as if it were still in a cash, the one where it
    weighs most, so no plan comes nearer by paying a cost.

    ``uninvested`` holds the money lost beside the cash left: ``N² + Σe²`` counts it there. With a cash above its target that
    is too little: a fee paid from it took money from where it was in excess and put it where it weighed less. So ``D`` is the
    largest among the ways of giving ``costs`` back: to the cash left, to a cash with a target, or to none. Whoever loses more
    has more ways, the earlier ones included, so ``D`` never goes down; a largest among convex functions is convex, so SCIP
    can still prove it (``objectives._rebalancer_parts``). With no cash with a target it is ``N²``.

    ``other_target`` is the target ``G`` of «all the cash»: the cash left is measured from it (plan §9.57). Alone, that gives
    the square of ``max(N − G, G − H)``, ``H`` the cash left: money lost counts as cash that is missing.
    """
    if not cash_residuals and other_target == _EXACT_ZERO:
        return uninvested.square()
    uninvested -= other_target
    left = uninvested - costs
    squares = sum((item.square() for item in cash_residuals), _EXACT_ZERO)
    ways = [squares + left.square(), squares + uninvested.square()]
    ways += [squares - item.square() + (item + costs).square() + left.square() for item in cash_residuals]
    return max(ways)


def _operation_count(view: ExactPolicyView, quanta: Mapping[str, int], state: EconomicState) -> ExactRatio:
    """The first tie-break of the Rebalancer (specifica §6.4): every operation of the plan, each counted once.

    Orders and deposits by their rows (the replay posts only nonzero ones); conversions by their decisions, since a conversion
    row can exist at zero. Transfers by the cash rule's balances (lot CR of project 67, specification §16.3): per currency, the
    Broker cells whose transfers do not cancel out, less one. It is the model's count (``objectives.build_operation_count_stage``)
    and, with up to three Brokers, the number of transfers the plan lists; from four Brokers, when two groups of cells balance
    each other exactly, the plan lists one transfer less (§16.9 n. 6). Counted the same way on both sides, the stage's bounds
    never contradict the plan's exact value.
    """
    conversions = sum(1 for item in view.decisions if item.family == "fx_debit" and quanta[item.decision_id] > 0)
    nets: dict[tuple[str, str], int] = defaultdict(int)
    for item in view.decisions:
        if item.family != "broker_transfer" or quanta[item.decision_id] == 0:
            continue
        refs = {ref.kind: ref.entity_id for ref in item.entity_refs}
        nets[(refs["source_broker"], refs["currency"])] -= quanta[item.decision_id]
        nets[(refs["destination_broker"], refs["currency"])] += quanta[item.decision_id]
    moving: dict[str, int] = defaultdict(int)
    for (_broker, currency), value in nets.items():
        moving[currency] += value != 0
    transfers = sum(max(count - 1, 0) for count in moving.values())
    return ExactRatio(len(state.orders) + len(state.funding_transfers) + conversions + transfers)


def objective_value_map(
    *,
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    view: ExactPolicyView,
    quanta: Mapping[str, int],
    state: EconomicState,
    checkpoint: Checkpoint | None,
) -> dict[ExactObjectiveCode, ExactRatio]:
    fixed_l2 = sum(
        (asset.residual.square() for asset in state.assets),
        _EXACT_ZERO,
    )
    active_order_rows = len(state.orders)
    active_buy_routes: dict[str, int] = defaultdict(int)
    for order in state.orders:
        check_budget(checkpoint)
        if order.side == "buy":
            active_buy_routes[order.asset_id] += 1
    split_asset_count = sum(count > 1 for count in active_buy_routes.values())

    route_priority = 0
    for transfer in state.funding_transfers:
        check_budget(checkpoint)
        route_priority += index.funding_routes[transfer.route_id].priority
    for order in state.orders:
        check_budget(checkpoint)
        route_priority += index.order_routes[order.route_id].priority

    values: dict[ExactObjectiveCode, ExactRatio] = {
        "fixed_l2": fixed_l2,
        "shortfall": state.accounting.shortfall,
        "explicit_cost": state.costs.explicit_cost,
        "split_asset_count": ExactRatio(split_asset_count),
        "active_order_rows": ExactRatio(active_order_rows),
        "route_priority": ExactRatio(route_priority),
    }
    # The common score (both Tools since SLIP of project 67); a PAC view kept only by the tests
    # (``min_fragmentation``) has no fidelity and reads none of it.
    if scenario.target_fidelity is not None:
        values |= rebalancer_score(scenario.target_fidelity, state.assets, state.cash_targets, state.accounting, costs=plan_costs(scenario, state.accounting), reference=plan_reference(scenario, state.accounting), other_cash=state.other_cash)
        values["operation_count"] = _operation_count(view, quanta, state)
    expected = {item.code for item in view.objectives}
    if "reserve_outside_sales" in expected:
        values["reserve_outside_sales"] = ExactRatio(reserve_outside_sales(index, tax_lines(scenario, index), state.orders, quanta))
    if not expected.issubset(values):
        raise ExactPolicyContractError("policy view contains an unsupported exact objective")
    return values
