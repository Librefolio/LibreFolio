"""The distance is written so that SCIP never expands a square into products (lot S1 of project 67).

Found on the G5 browser scenario (the consultant's diagnosis, journal ``67_rebalancer/notes/diagnosi-G5-soundness.md``): the
distance was written ``square ≥ (long sum)²``. SCIP expands such a row into pairwise products of integer variables, and its
cuts (cMIR, LCI) deduced at node 1 a false bound, «buy at least one unit of Asset 5 on Broker 1». Plans better than the one
published were excluded before the search, and the first stage could close «optimal» at a wrong value. The cure is one
auxiliary variable per residual, ``r = residual / √F``, and ``square ≥ r²``: the same function, no product, the score in
euros at scale 1.

The PAC keeps its own writing (``fixed_l2``, released in 1.3.0): rewritten the same way it lost the proof of its reference
case ``r-3x3`` and its node-1 incumbent got worse, and its sums are short (two or three variables per Asset). Whether to
harden it is a separate decision, with the A1 probe.

Three guards:
- the shape, on the compiled models: every quadratic row of the Rebalancer's distance squares exactly one variable, with no
  bilinear term (its score and the «Target first» chain);
- the behaviour, on the G5 request with the random seed that misled the search (shift 11), read at the solver: on the old
  model the first stage closed at 799.72 €, above a valid plan of the same scenario. That plan scores 796.70 € exactly: the as-is G5 plan
  found with Broker 1's purchases forbidden in the model, replayed against the full scenario
  (``67_rebalancer/notes/67-G5-diagnosis/result-as_is-broker1-buys-forbidden.json``). No bound may sit above it;
- the same, on large amounts traded in cents, three portfolios of the Rebalancer and three PACs (journal
  ``01_planner/notes/diagnosi-prova-falsa.md`` of release 1.5): a cMIR cut of SCIP's aggregation separator asked a yes/no
  variable for at least 1.001, so the root closed and the plan held was «optimal». The Rebalancer always runs without that
  separator, the PAC when its largest order counts ``solver.LARGE_ORDER_STEPS`` steps or more: a guard of its own holds both
  sides of that number. Two more Rebalancer cases are ordinary sales of a few thousand euros, each with a cause of its own: a
  square bounded by a line that lost its variable (``taxed-sale-balanced``, a guard of its own), and a relaxation valued
  above its optimum because the distance was too small a number (``sale-target-first``, ``objectives._DISTANCE_UNITS``). The
  PAC meets this last one on ordinary amounts too, and has a second proof for what the units leave
  (``test_pac_planner_second_proof.py``).
"""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

import pytest
from pyscipopt import SCIP_EVENTTYPE, Eventhdlr

from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER
from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate, rounding_top_ups
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision
from backend.app.services.pac_allocator.normalize import normalize_pac_plan, normalize_rebalancer_plan
from backend.app.services.pac_allocator.solver import _apply_engine_settings, solve_policy_program
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services._pac_synthetic_requests import asset_entry, cash_entry
from backend.test_scripts.test_services._reb_small_requests import request, selling

G5_REQUEST = Path(__file__).resolve().parents[1] / "fixtures" / "pac_allocator" / "rebalancer_plan_request.g5-browser.2-0-0.json"
# The exact score of a valid plan of the G5 scenario, «Balanced» (module docstring): no bound of the first stage may exceed it.
VALID_G5_PLAN_SCORE = Fraction("796.696628470523622586")


def _g5(fidelity: dict | None = None) -> dict:
    request = json.loads(G5_REQUEST.read_text())
    if fidelity is not None:
        request["target_fidelity"] = fidelity
    return request


def _rebalancer_model(request: dict):
    normalized = normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(request)).normalized
    return compile_policy_program(normalized, build_exact_policy_view(normalized)).model


def _quadratic_shapes(model) -> dict[str, tuple[int, int]]:
    """Every quadratic row of the model: its name → (bilinear terms, squared variables)."""
    shapes = {}
    for cons in model.getConss():
        if not cons.isNonlinear():
            continue
        bilinear, squares, _linear = model.getTermsQuadratic(cons)
        shapes[cons.name] = (len(bilinear), len(squares))
    return shapes


@pytest.mark.parametrize(
    "fidelity",
    [pytest.param(None, id="balanced"), pytest.param({"kind": "target_first"}, id="target-first")],
)
def test_every_square_of_the_rebalancer_distance_holds_one_variable(fidelity: dict | None) -> None:
    shapes = _quadratic_shapes(_rebalancer_model(_g5(fidelity)))
    distance = {name: shape for name, shape in shapes.items() if name.startswith("distance_epigraph:")}
    # Seven Assets, the uninvested row with the costs in it and without, two cash cells with a target without them and with them.
    assert len(distance) == 13
    assert {name: shape for name, shape in distance.items() if shape != (0, 1)} == {}


