"""Orchestration tests for ``plan_pac_allocation`` (PAC planner v2).

This suite is the durable form of the Stage-5b smoke harness, driven from the
*same real wire fixture* (``_pac_request`` → ``pac_plan_request.min.2-0-0.json``)
and validated through ``PAC_PLAN_INPUT_ADAPTER`` before it ever reaches the
service. Variants are built with ``copy.deepcopy`` plus targeted edits, never
hand-rolled.

``planner.py`` is one service function with a single non-negotiable spine:

    normalize → build_exact_policy_view → compile → SCIP
              → evaluate_exact_candidate replay (**always**) → proof → report

SCIP is the only production search engine, and since D-X1 its own status is
the proof: ``proof.conclude_with_solver`` is the only reader of it. The replay
is unconditional and its verdict is authoritative: SCIP is never trusted to
report its own result. Every rounded posting is rounded against the plan at
its currency's minor unit — credits (FX credits, sale proceeds) floored, debits
(buys, fees, taxes) ceiled — and the model encodes the same rule, so rounding
never creates value and a natural plan never ends a pool short
(test_rounding_tie_*, test_rounding_direction_*). Top-ups stay as a safety
net: a candidate whose only violation is a rounding deficit within N minor
units per cash pool (N = the pool's postings that carry a quantum) is
published with its top-ups — one per negative pool, "this broker/currency
needs D more" (test_rounding_top_up_*). Any other rejection raises
``ExactReplayRejectedError``, which the Tool reports as
``execution_failed`` (test_replay_rejection_*); the one exception is a
refused plan the solver held for want of another, which is
``ready_no_incumbent`` (R1-A, ``test_pac_planner_cash_rule.py``). The
locked properties, each mapped to a test:

* **No-op is a first-class optimum, not "no exception".** The unmodified fixture
  has €5 against a €10 whole-unit price, so doing nothing *is* the proven
  optimum. Asserting ``ready_no_op`` **and** ``optimal_proven`` is what caught a
  real defect once (building a ``PacIncumbentSolution``, which needs ≥1 step,
  before testing for no-op) — the single most common real-world PAC case
  early in the month.
* **The wire-union revalidation is the real gate**: ``model_dump`` →
  ``PAC_PLAN_OUTPUT_ADAPTER.validate_python`` runs every schema validator.
* **An optimum is SCIP's own status.** Every stage finished ``optimal`` on the
  plan the replay accepted ⇒ ``optimal_proven`` from ``solver_status``, whose
  witness names the published objective stages in order. The evidence is always
  ``reported_floating``: SCIP runs on every ready result.
* **``ready_infeasible`` is SCIP's verdict on the first, still-global stage**:
  ``infeasibility_proven`` from ``solver_status``, one stage of evidence with no
  primal, dual or gap, and ``stop_reason="completed"`` — the search ended on a
  verdict, not on a limit.
* **A limit is never a proof**: a budget that stops SCIP before a stage closes
  is ``ready_no_incumbent`` / ``not_proven`` with a limit stop, and its
  unfinished stages report nothing they did not observe.
* **The exhaustive oracle is a test instrument**: production cannot import it
  and its old module path no longer resolves (test_exhaustive_oracle_is_test_only);
  a domain far too large to enumerate is planned without enumerating it
  (test_x1_*).
* **``plan_rebalancing`` sits beside ``plan_pac_allocation``** (B3 of project 67); neither is
  deliberately re-exported from the package ``__init__`` so P1 consumers
  do not drag SCIP in at import — pinned by a subprocess (item 9).
* **A Broker's conversion mode changes no figure** (R4.9): the same FX plan,
  planned with manual and with automatic conversions, publishes the same
  orders, ledger, costs and objectives; only the conversion's mode and step
  number differ, and an automatic conversion takes no step, so the orders
  follow the funding directly (test_conversion_mode_*).
* **How a request is written changes no figure** (contract compaction, plan
  §1/§3): omitting every default publishes the identical result, fingerprint
  included (test_omitting_the_defaults_*); the compact twin with no fee schedule
  buys what ``min`` buys (test_compact_twin_*); a rate-only schedule charges
  like its explicit EUR twin (test_rate_only_*). The last two may differ only in
  ``request_fingerprint``, by design.
* **A funding source in another currency plans, or is refused, but never
  fails** (FX conversion fix): USD funding for a EUR-quoted Asset converts at
  the reciprocal of the stored EUR/USD rate, so the EUR pool's rounding residual
  does not terminate; it is published as an ``exact_ratio`` and the plan stays
  ``optimal_proven`` (test_fx_usd_funding_*), while a residual that terminates
  is a ``finite_decimal`` (test_fx_eur_funding_*). A cross rate that, net of the
  spread, beats the triangle through the valuation currency is an FX arbitrage:
  an ``invalid`` result with ``allocation.fx_rate_inconsistent``
  (test_fx_incoherent_cross_rate_*), never a crash; the implied rate itself,
  and a spread that covers the gap, still plan (test_fx_coherent_cross_rate_*),
  and so does a cross rate above the triangle by less than its three stored
  rates can miss, which converts at the triangle
  (test_rounding_direction_cross_rate_*).

These are pure in-process tests (``isolation="pure"``) except the one deliberate
subprocess in ``test_scip_import_isolation_in_subprocess``: no server, no
database, no clock, no sleeps, no network. Exact domain values compare with
``==``; SCIP floats are never compared exactly. Candidate/stage counts are read
off the live result objects, never hardcoded.

A FIXED REGRESSION this suite guards: a schema-valid, provably infeasible
request (require ≥1 whole unit against €5) used to make ``plan_pac_allocation``
*raise* instead of returning a result, violating its own "never raises on a
planning outcome" contract. It now returns ``ready_infeasible``, proven by
SCIP's own status (test_forced_infeasible_*).
"""

from __future__ import annotations

import ast
import copy
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import textwrap
from dataclasses import replace
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from fractions import Fraction
from pathlib import Path
from typing import get_args

import pytest
from pydantic import ValidationError

from backend.app.schemas.pac_allocator.evidence import InfeasibilityProvenProof, ReportedFloatingSolverEvidence
from backend.app.schemas.pac_allocator.exact import exact_fraction
from backend.app.schemas.pac_allocator.preview import PAC_TOOL_INPUT_ADAPTER, PAC_TOOL_OUTPUT_ADAPTER, REBALANCER_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_OUTPUT_ADAPTER
from backend.app.schemas.pac_allocator.results import (
    PAC_PLAN_INPUT_ADAPTER,
    PAC_PLAN_OUTPUT_ADAPTER,
    REBALANCER_PLAN_INPUT_ADAPTER,
    REBALANCER_PLAN_OUTPUT_ADAPTER,
    PacPlannerInvalidResult,
    PacPlannerNeedsInputResult,
    PacPlannerReadyIncumbentResult,
    PacPlannerReadyInfeasibleResult,
    PacPlannerReadyNoIncumbentResult,
    PacPlannerReadyNoOpResult,
    PacPlannerUnsupportedResult,
    PlannerResultSnapshot,
)
from backend.app.schemas.tools import ToolPlatformPolicy
from backend.app.services.pac_allocator import planner, rebalancer_report, seed_runs, solver
from backend.app.services.pac_allocator.evaluation.errors import ExactEvaluatorError, ExactReplayRejectedError
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_do_nothing, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.models import ExactCashEntry, ExactLimit
from backend.app.services.pac_allocator.normalize import normalize_pac_plan
from backend.app.services.pac_allocator.numeric import ExactRatio as R
from backend.app.services.pac_allocator.planner import plan_pac_allocation, plan_rebalancing
from backend.app.services.tools.catalog import effective_operation
from backend.app.services.tools.executor import TOOL_PROGRESS_MESSAGE_CAP
from backend.app.services.tools.registry import ToolPluginRegistry
from backend.app.services.tools.wire import encode_json
from backend.test_scripts.test_schemas.test_pac_planner_schemas import _compact_pac_request, _fixture, _pac_request
from backend.test_scripts.test_services import _pac_reference_values as ref
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services._pac_fx_decisions import fx_id
from backend.test_scripts.test_services._pac_synthetic_requests import FX_TRIANGLE, V, amount_limit, asset_entry, cash_entry, fx_conversion_request, make, scaled

# The repository root: parents = [test_services, test_scripts, backend, <root>].
REPO_ROOT = Path(__file__).resolve().parents[3]


# --------------------------------------------------------------------------
# Request builders — a fresh dict every call (``_pac_request`` re-reads JSON),
# deepcopy + targeted edits, validated through the real input adapter.
# --------------------------------------------------------------------------
def _validated(payload: dict):
    return PAC_PLAN_INPUT_ADAPTER.validate_python(payload)


def _revalidate(result):
    """The real gate: dump to python and re-validate against the wire union."""
    return PAC_PLAN_OUTPUT_ADAPTER.validate_python(result.model_dump(mode="python"))


def _incumbent_payload(payload: dict | None = None) -> dict:
    """The no-op fixture (or ``payload``), but with enough cash (€50) to buy whole units.

    €50 against a €10 whole-unit price buys 5 units, so the proven optimum stops
    being "do nothing" and becomes a single BUY.
    """
    payload = _pac_request() if payload is None else payload
    for cash in payload["existing_cash"]:
        cash["available"]["amount"] = "50.00"
        cash["selected"]["amount"] = "50.00"
    # The min fixture ships no funding_routes; still raise any transfer_cap a
    # future variant might carry so raised cash can actually reach the broker.
    for route in payload.get("funding_routes", []):
        cap = route.get("transfer_cap")
        if isinstance(cap, dict) and cap.get("kind") == "amount":
            cap["amount"]["amount"] = "1000000.00"
    return payload


def _forced_min_payload() -> dict:
    """A provably-infeasible request: a minimum of EUR10 on the Asset against EUR20 of cash and a unit that costs EUR30.

    The sum check passes (10 <= 20) so the request normalizes cleanly: infeasibility is a *search* result, not a normalization
    error. No oracle runs in production: SCIP closes the first, still-global stage ``infeasible``, and that status is the
    proof. The Asset's minimum obliges the buy that the route's «required minimum» used to oblige (M19).
    """
    return _limited_request(asset_entry(_ASSET_ONE_ID, "1", minimum=amount_limit("10")), cash="20.00", unit_price="30.00")


def _empty_assets_payload() -> dict:
    payload = _pac_request()
    payload["assets"] = []
    del payload["exposure_labels"]
    return payload


def _duplicate_provenance_payload() -> dict:
    payload = _pac_request()
    payload["provenance"].append(copy.deepcopy(payload["provenance"][0]))
    return payload


def _negative_cash_payload() -> dict:
    payload = _pac_request()
    for cash in payload["existing_cash"]:
        cash["available"]["amount"] = "-5.00"
        cash["selected"]["amount"] = "-5.00"
    return payload


_ASSET_ONE_ID = "asset-one"
_ASSET_ONE_ROUTE_ID = "route-asset-one-broker-one-buy"
_ASSET_TWO_ID = "asset-two"
_ASSET_TWO_ROUTE_ID = "route-asset-two-broker-one-buy"


def _two_etf_contribution_payload() -> dict:
    """Pure PAC, the X1 shape: no existing cash, one €100 contribution, two ETFs.

    The fixture's Asset repriced to €40 plus a copy at €60 on the same Broker,
    target 0.5/0.5, one BUY route each, and one funding route able to move the
    whole contribution to the Broker. The exact optimum is one whole unit of
    each: €40 + €60 spend the contribution exactly, and every other whole-unit
    mix lands further from the €50/€50 target.
    """
    payload = _pac_request()
    asset_one = next(row for row in payload["assets"] if row["asset_id"] == _ASSET_ONE_ID)
    asset_one["quote"]["amount"] = "40.00"
    asset_two = copy.deepcopy(asset_one)
    asset_two["asset_id"] = _ASSET_TWO_ID
    asset_two["identity"] = {"kind": "manual_asset", "name": "Synthetic Asset Two", "ticker": "SYN2", "asset_class": "etf"}
    asset_two["quote"]["amount"] = "60.00"
    payload["assets"].append(asset_two)

    route_one = next(row for row in payload["order_routes"] if row["route_id"] == _ASSET_ONE_ROUTE_ID)
    route_two = copy.deepcopy(route_one)
    route_two["route_id"] = _ASSET_TWO_ROUTE_ID
    route_two["asset_id"] = _ASSET_TWO_ID
    payload["order_routes"].append(route_two)

    payload["target_weights"] = [asset_entry(_ASSET_ONE_ID, "0.5"), asset_entry(_ASSET_TWO_ID, "0.5")]
    payload["existing_cash"] = []
    payload["contributions"] = [{"contribution_id": "contribution-one", "label": "Monthly", "amount": {"amount": "100.00", "currency": "EUR"}, "provenance_id": "prov-manual"}]
    payload["funding_routes"] = [
        {
            "funding_route_id": "funding-contribution-one-broker-one",
            "source": {"kind": "contribution", "contribution_id": "contribution-one"},
            "broker_id": "broker-one",
            "currency": "EUR",
            "priority": 1,
            "transfer_cap": {"amount": "100.00", "currency": "EUR"},
            "provenance_id": "prov-manual",
        }
    ]
    return payload


# --------------------------------------------------------------------------
# Fixtures — the two canonical ready results, computed once per module (pure,
# immutable pydantic models, safe to share read-only).
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def noop_result():
    return plan_pac_allocation(_validated(_pac_request()))


@pytest.fixture(scope="module")
def incumbent_result():
    return plan_pac_allocation(_validated(_incumbent_payload()))


@pytest.fixture(params=["no_op", "incumbent"])
def ready_result(request, noop_result, incumbent_result):
    """Every ready result the fixture can produce end-to-end, one at a time."""
    return {"no_op": noop_result, "incumbent": incumbent_result}[request.param]


# --------------------------------------------------------------------------
# Item 1 — the no-op-optimal fixture (a REQUIREMENT: state AND proof, not "no
# exception").
# --------------------------------------------------------------------------
def test_unmodified_fixture_is_no_op_optimal(noop_result):
    """€5 vs a €10 whole-unit price ⇒ doing nothing is the proven optimum.

    This asserts the *shape*, not merely the absence of an exception: a
    ``PacIncumbentSolution`` needs ≥1 order row, so building one before testing
    for no-op is the exact defect this case exists to catch.
    """
    assert isinstance(noop_result, PacPlannerReadyNoOpResult)
    assert noop_result.result_state == "ready_no_op"
    assert noop_result.outcome == "no_op"
    assert noop_result.proof.kind == "optimal_proven"
    # SCIP closed every stage optimal on the plan the replay accepted: its own
    # status is the proof (D-X1), so doing nothing is proven, not presumed.
    assert noop_result.proof.proof_source == "solver_status"

    solution = noop_result.primary_solution
    assert solution.validation == "decimal_verified"
    assert solution.order_rows == []
    assert solution.funding_actions == []
    assert solution.conversions == []
    _revalidate(noop_result)


# --------------------------------------------------------------------------
# Item 2 — incumbent path end-to-end.
# --------------------------------------------------------------------------
def test_incumbent_path_end_to_end(incumbent_result):
    """€50 buys 5 whole units ⇒ one BUY, €50 debited, decimal-verified."""
    assert isinstance(incumbent_result, PacPlannerReadyIncumbentResult)
    assert incumbent_result.result_state == "ready_incumbent"
    assert incumbent_result.outcome == "incumbent_found"

    solution = incumbent_result.primary_solution
    assert solution.validation == "decimal_verified"
    assert len(solution.order_rows) == 1

    order = solution.order_rows[0]
    assert order.cash_debit.currency == "EUR"
    assert Fraction(order.cash_debit.amount) == Fraction(50)
    _revalidate(incumbent_result)


# --------------------------------------------------------------------------
# Item 3 — wire-union revalidation for every ready result.
# --------------------------------------------------------------------------
def test_ready_output_revalidates_against_wire_union(ready_result):
    revalidated = _revalidate(ready_result)
    assert revalidated is not None
    assert revalidated.result_state == ready_result.result_state


# --------------------------------------------------------------------------
# Item 4 — the three failure availabilities, end-to-end and via the mapping.
# --------------------------------------------------------------------------
_FAILURES = [
    pytest.param(_empty_assets_payload, "needs_input", "missing", PacPlannerNeedsInputResult, id="needs_input"),
    pytest.param(_duplicate_provenance_payload, "invalid", "invalid", PacPlannerInvalidResult, id="invalid"),
    pytest.param(_negative_cash_payload, "unsupported", "unsupported", PacPlannerUnsupportedResult, id="unsupported"),
]


@pytest.mark.parametrize(("builder", "availability", "issue_kind", "result_type"), _FAILURES)
def test_failure_availabilities_end_to_end(builder, availability, issue_kind, result_type):
    """A failure is a *result*, never an exception, and always carries an issue."""
    result = plan_pac_allocation(_validated(builder()))
    assert isinstance(result, result_type)
    assert result.result_state == availability
    assert result.availability == availability
    assert len(result.issues) >= 1
    assert any(issue.kind == issue_kind and issue.severity == "error" for issue in result.issues)
    _revalidate(result)


@pytest.mark.parametrize(("builder", "availability", "issue_kind", "result_type"), _FAILURES)
def test_failure_results_do_not_use_the_snapshot_id_as_request_fingerprint(builder, availability, issue_kind, result_type):
    """§6, §10.2: a failure has no exact scenario, so it has no scenario fingerprint to carry. The field is empty; it is never the
    snapshot's own identifier, which says nothing about the request."""
    request = _validated(builder())

    result = plan_pac_allocation(request)

    assert isinstance(result, result_type)
    assert result.snapshot.snapshot_id == request.snapshot.snapshot_id
    assert result.snapshot.request_fingerprint == ""
    _revalidate(result)


@pytest.mark.parametrize(("builder", "availability", "issue_kind", "result_type"), _FAILURES)
def test_failure_result_mapping_is_direct(builder, availability, issue_kind, result_type):
    """``_failure_result`` maps each normalizer availability onto its wire type.

    Belt-and-suspenders for the end-to-end coverage above: it pins the mapping
    itself using the *real* issues the normalizer produced, so a future change
    to ``plan_pac_allocation``'s routing cannot silently mis-file a failure.
    """
    request = _validated(builder())
    outcome = normalize_pac_plan(request)
    assert outcome.availability == availability
    snapshot = PlannerResultSnapshot(snapshot_id=request.snapshot.snapshot_id, request_fingerprint="")

    result = planner._failure_result(outcome.availability, snapshot, list(outcome.issues))
    assert isinstance(result, result_type)
    assert result.result_state == availability
    assert len(result.issues) >= 1
    assert any(issue.kind == issue_kind and issue.severity == "error" for issue in result.issues)


# --------------------------------------------------------------------------
# Item 5 — the replay's verdict is authoritative (commit 5, QX1-b). Every
# posting is rounded against the plan (credits floored, debits ceiled) and the
# model encodes the same rule, so a natural plan is never short: a tie buys
# only what the cash covers. A candidate whose only violation is a rounding
# deficit within N minor units per cash pool is still published with its
# top-ups (the safety net, reached here through a seam); any other rejection
# raises ExactReplayRejectedError, never ready_no_incumbent. Asserted on the
# published wire result, never on the planner's internal path.
# --------------------------------------------------------------------------
_BROKER_ONE_ID = "broker-one"

# The conflict codes a pure rounding deficit leaves behind; any other is a rejection.
_TOP_UP_TOLERATED_CODES = frozenset({"FX_SOURCE_CASH", "NO_SHORT_OR_LEVERAGE", "ROUNDING_BOUND", "SPENDABLE_CASH_NONNEGATIVE"})

