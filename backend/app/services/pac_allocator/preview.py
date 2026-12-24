"""The scenario preview of both Tools (contract §11, decisioni-REB §11.2; B4 of project 67).

``preview_pac_allocation`` and ``preview_rebalancing`` read the request of ``plan`` with the engine's own normalizer and
exact arithmetic, and return the numbers the screen shows before the calculation (N1: the frontend computes none of them):

* the total of the plan: ``F`` for the Rebalancer, the PAC's fixed reference, the cash that can reach a purchase or a cash with a weight;
* the Rebalancer's target entries today, value and weight on ``F``;
* the Rebalancer's positions, each with its unrealized gain or the reason it has none (PN-PL of release 1.5). They are counted
  from the request, one by one, so they are in the answers that cannot count the rest too: the Assets step shows them long
  before targets and strategy make the draft whole;
* the λ of the three fidelity levels (``FIDELITY_LEVEL_WEIGHTS``, the normalizer's table), in both Tools since SLIP-C of
  project 67. The page computes the table «maximum acceptable cost» from them and the total (R1-F (b) of project 67): no
  number here depends on the request's target fidelity, so the page asks no preview when only the fidelity changes.

The other numbers come from the replay of the do-nothing plan (``evaluation.evaluator.evaluate_do_nothing``), the same exact
reading the planner publishes in a scenario basis. **No optimizer**: this module never imports the compiler, the solver or
SCIP, so it answers in milliseconds and stays importable where SCIP is not. A request that cannot be counted answers like
``plan`` does, with the normalizer's issues. Limits that contradict each other or the portfolio (the normalizer's three
cross checks) do not stop it: they make the plan ``invalid``, while the preview counts and names them in ``limit_problems``.
A cash weight the PAC refuses (``limits.check_weighted_cash``) does stop it: the total would count money the plan cannot place.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from decimal import Decimal

from backend.app.schemas.pac_allocator.preview import (
    FidelityLevelWeights,
    PacPreviewReadyResult,
    PlannerPreviewInvalidResult,
    PlannerPreviewNeedsInputResult,
    PlannerPreviewUnsupportedResult,
    PreviewAssetItem,
    PreviewCashItem,
    PreviewGainAvailable,
    PreviewGainUnavailable,
    PreviewOtherCashItem,
    PreviewPosition,
    RebalancerPreviewInvalidResult,
    RebalancerPreviewNeedsInputResult,
    RebalancerPreviewReadyResult,
    RebalancerPreviewUnsupportedResult,
)
from backend.app.schemas.pac_allocator.request import PacPlannerRequest, PlannerAssetInput, PlannerHoldingInput, RebalancerCostBasisInput, RebalancerPlannerRequest
from backend.app.schemas.pac_allocator.results import PlannerResultSnapshot
from backend.app.services.financial_math.returns import unrealized_gain
from backend.app.services.financial_math.valuation import price_per_unit
from backend.app.services.pac_allocator.evaluation.economics import initial_cash_by_cell
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_do_nothing
from backend.app.services.pac_allocator.evaluation.limits import plan_reference, zero_reference_share
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index, exact_scenario_fingerprint
from backend.app.services.pac_allocator.models import FIDELITY_LEVEL_WEIGHTS, Checkpoint, ExactEvaluation, ExactPlannerScenario, check_budget
from backend.app.services.pac_allocator.normalize import COUNTED_ANYWAY, PlannerV2NormalizationResult, normalize_pac_plan, normalize_rebalancer_plan
from backend.app.services.pac_allocator.normalize.fx import _FxRules
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.wire_numbers import WireNumberTooLargeError, ratio_to_exact_number, ratio_to_money

__all__ = ["preview_pac_allocation", "preview_rebalancing"]

_ZERO = ExactRatio(0)

_PAC_FAILURES = {"needs_input": PlannerPreviewNeedsInputResult, "invalid": PlannerPreviewInvalidResult, "unsupported": PlannerPreviewUnsupportedResult}
_REBALANCER_FAILURES = {"needs_input": RebalancerPreviewNeedsInputResult, "invalid": RebalancerPreviewInvalidResult, "unsupported": RebalancerPreviewUnsupportedResult}


def preview_pac_allocation(request: PacPlannerRequest, *, checkpoint: Checkpoint | None = None):
    """The PAC's preview: the cash the plan invests and the λ of the three fidelity levels, or the issues that keep it from
    being counted."""
    check_budget(checkpoint)
    normalized = normalize_pac_plan(request)
    scenario = _counted(normalized)
    if scenario is None:
        return _PAC_FAILURES[normalized.availability](**_failure_fields(normalized, request.snapshot.snapshot_id))
    accounting = _do_nothing(scenario, checkpoint).accounting
    return PacPreviewReadyResult(**_ready_fields(scenario, normalized), total=ratio_to_money(accounting.fixed_reference, scenario.valuation_currency), fidelity_level_weights=_level_weights())


def preview_rebalancing(request: RebalancerPlannerRequest, *, checkpoint: Checkpoint | None = None):
    """The Rebalancer's preview: ``F``, today's target entries on it and the λ of the three fidelity levels; or the issues
    that keep it from being counted. Either way, the unrealized gain of every position."""
    check_budget(checkpoint)
    positions = _positions(request)
    normalized = normalize_rebalancer_plan(request)
    scenario = _counted(normalized)
    if scenario is None:
        return _REBALANCER_FAILURES[normalized.availability](**_failure_fields(normalized, request.snapshot.snapshot_id), positions=positions)
    evaluation = _do_nothing(scenario, checkpoint)
    wealth = plan_reference(scenario, evaluation.accounting)
    return RebalancerPreviewReadyResult(**_ready_fields(scenario, normalized), total=ratio_to_money(wealth, scenario.valuation_currency), items=_items(scenario, evaluation, request), fidelity_level_weights=_level_weights(), positions=positions)


def _level_weights() -> FidelityLevelWeights:
    """The λ of the three fidelity levels, as the plan's normalizer reads them: the same in both Tools."""
    return FidelityLevelWeights(**{level: ratio_to_exact_number(weight) for level, weight in FIDELITY_LEVEL_WEIGHTS.items()})