def test_the_seed_that_misled_the_search_no_longer_bounds_the_score_above_a_valid_plan() -> None:
    """Read at the solver, not through the planner: the subject is the first stage's bound, not the numbering of a plan."""
    normalized = normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(_g5())).normalized
    program = compile_policy_program(normalized, build_exact_policy_view(normalized))
    program.model.setParam("randomization/randomseedshift", 11)
    run = solve_policy_program(program, time_budget_seconds=6)
    stage = run.stages[0]
    assert stage.objective_code == "plan_score"
    assert stage.dual is not None
    dual = Fraction(stage.dual) / stage.scale
    # A lower bound above a valid plan is false. Its quadratic rows let the stage sit below the truth by its band, never above.
    assert dual <= VALID_G5_PLAN_SCORE, f"stage 1 bounds the score at {float(dual):.2f} €, above a valid plan of {float(VALID_G5_PLAN_SCORE):.2f} €"


WEIGHTS = {"asset-a": "0.5", "asset-b": "0.25", "asset-c": "0.25"}


def _in_cents(holdings: tuple[str, str, str], cash: str, *, sells: bool) -> dict:
    """Three Assets at 1 € a unit, traded in cents for 0.19 %, «Target first»: large amounts in the smallest steps."""
    payload = request("in-cents", holdings=dict(zip(WEIGHTS, holdings, strict=True)), cash=cash, weights=WEIGHTS, amount_step="0.01", fidelity={"kind": "target_first"})
    for fee in payload["brokers"][0]["fee_schedules"]:
        fee |= {"fixed_fee": {"amount": "0", "currency": "EUR"}, "rate": "0.0019"}
    return selling(payload, assets=tuple(WEIGHTS)) if sells else payload


def _small_sale(weights: tuple[str, str, str], holdings: tuple[str, str, str], cash: str, *, tax_rate: str, fidelity: dict) -> dict:
    """An ordinary portfolio of a few thousand euros, sold and bought in cents for 2 € and 0.19 %, every holding in gain."""
    by_asset = dict(zip(WEIGHTS, weights, strict=True))
    payload = request("small-sale", holdings=dict(zip(by_asset, holdings, strict=True)), cash=cash, weights=by_asset, amount_step="0.01", fidelity=fidelity)
    for fee in payload["brokers"][0]["fee_schedules"]:
        fee |= {"fixed_fee": {"amount": "2", "currency": "EUR"}, "rate": "0.0019"}
    return selling(payload, assets=tuple(by_asset), costs=dict.fromkeys(by_asset, "0.8"), tax_rate=tax_rate)


def _pac_in_cents(weights: tuple[str, str], deposits: tuple[str, str], *, rate: str, fidelity: dict) -> dict:
    """A PAC of two Assets at 0.01 € a unit, bought on one Broker for ``rate``, and a tenth of the money in cash on another."""
    entries = (*(asset_entry(asset, weight) for asset, weight in zip((pac.ETF_A, pac.ETF_B), weights, strict=True)), cash_entry("fineco", "EUR", weight="0.1"))
    payload = pac._request(*entries, deposits={"salary": dict(zip(("directa", "fineco"), deposits, strict=True))})
    payload["target_fidelity"] = fidelity
    for asset in payload["assets"]:
        asset["quote"]["amount"] = "0.01"
    for route in payload["order_routes"]:
        route["cap"]["quantity"] = "50000000"
        route["fee_schedule_id"] = "fee"
    directa = next(broker for broker in payload["brokers"] if broker["broker_id"] == "directa")
    directa["fee_schedules"] = [{"fee_schedule_id": "fee", "capability_id": "cap-directa", "side": "buy", "fixed_fee": {"amount": "0", "currency": "EUR"}, "rate": rate}]
    return payload


BALANCED = {"kind": "level", "level": "balanced"}