# currency -> (tie price, cash, cash plus one minor unit). Three whole units at
# the tie price cost exactly half a minor unit more than the cash, so their
# ceiled debit is one whole minor unit more: the cash alone buys two units
# (an exact debit), and the third needs the extra minor unit.
_ROUNDING_TIES = {
    "BHD": ("33.3335", "100.000", "100.001"),
    "EUR": ("33.335", "100.00", "100.01"),
    "JPY": ("333.5", "1000", "1001"),
}


def _tie_payload(currency: str, price: str, cash: str) -> dict:
    """The min fixture moved to ``currency``: a zero-fee whole-unit Asset at ``price``, ``cash`` on broker-one."""
    payload = _pac_request()
    payload["valuation_currency"] = currency
    asset = next(row for row in payload["assets"] if row["asset_id"] == _ASSET_ONE_ID)
    asset["quote"]["amount"] = price
    asset["quote"]["currency"] = currency
    broker = next(row for row in payload["brokers"] if row["broker_id"] == _BROKER_ONE_ID)
    for fee in broker["fee_schedules"]:
        fee["fixed_fee"]["currency"] = currency
        fee["variable_floor"]["currency"] = currency
        fee["variable_cap"]["amount"]["currency"] = currency
        fee["rate"] = "0"
    for row in payload["existing_cash"]:
        row["available"] = {"amount": cash, "currency": currency}
        row["selected"] = {"amount": cash, "currency": currency}
    return payload


def _plan_wire(payload: dict) -> dict:
    """Plan ``payload`` in the Tool's engine window, revalidate it, return the dumped wire result."""
    result = plan_pac_allocation(_validated(payload), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    _revalidate(result)
    return PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)


def _published_minor_unit(wire: dict, currency: str) -> Decimal:
    (row,) = [row for row in wire["catalogs"]["currencies"] if row["currency"] == currency]
    return Decimal(row["minor_unit"])


def _assert_units_bought(wire: dict, units: int) -> None:
    """The plan buys ``units`` whole units of asset-one on its one route, and nothing else."""
    order_rows = wire["primary_solution"]["order_rows"]
    bought = {(row["asset_id"], row["route_id"]): _order_summary(row) for row in order_rows}
    assert len(bought) == len(order_rows), f"more than one order row on one route: {order_rows}"
    assert bought == {(_ASSET_ONE_ID, _ASSET_ONE_ROUTE_ID): ("buy", "whole_quantity", Fraction(units), "asset_unit")}


def _broker_one_final_cash(wire: dict, currency: str) -> tuple[Decimal, Decimal]:
    (row,) = [row for row in wire["primary_solution"]["ledger_rows"] if (row["broker_id"], row["currency"]) == (_BROKER_ONE_ID, currency)]
    return Decimal(row["final_spendable"]), Decimal(row["final_physical"])


@pytest.mark.parametrize("currency", sorted(_ROUNDING_TIES))
def test_rounding_tie_buys_only_what_the_cash_covers(currency):
    """A tie buys two units, not three: a proven plan the cash covers, with no top-up.

    Three whole units cost exactly half a minor unit more than the cash. Rounded
    against the plan, their debit is ceiled to one whole minor unit more, and
    the model encodes the same ceiling, so SCIP stops at two units, whose debit
    is exact. The result is ``ready_incumbent`` / ``optimal_proven``, broker-one
    keeps the cash minus the two units' exact cost (read from the tie table and
    the published currency catalogue, never hard-coded), and
    ``rounding_top_ups`` is published and empty. Posted HALF_UP, the same tie
    bought three units one minor unit over the cash, a plan only a top-up could
    fund; the top-up is now a safety net (test_rounding_top_up_*).
    """
    price, cash, _ = _ROUNDING_TIES[currency]
    wire = _plan_wire(_tie_payload(currency, price, cash))
    minor = _published_minor_unit(wire, currency)
    assert 3 * Decimal(price) - Decimal(cash) == minor / 2, "the scenario must be a tie: exactly half a minor unit over the cash"
    assert (3 * Decimal(price)).quantize(minor, rounding=ROUND_CEILING) == Decimal(cash) + minor, "three units' ceiled debit must be one minor unit over the cash"
    two_units = 2 * Decimal(price)
    assert two_units == two_units.quantize(minor), "two units must cost a whole number of minor units: their debit is exact"

    assert (wire["result_state"], wire["outcome"], wire["stop_reason"]) == ("ready_incumbent", "incumbent_found", "completed")
    assert wire["proof"]["kind"] == "optimal_proven"
    _assert_units_bought(wire, 2)
    assert _broker_one_final_cash(wire, currency) == (Decimal(cash) - two_units, Decimal(cash) - two_units)

    assert "rounding_top_ups" in wire["primary_solution"], sorted(wire["primary_solution"])
    assert wire["primary_solution"]["rounding_top_ups"] == []


@pytest.mark.parametrize("currency", sorted(_ROUNDING_TIES))
def test_rounding_tie_with_one_more_minor_unit_needs_no_top_up(currency):
    """The counterfactual: one more minor unit of cash is exactly what the third unit lacks. The prudent model keeps one back
    for its debit, which rounds, and stops at two; the wide one is asked before the plan is called proven (plan §9.72 of
    release 1.5). So the plan buys three units, the pool at zero, with no top-up.
    """
    price, cash, one_more = _ROUNDING_TIES[currency]
    wire = _plan_wire(_tie_payload(currency, price, one_more))

    assert (wire["result_state"], wire["outcome"], wire["stop_reason"]) == ("ready_incumbent", "incumbent_found", "completed")
    assert wire["proof"]["kind"] == "optimal_proven"
    _assert_units_bought(wire, 3)
    minor = _published_minor_unit(wire, currency)
    assert Decimal(one_more) - Decimal(cash) == minor
    assert (3 * Decimal(price)).quantize(minor, rounding=ROUND_CEILING) == Decimal(one_more), "three units' ceiled debit must be all the cash"
    assert _broker_one_final_cash(wire, currency) == (Decimal(0), Decimal(0))

    assert "rounding_top_ups" in wire["primary_solution"], sorted(wire["primary_solution"])
    assert wire["primary_solution"]["rounding_top_ups"] == []


def test_rounding_top_up_covers_a_candidate_one_minor_unit_short(monkeypatch):
    """The safety net: a candidate one minor unit short is published with the one top-up that covers it.

    Rounded against the plan, a natural plan is never short (the EUR tie buys
    two units), so the top-up is reached through a seam:
    ``planner.solve_policy_program`` runs the real SCIP and hands the replay the
    same candidate (same view and candidate ids) with the route's buy decision
    set to the tie's three units; the replay, the classifier and the report stay
    real. The seam sets the quantity rather than adding to it, so the replay
    receives the same candidate whatever SCIP chose. The third unit is inside
    the view's box (verified, not assumed: outside it the replay would reject a
    contract failure, not publish a top-up). Its ceiled debit leaves broker-one
    exactly one EUR cent short over the pool's one quantum-carrying posting,
    the buy debit (the initial cash has none, a zero fee is not posted):
    N = 1 and D = one minor unit, within the rule. The result is a
    ``ready_incumbent`` buying three units, the pool at minus one minor unit,
    and one top-up naming the pool, the missing minor unit (read from the
    published currency catalogue), its one rounded posting and its valuation in
    the valuation currency. The proof is not pinned: what the planner proves
    about a candidate SCIP did not choose is not this test's subject.
    """
    price, cash, _ = _ROUNDING_TIES["EUR"]
    request = _validated(_tie_payload("EUR", price, cash))
    buy_id = exact_decision_id("buy_quantum", _ASSET_ONE_ROUTE_ID)
    tie_units = 3

    scenario = normalize_pac_plan(request).normalized
    (access,) = [access for access in build_exact_policy_view(scenario, purpose="primary").decisions if access.decision_id == buy_id]
    assert access.mode == "mutable"
    assert access.lower_quanta <= tie_units <= access.upper_quanta, f"the seam's {tie_units} units must lie inside the buy decision's box [{access.lower_quanta}, {access.upper_quanta}]"

    real_solve = planner.solve_policy_program
    scip_units = []

    def solve_and_buy_the_tie(*args, **kwargs):
        run = real_solve(*args, **kwargs)
        assert run.candidate is not None, "SCIP must hold a candidate for the seam to tamper with"
        scip_units.append({item.decision_id: item.quanta for item in run.candidate.decisions}[buy_id])
        candidate = replace(run.candidate, decisions=tuple(replace(item, quanta=tie_units) if item.decision_id == buy_id else item for item in run.candidate.decisions))
        return replace(run, candidate=candidate)

    monkeypatch.setattr(planner, "solve_policy_program", solve_and_buy_the_tie)
    result = plan_pac_allocation(request, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)

    assert len(scip_units) == 1, "the planner must run SCIP exactly once and replay its candidate"
    assert isinstance(result, PacPlannerReadyIncumbentResult), f"SCIP chose {scip_units[0]} units, the seam {tie_units}: {type(result).__name__}"
    _revalidate(result)
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)
    minor = _published_minor_unit(wire, "EUR")
    assert (wire["result_state"], wire["outcome"]) == ("ready_incumbent", "incumbent_found")
    _assert_units_bought(wire, tie_units)
    assert _broker_one_final_cash(wire, "EUR") == (-minor, -minor)

    top_ups = wire["primary_solution"]["rounding_top_ups"]
    assert [(row["broker_id"], row["currency"]) for row in top_ups] == [(_BROKER_ONE_ID, "EUR")]
    (top_up,) = top_ups
    assert Decimal(top_up["amount"]) == minor


def test_a_pac_plan_of_the_wide_model_with_a_top_up_is_published_and_roundtrips(monkeypatch):
    """Lot ZB-b of project 67 on the PAC: a plan of the wide model that needs a rounding top-up is published, not proven,
    with its top-up, and survives the PAC's output union strictly. Two seams, both of this file: the prudent model is made
    infeasible by one row (``test_a_pac_plan_of_the_wide_model_is_published_not_proven_and_roundtrips``), and the wide
    model's candidate is set to the EUR tie's three units, a minor unit short (the safety net's seam above)."""
    price, cash, _ = _ROUNDING_TIES["EUR"]
    request = _validated(_tie_payload("EUR", price, cash))
    buy_id = exact_decision_id("buy_quantum", _ASSET_ONE_ROUTE_ID)
    real_compile, real_solve = planner.compile_policy_program, planner.solve_policy_program

    def prudent_infeasible(scenario, view, **kwargs):
        program = real_compile(scenario, view, **kwargs)
        if not kwargs.get("outer", False):
            zero = program.model.addVar(vtype="C", lb=0.0, ub=0.0, name="test_zero")
            program.model.addCons(zero >= 1, name="test_prudent_infeasible")
        return program

    def wide_buys_the_tie(program, *args, **kwargs):
        run = real_solve(program, *args, **kwargs)
        if not program.outer:
            return run
        assert run.candidate is not None, "the wide model must hold a candidate for the seam to tamper with"
        candidate = replace(run.candidate, decisions=tuple(replace(item, quanta=3) if item.decision_id == buy_id else item for item in run.candidate.decisions))
        return replace(run, candidate=candidate)

    monkeypatch.setattr(planner, "compile_policy_program", prudent_infeasible)
    monkeypatch.setattr(planner, "solve_policy_program", wide_buys_the_tie)
    result = plan_pac_allocation(request, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert isinstance(result, PacPlannerReadyIncumbentResult)
    assert result.proof.kind == "not_proven"
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)
    assert [(row["broker_id"], row["currency"]) for row in wire["primary_solution"]["rounding_top_ups"]] == [(_BROKER_ONE_ID, "EUR")]
    assert PAC_PLAN_OUTPUT_ADAPTER.validate_json(PAC_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result


def _threshold_breach_payload() -> dict:
    """The EUR tie with a EUR 1 fixed fee: SCIP buys 2 units; a third leaves the pool EUR 1.01 short."""
    price, cash, _ = _ROUNDING_TIES["EUR"]
    payload = _tie_payload("EUR", price, cash)
    broker = next(row for row in payload["brokers"] if row["broker_id"] == _BROKER_ONE_ID)
    for fee in broker["fee_schedules"]:
        fee["fixed_fee"]["amount"] = "1"
    return payload


def test_replay_rejection_beyond_the_rounding_threshold_raises(monkeypatch):
    """A candidate short by more than N minor units raises; it never becomes ``ready_no_incumbent``.

    Replaces ``test_replay_failure_suppresses_the_plan``, obsolete by design: it
    pinned the behaviour the developer reversed on 25/09 (a replay rejection
    answered ``ready_no_incumbent`` + ``completed``). Not a flake, not a defect.

    Seam: ``planner.solve_policy_program`` runs the real SCIP and hands the
    replay the same candidate (same view and candidate ids) with one more buy
    quantum; the replay and the classifier stay real. The zero-fee tie cannot
    host it: one unit more than its cash covers leaves that pool a single minor
    unit short over its one rounded posting, within the threshold — the safety
    net test_rounding_top_up_* publishes. With a EUR 1 fixed fee SCIP buys 2
    units, and the tampered 3rd (still inside the view's box) ends broker-one
    EUR 1.01 short over two rounded postings (buy debit and fee). The candidate
    is also replayed directly, to prove that the cash rules are the only ones
    it breaks and that D > N x minor unit: the raise is attributable to the
    threshold alone.
    """
    real_solve = planner.solve_policy_program
    buy_id = exact_decision_id("buy_quantum", _ASSET_ONE_ROUTE_ID)
    tampered = []

    def solve_one_quantum_too_many(*args, **kwargs):
        run = real_solve(*args, **kwargs)
        assert run.candidate is not None, "SCIP must hold a candidate for the seam to tamper with"
        candidate = replace(run.candidate, decisions=tuple(replace(item, quanta=item.quanta + 1) if item.decision_id == buy_id else item for item in run.candidate.decisions))
        tampered.append(candidate)
        return replace(run, candidate=candidate)

    monkeypatch.setattr(planner, "solve_policy_program", solve_one_quantum_too_many)
    request = _validated(_threshold_breach_payload())
    try:
        outcome = plan_pac_allocation(request, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    except ValueError as error:  # ExactReplayRejectedError is an ExactEvaluatorError, a ValueError
        outcome = error

    assert len(tampered) == 1, "the planner must run SCIP exactly once and replay its candidate"
    (candidate,) = tampered
    assert {item.decision_id: item.quanta for item in candidate.decisions}[buy_id] == 3, "SCIP's own plan is 2 units"

    scenario = normalize_pac_plan(request).normalized
    evaluation = evaluate_exact_candidate(scenario, build_exact_policy_view(scenario, purpose="primary"), candidate)
    assert evaluation.candidate_valid is True
    assert "SPENDABLE_CASH_NONNEGATIVE" in evaluation.conflict_codes
    assert set(evaluation.conflict_codes) <= _TOP_UP_TOLERATED_CODES, evaluation.conflict_codes
    (ledger,) = [row for row in evaluation.ledgers if (row.broker_id, row.currency) == (_BROKER_ONE_ID, "EUR")]
    rounded_postings = sum(1 for posting in evaluation.postings if (posting.broker_id, posting.currency) == (_BROKER_ONE_ID, "EUR") and posting.quantum is not None)
    (spec,) = [row for row in scenario.currency_specs if row.currency == "EUR"]
    assert (rounded_postings, -ledger.final_spendable) == (2, spec.minor_unit * 101)
    assert -ledger.final_spendable > rounded_postings * spec.minor_unit

    assert not isinstance(outcome, PacPlannerReadyNoIncumbentResult), f"a replay rejection must raise ExactReplayRejectedError, not answer {outcome.result_state} / {outcome.stop_reason}"
    assert isinstance(outcome, ExactReplayRejectedError), repr(outcome)


# --------------------------------------------------------------------------
# Item 6 — a limit is never a proof: a budget that stops SCIP before any stage
# closes is an honest ready_no_incumbent / not_proven with a limit stop.
# --------------------------------------------------------------------------
def test_exhausted_solver_budget_degrades_to_honest_not_proven():
    """A search stopped by its budget publishes nothing and proves nothing.

    With no time at all SCIP closes no stage, so there is no candidate to
    replay and no status to conclude from: ``ready_no_incumbent`` with
    ``not_proven``, and a ``time_limit`` stop because the search ended on a
    limit, not on a verdict. The evidence still reports the stages — as
    ``unfinished``, with no primal, dual or gap, because SCIP observed none: an
    unfinished stage never carries a fabricated observation.
    """
    result = plan_pac_allocation(_validated(_incumbent_payload()), solver_time_budget_seconds=0.0)

    assert isinstance(result, PacPlannerReadyNoIncumbentResult)
    assert (result.result_state, result.outcome) == ("ready_no_incumbent", "no_incumbent")
    assert (result.proof.kind, result.proof.reason_code) == ("not_proven", "allocation.exact_proof_not_established")
    assert result.stop_reason == "time_limit"
    assert not hasattr(result, "primary_solution")

    evidence = result.solver_evidence
    assert isinstance(evidence, ReportedFloatingSolverEvidence)
    unfinished = [stage for stage in evidence.stages if stage.status == "unfinished"]
    assert unfinished, evidence.stages
    for stage in unfinished:
        assert (stage.primal, stage.dual, stage.absolute_gap, stage.relative_gap) == (None, None, None, None), stage
    _revalidate(result)


# --------------------------------------------------------------------------
# Item 7 — ready_infeasible is SCIP's verdict on the first, still-global stage:
# infeasibility_proven from solver_status, and a completed stop.
# --------------------------------------------------------------------------
def _forced_min_scenario_view():
    request = _validated(_forced_min_payload())
    outcome = normalize_pac_plan(request)
    assert outcome.ready, "forced-min request must normalize; infeasibility is a search result"
    scenario = outcome.normalized
    return scenario, build_exact_policy_view(scenario, purpose="primary")


def test_ready_infeasible_result_type_pins_completed_and_infeasibility_proof():
    """The wire contract itself forbids any other shape for ``ready_infeasible``.

    Its stop is ``completed`` — an infeasible verdict ends the search, it is not
    a limit — its proof is an ``InfeasibilityProvenProof``, and that proof has a
    single source: SCIP's own status.
    """
    fields = PacPlannerReadyInfeasibleResult.model_fields
    assert get_args(fields["stop_reason"].annotation) == ("completed",)
    assert fields["proof"].annotation is InfeasibilityProvenProof
    proof_source = InfeasibilityProvenProof.model_fields["proof_source"].annotation
    assert set(get_args(proof_source)) == {"solver_status"}


def test_forced_infeasible_returns_ready_infeasible_not_raise():
    """A provably-infeasible plan RETURNS ``ready_infeasible``, proven by SCIP's own status.

    The input — a minimum of €10 on the Asset, €20 of cash against a €30
    unit price — cannot be satisfied at all, so SCIP reports the first,
    still-global stage ``infeasible``. Under D-X1 that status *is* the proof:
    ``infeasibility_proven`` from ``solver_status``, whose witness names exactly
    that first objective, and ``stop_reason="completed"`` because the search
    ended on a verdict, not on a limit. The evidence reports what the solver
    actually did — one stage, ``infeasible``, global, with no primal, no dual
    and no gap, because an infeasible solve has none — and nothing about the
    later stages, which never had a face to run on.

    Regression origin, kept as this test's intent: this ordinary infeasible
    input once made ``plan_pac_allocation`` *raise* a ``ValidationError``
    (``completed`` against unfinished stage evidence) instead of returning a
    result, breaking its own "never raises on a planning outcome" contract. It
    must come back as a result, and that result must survive the wire union.
    """
    _scenario, view = _forced_min_scenario_view()
    first_objective_code = next(ref.code for ref in view.objectives if ref.ordinal == 1)

    result = plan_pac_allocation(_validated(_forced_min_payload()))
    assert isinstance(result, PacPlannerReadyInfeasibleResult)
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)

    assert (wire["result_state"], wire["outcome"], wire["stop_reason"]) == ("ready_infeasible", "infeasible_proven", "completed")
    assert wire["proof"] == {
        "kind": "infeasibility_proven",
        "proof_source": "solver_status",
        "witness": {"kind": "solver_status", "objective_codes": [first_objective_code]},
    }

    evidence = wire["solver_evidence"]
    assert evidence["kind"] == "reported_floating"
    # Exactly the stage that ran: no "not_reached" rows appended after it.
    assert len(evidence["stages"]) == 1, evidence["stages"]
    (stage,) = evidence["stages"]
    assert (stage["objective_code"], stage["ordinal"], stage["scope"], stage["status"]) == (first_objective_code, 1, "global", "infeasible")
    assert (stage["primal"], stage["dual"], stage["absolute_gap"], stage["relative_gap"]) == (None, None, None, None)
    _revalidate(result)  # the real gate: revalidate through the wire union


# --------------------------------------------------------------------------
# Item 8 — plan_rebalancing is exported beside plan_pac_allocation (B3 of project 67).
# --------------------------------------------------------------------------
def test_plan_rebalancing_is_exported_beside_plan_pac_allocation():
    """B3 test 8: both service functions are exported, and nothing else; neither is re-exported by the package (item 9)."""
    assert planner.__all__ == ["plan_pac_allocation", "plan_rebalancing"]
    assert callable(planner.plan_rebalancing)


# --------------------------------------------------------------------------
# B3 (project 67) — plan_rebalancing on the small cases of specifica-REB §11
# --------------------------------------------------------------------------
def _rebalance(payload: dict):
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(payload))
    return REBALANCER_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json")