def _counted(normalized: PlannerV2NormalizationResult) -> ExactPlannerScenario | None:
    """The scenario the preview counts on: the normalized one, or the one the limits' cross checks were found on (Q2: the
    plan refuses it, the preview counts and names them); none when the request cannot be counted."""
    if normalized.ready and normalized.normalized is not None:
        return normalized.normalized
    return normalized.counted


def _do_nothing(scenario: ExactPlannerScenario, checkpoint: Checkpoint | None) -> ExactEvaluation:
    evaluation = evaluate_do_nothing(scenario, build_exact_policy_view(scenario, purpose="primary"), checkpoint=checkpoint)
    if evaluation.accounting is None:
        raise ValueError("the preview requires a do-nothing replay that produced accounting")
    return evaluation


def _items(scenario: ExactPlannerScenario, evaluation: ExactEvaluation, request: RebalancerPlannerRequest) -> list:
    """Every target entry today, each on ``F``: the Assets' current values and the cash entries' selected cash, every cash
    entry of the request (one still at 0 % with no limit, which the scenario leaves out, included); and «other cash» (G5-2 of
    project 67): what of ``F`` no entry holds, the cash outside the entries and the contributions, zero when none is left.
    The items cover ``F`` whole.

    Where the request has «all the cash» (release 1.5) a cash entry at 0 % is inside it, as in the plan: it has no item of
    its own."""
    wealth = plan_reference(scenario, evaluation.accounting)
    currency = scenario.valuation_currency
    before = initial_cash_by_cell(build_scenario_index(scenario), evaluation.ledgers)
    items: list = [PreviewAssetItem(kind="asset", asset_id=row.asset_id, value=ratio_to_money(row.current_value, currency), weight=ratio_to_exact_number(zero_reference_share(row.current_value, wealth))) for row in evaluation.assets]
    held = sum((row.current_value for row in evaluation.assets), _ZERO)
    with_other = any(item.kind == "other_cash" for item in request.target_weights)
    for entry in (item for item in request.target_weights if item.kind == "cash" and not (with_other and _ratio(item.weight) == _ZERO)):
        value = before.get((entry.broker_id, entry.currency), _ZERO)
        held += value
        items.append(PreviewCashItem(kind="cash", broker_id=entry.broker_id, currency=entry.currency, value=ratio_to_money(value, currency), weight=ratio_to_exact_number(zero_reference_share(value, wealth))))
    other = wealth - held
    items.append(PreviewOtherCashItem(kind="other_cash", value=ratio_to_money(other, currency), weight=ratio_to_exact_number(zero_reference_share(other, wealth))))
    return items


def _ready_fields(scenario: ExactPlannerScenario, normalized: PlannerV2NormalizationResult) -> dict:
    """The fields of every ready preview; the limits' cross checks move from ``issues`` to ``limit_problems``."""
    limit_problems = list(normalized.limit_problems)
    return {
        "operation": "preview",
        "result_state": "preview_ready",
        "availability": "ready",
        "snapshot": PlannerResultSnapshot(snapshot_id=scenario.snapshot.snapshot_id, request_fingerprint=exact_scenario_fingerprint(scenario)),
        "valuation_currency": scenario.valuation_currency,
        # A target total not yet one (F3a step 8 of project 67) is the plan's refusal, not the preview's: the screen shows it.
        "issues": [issue for issue in normalized.issues if issue not in limit_problems and issue.code not in COUNTED_ANYWAY],
        "limit_problems": limit_problems,
    }