@pytest.mark.parametrize(
    ("payload", "seed", "valid_plan"),
    [
        pytest.param(
            _in_cents(("10000", "95000", "20000"), "617", sells=True),
            1,
            {"buy:route-buy-asset-a": 5272729, "buy:route-buy-asset-c": 1132285, "sell:route-sell-asset-b": 6367585},
            id="sales-10000-95000",
        ),
        pytest.param(
            _in_cents(("31000", "70001", "20000"), "617", sells=True),
            2,
            {"buy:route-buy-asset-a": 2975829, "buy:route-buy-asset-c": 1035349, "sell:route-sell-asset-b": 3964635},
            id="sales-31000-70001",
        ),
        pytest.param(
            _in_cents(("31000", "30001", "20000"), "50617", sells=False),
            1,
            {"buy:route-buy-asset-a": 3477693, "buy:route-buy-asset-b": 287159, "buy:route-buy-asset-c": 1287246},
            id="invest-only",
        ),
        pytest.param(
            _small_sale(("0.45", "0.23", "0.32"), ("640", "1787", "976"), "67", tax_rate="0.26", fidelity=BALANCED),
            5,
            {"buy:route-buy-asset-a": 86728, "buy:route-buy-asset-c": 8021, "sell:route-sell-asset-b": 93790},
            id="taxed-sale-balanced",
        ),
        pytest.param(
            _small_sale(("0.4", "0.17", "0.43"), ("4592", "722", "4045"), "90", tax_rate="0", fidelity={"kind": "target_first"}),
            8,
            {"buy:route-buy-asset-b": 88123, "buy:route-buy-asset-c": 1499, "sell:route-sell-asset-a": 81551},
            id="sale-target-first",
        ),
        pytest.param(
            _pac_in_cents(("0.35", "0.55"), ("97678", "9916"), rate="0.0025", fidelity={"kind": "target_first"}),
            1,
            {"buy:route-asset-1-buy": 3793873, "buy:route-asset-2-buy": 5945774, "funding:salary-to-directa": 9767800, "funding:salary-to-fineco": 991600},
            id="pac-target-first",
        ),
        pytest.param(
            _pac_in_cents(("0.35", "0.55"), ("97678", "9916"), rate="0.0025", fidelity=BALANCED),
            1,
            {"buy:route-asset-1-buy": 3789430, "buy:route-asset-2-buy": 5941365, "funding:salary-to-directa": 9767800, "funding:salary-to-fineco": 991600},
            id="pac-balanced",
        ),
        pytest.param(
            _pac_in_cents(("0.34", "0.56"), ("68550", "7150"), rate="0.0019", fidelity=BALANCED),
            1,
            {"buy:route-asset-1-buy": 2585381, "buy:route-asset-2-buy": 4250803, "funding:salary-to-directa": 6855000, "funding:salary-to-fineco": 715000},
            id="pac-balanced-smaller",
        ),
    ],
)
def test_no_cut_closes_the_first_stage_above_a_valid_plan(payload: dict, seed: int, valid_plan: dict[str, int]) -> None:
    """Each seed closed the first stage on a worse plan before its cure: by 320 to 157 000 €² under «Target first», by 0.13 and
    1.64 € of score in the two «Balanced» PACs; by 3.2 €² and 0.07 € in the two small sales.

    The bound may pass the plan by the stage's own ``band`` (about 0.5 €² for the distance), within which the engine compares
    its searches."""
    scenario = (normalize_pac_plan(PacPlannerRequest.model_validate(payload)) if "contributions" in payload else normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload))).normalized
    view = build_exact_policy_view(scenario)
    decisions = tuple(sorted((CandidateDecision(decision_id=access.decision_id, quanta=valid_plan.get(access.decision_id, 0)) for access in view.decisions), key=lambda decision: decision.decision_id))
    plan = evaluate_exact_candidate(scenario, view, CandidateActionVector(view_id=view.view_id, candidate_id="valid-plan", decisions=decisions))
    assert plan.candidate_valid
    rounding_top_ups(scenario, plan)  # raises when the plan could not be published

    program = compile_policy_program(scenario, view)
    band = Fraction(program.objective_stages[0].band) / program.objective_stages[0].scale
    stage = solve_policy_program(program, seed=seed, time_budget_seconds=1.5).stages[0]

    score = solver_view_objectives(scenario, view, plan)[stage.objective_code]
    assert stage.dual is not None
    dual = Fraction(stage.dual) / stage.scale
    assert dual <= Fraction(score.numerator, score.denominator) + band, f"the first stage bounds {stage.objective_code} at {float(dual):.2f}, above a valid plan of {float(score.numerator / score.denominator):.2f}"


AGGREGATION = "separating/aggregation/freq"


def _aggregation(scenario) -> tuple[int, int, int, list[str]]:
    """The largest order and the largest count of the model, the separator's frequency on it and what the run reports of it."""
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))
    counts = [(access.family, access.upper_quanta) for access in program.view.decisions]
    settings = _apply_engine_settings(program, 1.0, None)
    return max(count for family, count in counts if family == "buy_quantum"), max(count for _, count in counts), program.model.getParam(AGGREGATION), [setting.value for setting in settings if setting.name == AGGREGATION]