_REB_SMALL_CASES = (
    pytest.param(reb.t1, "ready_no_op", {}, id="t1-no-trade"),
    pytest.param(reb.t5, "ready_no_op", {}, id="t5-idle-cash-wins"),
    pytest.param(reb.t4, "ready_incumbent", {"asset-b": {"kind": "monetary_amount", "amount": {"amount": "195", "currency": "EUR"}, "order_amount_step": {"amount": "1", "currency": "EUR"}}}, id="t4-buy-195-of-b"),
    pytest.param(reb.t6, "ready_incumbent", {"asset-a": {"kind": "whole_quantity", "quantity": "1", "quantity_step": "1", "unit": "asset_unit"}}, id="t6-one-unit"),
)


@pytest.mark.parametrize(("build", "state", "orders"), _REB_SMALL_CASES)
def test_plan_rebalancing_small_cases_end_to_end(build, state: str, orders: dict) -> None:
    """B3 test 9: T1 (with its cash row at zero) and T5 are no operation; T4 buys 195 of B; T6 buys one unit and converts
    nothing. Every run is «optimal proven» on a completed search."""
    wire = _rebalance(build())
    assert (wire["result_state"], wire["proof"]["kind"], wire["stop_reason"]) == (state, "optimal_proven", "completed")
    solution = wire["primary_solution"]
    assert {row["asset_id"]: row["instruction"] for row in solution["order_rows"]} == orders
    assert solution["conversions"] == [] and solution["transfers"] == []
    if build is reb.t1:
        # T1's cash row is selected at zero: nothing is uninvested, before or after.
        assert solution["uninvested_row"]["final_value"]["value"] == {"kind": "finite_decimal", "value": "0"}


def test_rebalancer_positions_only_broker_gets_no_order_and_no_transfer() -> None:
    """Q-F3a-5b of project 67 (the consultant's (a)): the portfolio counts everything owned, the plan acts only where the user
    chose. T4 plus a Broker that only holds 1 000 of A (no capability, no fee, no cash, no route): the plan still runs, and
    no order row, transfer, funding action or conversion names that Broker."""
    wire = _rebalance(reb.with_positions_only_broker(reb.t4()))

    assert wire["availability"] == "ready"
    solution = wire["primary_solution"]
    for section in ("order_rows", "transfers", "funding_actions", "conversions"):
        assert reb.HELD_BROKER not in json.dumps(solution[section]), section


def test_rebalancer_plan_with_a_custom_fidelity_publishes_its_lambda() -> None:
    """F3a step 10b of project 67, found in the browser: a plan with the «custom» fidelity failed while building its basis
    (the request's λ reached the basis by its Python name, ``lambda_``). T4 at λ = 0.6 is a ready plan, and its basis
    publishes the fidelity as the request wrote it, on the wire as ``lambda``."""
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4(fidelity={"kind": "custom", "lambda": "0.6"})))
    wire = REBALANCER_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json")

    assert wire["availability"] == "ready"
    assert wire["scenario_basis"]["target_fidelity"] == {"kind": "custom", "lambda": "0.6"}
    # The result survives its wire union both ways, as every ready Rebalancer result.
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result


def test_rebalancer_ready_output_revalidates_against_the_wire_union() -> None:
    """B3 test 10: a ready Rebalancer result survives ``REBALANCER_PLAN_OUTPUT_ADAPTER`` as Python and as JSON."""
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4()))
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_python(result.model_dump(mode="python")) == result
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result


def _t4_with_operation_count_left_open(monkeypatch: pytest.MonkeyPatch, *, rejected: bool) -> None:
    """T4's real SCIP run, with its ``operation_count`` stage reported unfinished as the solver reports it: rejected by the
    exact comparison (D4, ``solver._close_stage``) or stopped by the clock. ``route_priority`` stays finished after it."""
    real_solve = planner.solve_policy_program

    def left_open(*args, **kwargs):
        run = real_solve(*args, **kwargs)
        named = {stage.objective_code: stage.status for stage in run.stages if not stage.stage.startswith("tie:")}
        assert (named["operation_count"], named["route_priority"]) == ("finished", "finished"), "PREMISE: T4 closes both"
        stages = tuple(replace(stage, status="unfinished", rejected=rejected, scip_status="optimal" if rejected else "timelimit") if stage.objective_code == "operation_count" else stage for stage in run.stages)
        return replace(run, stages=stages)

    monkeypatch.setattr(planner, "solve_policy_program", left_open)


def test_a_rejected_tie_break_before_a_closed_stage_publishes(monkeypatch: pytest.MonkeyPatch) -> None:
    """D4 (B2 review of project 67) meets the order of the solver evidence (lot CR; G5 seed 8 at 30 s failed to publish): a
    tie-break whose plan the exact comparison rejected is reported unfinished, and the cascade goes on, so a later stage
    can close. That is a legitimate state, and the wire says it: the order rule (finished before unfinished) skips a row
    whose tie-break ``score.tie_breaks`` names as rejected."""
    _t4_with_operation_count_left_open(monkeypatch, rejected=True)
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4()))

    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    statuses = {stage.objective_code: stage.status for stage in result.solver_evidence.stages}
    assert (statuses["operation_count"], statuses["route_priority"]) == ("unfinished", "finished")
    assert {stage.objective_code: stage.status for stage in result.primary_solution.score.tie_breaks}["operation_count"] == "rejected"
    assert result.stop_reason == "completed"


def _first_fixed_order_stage_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every run's first stage of the fixed order reads «infeasible» on its face, as SCIP reports it (SLIP-P). Keyed on the
    stage, not on a count of calls: the three runs are forked processes, each with its own."""
    real = solver._run_stage
    seen: dict[str, str] = {}

    def run_stage(model, stage, *args):
        if stage.code.startswith("tie:") and seen.setdefault("first", stage.code) == stage.code:
            return solver._StageObservation(scip_status="infeasible", has_solution=False, primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=0)
        return real(model, stage, *args)

    monkeypatch.setattr(solver, "_run_stage", run_stage)


@pytest.mark.parametrize("fidelity", [{"kind": "level", "level": "balanced"}, {"kind": "target_first"}], ids=["balanced", "target-first"])
def test_a_fixed_order_that_cannot_be_applied_keeps_the_proof(monkeypatch: pytest.MonkeyPatch, fidelity: dict) -> None:
    """SLIP-P of project 67 (the consultant's rule, SLIP-0 §11): after the score (or the chain) and the named tie-breaks
    closed, a stage of the fixed order with an empty face leaves the plan proven on its objective. The wire says which
    tie-break could not be applied, and the search is completed: no limit stopped it. It used to publish «not proven» and
    «time limit» after a third of a second."""
    _first_fixed_order_stage_empty(monkeypatch)
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4(fidelity=fidelity)))

    assert (result.result_state, result.proof.kind, result.stop_reason) == ("ready_incumbent", "optimal_proven", "completed")
    assert {stage.objective_code: stage.status for stage in result.primary_solution.score.tie_breaks} == {"operation_count": "closed", "route_priority": "closed", "canonical": "not_applied"}
    assert result.proof.witness.objective_codes == [stage.objective_code for stage in result.solver_evidence.stages]
    assert [issue.code for issue in result.issues] == []
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result


def test_a_fixed_order_not_applied_after_a_rejected_tie_break_publishes(monkeypatch: pytest.MonkeyPatch) -> None:
    """REB-MEASURE point 1 of project 67, option (a) (the developer, 09/12/2026), from the run to the wire: a named tie-break
    rejected by the exact comparison, then a fixed order with an empty face. The planner publishes it, the proof on the
    score, the stop «completed». The solver's side (the face counted as open) is in ``test_pac_planner_solver.py``; here
    the report and the schema, the chain the first remeasure of the two «Target first» requests broke."""
    _first_fixed_order_stage_empty(monkeypatch)
    _t4_with_operation_count_left_open(monkeypatch, rejected=True)
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4(fidelity={"kind": "target_first"})))

    assert (result.result_state, result.proof.kind, result.stop_reason) == ("ready_incumbent", "optimal_proven", "completed")
    assert {stage.objective_code: stage.status for stage in result.primary_solution.score.tie_breaks} == {"operation_count": "rejected", "route_priority": "closed", "canonical": "not_applied"}
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result


def test_an_unfinished_stage_before_a_closed_one_is_still_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """The order rule stays for every row that is not a rejected tie-break: a stage the clock stopped, followed by a stage
    that finished, is not a state the cascade produces, and the wire refuses it."""
    _t4_with_operation_count_left_open(monkeypatch, rejected=False)
    with pytest.raises(ValidationError, match="Finished solver stages must precede unfinished stages"):
        plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4()))


def _without_holdings() -> dict:
    payload = reb.t4()
    payload["holdings"] = []
    return payload


def _worth_nothing() -> dict:
    payload = reb.t4()
    for holding in payload["holdings"]:
        holding["planning_quantity"] = "0"
    return payload


@pytest.mark.parametrize(
    ("build", "availability", "code"),
    [
        pytest.param(_without_holdings, "needs_input", "portfolio_rebalancer.holdings_missing", id="no-holdings"),
        pytest.param(_worth_nothing, "needs_input", "portfolio_rebalancer.nonpositive_current_portfolio", id="worth-nothing"),
        pytest.param(lambda: reb.t1(cash=None), "needs_input", "allocation.no_selected_funding", id="t1-without-a-cash-row"),
    ],
)
def test_rebalancer_failure_availabilities(build, availability: str, code: str) -> None:
    """B3 test 11: no holdings, a portfolio worth nothing, and T1 with no cash row and no contribution are answered with
    their codes, never a plan."""
    wire = _rebalance(build())
    assert wire["availability"] == availability, wire["issues"]
    assert code in {issue["code"] for issue in wire["issues"]}
    assert "primary_solution" not in wire


# --------------------------------------------------------------------------
# Item 9 — SCIP import isolation, verified in a SUBPROCESS.
# --------------------------------------------------------------------------
_IMPORT_ISOLATION_PROBE = textwrap.dedent("""
    import sys
    import backend.app.services.pac_allocator  # the lightweight P1 package
    assert "pyscipopt" not in sys.modules, "pyscipopt leaked from the package __init__"
    import backend.app.services.pac_allocator.planner  # planner -> compiler -> pyscipopt
    assert "pyscipopt" in sys.modules, "pyscipopt missing after importing planner"
    print("IMPORT-ISOLATION-OK")
    """)


def test_scip_import_isolation_in_subprocess():
    """``plan_pac_allocation`` is deliberately not re-exported from the package.

    The chain ``planner -> compiler -> pyscipopt`` (``compiler.py`` imports
    ``Model`` at module level because it instantiates one) means re-exporting it
    from ``__init__`` would drag SCIP into every consumer of the lightweight P1
    analyses and silently falsify the package's "No solver" promise. An absent
    export with no explanation is indistinguishable from an oversight — so this
    test *is* the explanation. It runs in a fresh interpreter because in-process
    the modules are already loaded by sibling tests and the assertion would be
    vacuous.
    """
    proc = subprocess.run(
        [sys.executable, "-c", _IMPORT_ISOLATION_PROBE],
        cwd=REPO_ROOT,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout!r} stderr={proc.stderr[-2000:]!r}"
    assert "IMPORT-ISOLATION-OK" in proc.stdout


# --------------------------------------------------------------------------
# Item 10 — sequence, containment and evidence properties on ready results.
# --------------------------------------------------------------------------
def _numbered_sections(solution) -> tuple[list, list, list]:
    """The action sections a user executes in order: funding, manual conversions, orders.

    An FX action is the engine's per-route decision, not a step; an automatic
    conversion happens inside the orders, so it carries no sequence either.
    """
    return list(solution.funding_actions), [row for row in solution.conversions if row.sequence is not None], list(solution.order_rows)


def _action_sequences(solution) -> list[int]:
    return [row.sequence for section in _numbered_sections(solution) for row in section]


def _referenced_provenance(solution) -> set[str]:
    rows = (*solution.funding_actions, *solution.conversions, *solution.order_rows, *solution.exposure_rows)
    return {provenance_id for row in rows for provenance_id in row.provenance_ids}


def test_ready_result_sequence_and_containment_properties(ready_result):
    """Global sequence uniqueness, per-section ascent, provenance containment,
    and evidence that matches the search that ran — read off
    the live result.

    SCIP runs on every ready result, so the evidence is always
    ``ReportedFloatingSolverEvidence`` with ≥1 stage (min_length=1) and no
    ``tie:*`` leakage — the wire ObjectiveCode enum cannot express those stages.
    """
    evidence = ready_result.solver_evidence
    assert isinstance(evidence, ReportedFloatingSolverEvidence)
    assert len(evidence.stages) >= 1
    assert all(not stage.objective_code.startswith("tie") for stage in evidence.stages)
    assert ready_result.stop_reason in {"completed", "time_limit", "node_limit"}
    assert ready_result.proof.kind in {"optimal_proven", "not_proven", "infeasibility_proven"}

    solution = ready_result.primary_solution
    sequences = _action_sequences(solution)
    assert len(sequences) == len(set(sequences))  # globally unique across funding/manual conversions/orders
    for section in _numbered_sections(solution):
        section_sequences = [row.sequence for row in section]
        assert section_sequences == sorted(section_sequences)  # each section internally ascending

    published = {provenance.provenance_id for provenance in ready_result.provenance}
    assert _referenced_provenance(solution) <= published


# --------------------------------------------------------------------------
# R4.9 — a Broker's conversion mode is presentation only. The same FX plan,
# planned once with manual and once with automatic conversions, differs only in
# the mode and step number of its conversion — and, since an automatic
# conversion is not a step the user performs, in where the order numbering
# starts.
# --------------------------------------------------------------------------
_FX_CONTRIBUTION_ID = "contribution-one"
_FX_FUNDING_ROUTE_ID = "funding-contribution-one-broker-one"
_CONVERSION_MODES = ("manual", "automatic")


def _fx_contribution_payload(conversion_mode: str) -> dict:
    """A EUR contribution buying a USD-quoted Asset at broker-one: the plan must convert.

    The min fixture's Asset is quoted in USD (its zero fee schedule moves with
    it), the Broker holds no cash, and one €50 contribution can reach it in EUR
    only. A 1.25 EUR/USD rate with a 4% spread makes the conversion cost
    something, so equal figures across modes are not trivially equal zeros.
    The spread is chosen, not incidental: the effective rate 1.25 × 0.96 = 6/5
    makes every EUR→USD credit a whole number of fifths of a USD cent, never
    half a cent, so the conversion-mode tests never meet a credit tie. Ties
    plan like any other credit (option A removed the compiler's credit-tie
    guard, and a credit is floored against the plan), and
    ``test_manual_conversion_reaching_an_exact_credit_tie_still_plans`` plans
    one, but this fixture keeps the conversion-mode tests free of them.
    """
    payload = _pac_request()
    asset = next(row for row in payload["assets"] if row["asset_id"] == _ASSET_ONE_ID)
    asset["quote"]["currency"] = "USD"
    broker = next(row for row in payload["brokers"] if row["broker_id"] == _BROKER_ONE_ID)
    broker["conversion_mode"] = conversion_mode
    for fee in broker["fee_schedules"]:
        fee["fixed_fee"]["currency"] = "USD"
        fee["variable_floor"]["currency"] = "USD"
        fee["variable_cap"]["amount"]["currency"] = "USD"
    payload["fx_rates"] = {"EUR/USD": "1.25"}
    payload["fx_spread_rate"] = "0.04"
    payload["existing_cash"] = []
    payload["contributions"] = [{"contribution_id": _FX_CONTRIBUTION_ID, "label": "Monthly", "amount": {"amount": "50.00", "currency": "EUR"}, "provenance_id": "prov-manual"}]
    payload["funding_routes"] = [
        {
            "funding_route_id": _FX_FUNDING_ROUTE_ID,
            "source": {"kind": "contribution", "contribution_id": _FX_CONTRIBUTION_ID},
            "broker_id": _BROKER_ONE_ID,
            "currency": "EUR",
            "priority": 1,
            "transfer_cap": {"amount": "50.00", "currency": "EUR"},
            "provenance_id": "prov-manual",
        }
    ]
    return payload


@pytest.fixture(scope="module")
def fx_plan_by_mode() -> dict[str, dict]:
    """The FX scenario planned once per conversion mode, as dumped wire results."""
    return {mode: _plan_wire(_fx_contribution_payload(mode)) for mode in _CONVERSION_MODES}


def _without_numbering(solution: dict) -> dict:
    """The solution's figures: every step number and every conversion mode removed."""
    figures = copy.deepcopy(solution)
    for section in ("funding_actions", "conversions", "order_rows"):
        for row in figures[section]:
            row.pop("sequence")
    for row in figures["conversions"]:
        row.pop("mode")
    return figures


def _wire_exact(number: dict) -> Fraction:
    """An ``ExactNumber`` read off the wire, exactly: either branch of the union."""
    if number["kind"] == "finite_decimal":
        return Fraction(Decimal(number["value"]))
    return Fraction(int(number["numerator"]), int(number["denominator"]))