def _failure_fields(normalized: PlannerV2NormalizationResult, snapshot_id: str) -> dict:
    """The fields of every failure, like ``plan``'s: no exact scenario, so no fingerprint."""
    return {
        "operation": "preview",
        "result_state": f"preview_{normalized.availability}",
        "availability": normalized.availability,
        "snapshot": PlannerResultSnapshot(snapshot_id=snapshot_id, request_fingerprint=""),
        "issues": list(normalized.issues),
    }


def _positions(request: RebalancerPlannerRequest) -> list[PreviewPosition]:
    """The unrealized gain of every holding of the request, by ID (PN-PL of release 1.5). A draft never makes it raise: what
    keeps a row from being counted is that row's reason, and no other row depends on it."""
    repeated = {
        "holding": _repeated(item.holding_id for item in request.holdings),
        "asset": _repeated(item.asset_id for item in request.assets),
        "cost": _repeated(item.holding_id for item in request.tax.cost_bases),
    }
    asset_by_id = {item.asset_id: item for item in request.assets}
    cost_by_holding = {item.holding_id: item for item in request.tax.cost_bases}
    rates = _FxRules(request, ())  # the plan's own reading of the request's rates
    rows = []
    for holding in sorted(request.holdings, key=lambda item: item.holding_id):
        # Two rows under one ID: which one is meant is not ours to choose.
        ambiguous = holding.holding_id in repeated["holding"] or holding.asset_id in repeated["asset"] or holding.holding_id in repeated["cost"]
        gain = PreviewGainUnavailable(kind="unavailable", reason="allocation.duplicate_id") if ambiguous else _gain(holding, asset_by_id.get(holding.asset_id), cost_by_holding.get(holding.holding_id), rates)
        rows.append(PreviewPosition(holding_id=holding.holding_id, unrealized_gain=gain))
    return rows


def _repeated(ids: Iterable[str]) -> set[str]:
    return {item for item, count in Counter(ids).items() if count > 1}


def _gain(holding: PlannerHoldingInput, asset: PlannerAssetInput | None, cost: RebalancerCostBasisInput | None, rates: _FxRules) -> PreviewGainAvailable | PreviewGainUnavailable:
    """What selling ``holding`` today would gain, before fees and taxes: its value, as the plan counts it, less its cost. The
    checks run in the order the user can fix them: the Assets step's figures first, then the FX step's."""
    currency = rates.request.valuation_currency
    reason = _value_problem(holding, asset) or _cost_problem(cost, currency)
    if reason is not None:
        return PreviewGainUnavailable(kind="unavailable", reason=reason)
    rate = rates.fx_rate(asset.quote.currency, currency)
    if rate is None:
        return PreviewGainUnavailable(kind="unavailable", reason="allocation.fx_rate_missing")
    quantity = _ratio(holding.planning_quantity)
    value = quantity * price_per_unit(_ratio(asset.quote.amount), _ratio(asset.quote.quote_base_quantity)) * rate
    gain = unrealized_gain(value, quantity * _ratio(cost.average_unit_cost.amount))
    try:
        return PreviewGainAvailable(kind="available", value=ratio_to_money(gain, currency))
    except WireNumberTooLargeError:
        # Not logged: the error's message carries the figure.
        return PreviewGainUnavailable(kind="unavailable", reason="allocation.coefficient_envelope_unsupported")


def _ratio(text: str) -> ExactRatio:
    return ExactRatio.from_decimal(Decimal(text))


def _value_problem(holding: PlannerHoldingInput, asset: PlannerAssetInput | None) -> str | None:
    """The code of what keeps the position from having a value in its own currency, if anything does."""
    if asset is None:
        return "allocation.reference_not_found"
    if asset.quote is None:
        return "allocation.price_missing"
    if _ratio(asset.quote.amount) <= _ZERO:
        return "allocation.nonpositive_price"
    if _ratio(asset.quote.quote_base_quantity) <= _ZERO:
        return "allocation.invalid_quote_basis"
    return "allocation.planning_quantity_negative" if _ratio(holding.planning_quantity) < _ZERO else None


def _cost_problem(cost: RebalancerCostBasisInput | None, currency: str) -> str | None:
    """The code of what keeps the average cost from being read, if anything does."""
    if cost is None:
        return "allocation.wac_missing"
    if cost.average_unit_cost.currency != currency:
        # The contract gives costs in the valuation currency: one left in another is not converted at today's rate.
        return "allocation.currency_mismatch"
    return "portfolio_rebalancer.cost_basis_negative" if _ratio(cost.average_unit_cost.amount) < _ZERO else None