@pytest.mark.parametrize(
    ("deposit", "usd", "largest_order", "off"),
    [
        pytest.param("99999", False, 99_999, False, id="order-one-step-below"),
        pytest.param("100000", False, 100_000, True, id="order-at-the-threshold"),
        pytest.param("50000", True, 50_000, False, id="only-the-conversion-is-large"),
    ],
)
def test_the_pac_drops_the_separator_from_an_order_of_a_hundred_thousand_steps_up(deposit: str, usd: bool, largest_order: int, off: bool) -> None:
    """The largest order decides, at 1 € a unit here. The deposit and the conversion, in cents, count millions and do not weigh:
    five ETFs on two Brokers without fees, 3 000 € to deposit, took 9.2 s without the separator, 0.28 s with it."""
    cash = cash_entry("directa", "USD" if usd else "EUR", weight="0.1")
    payload = pac._request(asset_entry(pac.ETF_A, "0.9"), cash, deposits={"salary": {"directa": deposit}}, usd=usd)
    order, count, frequency, reported = _aggregation(normalize_pac_plan(PacPlannerRequest.model_validate(payload)).normalized)
    assert order == largest_order and count >= 5_000_000, "PREMISE"
    assert (frequency == -1, reported) == (off, ["-1"] if off else [])


def test_the_rebalancer_drops_the_separator_at_any_size() -> None:
    """Below the PAC's threshold it was never measured, and there it costs nothing: no threshold of its own."""
    payload = request("small", holdings={"asset-a": "10", "asset-b": "10", "asset-c": "10"}, cash="5", weights=WEIGHTS, fidelity=BALANCED)
    _order, count, frequency, reported = _aggregation(normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload)).normalized)
    assert count < 100_000, "PREMISE"
    assert (frequency, reported) == (-1, ["-1"])


class _Secants(Eventhdlr):
    """Counts the lines SCIP draws through two whole numbers."""

    def __init__(self) -> None:
        self.count = 0

    def eventinit(self) -> None:
        self.model.catchEvent(SCIP_EVENTTYPE.ROWADDEDSEPA, self)

    def eventexec(self, event) -> None:
        self.count += "convexsecant" in event.getRow().name


@pytest.mark.parametrize("fidelity", [pytest.param(BALANCED, id="balanced"), pytest.param({"kind": "target_first"}, id="target-first")])
def test_no_line_through_two_whole_numbers_bounds_a_square_of_the_rebalancer(fidelity: dict) -> None:
    """The line that lost its variable (``taxed-sale-balanced``) appeared in one search of ten: here none of its kind may be
    drawn, in a search that drew hundreds before. Each fidelity has a cure of its own (``solver._apply_engine_settings``)."""
    payload = _small_sale(("0.45", "0.23", "0.32"), ("640", "1787", "976"), "67", tax_rate="0.26", fidelity=fidelity)
    scenario = normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload)).normalized
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))
    secants = _Secants()
    program.model.includeEventhdlr(secants, "secants", "counts the convex handler's secants")
    run = solve_policy_program(program, seed=5, time_budget_seconds=1.5)
    assert run.stages[0].nodes > 0, "PREMISE"
    assert secants.count == 0


@pytest.mark.parametrize(("fidelity", "units"), [pytest.param(BALANCED, 1, id="balanced"), pytest.param({"kind": "target_first"}, 1000, id="target-first")])
def test_the_pac_takes_the_units_of_the_rebalancer_and_not_its_other_cures(fidelity: dict, units: int) -> None:
    """The PAC counts its «Target first» distance in thousandths, as the Rebalancer does, when its orders
    are large, as here. It keeps the convex handler and the
    residuals as they are: the mark was not measured on it, and a whole search without the handler loses proofs."""
    payload = _pac_in_cents(("0.34", "0.56"), ("68550", "7150"), rate="0.0019", fidelity=fidelity)
    program = compile_policy_program(scenario := normalize_pac_plan(PacPlannerRequest.model_validate(payload)).normalized, build_exact_policy_view(scenario))
    assert program.objective_stages[0].units == units
    secants = _Secants()
    program.model.includeEventhdlr(secants, "secants", "counts the convex handler's secants")
    solve_policy_program(program, seed=1, time_budget_seconds=1.5)
    assert program.model.getParam("nlhdlr/convex/enabled")
    assert secants.count > 0, "the residuals are still the orders: SCIP draws its lines through them"