def test_conversion_mode_changes_no_figure_of_the_plan(fx_plan_by_mode):
    """Manual and automatic conversions publish the same plan, figure for figure.

    Both runs are proven optima on the same compiled model — the engine never
    reads the mode — so orders, FX actions, ledger, costs, accounting and
    objectives must agree exactly. The conversion row agrees too, once its mode
    and step number are set aside; nothing else may differ.
    """
    for mode, wire in fx_plan_by_mode.items():
        assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven"), mode
        solution = wire["primary_solution"]
        assert solution["funding_actions"] and solution["conversions"] and solution["order_rows"], f"{mode}: the scenario must fund, convert and buy"
        assert [row["mode"] for row in solution["conversions"]] == [mode], solution["conversions"]

    manual, automatic = fx_plan_by_mode["manual"], fx_plan_by_mode["automatic"]
    assert _without_numbering(manual["primary_solution"]) == _without_numbering(automatic["primary_solution"])
    assert manual["scenario_basis"] == automatic["scenario_basis"]


def test_conversion_mode_publishes_one_conversion_per_decision(fx_plan_by_mode):
    """The published conversion is the EUR→USD one at broker-one, the engine's one FX decision for that pair, in either mode.

    Since A2 the engine decides FX once per Broker and pair, and since contract 2.0.0 the conversion is that decision: its
    debit, posted credit and spread are read straight off the live result.
    """
    for mode, wire in fx_plan_by_mode.items():
        solution = wire["primary_solution"]
        assert "fx_actions" not in solution
        (conversion,) = solution["conversions"]
        assert conversion["conversion_id"] == f"conversion:{_BROKER_ONE_ID}:EUR:USD", mode
        assert (conversion["broker_id"], conversion["source_debit"]["currency"], conversion["destination_credit"]["currency"]) == (_BROKER_ONE_ID, "EUR", "USD")
        assert "fx_action_ids" not in conversion
        assert _wire_exact(conversion["spread_loss"]["value"]) > 0, "a 4% spread must cost something"


@pytest.mark.parametrize("mode", _CONVERSION_MODES)
def test_conversion_mode_decides_whether_the_conversion_is_a_step(fx_plan_by_mode, mode):
    """Manual: the conversion is the step between funding and orders. Automatic: it is none.

    The steps a user performs are numbered 1..n in execution order — funding,
    manual conversions, orders — with no gap: an automatic conversion consumes
    no number, so the first order directly follows the last funding action.
    """
    solution = fx_plan_by_mode[mode]["primary_solution"]
    funding = [row["sequence"] for row in solution["funding_actions"]]
    conversions = [row["sequence"] for row in solution["conversions"]]
    orders = [row["sequence"] for row in solution["order_rows"]]

    assert funding == list(range(1, len(funding) + 1))
    if mode == "manual":
        assert conversions == list(range(len(funding) + 1, len(funding) + len(conversions) + 1))
        first_order = len(funding) + len(conversions) + 1
    else:
        assert conversions == [None] * len(conversions)
        first_order = len(funding) + 1
    assert orders == list(range(first_order, first_order + len(orders)))


# --------------------------------------------------------------------------
# R13 — option A: a conversion whose range reaches an exact credit tie (half a
# quantum) plans like any other. The compiler's credit-tie guard is gone; the
# developer's EUR→USD case, rebuilt synthetically on the R4.9 FX fixture, is
# the regression. Rounded against the plan, a credit is floored, so a tie is
# an ordinary point of the range.
# --------------------------------------------------------------------------
def test_manual_conversion_reaching_an_exact_credit_tie_still_plans():
    """1.1298 EUR/USD, no spread, a €30 contribution: a proven optimum, not ``execution_failed``.

    €25.00 converts to exactly 28.245 USD, half a USD cent: an exact credit tie
    inside the conversion's range (the EUR quantum is one cent and the FX
    decision's box reaches 2500 of them). Before option A the compiler's
    credit-tie guard raised ``LedgerPostingScopeError`` as soon as such a tie
    was reachable, published as ``execution_failed``, while €20 (below the
    first tie, at €25) already planned. Rounded against the plan, a credit is
    floored at its minor unit (28.245 posts as 28.24), so a tie gives the model
    no latitude at all: the request must plan to a proven optimum, and every
    published credit must be the floor of its exact conversion.
    """
    payload = _fx_contribution_payload("manual")
    payload["fx_rates"] = {"EUR/USD": "1.1298"}
    payload["fx_spread_rate"] = "0"
    payload["contributions"][0]["amount"]["amount"] = "30.00"
    payload["funding_routes"][0]["transfer_cap"]["amount"] = "30.00"
    request = _validated(payload)

    # The precondition, verified rather than assumed: €25.00 is a whole number
    # of EUR quanta, converts to exactly half a USD quantum, and lies inside the
    # FX decision's box -- the tie is reachable in the compiled scenario.
    assert Decimal("25.00") * Decimal("1.1298") == Decimal("28.245")
    outcome = normalize_pac_plan(request)
    assert outcome.ready, [issue.code for issue in outcome.issues]
    scenario = outcome.normalized
    minor_unit = {spec.currency: Fraction(*spec.minor_unit.as_integer_ratio()) for spec in scenario.currency_specs}
    (rate,) = [Fraction(*row.rate.as_integer_ratio()) for row in scenario.fx_rates if (row.pair_first, row.pair_second) == ("EUR", "USD")]
    assert (rate, scenario.fx_spread_rate) == (Fraction(Decimal("1.1298")), 0)
    tie_quanta = Fraction(Decimal("25.00")) / minor_unit["EUR"]
    assert tie_quanta.denominator == 1
    assert (tie_quanta * minor_unit["EUR"] * rate / minor_unit["USD"]) % 1 == Fraction(1, 2)
    fx_decision_id = fx_id(scenario, source="EUR")
    (fx_access,) = [access for access in build_exact_policy_view(scenario, purpose="primary").decisions if access.decision_id == fx_decision_id]
    assert fx_access.mode == "mutable"
    assert fx_access.lower_quanta <= tie_quanta <= fx_access.upper_quanta

    result = plan_pac_allocation(request, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert result.availability == "ready"
    assert isinstance(result, PacPlannerReadyIncumbentResult)
    assert (result.result_state, result.proof.kind, result.stop_reason) == ("ready_incumbent", "optimal_proven", "completed")
    _revalidate(result)

    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)
    solution = wire["primary_solution"]
    assert solution["funding_actions"] and solution["conversions"] and solution["order_rows"], "the plan must fund, convert and buy"
    usd_minor_unit = _published_minor_unit(wire, "USD")
    for action in solution["conversions"]:
        debit, credit = action["source_debit"], action["destination_credit"]
        assert (debit["currency"], credit["currency"]) == ("EUR", "USD"), action
        assert Decimal(credit["amount"]) == (Decimal(debit["amount"]) * Decimal("1.1298")).quantize(usd_minor_unit, rounding=ROUND_FLOOR), action


# --------------------------------------------------------------------------
# FX conversions across currencies — the FX conversion fix. A funding source in
# a currency other than the Asset's ended in "Calculation failed", through two
# separate defects. Each one is pinned by RED cases, and each has green controls
# that already pass and must keep passing.
#
# 1. A rounding residual that does not terminate. USD funding for a EUR-quoted
#    Asset (valuation EUR, stored pair EUR/USD) converts USD→EUR at the
#    reciprocal of the stored rate, so the exact credit repeats and the EUR
#    pool's rounding residual (posted − exact) is a ratio such as −47/21700.
#    ``planner_report.build_ledger_rows`` spelled it as fixed-decimal text and
#    raised ``WireNumberTooLargeError``. The ledger row's ``rounding_delta`` is
#    now an ``ExactNumber``: ``exact_ratio`` (non-authoritative display) when it
#    does not terminate, ``finite_decimal`` when it does. Nothing else moves:
#    the credit is still posted at the minor unit (floored, rounded against the
#    plan) and the plan is still ``optimal_proven``. R1 (both conversion modes)
#    and R1b (with a spread) pin the ratio; V1, the EUR→USD direction that
#    always planned, pins the terminating branch, its plan figures being the
#    control.
# 2. A cross rate that is an arbitrage. CHF funding for a USD-quoted Asset
#    (valuation EUR, CHF/EUR 1.06, EUR/USD 1.085): a declared CHF/USD that, net
#    of the spread, beats the implied 1.06 × 1.085 = 1.1501 makes the CHF→USD
#    credit worth more EUR than the CHF it cost. The evaluator turned the gain
#    into a negative ``spread_loss`` and raised ``ValueError``. The normalizer
#    now refuses the rate up front (``allocation.fx_rate_inconsistent``), so the
#    plan is an ``invalid`` result. R2 (1.1502, no spread) and V2-invalid (1.16
#    against a 0.8% spread) pin it; R3 (exactly 1.1501, since equality is
#    coherent) and V2-ready (1.16 with a 1% spread, which covers the gap) are the
#    controls that still plan, each credit floored at the planning rate (the
#    lower of the net rate and the triangle). A cross rate above the triangle
#    by less than its stored rates can miss is coherent too
#    (test_rounding_direction_cross_rate_*).
# The normalizer-level cases of the new check live in
# test_pac_planner_normalize.py.
# --------------------------------------------------------------------------
_FX_BROKER_ID = "broker-one"
_FX_STORED_EUR_USD = Fraction(Decimal("1.085"))
# Both directions between EUR and USD read the one stored pair EUR/USD: the rate itself
# for EUR→USD, its reciprocal for USD→EUR.
_FX_EUR_USD_RATES = {("EUR", "USD"): _FX_STORED_EUR_USD, ("USD", "EUR"): 1 / _FX_STORED_EUR_USD}
# The one issue an incoherent CHF/USD raises. Its params are sorted by name.
_FX_RATE_INCONSISTENT_CHF_USD = {
    "code": "allocation.fx_rate_inconsistent",
    "severity": "error",
    "kind": "invalid",
    "path": {"kind": "field", "section": "fx", "entity_kind": "fx_rate", "entity_id": "CHF/USD", "field": "rate"},
    "params": [
        {"kind": "currency", "name": "destination_currency", "value": "USD"},
        {"kind": "id", "name": "pair", "value": "CHF/USD"},
        {"kind": "currency", "name": "source_currency", "value": "CHF"},
        {"kind": "currency", "name": "valuation_currency", "value": "EUR"},
    ],
}


def _fx_actions(wire: dict) -> list[tuple[str, str, str, str]]:
    """Every published conversion as ``(source currency, debit, destination currency, credit)``."""
    return [(action["source_debit"]["currency"], action["source_debit"]["amount"], action["destination_credit"]["currency"], action["destination_credit"]["amount"]) for action in wire["primary_solution"]["conversions"]]


def _fx_orders(wire: dict) -> list[tuple[str, str, str]]:
    """Every published order as ``(asset id, cash debit, its currency)``."""
    return [(row["asset_id"], row["cash_debit"]["amount"], row["cash_debit"]["currency"]) for row in wire["primary_solution"]["order_rows"]]


def _fx_ledger_row(wire: dict, currency: str) -> dict:
    """The ledger row of ``broker-one``'s ``currency`` pool, found by its key and never by position."""
    rows = wire["primary_solution"]["ledger_rows"]
    matches = [row for row in rows if (row["broker_id"], row["currency"]) == (_FX_BROKER_ID, currency)]
    assert len(matches) == 1, f"expected one ledger row for ({_FX_BROKER_ID}, {currency}), got {[(row['broker_id'], row['currency']) for row in rows]}"
    (row,) = matches
    return row


def _fx_eur_usd_residual(wire: dict, currency: str, spread: str) -> Fraction:
    """The ``currency`` pool's rounding residual, recomputed from the published FX actions alone.

    Independent of the planner's arithmetic: every action credited in ``currency`` adds its
    posted credit minus the exact one, ``debit × (1 − spread) × rate``, where the rate is the
    stored EUR/USD read in the action's direction (its reciprocal for USD→EUR).
    """
    kept = 1 - Fraction(Decimal(spread))
    residual = Fraction(0)
    for action in wire["primary_solution"]["conversions"]:
        debit, credit = action["source_debit"], action["destination_credit"]
        if credit["currency"] == currency:
            exact = Fraction(Decimal(debit["amount"])) * kept * _FX_EUR_USD_RATES[(debit["currency"], credit["currency"])]
            residual += Fraction(Decimal(credit["amount"])) - exact
    return residual


@pytest.mark.parametrize("mode", _CONVERSION_MODES)
def test_fx_usd_funding_publishes_a_repeating_rounding_residual_as_an_exact_ratio(mode):
    """R1: USD funding, a EUR-quoted Asset at 10.01. The result is a plan, not ``WireNumberTooLargeError``.

    97.76 USD convert to exactly 97.76 / 1.085 = 90.1013824… EUR, floored to 90.10, which buys
    nine units (90.09). The prudent model converts the cent its reserve keeps back (SLIP-0 §6.3;
    today's PAC converted 97.75 USD, 90.09 EUR). The EUR pool's residual is −3/2170, which no decimal of any length spells,
    so it is published as an ``exact_ratio`` with a non-authoritative display. It must equal the
    residual recomputed from the published action. The USD pool, funded and debited in whole
    cents, has a zero residual. The conversion mode changes nothing (R4.9), and the plan stays a
    proven optimum: only its publication was broken. The ratio's display digits are deliberately
    not pinned.
    """
    wire = _plan_wire(fx_conversion_request(f"usd-funds-eur-{mode}", funding_currency="USD", assets=[("EUR", "10.01")], fx_rates={"EUR/USD": "1.085"}, conversion_mode=mode))

    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _fx_actions(wire) == [("USD", "97.76", "EUR", "90.1")]
    eur_residual = _fx_ledger_row(wire, "EUR")["rounding_delta"]
    assert eur_residual["kind"] == "exact_ratio", eur_residual
    assert eur_residual["display_authority"] == "non_authoritative", eur_residual
    assert _wire_exact(eur_residual) == Fraction(-3, 2170)
    assert _wire_exact(eur_residual) == _fx_eur_usd_residual(wire, "EUR", spread="0")
    assert _fx_ledger_row(wire, "USD")["rounding_delta"] == {"kind": "finite_decimal", "value": "0"}


def test_fx_usd_funding_with_a_spread_publishes_its_residual_as_an_exact_ratio():
    """R1b: the same direction with a 1% spread, which enters the exact credit and never the posting rule.

    98.65 USD credit exactly 98.65 × 0.99 / 1.085 = 90.0124424… EUR, floored to 90.01, which buys
    nine units at 10.00 with the prudent model's cent kept back (SLIP-0 §6.3; today's PAC converted
    98.64 USD, 90.00 EUR). The EUR pool's residual is −53/21700: an ``exact_ratio`` equal to the
    residual recomputed from the published action, spread included.
    """
    wire = _plan_wire(fx_conversion_request("usd-funds-eur-spread", funding_currency="USD", assets=[("EUR", "10.00")], fx_rates={"EUR/USD": "1.085"}, fx_spread_rate="0.01"))

    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _fx_actions(wire) == [("USD", "98.65", "EUR", "90.01")]
    eur_residual = _fx_ledger_row(wire, "EUR")["rounding_delta"]
    assert eur_residual["kind"] == "exact_ratio", eur_residual
    assert eur_residual["display_authority"] == "non_authoritative", eur_residual
    assert _wire_exact(eur_residual) == Fraction(-53, 21700)
    assert _wire_exact(eur_residual) == _fx_eur_usd_residual(wire, "EUR", spread="0.01")


@pytest.fixture(scope="module")
def eur_funds_usd_wire() -> dict:
    """V1: EUR funding for a USD-quoted Asset at 10.01, planned once and read by two tests."""
    return _plan_wire(fx_conversion_request("eur-funds-usd", funding_currency="EUR", assets=[("USD", "10.01")], fx_rates={"EUR/USD": "1.085"}))


def test_fx_eur_funding_buys_a_usd_asset_through_one_conversion(eur_funds_usd_wire):
    """V1, control: the direction that always planned, and must still plan the same way.

    92.27 EUR credit exactly 92.27 × 1.085 = 100.11295 USD, floored to 100.11, which buys ten units
    at 10.01 with the prudent model's cent kept back (SLIP-0 §6.3; today's PAC converted 92.26 EUR,
    100.10 USD): a proven optimum. Nothing here reads the residual, whose shape is the next test's subject.
    """
    wire = eur_funds_usd_wire

    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _fx_actions(wire) == [("EUR", "92.27", "USD", "100.11")]
    assert _fx_orders(wire) == [("asset-1", "100.1", "USD")]


def test_fx_eur_funding_publishes_a_terminating_residual_as_a_finite_decimal(eur_funds_usd_wire):
    """V1: a residual that terminates is the ``finite_decimal`` branch of the same ``ExactNumber``, never bare text.

    The USD pool posts 100.11 against an exact 100.11295: −0.00295, equal to the residual
    recomputed from the published action. The EUR pool, debited in whole cents, has a zero one,
    and a zero is an exact number too.
    """
    wire = eur_funds_usd_wire

    usd_residual = _fx_ledger_row(wire, "USD")["rounding_delta"]
    assert usd_residual == {"kind": "finite_decimal", "value": "-0.00295"}
    assert _wire_exact(usd_residual) == _fx_eur_usd_residual(wire, "USD", spread="0")
    assert _fx_ledger_row(wire, "EUR")["rounding_delta"] == {"kind": "finite_decimal", "value": "0"}


@pytest.mark.parametrize(
    ("cross_rate", "spread"),
    (
        pytest.param("1.1502", "0", id="R2-above-the-implied-rate"),
        pytest.param("1.16", "0.008", id="V2-spread-too-thin"),
    ),
)
def test_fx_incoherent_cross_rate_is_an_invalid_result_not_a_failure(cross_rate, spread):
    """R2 / V2-invalid: a CHF/USD that, net of the spread, beats CHF/EUR × EUR/USD = 1.1501.

    CHF→USD at the declared cross, valued back at USD→EUR, would be worth more EUR than CHF→EUR
    directly: 1.1502 / 1.085 > 1.06 with no spread, and 1.16 × 0.992 / 1.085 > 1.06 with a 0.8%
    spread (covering 1.16 would take about 0.853%). The evaluator used to turn that gain into a
    negative ``spread_loss`` and raise. The normalizer now refuses the rate, so the plan is an
    ``invalid`` result naming the pair, the conversion's two currencies and the valuation currency.
    """
    payload = fx_conversion_request(f"chf-funds-usd-{cross_rate}-{spread}", funding_currency="CHF", assets=[("USD", "10.00")], fx_rates={**FX_TRIANGLE, "CHF/USD": cross_rate}, fx_spread_rate=spread)
    result = plan_pac_allocation(_validated(payload))

    assert isinstance(result, PacPlannerInvalidResult), type(result).__name__
    assert (result.result_state, result.availability) == ("invalid", "invalid")
    assert [issue.model_dump(mode="json") for issue in result.issues] == [_FX_RATE_INCONSISTENT_CHF_USD]
    _revalidate(result)


@pytest.mark.parametrize(
    ("cross_rate", "spread", "fx_actions"),
    (
        pytest.param("1.1501", "0", [("CHF", "95.66", "USD", "110.01")], id="R3-exactly-the-implied-rate"),
        pytest.param("1.16", "0.01", [("CHF", "95.8", "USD", "110.01")], id="V2-spread-covers-the-gap"),
    ),
)
def test_fx_coherent_cross_rate_still_plans_to_a_proven_optimum(cross_rate, spread, fx_actions):
    """R3 / V2-ready, controls: the new check refuses an arbitrage and nothing else.

    The implied rate itself is coherent, because equality is allowed. So is a rate above it once
    the spread covers the gap (1.16 × 0.99 / 1.085 < 1.06). Both plan to a proven optimum, buying
    eleven units at 10.00 USD through one CHF→USD conversion whose credit is floored at the USD
    cent at the planning rate, the lower of the net rate and the triangle 1.1501. The prudent model
    keeps one cent of the credit back (SLIP-0 §6.3), so it converts the cent more: R3 at 1.1501,
    95.66 CHF credit 110.018566 → 110.01 (today's PAC: 95.65 CHF, 110.00); V2-ready at its net rate
    1.16 × 0.99 = 1.1484, below the triangle, 95.80 CHF credit 110.01672 → 110.01 (today: 95.79 CHF,
    110.00).
    """
    wire = _plan_wire(fx_conversion_request(f"chf-funds-usd-{cross_rate}-{spread}", funding_currency="CHF", assets=[("USD", "10.00")], fx_rates={**FX_TRIANGLE, "CHF/USD": cross_rate}, fx_spread_rate=spread))

    assert (wire["result_state"], wire["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert _fx_actions(wire) == fx_actions
    assert _fx_orders(wire) == [("asset-1", "110", "USD")]


# --------------------------------------------------------------------------
# Rounding against the plan (README row 16). Every rounded posting is rounded
# at its currency's minor unit in the plan's disfavour: an FX credit (and a
# sale's gross credit) is floored; a buy debit, a fee and a tax are ceiled; an
# initial balance, a funding transfer and an FX debit are exact. Rounded
# HALF_UP, each credit could gain up to half a minor unit, and the optimizer
# exploited it: it split one conversion into several, or converted back and
# forth, to buy with cents that rounding had created. Floored and ceiled,
# Σ floor ≤ floor Σ and Σ ceil ≥ ceil Σ, so splitting never pays, and an FX
# action whose credit would floor to zero does not exist (C-FXPOS).
#
# One Broker, no fee, valuation EUR, every BUY route capped at one unit, and
# one stored EUR/USD of 1.1193593463 USD per EUR (no spread unless stated). The
# RON case is a cross rate inside the coherence band of its triangle, converted
# at the planning rate: the user's rate net of the spread, never above the
# triangle through EUR. Each case pins the outcome its rounded postings afford
# (never which Asset, where either would do), and every case is checked against
# the rule itself, recomputed from the wire with Fractions.
# --------------------------------------------------------------------------
_RD_EUR_USD = "1.1193593463"
# A stored RON/USD a hair above the triangle EUR/USD ÷ EUR/RON = 1.085 / 4.97 = 31/142.
_RD_RON_RATES = {"EUR/RON": "4.97", "EUR/USD": "1.085", "RON/USD": "0.2183098592"}
# JPY/USD = 1.07 / 162.37 cut at ten decimals, as 1.4 stored it: read as USD → JPY it is 1.4e-8 above the triangle.
_RD_JPY_RATES = {"EUR/JPY": "162.37", "EUR/USD": "1.07", "JPY/USD": "0.0065898872"}

# case -> the request: (quote currency, price) per Asset, (amount, currency) per balance held at
# broker-one, one optional (amount, currency) external contribution, target weights, spread.
_ROUNDING_DIRECTION_CASES = {
    "P1-11.18": {"assets": [("EUR", "10.00")], "contribution": ("11.18", "USD")},
    "P1-11.19": {"assets": [("EUR", "10.00")], "contribution": ("11.19", "USD")},
    "P1-11.20": {"assets": [("EUR", "10.00")], "contribution": ("11.20", "USD")},
    "R1b": {"assets": [("EUR", "10.00")], "cash": [("9.99", "EUR")], "contribution": ("0.01", "USD")},
    "P2": {"assets": [("USD", "615.63"), ("USD", "617.79")], "cash": [("1101.89", "EUR")]},
    "P2-ctrl": {"assets": [("USD", "615.63"), ("USD", "617.79")], "cash": [("1101.90", "EUR")]},
    "P3": {"assets": [("EUR", "52.40"), ("USD", "410.00")], "weights": ["0.125", "0.875"], "cash": [("52.26", "EUR"), ("410.15", "USD")]},
    "P4": {"assets": [("EUR", "10.004")], "cash": [("10.00", "EUR")]},
    "P4-ctrl": {"assets": [("EUR", "10.004")], "cash": [("10.01", "EUR")]},
    "CTRL": {"assets": [("USD", "11.19")], "cash": [("10.00", "EUR")]},
    "R1s": {"assets": [("EUR", "10.00")], "contribution": ("11.20", "USD"), "spread": "0.001"},
    "R2s": {"assets": [("USD", "615.63"), ("USD", "616.56")], "cash": [("1101.89", "EUR")], "spread": "0.001"},
}


def _rounding_direction_request(case: str, *, assets: list[tuple[str, str]], cash: list[tuple[str, str]] | None = None, contribution: tuple[str, str] | None = None, weights: list[str] | None = None, spread: str = "0") -> dict:
    """``fx_conversion_request`` at the stored EUR/USD, every BUY route capped at one unit, ``cash`` held at broker-one.

    ``contribution`` is the external contribution routed to broker-one, or ``None`` for none at
    all; ``weights`` replace the equal target weights.
    """
    amount, currency = ("100.00", "EUR") if contribution is None else contribution
    payload = fx_conversion_request(f"rounding-direction-{case.lower()}", funding_currency=currency, assets=assets, fx_rates={"EUR/USD": _RD_EUR_USD}, fx_spread_rate=spread, amount=amount)
    if contribution is None:
        payload.pop("contributions")
        payload.pop("funding_routes")
    for route in payload["order_routes"]:
        route["cap"]["quantity"] = "1"
    if weights is not None:
        for target, weight in zip(payload["target_weights"], weights, strict=True):
            target["weight"] = weight
    payload["existing_cash"] = [
        {
            "cash_id": f"cash-{_FX_BROKER_ID}-{balance_currency.lower()}",
            "broker_id": _FX_BROKER_ID,
            "available": {"amount": balance, "currency": balance_currency},
            "selected": {"amount": balance, "currency": balance_currency},
            "provenance_id": "prov-manual",
        }
        for balance, balance_currency in cash or []
    ]
    return payload


def _rounding_direction_payload(case: str) -> dict:
    """The case's request, built fresh; RON is ``fx_conversion_request`` itself (100.05 RON, routes capped at 100)."""
    if case == "RON":
        return fx_conversion_request("rounding-direction-ron", funding_currency="RON", assets=[("USD", "21.83")], fx_rates=_RD_RON_RATES, amount="100.05")
    if case == "JPY":
        return fx_conversion_request("rounding-direction-jpy", funding_currency="USD", assets=[("JPY", "758882")], fx_rates=_RD_JPY_RATES, amount="5000.96")
    return _rounding_direction_request(case, **_ROUNDING_DIRECTION_CASES[case])


class _RoundingDirectionPlans(dict):
    """``case -> (payload, wire)``: each case planned once, on first use, and shared by every test that reads it."""

    def __missing__(self, case: str) -> tuple[dict, dict]:
        payload = _rounding_direction_payload(case)
        planned = self[case] = (payload, _plan_wire(payload))
        return planned


@pytest.fixture(scope="module")
def rounding_direction_plans() -> _RoundingDirectionPlans:
    return _RoundingDirectionPlans()


def _rd_value_in_valuation(payload: dict) -> dict[str, Fraction]:
    """``val[c]``: units of the valuation currency per unit of ``c``, read off the stored pairs that touch it.

    A pair ``A/B`` stores B per A: ``V/c`` gives ``val[c] = 1 / rate``, ``c/V`` gives ``val[c] = rate``.
    """
    valuation = payload["valuation_currency"]
    val = {valuation: Fraction(1)}
    for pair, rate in payload["fx_rates"].items():
        first, second = pair.split("/")
        if first == valuation:
            val[second] = 1 / Fraction(Decimal(rate))
        elif second == valuation:
            val[first] = Fraction(Decimal(rate))
    return val


def _rd_planning_rate(payload: dict, source: str, destination: str) -> Fraction:
    """Destination units per source unit: the user's rate net of the spread, never above the triangle through V."""
    rates = payload["fx_rates"]
    direct = f"{source}/{destination}"
    user_rate = Fraction(Decimal(rates[direct])) if direct in rates else 1 / Fraction(Decimal(rates[f"{destination}/{source}"]))
    val = _rd_value_in_valuation(payload)
    return min(user_rate * (1 - Fraction(Decimal(payload["fx_spread_rate"]))), val[source] / val[destination])


def _rd_decimal(value: Fraction) -> Decimal:
    """A whole number of minor units, spelled exactly for a failure message."""
    return Decimal(value.numerator) / Decimal(value.denominator)


def _rd_rounding_violations(payload: dict, wire: dict) -> list[str]:
    """Every way ``wire`` breaks rounding against the plan, recomputed with Fractions from the request and the wire alone."""
    violations = []
    state = (wire["result_state"], (wire.get("proof") or {}).get("kind"), wire.get("stop_reason"))
    if state not in {("ready_incumbent", "optimal_proven", "completed"), ("ready_no_op", "optimal_proven", "completed")}:
        violations.append(f"result {state}, issues {[issue['code'] for issue in wire.get('issues', [])]}")
    solution = wire.get("primary_solution")
    if solution is None:
        return [*violations, "no primary solution"]

    val = _rd_value_in_valuation(payload)
    for action in solution["conversions"]:
        debit, credit = action["source_debit"], action["destination_credit"]
        debit_amount, credit_amount = Fraction(Decimal(debit["amount"])), Fraction(Decimal(credit["amount"]))
        minor = Fraction(_published_minor_unit(wire, credit["currency"]))
        floored = math.floor(debit_amount * _rd_planning_rate(payload, debit["currency"], credit["currency"]) / minor) * minor
        if credit_amount != floored:
            violations.append(f"FX {debit['amount']} {debit['currency']} credits {credit['amount']} {credit['currency']}, not its floor {_rd_decimal(floored)}")
        if credit_amount * val[credit["currency"]] > debit_amount * val[debit["currency"]]:
            violations.append(f"FX {debit['amount']} {debit['currency']} -> {credit['amount']} {credit['currency']} is worth more {payload['valuation_currency']} than it costs")

    quotes = {asset["asset_id"]: asset["quote"] for asset in payload["assets"]}
    for row in solution["order_rows"]:
        quote, cash_debit = quotes[row["asset_id"]], row["cash_debit"]
        exact = _wire_exact(row["economic_quantity"]["value"]) * Fraction(Decimal(quote["amount"])) / Fraction(Decimal(quote["quote_base_quantity"]))
        minor = Fraction(_published_minor_unit(wire, quote["currency"]))
        ceiled = math.ceil(exact / minor) * minor
        if (cash_debit["currency"], Fraction(Decimal(cash_debit["amount"]))) != (quote["currency"], ceiled):
            violations.append(f"order {row['asset_id']} debits {cash_debit['amount']} {cash_debit['currency']}, not its ceiling {_rd_decimal(ceiled)} {quote['currency']}")

    rounding_delta = _wire_exact(solution["accounting"]["rounding_delta"]["value"])
    if rounding_delta < 0:
        violations.append(f"accounting.rounding_delta {float(rounding_delta):+.6f}: rounding paid the plan")
    return violations


@pytest.mark.parametrize("case", [pytest.param(case, id=f"rounding-direction-{case}") for case in ("P1-11.18", "P1-11.19", "R1b", "P4", "R1s")])
def test_rounding_direction_buys_nothing_only_rounding_would_pay_for(rounding_direction_plans, case):
    """An order the rounded postings cannot afford is not planned: a proven no-op, with no conversion at all.

    * P1-11.18, control: 11.18 USD credit exactly 9.98785… EUR, short of a 10.00 unit whichever
      way the credit is rounded.
    * P1-11.19: 11.19 USD credit exactly 9.99679… EUR, floored to 9.99. Posted HALF_UP, the
      credit was 10.00, and the unit was bought with 0.00321 EUR that rounding had created.
    * R1b: 9.99 EUR at the Broker and a 0.01 USD contribution, worth 0.00893… EUR. Its credit
      floors to 0.00, and a conversion that credits nothing is no conversion (C-FXPOS).
    * P4: 10.00 EUR against a EUR Asset at 10.004, whose debit is ceiled to 10.01.
    * R1s: P1-11.20 with a 0.1% spread: 11.20 USD credit exactly 9.99571… EUR, floored to 9.99.
    """
    _, wire = rounding_direction_plans[case]

    assert (wire["result_state"], (wire.get("proof") or {}).get("kind"), wire.get("stop_reason")) == ("ready_no_op", "optimal_proven", "completed")
    assert _fx_actions(wire) == []
    assert wire["primary_solution"]["order_rows"] == []


@pytest.mark.parametrize(
    ("case", "fx_actions", "orders"),
    (pytest.param("P3", [], [("asset-2", "410", "USD")], id="rounding-direction-P3"),),
)
def test_rounding_direction_converts_only_what_a_floored_credit_affords(rounding_direction_plans, case, fx_actions, orders):
    """Plans the rounded postings pin, conversions and orders alike.

    * P3: 52.26 EUR and 410.15 USD at the Broker, a EUR bond at 52.40 (weight 0.125) and a USD
      stock at 410.00 (0.875). The USD buys the stock; the bond lacks 0.14 EUR, and the 0.15 USD
      left credit 0.13 EUR at most, floored: no conversion at all. Posted HALF_UP, a round trip
      (0.21 USD → 0.19 EUR, 0.05 EUR → 0.06 USD) created the missing cent and bought the bond too.
    """
    _, wire = rounding_direction_plans[case]

    assert (wire["result_state"], wire["proof"]["kind"], wire["stop_reason"]) == ("ready_incumbent", "optimal_proven", "completed")
    assert _fx_actions(wire) == fx_actions
    assert _fx_orders(wire) == orders


@pytest.mark.parametrize(
    ("case", "fx_actions", "orders"),
    (
        pytest.param("P1-11.20", [("USD", "11.2", "EUR", "10")], [("asset-1", "10", "EUR")], id="rounding-direction-P1-11.20"),
        pytest.param("CTRL", [("EUR", "10", "USD", "11.19")], [("asset-1", "11.19", "USD")], id="rounding-direction-CTRL"),
    ),
)
def test_rounding_direction_uses_a_credit_to_the_last_cent(rounding_direction_plans, case, fx_actions, orders):
    """A conversion whose floored credit pays the order to the last cent. The prudent model keeps one minor unit of the credit
    back and does nothing; the wide one, asked before that is called proven (plan §9.72 of release 1.5), has the plan.

    * P1-11.20: 11.20 USD credit exactly 10.00572… EUR, floored to 10.00, the unit's price.
    * CTRL: 10.00 EUR credit exactly 11.19359… USD, floored to 11.19, the USD Asset's price.
    """
    _, wire = rounding_direction_plans[case]

    assert (wire["result_state"], wire["proof"]["kind"], wire["stop_reason"]) == ("ready_incumbent", "optimal_proven", "completed")
    assert _fx_actions(wire) == fx_actions
    assert _fx_orders(wire) == orders


@pytest.mark.parametrize(
    ("case", "order_rows"),
    (
        pytest.param("P2", range(1, 2), id="rounding-direction-P2"),
        pytest.param("P2-ctrl", range(2, 3), id="rounding-direction-P2-ctrl"),
        pytest.param("P4-ctrl", range(1, 2), id="rounding-direction-P4-ctrl"),
        pytest.param("R2s", range(0, 2), id="rounding-direction-R2s"),
    ),
)
def test_rounding_direction_buys_no_more_than_one_conversion_affords(rounding_direction_plans, case, order_rows):
    """How many orders the rounded postings afford; which Asset is bought is an incidental choice, never pinned.

    Every route is capped at one unit, so each order row buys exactly one.

    * P2: 1101.89 EUR against two USD Assets at 615.63 and 617.79, 1233.42 USD for both. One
      conversion credits exactly 1233.41087… USD, floored to 1233.41: one Asset, not both.
      Posted HALF_UP, a split conversion (0.13 EUR → 0.15 USD, 1101.76 EUR → 1233.27 USD)
      created the missing cent, and the plan bought both.
    * P2-ctrl: 1101.90 EUR credit exactly 1233.42206… USD, floored to 1233.42, both Assets to the last cent.
    * P4-ctrl: 10.01 EUR against the EUR Asset at 10.004, whose debit is ceiled to 10.01: bought to the last cent.
    * R2s: P2 with a 0.1% spread and the second Asset at 616.56, 1232.19 USD for both. One
      conversion credits exactly 1232.17745… USD, floored to 1232.17: one Asset at most.
    """
    _, wire = rounding_direction_plans[case]

    rows = wire["primary_solution"]["order_rows"]
    assert len(rows) in order_rows, (_fx_actions(wire), _fx_orders(wire))
    assert [_order_summary(row) for row in rows] == [("buy", "whole_quantity", Fraction(1), "asset_unit")] * len(rows)


@pytest.mark.parametrize("case", [pytest.param(case, id=f"rounding-direction-{case}") for case in (*_ROUNDING_DIRECTION_CASES, "RON", "JPY")])
def test_rounding_direction_rounds_every_posting_against_the_plan(rounding_direction_plans, case):
    """Every case, checked against the rule itself, recomputed from the request and the wire alone.

    With Fractions, never through the planner's own rounding: each FX credit is the floor, at
    the destination's minor unit, of its debit at the planning rate (the user's rate net of the
    spread, never above the triangle through EUR), and is worth no more EUR than its debit; each
    order's cash debit is the ceiling, at its minor unit, of its exact quantity at the quoted
    price; the plan's ``accounting.rounding_delta`` (positive when rounding costs the plan) is
    never negative; and the result is a proven plan or a proven no-op.
    """
    payload, wire = rounding_direction_plans[case]

    assert _rd_rounding_violations(payload, wire) == []


def test_rounding_direction_cross_rate_inside_the_coherence_band_converts_at_the_triangle(rounding_direction_plans):
    """RON: a stored cross rate a hair above its triangle is coherent, and converts at the triangle.

    100.05 RON fund a USD Asset at 21.83 (EUR/RON 4.97, EUR/USD 1.085, RON/USD 0.2183098592). The
    triangle through EUR is 1.085 / 4.97 = 31/142 = 0.21830985915…; the stored cross is that
    rate rounded to its 10th decimal, above it by less than one unit of that decimal, a
    relative gap inside β = 1e-10 × (1/4.97 + 1/1.085 + 1/0.2183098592), what the three stored
    rates can miss. So the request plans, where it was refused as
    ``allocation.fx_rate_inconsistent``: the conversion uses the planning rate
    min(0.2183098592, 31/142) = 31/142, 100.05 RON credit exactly 21.8419014… USD, floored to
    21.84, and the unit is bought. (100 RON would credit 21.83, the price to the last cent, which
    the prudent model of SLIP-0 §6.3 cannot hold: today's PAC planned it.) The FX action publishes the user's rate as its spot and the
    planning rate as its effective rate, and a conversion at the triangle loses nothing to the
    spread.
    """
    payload, wire = rounding_direction_plans["RON"]
    rates = {pair: Fraction(Decimal(rate)) for pair, rate in payload["fx_rates"].items()}
    triangle = rates["EUR/USD"] / rates["EUR/RON"]
    assert triangle == Fraction(31, 142)
    beta = Fraction(1, 10**10) * sum(1 / rate for rate in rates.values())
    assert 0 < rates["RON/USD"] / triangle - 1 <= beta, "the stored cross must sit above the triangle, inside the coherence band"

    assert wire["result_state"] == "ready_incumbent", [issue["code"] for issue in wire.get("issues", [])]
    assert (wire["proof"]["kind"], wire["stop_reason"]) == ("optimal_proven", "completed")
    assert _fx_actions(wire) == [("RON", "100.05", "USD", "21.84")]
    assert [_order_summary(row) for row in wire["primary_solution"]["order_rows"]] == [("buy", "whole_quantity", Fraction(1), "asset_unit")]
    (action,) = wire["primary_solution"]["conversions"]
    spot, effective = action["spot_rate"], action["effective_rate"]
    assert (spot["source_currency"], spot["destination_currency"], _wire_exact(spot["value"])) == ("RON", "USD", rates["RON/USD"])
    assert (effective["source_currency"], effective["destination_currency"], _wire_exact(effective["value"])) == ("RON", "USD", Fraction(31, 142))
    assert _wire_exact(action["spread_loss"]["value"]) == 0


def test_rounding_direction_a_cut_cross_rate_read_inverted_creates_no_yen(rounding_direction_plans):
    """JPY: JPY/USD was stored cut at ten decimals, so read as USD → JPY it is too high, by more than half a unit of the
    tenth decimal on each rate would explain; the request plans all the same, at the triangle.

    5 000.96 USD fund a JPY Asset at 758 882. At the triangle, 162.37 / 1.07 = 151.7476635…, they credit 758 883.99…,
    floored to 758 883. At the stored rate they would credit one yen more, worth more EUR than the dollars.
    """
    payload, wire = rounding_direction_plans["JPY"]
    rates = {pair: Fraction(Decimal(rate)) for pair, rate in payload["fx_rates"].items()}
    triangle, as_stored = rates["EUR/JPY"] / rates["EUR/USD"], 1 / rates["JPY/USD"]
    unit = Fraction(1, 10**10) * sum(1 / rate for rate in rates.values())
    assert unit / 2 < as_stored / triangle - 1 <= unit, "PREMISE: the cross rate needs a whole unit"
    debit = Fraction(Decimal("5000.96"))
    assert [math.floor(debit * rate) for rate in (triangle, as_stored)] == [758_883, 758_884] and 758_884 / rates["EUR/JPY"] > debit / rates["EUR/USD"], "PREMISE: the stored rate would create a yen"

    assert wire["result_state"] == "ready_incumbent", [issue["code"] for issue in wire.get("issues", [])]
    assert _fx_actions(wire) == [("USD", "5000.96", "JPY", "758883")]
    (action,) = wire["primary_solution"]["conversions"]
    assert (_wire_exact(action["spot_rate"]["value"]), _wire_exact(action["effective_rate"]["value"])) == (as_stored, triangle)
    assert _wire_exact(action["spread_loss"]["value"]) == 0


# --------------------------------------------------------------------------
# Item 11 — the solver evidence and the stop/evidence invariant. SCIP is the
# only route, so every ready result carries reported_floating evidence, and a
# completed stop means no stage was left unfinished.
# --------------------------------------------------------------------------
def test_solver_route_carries_reported_floating_evidence(ready_result):
    """Every ready result reports the SCIP stages it ran, and proves only by them.

    ``completed`` ⇔ no stage unfinished is the biconditional
    ``_validate_stop_evidence`` enforces; asserted here as a property of the
    live results, so a routing regression fails at the planner rather than deep
    in the wire validator. Both fixtures are small and SCIP closes every stage
    optimal on them: every stage is ``finished``, and the proof is
    ``optimal_proven`` from ``solver_status``, whose witness names the published
    objective stages in order — the same codes, in the same order, as the
    evidence.
    """
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(ready_result, mode="json", by_alias=True)
    evidence = wire["solver_evidence"]
    assert evidence["kind"] == "reported_floating"
    stages = evidence["stages"]
    assert len(stages) >= 1
    unfinished = any(stage["status"] == "unfinished" for stage in stages)
    assert (wire["stop_reason"] == "completed") == (not unfinished)

    assert {stage["status"] for stage in stages} == {"finished"}, stages
    published_codes = [stage["objective_code"] for stage in wire["primary_solution"]["objectives"]["stages"]]
    assert [stage["objective_code"] for stage in sorted(stages, key=lambda stage: stage["ordinal"])] == published_codes
    assert wire["proof"] == {
        "kind": "optimal_proven",
        "proof_source": "solver_status",
        "witness": {"kind": "solver_status", "objective_codes": published_codes},
    }
    _revalidate(ready_result)


# --------------------------------------------------------------------------
# C0b.1 — currency quanta come from babel, never from the request; C0b.3 — an
# exposure total above one is an invalid *result*. Both end to end through the
# service (the normalizer-level cases live in test_pac_planner_normalize.py).
# --------------------------------------------------------------------------
def _exposure_total_above_one_payload() -> dict:
    """The fixture Asset with its sector exposure split 0.7 + 0.5 = 1.2."""
    payload = _pac_request()
    asset = next(row for row in payload["assets"] if row["asset_id"] == "asset-one")
    sector = next(group for group in asset["exposures"] if group["dimension"] == "sector")
    sector["category_ids"].append("tech")
    sector["weights"] = ["0.7", "0.5"]
    payload["exposure_labels"].append({"dimension": "sector", "category_id": "tech", "label": "Tech"})
    return payload


def test_exposure_total_above_one_is_an_invalid_result_not_a_failure():
    result = plan_pac_allocation(_validated(_exposure_total_above_one_payload()))

    assert isinstance(result, PacPlannerInvalidResult)
    assert (result.result_state, result.availability) == ("invalid", "invalid")
    assert [issue.model_dump(mode="json") for issue in result.issues] == [
        {
            "code": "allocation.exposure_total_exceeds_one",
            "severity": "error",
            "kind": "invalid",
            "path": {"kind": "field", "section": "assets", "entity_kind": "asset", "entity_id": "asset-one", "field": "exposures.weight"},
            "params": [{"kind": "text", "name": "dimension", "value": "sector"}],
        }
    ]
    _revalidate(result)


def test_manual_only_scenario_plans_without_any_currency_input(noop_result, incumbent_result):
    """No copy and no currency table: the quantum is derived, so both ready paths run."""
    payload = _pac_request()
    assert "currency_specs" not in payload
    assert {record["kind"] for record in payload["provenance"]} == {"manual"}

    for result, state in ((noop_result, "ready_no_op"), (incumbent_result, "ready_incumbent")):
        assert result.result_state == state
        assert result.proof.kind == "optimal_proven"
        assert result.model_dump(mode="json")["catalogs"]["currencies"] == [{"currency": "EUR", "minor_unit": "0.01"}]


def test_currency_catalog_publishes_the_babel_quantum_of_every_referenced_currency():
    payload = _incumbent_payload()
    # Rates only reference JPY and KWD: enough to put them in the scenario.
    payload["fx_rates"] = {"EUR/JPY": "160", "EUR/KWD": "0.33"}

    result = plan_pac_allocation(_validated(payload))

    assert isinstance(result, PacPlannerReadyIncumbentResult)
    assert result.proof.kind == "optimal_proven"
    # Sorted by code; zero, two and three CLDR digits respectively.
    assert result.model_dump(mode="json")["catalogs"]["currencies"] == [
        {"currency": "EUR", "minor_unit": "0.01"},
        {"currency": "JPY", "minor_unit": "1"},
        {"currency": "KWD", "minor_unit": "0.001"},
    ]
    _revalidate(result)


# --------------------------------------------------------------------------
# D-X1 — SCIP is the only production search engine and its own status is the
# proof; the exhaustive oracle is a test instrument. Asserted on the dumped
# wire JSON, so the module imports whatever the schema's Python types say.
# --------------------------------------------------------------------------

# Far above a SCIP plan of the X1 scenario (~189 polls measured 2026-09-28),
# far below any enumeration of it (the oracle polls ~89-96 times per candidate).
_ENUMERATION_CHECKPOINT_BUDGET = 2_000

# The engine window the Tool claims for a PAC plan (the one-turn row of ``plan_policy`` in
# ``tool_plugins/pac_allocator/plugin.py``, 30 000 ms), so the X1 scenario is planned exactly as
# production plans it. A budget handed to SCIP, never an assertion: the test
# itself neither reads nor asserts on the clock.
_TOOL_ENGINE_WINDOW_SECONDS = 30.0

# Decision modes whose value the view fixes: they span one point, not a range.
_SINGLE_POINT_DECISION_MODES = frozenset({"disabled", "frozen_exact"})


class _CheckpointBudgetExceeded(Exception):
    """Raised by ``_CountingCheckpoint`` when the planner polls past its budget."""


class _CountingCheckpoint:
    """A ``Checkpoint`` that counts its polls and trips once they pass a budget.

    Every production engine polls the cooperative checkpoint inside its loops —
    that is the cancellation contract — so the poll count measures how much
    search work a plan did without ever reading a clock.
    """

    def __init__(self, budget: int) -> None:
        self.budget = budget
        self.calls = 0

    def __call__(self) -> None:
        self.calls += 1
        if self.calls > self.budget:
            raise _CheckpointBudgetExceeded(f"checkpoint polled {self.calls} times, past the budget of {self.budget}: a SCIP plan of this scenario polls it a few hundred times at most, so the production planner is enumerating the candidate domain (defect X1)")


def _candidate_domain_size(view) -> int:
    """How many candidates a brute-force search of ``view`` would have to visit.

    Read off the view's own decision boxes (a fixed decision spans one point),
    not off the oracle module this batch evicts from production.
    """
    return math.prod(1 if access.mode in _SINGLE_POINT_DECISION_MODES else access.upper_quanta - access.lower_quanta + 1 for access in view.decisions)


def _order_summary(row: dict) -> tuple:
    instruction = row["instruction"]
    quantity = instruction.get("quantity")
    return row["kind"], instruction["kind"], None if quantity is None else Fraction(quantity), instruction.get("unit")


def test_x1_planner_does_not_enumerate_a_large_domain():
    """X1, deterministically: the production planner never enumerates the domain.

    The X1 shape — pure PAC, a €100 contribution, two ETFs at €40/€60 — has a
    domain of 60 006 candidates (two BUY decisions plus a funding transfer
    counted in cents). Enumerating it is what blew the soft deadline (defect
    X1); D-X1 cures it by making SCIP the only production search engine.

    "Does not enumerate" is proven by counting ``Checkpoint`` polls, never by
    the clock. Measured 2026-09-28 on this scenario: SCIP polls once per
    cascade stage (8 here), the exact replay ~178 times, the whole SCIP path
    ~189; the exhaustive oracle ~89-96 times *per candidate*, ≈5.7 million
    here. The budget sits an order of magnitude above the first figure and
    three below the second — and since the domain alone exceeds it, even an
    enumerator polling once per candidate would trip it. That precondition is
    verified, not assumed: a smaller scenario would let this test pass on a
    planner that still enumerates.

    Then the published result, as D-X1 defines it: SCIP optimal on every stage
    ⇒ ``optimal_proven`` from ``solver_status``, whose witness names the
    published objective stages in order; ``completed``; ``reported_floating``
    evidence with every stage finished; and the exact optimum — one whole unit
    of each ETF, rows found by Asset and route, never by position.
    """
    request = _validated(_two_etf_contribution_payload())
    normalized = normalize_pac_plan(request)
    assert normalized.ready, [issue.code for issue in normalized.issues]
    domain_size = _candidate_domain_size(build_exact_policy_view(normalized.normalized, purpose="primary"))
    assert domain_size > _ENUMERATION_CHECKPOINT_BUDGET, f"the X1 scenario must be too large to enumerate within the budget: {domain_size} candidates vs {_ENUMERATION_CHECKPOINT_BUDGET} polls"

    checkpoint = _CountingCheckpoint(budget=_ENUMERATION_CHECKPOINT_BUDGET)
    result = plan_pac_allocation(request, checkpoint=checkpoint, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)

    assert (wire["result_state"], wire["outcome"], wire["stop_reason"]) == ("ready_incumbent", "incumbent_found", "completed")
    published_codes = [stage["objective_code"] for stage in wire["primary_solution"]["objectives"]["stages"]]
    assert wire["proof"] == {
        "kind": "optimal_proven",
        "proof_source": "solver_status",
        "witness": {"kind": "solver_status", "objective_codes": published_codes},
    }

    evidence = wire["solver_evidence"]
    assert evidence["kind"] == "reported_floating"
    assert evidence["stages"], "reported_floating evidence must carry the stages SCIP ran"
    assert {stage["status"] for stage in evidence["stages"]} == {"finished"}, evidence["stages"]

    order_rows = wire["primary_solution"]["order_rows"]
    bought = {(row["asset_id"], row["route_id"]): _order_summary(row) for row in order_rows}
    assert len(bought) == len(order_rows), f"more than one order row on one route: {order_rows}"
    one_whole_unit = ("buy", "whole_quantity", Fraction(1), "asset_unit")
    assert bought == {(_ASSET_ONE_ID, _ASSET_ONE_ROUTE_ID): one_whole_unit, (_ASSET_TWO_ID, _ASSET_TWO_ROUTE_ID): one_whole_unit}

    assert checkpoint.calls <= _ENUMERATION_CHECKPOINT_BUDGET


_ORACLE_MODULE = "backend.app.services.pac_allocator.oracle"
_TEST_TREE_PACKAGE = "backend.test_scripts"
_PRODUCTION_ROOT = REPO_ROOT / "backend" / "app"

# Every import shape the scan must reject, with the module it resolves to from
# inside ``backend.app.services.pac_allocator``: the presence barrier for the
# absence the structural test asserts.
_TEST_ONLY_IMPORT_SHAPES = (
    ("import backend.test_scripts.test_utils", "backend.test_scripts.test_utils"),
    ("from backend.app.services.pac_allocator.oracle import OracleResult", _ORACLE_MODULE),
    ("from backend.app.services.pac_allocator import oracle", _ORACLE_MODULE),
    ("from .oracle import run_exhaustive_oracle", _ORACLE_MODULE),
    ("from . import oracle as exhaustive", _ORACLE_MODULE),
    ("from ....test_scripts import test_utils", _TEST_TREE_PACKAGE),
)


def _is_test_only(module: str) -> bool:
    return any(module == root or module.startswith(f"{root}.") for root in (_ORACLE_MODULE, _TEST_TREE_PACKAGE))


def _test_only_imports(source: str, package: str) -> list[tuple[int, str]]:
    """``(line, module)`` for every import in ``source`` that binds test-only code.

    ``import a.b`` binds ``a.b``; ``from a import b`` binds ``a`` and may bind the
    submodule ``a.b`` — ``from ...pac_allocator import oracle`` is exactly that
    shape. Relative forms resolve against ``package``, as the interpreter does.
    """
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names if _is_test_only(alias.name))
        elif isinstance(node, ast.ImportFrom):
            base = importlib.util.resolve_name("." * node.level + (node.module or ""), package)
            if _is_test_only(base):
                found.append((node.lineno, base))
            else:
                found.extend((node.lineno, f"{base}.{alias.name}") for alias in node.names if _is_test_only(f"{base}.{alias.name}"))
    return sorted(found)


def _scan_production_imports() -> tuple[list[str], list[str]]:
    """Scan every ``backend/app/**/*.py``; return (scanned files, offending imports)."""
    scanned: list[str] = []
    offenders: list[str] = []
    for path in sorted(_PRODUCTION_ROOT.rglob("*.py")):
        relative = path.relative_to(REPO_ROOT)
        # A module's package is its directory; so is an ``__init__``'s.
        package = ".".join(relative.with_suffix("").parts[:-1])
        scanned.append(relative.as_posix())
        offenders.extend(f"{relative.as_posix()}:{line} imports {module}" for line, module in _test_only_imports(path.read_text(encoding="utf-8"), package))
    return scanned, offenders


def test_exhaustive_oracle_is_test_only():
    """D-X1: the exhaustive oracle is a test instrument, never a production engine.

    It moves into the test tree, where it remains the independent cross-check
    of SCIP and the Decimal evaluator. Production must not be able to reach it,
    nor anything else under ``backend.test_scripts``: the old module path no
    longer resolves, and no module under ``backend/app`` imports either, by any
    absolute or relative form.

    Two presence barriers keep that absence honest: the detector must flag
    every import shape it exists to reject, and the scan must actually have
    walked ``planner.py`` — a scan that looked at nothing would find nothing too.
    """
    for statement, module in _TEST_ONLY_IMPORT_SHAPES:
        assert _test_only_imports(statement, "backend.app.services.pac_allocator") == [(1, module)], statement

    scanned, offenders = _scan_production_imports()
    assert "backend/app/services/pac_allocator/planner.py" in scanned, f"the scan did not reach the planner: {len(scanned)} files under {_PRODUCTION_ROOT}"

    violations = list(offenders)
    spec = importlib.util.find_spec(_ORACLE_MODULE)
    if spec is not None:
        # A leftover ``oracle/`` directory resolves as a namespace package, whose spec has no origin.
        where = os.path.relpath(spec.origin, REPO_ROOT) if spec.origin else f"a namespace package in {list(spec.submodule_search_locations or ())}"
        violations.insert(0, f"{_ORACLE_MODULE} still resolves, to {where}")
    assert not violations, "the exhaustive oracle must be test-only (D-X1), and backend/app must import neither it nor backend.test_scripts:\n" + "\n".join(violations)


# --------------------------------------------------------------------------
# Contract compaction — how a request is written changes no figure of the plan.
# A field equal to its default may be omitted; a fee schedule without money
# takes the route's quote currency (F1-extended, plan §3).
# --------------------------------------------------------------------------
_CANDIDATE_MAX_FIXTURE = "pac_plan_request.candidate-max.2-0-0.json"
_BROKER_ONE_CAPABILITY_ID = "cap-broker-one-eur-whole"
_RATE_SCHEDULE_ID = "fee-broker-one-rate-buy"
# SCIP's own floats: compared with a tolerance, never exactly.
_SCIP_FLOAT_FIELDS = ("primal", "dual", "absolute_gap", "relative_gap")


def _defaults_omitted(payload: dict) -> dict:
    """``payload`` as a compact client sends it: every field equal to its default dropped."""
    validated = _validated(payload)
    compact = validated.model_dump(mode="json", exclude_defaults=True)
    assert compact != validated.model_dump(mode="json"), "nothing to omit: the comparison would be vacuous"
    return compact


_EXPLICIT_REQUESTS = (
    pytest.param(_pac_request, id="min-no-op"),
    pytest.param(_incumbent_payload, id="min-incumbent"),
    pytest.param(lambda: _fixture(_CANDIDATE_MAX_FIXTURE), id="candidate-max"),
)


@pytest.mark.parametrize("build_payload", _EXPLICIT_REQUESTS)
def test_omitting_the_defaults_publishes_the_identical_result(build_payload):
    """The same validated request, written in full or without its defaults: one result, one fingerprint."""
    explicit = build_payload()

    explicit_wire = _plan_wire(explicit)
    compact_wire = _plan_wire(_defaults_omitted(explicit))

    assert compact_wire["snapshot"]["request_fingerprint"] == explicit_wire["snapshot"]["request_fingerprint"]
    assert compact_wire == explicit_wire


def _economic_projection(wire: dict) -> dict:
    """What the user acts on: each order (by route), its debit and fee, the costs, the objectives and the proof."""
    solution = wire["primary_solution"]
    orders = {row["route_id"]: (row["kind"], row["asset_id"], row["broker_id"], row["instruction"], row["cash_debit"], row["fee"]) for row in solution["order_rows"]}
    assert len(orders) == len(solution["order_rows"]), f"more than one order row on one route: {solution['order_rows']}"
    return {"orders": orders, "costs": solution["costs"], "objectives": solution["objectives"], "proof": wire["proof"]}


def _without_request_fingerprint_and_scip_floats(wire: dict) -> dict:
    """Every published field but the two kinds that may legitimately differ.

    Measured on this scenario (S1): ``snapshot.request_fingerprint`` is the only
    field that depends on how the request was written — the implicit and the
    explicit zero schedule carry different IDs, so they hash differently (plan
    §3). SCIP's floats are compared on their own, with a tolerance.
    """
    figures = copy.deepcopy(wire)
    figures["snapshot"].pop("request_fingerprint")
    for stage in figures["solver_evidence"]["stages"]:
        for field in _SCIP_FLOAT_FIELDS:
            stage.pop(field, None)
    return figures


def _scip_primals(wire: dict) -> list[tuple[str, float]]:
    return [(stage["objective_code"], float(stage["primal"])) for stage in wire["solver_evidence"]["stages"]]


def _assert_same_plan_figures(candidate: dict, reference: dict) -> None:
    assert _economic_projection(candidate) == _economic_projection(reference)
    assert _without_request_fingerprint_and_scip_floats(candidate) == _without_request_fingerprint_and_scip_floats(reference)
    candidate_primals, reference_primals = _scip_primals(candidate), _scip_primals(reference)
    assert [code for code, _ in candidate_primals] == [code for code, _ in reference_primals]
    for (code, candidate_primal), (_, reference_primal) in zip(candidate_primals, reference_primals, strict=True):
        assert math.isclose(candidate_primal, reference_primal, rel_tol=1e-9, abs_tol=1e-6), code


def test_compact_twin_plans_like_min_figure_for_figure():
    """The compact twin (no defaults, no fee schedule at all) buys exactly what ``min`` buys.

    ``min`` alone is a no-op (€5 against a €10 whole unit), which any two
    requests would agree on: both get the same €50 of cash first, and the
    reference must really trade. The fingerprints are not compared — the twin's
    implicit zero instance has its own ID (plan §3).
    """
    reference = _plan_wire(_incumbent_payload())
    twin = _plan_wire(_incumbent_payload(_compact_pac_request()))

    assert (reference["result_state"], reference["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    assert reference["primary_solution"]["order_rows"], "positive control: the reference must buy something"
    _assert_same_plan_figures(twin, reference)


def _incumbent_with_buy_schedule(**schedule: object) -> dict:
    payload = _incumbent_payload()
    broker = next(row for row in payload["brokers"] if row["broker_id"] == _BROKER_ONE_ID)
    broker["fee_schedules"] = [{"fee_schedule_id": _RATE_SCHEDULE_ID, "capability_id": _BROKER_ONE_CAPABILITY_ID, "side": "buy", **schedule}]
    route = next(row for row in payload["order_routes"] if row["route_id"] == _ASSET_ONE_ROUTE_ID)
    route["fee_schedule_id"] = _RATE_SCHEDULE_ID
    return payload


def test_rate_only_schedule_charges_like_its_explicit_eur_twin():
    """A 1% schedule with no money field charges what the same schedule spelled out in EUR charges.

    The fee is real (> 0), so the agreement is not two zeroes agreeing.
    """
    zero_eur = {"amount": "0", "currency": "EUR"}
    reference = _plan_wire(_incumbent_with_buy_schedule(fixed_fee=zero_eur, rate="0.01", variable_floor=zero_eur, variable_cap={"kind": "none"}))
    rate_only = _plan_wire(_incumbent_with_buy_schedule(rate="0.01"))

    assert (reference["result_state"], reference["proof"]["kind"]) == ("ready_incumbent", "optimal_proven")
    order_rows = reference["primary_solution"]["order_rows"]
    assert order_rows, "positive control: the reference must buy something"
    assert all(Fraction(row["fee"]["amount"]) > 0 for row in order_rows), order_rows
    assert _wire_exact(reference["primary_solution"]["costs"]["buy_fees"]["value"]) > 0
    _assert_same_plan_figures(rate_only, reference)


# --------------------------------------------------------------------------
# Item 12 — solver robustness: a limit inside the tie-breaks is visible on the
# wire, and a solver "infeasible" the exact zero plan contradicts is an error.
# Solver robustness slice, 2026-10.
# --------------------------------------------------------------------------
def _cut_last_tie_stage(run):
    """The same SCIP run, its last stage — a tie-break — never reached by the budget."""
    assert all(stage.status == "finished" for stage in run.stages), f"PREMISE: every stage finished, got {[(stage.stage, stage.status, stage.scip_status) for stage in run.stages]}"
    last = run.stages[-1]
    assert last.stage.startswith("tie:"), f"PREMISE: the last stage is a tie, got {last.stage}"
    cut = replace(last, status="unfinished", scip_status="budget_exhausted", primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=0)
    return replace(run, stages=(*run.stages[:-1], cut), finished_stage_count=run.finished_stage_count - 1)


def test_unfinished_tie_stage_reaches_the_wire_as_an_unfinished_canonical_entry(monkeypatch):
    """A budget that runs out inside the canonical vector is a ``time_limit``
    stop the wire can carry. Since SLIP of project 67 the PAC has the common
    form: the canonical vector has its own entry in ``score.tie_breaks``,
    which reports ``unfinished``, the named stages keep their evidence rows,
    and the proof stands — a tie-break left open does not downgrade it (D4,
    specifica §15 n. 10). The result survives the wire union.

    Seam: the real SCIP run, its last stage replaced by one the budget never
    reached; the replay, the proof and the report stay real.
    """
    real_solve = planner.solve_policy_program
    runs = []

    def solve_then_cut_the_last_tie(program, *args, **kwargs):
        run = _cut_last_tie_stage(real_solve(program, *args, **kwargs))
        runs.append(run)
        return run

    monkeypatch.setattr(planner, "solve_policy_program", solve_then_cut_the_last_tie)
    try:
        outcome = plan_pac_allocation(_validated(_incumbent_payload()), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    except ValueError as error:  # a stop the evidence cannot carry fails the wire validator, a ValueError
        outcome = error

    assert len(runs) == 1, "the planner must run SCIP exactly once"
    assert isinstance(outcome, PacPlannerReadyIncumbentResult), f"{type(outcome).__name__}: {outcome}"
    assert (outcome.stop_reason, outcome.proof.kind) == ("time_limit", "optimal_proven")
    assert {stage.objective_code: stage.status for stage in outcome.primary_solution.score.tie_breaks}["canonical"] == "unfinished"
    assert {stage.status for stage in outcome.solver_evidence.stages} == {"finished"}
    _revalidate(outcome)


def test_solver_infeasibility_contradicted_by_the_exact_zero_plan_raises(monkeypatch):
    """SCIP's ``infeasible`` on stage 1 proves nothing the exact replay
    refutes. Every no-incumbent result replays the do-nothing plan anyway; when
    that replay is valid and feasible the scenario is feasible, so the verdict
    is SCIP's error: ``plan_pac_allocation`` raises
    ``SolverInfeasibilityContradictedError`` rather than publish an
    ``infeasibility_proven`` the exact arithmetic contradicts. The message
    names no amount.

    Seam: the real SCIP run, reported back as the single infeasible first
    stage of an infeasible scenario.
    """
    request = _validated(_incumbent_payload())
    normalized = normalize_pac_plan(request)
    assert normalized.ready, f"PREMISE: the request normalizes, issues {[issue.code for issue in normalized.issues]}"
    scenario = normalized.normalized
    zero = evaluate_do_nothing(scenario, build_exact_policy_view(scenario, purpose="primary"))
    assert (zero.candidate_valid, zero.feasible) == (True, True), f"PREMISE: the do-nothing plan is valid and feasible, conflicts {zero.conflict_codes}"

    real_solve = planner.solve_policy_program

    def solve_then_report_infeasible(program, *args, **kwargs):
        real = real_solve(program, *args, **kwargs)
        first = replace(real.stages[0], status="infeasible", scip_status="infeasible", primal=None, dual=None, absolute_gap=None, relative_gap=None)
        return replace(real, outcome="reported_infeasible", candidate=None, stages=(first,), finished_stage_count=0, anomaly=None)

    monkeypatch.setattr(planner, "solve_policy_program", solve_then_report_infeasible)
    try:
        outcome = plan_pac_allocation(request, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    except ValueError as error:  # the contradiction is an ExactEvaluatorError, a ValueError
        outcome = error

    assert not isinstance(outcome, PacPlannerReadyInfeasibleResult), f"a feasible do-nothing plan was published as {outcome.result_state} / {outcome.proof.kind}"
    from backend.app.services.pac_allocator.planner import SolverInfeasibilityContradictedError  # noqa: PLC0415 — added by S3

    assert isinstance(outcome, SolverInfeasibilityContradictedError), repr(outcome)
    assert isinstance(outcome, ExactEvaluatorError)
    assert re.search(r"\d+\.\d+", str(outcome)) is None, str(outcome)


def test_huge_amounts_never_turn_a_feasible_zero_plan_into_proven_infeasibility():
    """SCIP's float tolerances do not scale with the amounts: on large enough
    money it can close a feasible stage 1 ``infeasible``. The exact do-nothing
    plan, feasible here, keeps that from ever being published as
    ``infeasibility_proven``: the plan raises
    ``SolverInfeasibilityContradictedError`` or returns a result the wire
    union accepts.

    The synthetic 5x1 grid with every money amount ×10**8: prices from 2e9 to
    5e9, cash 1.5e11. Real SCIP, no seam.
    """
    request = _validated(scaled(make(**V["5x1"]), 8))
    normalized = normalize_pac_plan(request)
    assert normalized.ready, f"PREMISE: the scaled request normalizes, issues {[issue.code for issue in normalized.issues]}"
    scenario = normalized.normalized
    zero = evaluate_do_nothing(scenario, build_exact_policy_view(scenario, purpose="primary"))
    assert (zero.candidate_valid, zero.feasible) == (True, True), f"PREMISE: the do-nothing plan is valid and feasible, conflicts {zero.conflict_codes}"

    try:
        outcome = plan_pac_allocation(request, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    except ValueError as error:  # the contradiction is an ExactEvaluatorError, a ValueError
        outcome = error

    assert not isinstance(outcome, PacPlannerReadyInfeasibleResult), f"a feasible do-nothing plan was published as {outcome.result_state} / {outcome.proof.kind} / {outcome.stop_reason}"
    if isinstance(outcome, Exception):
        from backend.app.services.pac_allocator.planner import SolverInfeasibilityContradictedError  # noqa: PLC0415 — added by S3

        assert isinstance(outcome, SolverInfeasibilityContradictedError), repr(outcome)
    else:
        _revalidate(outcome)


# --------------------------------------------------------------------------
# A3 step 5 (project 67), M20: «no solution with these limits» is decided after the calculation, without a second search
# --------------------------------------------------------------------------


def _scenario_with_entry_limit(*, minimum: str | None = "10000", cash_maximum: str | None = None):
    """The incumbent payload's scenario (EUR50 against an EUR10 unit) with a limit on its one Asset or its one cash cell.

    A minimum of EUR10000 on the Asset cannot be reached with EUR50: the model has no solution *because of the limit*.
    """
    scenario = normalize_pac_plan(_validated(_incumbent_payload())).normalized
    (weight,) = scenario.target_weights
    if minimum is not None:
        scenario = replace(scenario, target_weights=(replace(weight, minimum=ExactLimit("amount", R(int(minimum)))),))
    if cash_maximum is not None:
        (cash,) = scenario.existing_cash
        scenario = replace(scenario, cash_entries=(ExactCashEntry(broker_id=cash.broker_id, currency=cash.selected.currency, minimum=None, maximum=ExactLimit("amount", R(int(cash_maximum)))),))
    return scenario


@pytest.mark.parametrize("name", sorted(ref.GRID_VARIANTS) + sorted(ref.CASES))
def test_zero_plan_passes_the_replay_without_limits(name):
    """M20: a PAC request with no limit never is ``ready_infeasible``, because doing nothing is a valid and feasible plan.
    This is the verification of 12/11 turned into a test, over every case of the reference corpus and every variant of the
    two grids. A new rule that obliges an operation turns it red, and the rule of M20 no longer holds. The routes'
    ``required_minimum``, the one such rule, left the request with A4 (M19): the first assertion keeps the corpus free of it."""
    builders = {**ref.GRID_VARIANTS, **ref.CASES}
    payload = builders[name]()
    assert not ref.uses_required_minimum(payload)
    scenario = normalize_pac_plan(_validated(payload)).normalized
    evaluation = evaluate_do_nothing(scenario, build_exact_policy_view(scenario, purpose="primary"))
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True), evaluation.conflict_codes


def test_infeasible_with_limits_lists_the_limited_entries_and_no_incumbent_never_does():
    """The planner reports which entries carry a limit only when SCIP proves there is no plan: ``ready_infeasible`` and at
    least one limit. A search that merely ran out of time (``ready_no_incumbent``) never gets the list, nor does a plan, nor
    a scenario with no limit (which, with M19, is never ``ready_infeasible``). The list is the planner's own; the wire result
    carries it as ``allocation.bounds_unsatisfiable``, one issue per entry."""
    scenario = _scenario_with_entry_limit(minimum="10000", cash_maximum="20")
    report = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert isinstance(report.result, PacPlannerReadyInfeasibleResult)
    assert [entry.key for entry in report.limited_entries] == [f"asset:{scenario.target_weights[0].asset_id}", f"cash:{scenario.existing_cash[0].broker_id}:EUR"]

    timed_out = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=0.0)
    assert isinstance(timed_out.result, PacPlannerReadyNoIncumbentResult)
    assert timed_out.limited_entries == ()

    feasible = planner.plan_exact_scenario(_scenario_with_entry_limit(minimum=None, cash_maximum="40"), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert isinstance(feasible.result, (PacPlannerReadyIncumbentResult, PacPlannerReadyNoOpResult))
    assert feasible.limited_entries == ()


def test_planner_solves_once_and_checks_a_prudent_infeasible_once_on_the_wide_model(monkeypatch):
    """M20: no second search to find out whether the limits are the cause. ``solve_policy_program`` runs once for a request
    with a plan. Lot ZB of project 67 (specification §16.16): the model is prudent, so when it closes infeasible the
    planner solves the wide model once, the one whose «infeasible» is a proof; nothing more."""
    calls = []
    real_solve = planner.solve_policy_program

    def counting_solve(program, *args, **kwargs):
        calls.append(program)
        return real_solve(program, *args, **kwargs)

    monkeypatch.setattr(planner, "solve_policy_program", counting_solve)
    report = planner.plan_exact_scenario(_scenario_with_entry_limit(), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert isinstance(report.result, PacPlannerReadyInfeasibleResult)
    assert [program.outer for program in calls] == [False, True]

    calls.clear()
    feasible = planner.plan_exact_scenario(_scenario_with_entry_limit(minimum=None, cash_maximum="40"), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert isinstance(feasible.result, (PacPlannerReadyIncumbentResult, PacPlannerReadyNoOpResult))
    assert [program.outer for program in calls] == [False]


def test_a_pac_plan_of_the_wide_model_is_published_not_proven_and_roundtrips(monkeypatch):
    """Lot ZB of project 67 on the PAC: when the prudent model closes infeasible, the PAC's plan of the wide model is
    published, not proven, and the result survives the PAC's output union strictly. The prudent model is made infeasible
    here by one row, so the wide one (the same scenario, without that row) holds the plan the PAC would have published."""
    real_compile = planner.compile_policy_program
    compiled = []

    def prudent_infeasible(scenario, view, **kwargs):
        program = real_compile(scenario, view, **kwargs)
        compiled.append(kwargs.get("outer", False))
        if not kwargs.get("outer", False):
            zero = program.model.addVar(vtype="C", lb=0.0, ub=0.0, name="test_zero")
            program.model.addCons(zero >= 1, name="test_prudent_infeasible")
        return program

    monkeypatch.setattr(planner, "compile_policy_program", prudent_infeasible)
    scenario = normalize_pac_plan(_validated(_incumbent_payload())).normalized
    result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS).result
    assert compiled == [False, True]
    assert isinstance(result, (PacPlannerReadyIncumbentResult, PacPlannerReadyNoOpResult))
    assert result.proof.kind == "not_proven"
    assert PAC_PLAN_OUTPUT_ADAPTER.validate_json(PAC_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result


def test_a_limit_a_thousandth_under_a_reachable_value_never_makes_the_run_fail():
    """A3 fix: an Asset in USD bought by amount (FX 1.085) and an EUR maximum less than a thousandth under a value the plan can
    reach. SCIP's relative row tolerance would let it buy the overshooting cents and the replay would raise
    ``ExactReplayRejectedError`` (the user's «run failed»); the integer bound keeps it a plan, and a plan within the maximum."""
    from backend.test_scripts.test_services.test_pac_planner_evaluator import _MAXIMUM_JUST_UNDER_IT, _usd_by_amount_scenario  # noqa: PLC0415 — scenario builders live with the evaluator suite

    scenario = _usd_by_amount_scenario(_MAXIMUM_JUST_UNDER_IT)
    report = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert isinstance(report.result, PacPlannerReadyIncumbentResult)
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(report.result, mode="json", by_alias=True)
    published = ref.wire_fraction(wire["primary_solution"]["asset_rows"][0]["final_value"])
    assert published <= Fraction(_MAXIMUM_JUST_UNDER_IT.numerator, _MAXIMUM_JUST_UNDER_IT.denominator)


# --------------------------------------------------------------------------
# A4 steps 3 and 5 (project 67): limits from the request, T11, T12, M20
# --------------------------------------------------------------------------


def _limited_request(*entries: dict, cash: str = "50.00", unit_price: str | None = None) -> dict:
    """The incumbent payload (EUR50, one whole-unit Asset at EUR10) with ``entries`` as its target entries."""
    payload = _incumbent_payload()
    for row in payload["existing_cash"]:
        row["available"]["amount"] = cash
        row["selected"]["amount"] = cash
    if unit_price is not None:
        payload["assets"][0]["quote"]["amount"] = unit_price
    payload["target_weights"] = list(entries)
    return payload


def _codes(result) -> list[str]:
    return [issue.code for issue in result.issues]


def test_sum_of_minimums_above_the_reference_is_refused_with_the_entry_names(monkeypatch):
    """T12, from the request, before SCIP: a minimum of EUR100 on the Asset and one of EUR30 on the Broker's cash cell add up
    to more than the EUR50 the plan can reach. The result is ``invalid``, one issue per entry that counts, each naming its
    entry; the solver never runs."""
    calls = []
    monkeypatch.setattr(planner, "solve_policy_program", lambda *args, **kwargs: calls.append(args))
    payload = _limited_request(asset_entry(_ASSET_ONE_ID, "1", minimum=amount_limit("100")), cash_entry("broker-one", "EUR", minimum=amount_limit("30")))

    result = plan_pac_allocation(_validated(payload))

    assert isinstance(result, PacPlannerInvalidResult)
    issues = [issue for issue in result.issues if issue.code == "allocation.bounds_min_sum_exceeds_reference"]
    assert sorted((issue.path.entity_kind, issue.path.entity_id) for issue in issues) == [("asset", _ASSET_ONE_ID), ("cash", "broker-one:EUR")]
    assert calls == []
    _revalidate(result)


def test_cash_maximum_request_invests_the_excess():
    """T11, PAC form, from request to result: EUR50 of cash, a whole-unit Asset at EUR10 and a maximum of EUR10 on the cash cell.
    The plan buys at least four units and leaves at most EUR10 in the cell."""
    payload = _limited_request(asset_entry(_ASSET_ONE_ID, "1"), cash_entry("broker-one", "EUR", maximum=amount_limit("10")))

    result = plan_pac_allocation(_validated(payload), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)

    assert isinstance(result, PacPlannerReadyIncumbentResult), _codes(result)
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)
    (cell,) = [row for row in wire["primary_solution"]["ledger_rows"] if (row["broker_id"], row["currency"]) == ("broker-one", "EUR")]
    assert Decimal(cell["final_spendable"]) <= Decimal("10")
    assert sum(Decimal(row["cash_debit"]["amount"]) for row in wire["primary_solution"]["order_rows"]) >= Decimal("40")


def test_infeasible_plan_lists_every_entry_with_a_limit():
    """M20, §10.2: ``ready_infeasible`` with limits in the request carries one ``allocation.bounds_unsatisfiable`` per entry
    that has a limit, severity ``warning``, kind ``constraint``, the path on the entry. EUR50 of cash and units of EUR20: a
    minimum of EUR45 on the Asset passes the checks (45 <= 50) but cannot be bought (three units cost EUR60)."""
    payload = _limited_request(
        asset_entry(_ASSET_ONE_ID, "1", minimum=amount_limit("45")),
        cash_entry("broker-one", "EUR", maximum=amount_limit("5")),
        unit_price="20.00",
    )

    result = plan_pac_allocation(_validated(payload), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)

    assert isinstance(result, PacPlannerReadyInfeasibleResult), _codes(result)
    listed = [issue for issue in result.issues if issue.code == "allocation.bounds_unsatisfiable"]
    assert sorted((issue.path.entity_kind, issue.path.entity_id) for issue in listed) == [("asset", _ASSET_ONE_ID), ("cash", "broker-one:EUR")]
    assert {(issue.severity, issue.kind) for issue in listed} == {("warning", "constraint")}
    _revalidate(result)


def test_no_incumbent_never_carries_bounds_unsatisfiable():
    """M20: a search that ran out of time says nothing about the limits."""
    payload = _limited_request(asset_entry(_ASSET_ONE_ID, "1", minimum=amount_limit("45")), unit_price="20.00")

    result = plan_pac_allocation(_validated(payload), solver_time_budget_seconds=0.0)

    assert isinstance(result, PacPlannerReadyNoIncumbentResult)
    assert "allocation.bounds_unsatisfiable" not in _codes(result)


def test_asset_minimum_obliges_a_buy_where_required_minimum_did():
    """The case of ``_forced_min_payload`` redone with the Asset's minimum (M19): EUR5 of cash against a EUR10 unit, a minimum of
    EUR10 on the Asset. Same ``ready_infeasible`` with the solver's proof, and the issue names the entry. (The sum check passes
    only because the minimum is a share of nothing: a minimum of EUR10 over EUR5 of cash would be refused as a sum first, so
    the cash is EUR20 and the unit EUR30.)"""
    payload = _limited_request(asset_entry(_ASSET_ONE_ID, "1", minimum=amount_limit("10")), cash="20.00", unit_price="30.00")

    result = plan_pac_allocation(_validated(payload), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)

    assert isinstance(result, PacPlannerReadyInfeasibleResult), _codes(result)
    assert result.proof.kind == "infeasibility_proven" and result.proof.proof_source == "solver_status"
    assert [(issue.path.entity_kind, issue.path.entity_id) for issue in result.issues if issue.code == "allocation.bounds_unsatisfiable"] == [("asset", _ASSET_ONE_ID)]


def test_result_publishes_the_limit_rows_and_the_new_ledger_columns():
    """Contract §6.2, §6.5: the Asset row says its minimum and maximum (amounts, ``null`` when unset), a cash entry with a limit has
    a row of its own with its final spendable cash in the valuation currency, and the ledger rows carry the transfer and foreign
    withholding columns, all zero in a PAC (it has no transfers and no foreign tax)."""
    payload = _limited_request(asset_entry(_ASSET_ONE_ID, "1", minimum=amount_limit("20")), cash_entry("broker-one", "EUR", maximum=amount_limit("10")))

    result = plan_pac_allocation(_validated(payload), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)

    assert isinstance(result, PacPlannerReadyIncumbentResult), _codes(result)
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)["primary_solution"]
    (asset,) = wire["asset_rows"]
    assert asset["minimum"]["currency"] == "EUR" and Decimal(asset["minimum"]["value"]["value"]) == Decimal("20")
    assert asset["maximum"] is None
    (cash,) = wire["cash_rows"]
    assert (cash["broker_id"], cash["currency"], cash["minimum"]) == ("broker-one", "EUR", None)
    assert Decimal(cash["maximum"]["value"]["value"]) == Decimal("10")
    assert Decimal(cash["final_value"]["value"]["value"]) <= Decimal("10")
    assert all((row["transfer_in"], row["transfer_out"], row["foreign_withholding_tax"]) == ("0", "0", "0") for row in wire["ledger_rows"])
    assert Decimal(wire["costs"]["foreign_withholding_tax"]["value"]["value"]) == 0
    _revalidate(result)


def test_result_without_limits_has_no_cash_rows_and_null_asset_limits():
    result = plan_pac_allocation(_validated(_incumbent_payload()), solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)

    assert isinstance(result, PacPlannerReadyIncumbentResult), _codes(result)
    wire = PAC_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json", by_alias=True)["primary_solution"]
    assert wire["cash_rows"] == []
    assert all((row["minimum"], row["maximum"]) == (None, None) for row in wire["asset_rows"])


# --------------------------------------------------------------------------
# V2 (project 67) — the planner reports its phases
# --------------------------------------------------------------------------
_PLANNER_PHASES = ("validate", "model", "search", "verify", "report")
# The cap of progress messages per item the platform forwards (V1 of project 67).
_PROGRESS_CAP = TOOL_PROGRESS_MESSAGE_CAP


class _Recorder:
    """A progress function that only records what it is told, as ``report_progress(phase, step=None, total=None)``."""

    def __init__(self) -> None:
        self.messages: list[tuple[str, int | None, int | None]] = []

    def __call__(self, phase: str, step: int | None = None, total: int | None = None) -> None:
        self.messages.append((phase, step, total))


def _pac_buying_request():
    payload = _pac_request()
    for cash in payload["existing_cash"]:
        cash["available"]["amount"] = "50.00"
        cash["selected"]["amount"] = "50.00"
    return PAC_PLAN_INPUT_ADAPTER.validate_python(payload)


def test_pac_plan_reports_its_phases_in_order() -> None:
    """V2 test 1: validate, model, search over the three named stages of the common cascade («2 of 3»: the score, then the
    two named tie-breaks; SLIP of project 67), verify, report. One run, the test configuration's."""
    recorder = _Recorder()
    plan_pac_allocation(_pac_buying_request(), progress=recorder)
    assert recorder.messages == [("validate", None, None), ("model", None, None), *(("search", step, 3) for step in range(1, 4)), ("verify", None, None), ("report", None, None)]


@pytest.mark.parametrize(("fidelity", "total"), [pytest.param(reb.BALANCED, 3, id="weighted"), pytest.param({"kind": "target_first"}, 4, id="target-first")])
def test_rebalancer_search_counts_the_score_then_the_tie_breaks(monkeypatch, fidelity: dict, total: int) -> None:
    """V2 test 2: the search counts the stages of the program by name: the score (or the chain's two) first, then the two
    named tie-breaks; the canonical vector, one stage per decision, is not counted. On three usable CPUs, one turn: on
    fewer, the steps count every turn's stages (TURNI 4d, ``test_pac_planner_seeds.py``)."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 3)
    recorder = _Recorder()
    plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4(fidelity=fidelity)), progress=recorder)
    searches = [message for message in recorder.messages if message[0] == "search"]
    assert searches == [("search", step, total) for step in range(1, total + 1)]


@pytest.mark.parametrize("plan", [pytest.param(lambda progress: plan_pac_allocation(_pac_buying_request(), progress=progress), id="pac"), pytest.param(lambda progress: plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4()), progress=progress), id="rebalancer-t4")])
def test_a_plan_without_reporter_is_unchanged(plan) -> None:
    """V2 test 3: the same result, field by field, with and without the progress function."""
    assert plan(_Recorder()).model_dump(mode="json") == plan(None).model_dump(mode="json")


def test_validation_failure_reports_only_the_validate_phase() -> None:
    """V2 test 4: a result without a plan stops at the phase it is born in: a request without holdings, only ``validate``."""
    payload = reb.t4()
    payload["holdings"] = []
    recorder = _Recorder()
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(payload), progress=recorder)
    assert result.result_state == "needs_input"
    assert recorder.messages == [("validate", None, None)]


@pytest.mark.parametrize("plan", [pytest.param(lambda progress: plan_pac_allocation(_pac_buying_request(), progress=progress), id="pac"), pytest.param(lambda progress: plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4()), progress=progress), id="rebalancer-t4")])
def test_progress_messages_carry_only_a_phase_and_two_counts(plan) -> None:
    """V2 test 5: each message is one of the five phase names and at most two whole counts, never a datum of the scenario
    or of the result; tests 6: under the cap, no (phase, step) twice."""
    recorder = _Recorder()
    plan(recorder)
    assert recorder.messages
    for phase, step, total in recorder.messages:
        assert phase in _PLANNER_PHASES
        assert all(value is None or (type(value) is int and value >= 1) for value in (step, total))
        assert (step is None) == (total is None) == (phase != "search")
    assert len(recorder.messages) <= _PROGRESS_CAP
    assert len({(phase, step) for phase, step, _total in recorder.messages}) == len(recorder.messages)
    assert list(dict.fromkeys(phase for phase, _step, _total in recorder.messages)) == list(_PLANNER_PHASES)


# --------------------------------------------------------------------------
# The Rebalancer's exposure covers the whole portfolio, with a cash row (developer's decision 4 of 13/11, project 67)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("build", "adapter", "run"),
    [(_pac_request, PAC_PLAN_INPUT_ADAPTER, plan_pac_allocation), (reb.t4, REBALANCER_PLAN_INPUT_ADAPTER, plan_rebalancing)],
    ids=["pac", "rebalancer"],
)
def test_exposure_rows_take_their_names_from_exposure_labels(build, adapter, run) -> None:
    """The request names a category once: the plan's exposure rows carry that name."""
    payload = build()
    (equity,) = [item for item in payload["exposure_labels"] if (item["dimension"], item["category_id"]) == ("asset_type", "equity")]
    equity["label"] = "Named once for every Asset"

    rows = run(adapter.validate_python(payload)).primary_solution.exposure_rows

    assert {row.label for row in rows if row.dimension == "asset_type" and getattr(row, "category_id", None) == "equity"} == {"Named once for every Asset"}


def test_rebalancer_exposure_is_on_the_whole_portfolio_with_a_cash_row() -> None:
    """T4 (A 5 000, B 4 800, cash 200, F = 10 000; buy 195 of B with a 5 EUR fee, W = 9 995): every dimension has its
    categories and exactly one ``cash`` row. Before is on F, the target on the items' weights (not renormalised), after on
    W; the cash row is present even where its target and its final value are zero."""
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t4()))
    assert result.result_state == "ready_incumbent"
    rows = result.primary_solution.exposure_rows
    expected = {"before": Fraction(9_800, 10_000), "target": Fraction(1), "after": Fraction(9_995, 9_995)}
    expected_cash = {"before": Fraction(200, 10_000), "target": Fraction(0), "after": Fraction(0)}
    for dimension in ("asset_type", "sector", "geography"):
        dimension_rows = [row for row in rows if row.dimension == dimension]
        (cash,) = [row for row in dimension_rows if row.kind == "cash"]
        (category,) = [row for row in dimension_rows if row.kind == "category"]
        for row, values in ((category, expected), (cash, expected_cash)):
            read = {"before": _available(row.before_weight), "target": _exact(row.target_weight), "after": _available(row.final_weight)}
            assert read == values, (dimension, row.kind)
    (equity,) = [row for row in rows if row.dimension == "asset_type" and row.kind == "category"]
    assert (equity.category_id, equity.label) == ("equity", "Equity")
    assert not hasattr(next(row for row in rows if row.kind == "cash"), "category_id")


def test_rebalancer_exposure_cash_row_reads_the_cash_items() -> None:
    """A cash item with a weight (A 0.50, B 0.48, cash 0.02 on T4): the cash row's target is the cash item's weight, the
    categories hold the Assets' weights as they are, and each base still sums to one, as the schema checks it."""
    payload = reb.t4()
    payload["target_weights"] = [
        {"kind": "asset", "asset_id": "asset-a", "weight": "0.5", "minimum": None, "maximum": None},
        {"kind": "asset", "asset_id": "asset-b", "weight": "0.48", "minimum": None, "maximum": None},
        {"kind": "cash", "broker_id": reb.BROKER, "currency": "EUR", "weight": "0.02", "minimum": None, "maximum": None},
    ]
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(payload))
    assert result.result_state in ("ready_incumbent", "ready_no_op"), result.issues
    solution = result.primary_solution
    accounts = solution.plan_accounts
    initial, final = _exact(accounts.initial_wealth.value), _exact(accounts.final_wealth.value)
    for dimension in ("asset_type", "sector", "geography"):
        rows = [row for row in solution.exposure_rows if row.dimension == dimension]
        (cash,) = [row for row in rows if row.kind == "cash"]
        assert _exact(cash.target_weight) == Fraction(1, 50)
        assert _available(cash.before_weight) == (initial - _exact(solution.accounting.current_invested.value)) / initial
        assert _available(cash.final_weight) == (final - _exact(solution.accounting.final_invested.value)) / final
        assert sum(_exact(row.target_weight) for row in rows) == 1
        assert sum(_available(row.before_weight) for row in rows) == sum(_available(row.final_weight) for row in rows) == 1
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_python(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_python(result, mode="json")) == result


def test_rebalancer_exposure_weight_at_a_zero_base() -> None:
    """The report's weight: unavailable for its base's own reason at a zero base, the exact ratio otherwise."""
    assert rebalancer_report._weight(R(5), R(0), "zero_final_wealth").reason == "zero_final_wealth"
    assert _available(rebalancer_report._weight(R(5), R(20), "zero_final_wealth")) == Fraction(1, 4)


def _available(value) -> Fraction:
    assert value.kind == "available", value
    return _exact(value.value)


def _exact(number) -> Fraction:
    return exact_fraction(number)


def test_a_stage_error_before_any_plan_is_not_an_execution_failure() -> None:
    """SCIP failing inside the first stage, before it holds any plan, still answers a planner result.

    The gallery's PAC draft of 19/11/2026 (mock data, contract 2.0.0) at EUR/USD 1.0792 with every cash amount and the
    contribution multiplied by 300: SCIP fails inside ``fixed_l2`` in under a second, deterministically, and
    ``_optimize_stage`` raises ``SolverStageError``, which the Tool reports as ``execution_failed`` (consultant REB,
    R1-A, ``r1a_err``). It was a known defect, reported as an expected failure until SLIP-A2b of project 67: the PAC's
    ``fixed_l2`` stage is retired with the common cascade, and the same request now answers a plan.
    """
    request = _validated(_fixture("pac_plan_request.stage-error-fixed-l2.2-0-0.json"))
    result = plan_pac_allocation(request, solver_time_budget_seconds=_TOOL_ENGINE_WINDOW_SECONDS)
    assert result.result_state in ("ready_incumbent", "ready_no_op", "ready_no_incumbent"), result.result_state


# --------------------------------------------------------------------------
# PN-LIMITI (release 1.5) — the answer's byte cap: a request the parameter cap admits gets an answer the result cap admits.
#
# The limits of each request leave one plan alone, an order for every Asset, so any plan the search publishes is that plan
# and its size depends neither on the clock nor on the seeds (only the solver's own gaps change, a few bytes).
# --------------------------------------------------------------------------
def _pac_that_buys_every_asset() -> dict:
    """The PAC on one Broker with 299 Assets and no composition: every Asset's minimum is its route's cap, 7 units, and the
    cash pays them all. The routes leave out their defaults, which makes room for the minimums under the parameter cap."""
    payload = make(299, 1, fixed=("1.00",), cash=("2500000.00",))
    del payload["exposure_labels"]
    for asset, entry, route in zip(payload["assets"], payload["target_weights"], payload["order_routes"], strict=True):
        del asset["exposures"], route["minimum_if_active"], route["execution_margin_rate"]
        route["cap"]["quantity"] = "7"
        entry["minimum"] = amount_limit(str(7 * Decimal(asset["quote"]["amount"])))
    return payload


def _rebalancer_that_trades_every_asset() -> dict:
    """The selling Rebalancer on one Broker with 136 Assets: the limits hold each Asset 10 above its value today (the first
    four) or 10 below it (the others), in its own currency. Every second Asset is in USD, where an order moves 1 USD (0.92
    EUR): a band of 0.30 EUR either side holds one amount."""
    payload = reb.grid(136, 1, sells=True)
    for index, (entry, holding) in enumerate(zip(payload["target_weights"], payload["holdings"], strict=True)):
        final = Decimal(holding["planning_quantity"]) + (10 if index < 4 else -10)
        band = Decimal(0)
        if index % 2:
            final, band = round(final / Decimal(payload["fx_rates"]["EUR/USD"]), 2), Decimal("0.30")
        entry["minimum"], entry["maximum"] = amount_limit(str(final - band)), amount_limit(str(final + band))
    return payload


@pytest.mark.parametrize(
    ("tool_code", "build", "plan", "input_adapter", "output_adapter", "ordered"),
    [
        pytest.param("pac_allocator", _pac_that_buys_every_asset, plan_pac_allocation, PAC_TOOL_INPUT_ADAPTER, PAC_TOOL_OUTPUT_ADAPTER, "7", id="pac-299-assets"),
        pytest.param("portfolio_rebalancer", _rebalancer_that_trades_every_asset, plan_rebalancing, REBALANCER_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_OUTPUT_ADAPTER, "10", id="rebalancer-sells-136-assets"),
    ],
)
def test_a_plan_with_an_order_for_every_asset_fits_the_result_cap(tool_code: str, build, plan, input_adapter, output_adapter, ordered: str) -> None:
    """A large request the platform admits gets its answer: before PN-LIMITI the user waited for the whole search and read
    ``output_limit_exceeded``. Both caps are the shipped «plan» operation's own under the platform's, and both sizes are the
    bytes the worker counts."""
    declared = next(policy for policy in ToolPluginRegistry.get_definition(tool_code).descriptor.operations if policy.operation == "plan")
    caps = effective_operation(declared, ToolPlatformPolicy())
    payload = build()
    request = encode_json(payload)
    assert len(request) <= caps.max_parameter_bytes, "PREMISE: the platform admits the request"

    result = plan(input_adapter.validate_json(request, strict=True), solver_time_budget_seconds=3.0)

    assert result.result_state == "ready_incumbent"
    wire = output_adapter.dump_python(result, mode="json", by_alias=True)
    orders = {row["asset_id"]: row["instruction"] for row in wire["primary_solution"]["order_rows"]}
    assert orders.keys() == {asset["asset_id"] for asset in payload["assets"]}, "PREMISE: an order for every Asset"
    assert {row["quantity"] if row["kind"] == "whole_quantity" else row["amount"]["amount"] for row in orders.values()} == {ordered}, "PREMISE: the one plan the limits leave"
    size = len(encode_json(wire))
    assert size <= caps.max_result_bytes, f"{size} bytes of answer against a cap of {caps.max_result_bytes}"
