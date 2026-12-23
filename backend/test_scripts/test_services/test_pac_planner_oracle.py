"""Contract tests for the zero-SCIP-dependency exhaustive PAC/Rebalancer oracle.

The module under test is a **test instrument**, not production code. Since
D-X1 (SCIP is the only production search engine, and its own status is the
proof) it lives in the test tree, at
`backend/test_scripts/test_services/_pac_exhaustive_oracle.py`, where it
stays the independent referee that the solver and proof suites cross-check
SCIP and the Decimal evaluator against on small domains. It has no
production role: production cannot import it, and
`test_exhaustive_oracle_is_test_only` (planner suite) guards that. Its
contract still matters, because a referee that enumerates the wrong domain
or picks the wrong optimum would make every cross-check it backs vacuous.

All scenarios are small, pure, in-memory witnesses built by hand (mostly by
reusing the frozen-record fixture helpers from
`test_pac_planner_evaluator.py`, its sibling suite). Nothing here touches
the database, server, clock, or network, and `_pac_exhaustive_oracle.py`
itself is treated as frozen: every assertion below is a read of its
behaviour, never a patch around it.

`run_exhaustive_oracle` explicitly promises to never re-derive feasibility
or objective values itself — it only replays `evaluate_exact_candidate`,
already exercised in full by the sibling suite, and then searches/compares.
So the tests here are deliberately not about re-proving the evaluator's
accounting; they are about the oracle's own three jobs: (1) enumerating
the right domain, (2) picking the lexicographically-best feasible
candidate out of it without silently re-deriving anything, and (3)
refusing to enumerate a domain that is too large rather than truncating it
silently.

Item 1's "exhaustive equality" test in particular builds its own
independent oracle-of-the-oracle: it collects every candidate's
`evaluate_exact_candidate` result itself and computes the expected
lexicographic best with its own, differently-written comparison — it does
not import or reuse `_pac_exhaustive_oracle.py`'s private `_lexicographic_key`.

Item 3b fixes an expected optimum by hand, independently of both SCIP and the
oracle's own search: on `_credit_tie_fx_scenario` the cap-limited best needs
the 7.5 USD of an exact FX-credit tie, and a credit -- rounded against the
plan -- posts its floor, 7 USD, so the optimum is the next-best point, which
converts an exact 6 USD. The solver suite reuses that fixture in its
oracle-agreement gate. Item 3c sweeps whole small domains and re-derives
every rounded posting with its own `Fraction` arithmetic: credits at their
floor, debits at their ceiling, one currency quantum at most.

Several monetary/FX fixtures in the sibling suite (e.g. `_funding_fx_scenario`)
use a `CENT` currency quantum and blow up combinatorially fast once funding
and FX decisions are free at the same time (`estimate_oracle_domain_size`
reaches roughly 1.2 billion for that one fixture) — exactly the case
`OracleDomainTooLargeError` exists to refuse. Any fixture below that needs
`run_exhaustive_oracle` to actually *finish* therefore uses a coarse,
whole-currency-unit quantum and small route caps to keep the domain in the
tens/low-hundreds, so the suite stays fast and deterministic.
"""

from __future__ import annotations

import time
from dataclasses import replace
from fractions import Fraction
from functools import partial
from itertools import product
from types import SimpleNamespace
from typing import Callable

import pytest

from backend.app.services.pac_allocator.evaluation.errors import ExactEvaluatorError
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.models import DecisionAccess, ExactEvaluation, ExactLimit, ExactPlannerScenario, ExactTargetFidelity, ExactTargetWeight
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services._pac_exhaustive_oracle import (
    MAX_EXHAUSTIVE_ORACLE_CANDIDATES,
    OracleDomainTooLargeError,
    estimate_oracle_domain_size,
    run_exhaustive_oracle,
)
from backend.test_scripts.test_services._pac_fx_decisions import fx_id
from backend.test_scripts.test_services.test_pac_planner_evaluator import (
    ONE,
    ZERO,
    R,
    _asset,
    _broker,
    _candidate,
    _capability,
    _cash,
    _decision,
    _deployment_over,
    _fee,
    _funding_fx_scenario,
    _funding_route,
    _fx_rate,
    _invest_and_sell_scenario,
    _min_fragmentation_scenario,
    _objective_map,
    _order_route,
    _pac_scenario,
    _scenario,
)

# --------------------------------------------------------------------------
# Local scenario fixtures
# --------------------------------------------------------------------------


def _two_asset_pac_scenario() -> ExactPlannerScenario:
    """Two independent buy routes, each capped at 3 quanta (4 values: 0-3).

    Gives a small (16-candidate) but genuinely two-dimensional domain: one
    decision alone would not exercise the cartesian-product enumeration or
    give the lexicographic tie-break vector more than one component.
    """
    capability = _capability("capability:a")
    fee = _fee("fee:buy:a", capability.capability_id, "buy")
    broker = _broker("broker:a", (capability,), (fee,))
    return _scenario(
        "scenario:two-asset",
        product="pac",
        policy="proportional",
        assets=(
            _asset("asset:a", price=R(10)),
            _asset("asset:b", price=R(20)),
        ),
        brokers=(broker,),
        existing_cash=(_cash("cash:a", "broker:a", R(100)),),
        order_routes=(
            _order_route(
                "route:buy:a",
                broker_id="broker:a",
                asset_id="asset:a",
                capability=capability,
                fee_id=fee.fee_schedule_id,
                side="buy",
                cap=R(3),
                priority=1,
            ),
            _order_route(
                "route:buy:b",
                broker_id="broker:a",
                asset_id="asset:b",
                capability=capability,
                fee_id=fee.fee_schedule_id,
                side="buy",
                cap=R(3),
                priority=2,
            ),
        ),
    )


def _coarse_funding_fx_scenario() -> ExactPlannerScenario:
    """A funding+FX+buy scenario shaped like the sibling suite's
    `_funding_fx_scenario`, but deliberately detuned to keep the domain
    small: a whole-currency-unit quantum (`ONE`, not `CENT`) and a cheaper
    asset so the buy decision is not clamped to a single value by the
    resource constraint.

    `_funding_fx_scenario` itself has `estimate_oracle_domain_size` in the
    ~1.2 billion range (see the module docstring) precisely because it
    uses a cent quantum over ~200 currency units of funding/FX headroom;
    this local variant keeps the same three free decision families
    (funding_transfer, fx_debit, buy_quantum) but at a domain small enough
    to actually enumerate in a test.
    """
    capability = _capability("capability:usd")
    buy_fee = _fee("fee:buy:usd", capability.capability_id, "buy", currency="USD")
    destination = _broker("broker:destination", (capability,), (buy_fee,))
    source = _broker("broker:source")
    return _scenario(
        "scenario:coarse-funding-fx",
        product="pac",
        policy="proportional",
        assets=(_asset("asset:a", price=R(5), currency="USD"),),
        brokers=(destination, source),
        existing_cash=(_cash("cash:source", source.broker_id, R(12)),),
        funding_routes=(
            _funding_route(
                "route:funding:eur",
                broker_id=destination.broker_id,
                source_kind="existing_cash",
                source_id="cash:source",
                amount=R(12),
                priority=2,
            ),
        ),
        order_routes=(
            _order_route(
                "route:buy:usd",
                broker_id=destination.broker_id,
                asset_id="asset:a",
                capability=capability,
                fee_id=buy_fee.fee_schedule_id,
                side="buy",
                cap=R(2),
                priority=5,
            ),
        ),
        fx_rates=(_fx_rate("EUR", "USD", R(6, 5)),),
        fx_spread_rate=R(1, 100),
        currency_quantums=(("EUR", ONE), ("USD", ONE)),
    )


def _credit_tie_fx_scenario(*, price: ExactRatio, cap: ExactRatio, fee_rate: ExactRatio = ZERO, rate: ExactRatio = R(3, 2)) -> ExactPlannerScenario:
    """A funding+FX+buy scenario in which an exact **credit** tie is
    reachable and, by default, every debit sits on a quantum multiple.

    A 3/2 EUR/USD rate with a zero spread and whole-unit quanta converts every
    odd EUR amount into an exact `.5` USD -- a tie of the USD quantum (5 EUR
    -> exactly 7.5 USD). A credit is rounded against the plan, so even at a
    tie it posts its floor (7 USD), never the round-half-up neighbour. With a
    whole USD `price` and the default zero `fee_rate`, every buy debit is a
    whole USD and no fee is posted, so no debit moves when rounded; a
    fractional `price` or a nonzero `fee_rate` (Item 3c) makes the debits
    fractional too.

    The compiled model encodes a posted credit `q*u` under the rows
    `q*u <= exact` and `exact <= q*u + q`. Off a quantum multiple they pin
    `u` to the floor itself; only at an exact multiple do they also admit one
    quantum less -- a smaller credit, which nothing can prefer: the posted
    credit enters every ledger `>= 0` row with a `+` sign and no objective at
    all. On this fixture the compiled model's feasible set must therefore
    equal the exact one. 5 EUR of existing cash at the source broker is the
    only money; the destination broker holds the USD route. ``rate`` (3/2 by
    default) is the EUR/USD rate: a whole one never makes a tie, so no credit
    ever rounds (SLIP of project 67: the prudent model's reserve is then zero).
    """
    capability = _capability("capability:usd")
    buy_fee = _fee("fee:buy:usd", capability.capability_id, "buy", currency="USD", rate=fee_rate)  # zero by default: no fee posted
    destination = _broker("broker:destination", (capability,), (buy_fee,))
    source = _broker("broker:source")
    return _scenario(
        "scenario:credit-tie-fx",
        product="pac",
        policy="proportional",
        assets=(_asset("asset:a", price=price, currency="USD"),),
        brokers=(destination, source),
        existing_cash=(_cash("cash:source", source.broker_id, R(5)),),
        funding_routes=(
            _funding_route(
                "route:funding:eur",
                broker_id=destination.broker_id,
                source_kind="existing_cash",
                source_id="cash:source",
                amount=R(5),
                priority=2,
            ),
        ),
        order_routes=(
            _order_route(
                "route:buy:usd",
                broker_id=destination.broker_id,
                asset_id="asset:a",
                capability=capability,
                fee_id=buy_fee.fee_schedule_id,
                side="buy",
                cap=cap,
                priority=5,
            ),
        ),
        fx_rates=(_fx_rate("EUR", "USD", rate),),
        fx_spread_rate=ZERO,
        currency_quantums=(("EUR", ONE), ("USD", ONE)),
    )


# --------------------------------------------------------------------------
# Local small helpers
# --------------------------------------------------------------------------


def _fake_view(*decisions: DecisionAccess) -> SimpleNamespace:
    """A minimal duck-typed stand-in for `ExactPolicyView`.

    `estimate_oracle_domain_size` only ever reads `view.decisions` (it is
    the only attribute it accesses; see `_pac_exhaustive_oracle.py`), so item 8's
    domain-size unit tests can probe `DecisionAccess` combinations
    directly without paying for a full scenario/view build.
    """
    return SimpleNamespace(decisions=tuple(decisions))


class _Cancelled(RuntimeError):
    """Local cooperative-cancellation sentinel for the checkpoint tests."""


class _CountingCheckpoint:
    """Records how many times it was called; never raises."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> None:
        self.calls += 1


class _RaiseAfterCheckpoint:
    """Raises `_Cancelled` once it has been called more than `trigger_after` times."""

    def __init__(self, trigger_after: int) -> None:
        self.trigger_after = trigger_after
        self.calls = 0

    def __call__(self) -> None:
        self.calls += 1
        if self.calls > self.trigger_after:
            raise _Cancelled(f"cancelled after {self.calls} checkpoint call(s)")


def _unsafe_frozen_exact_access_missing_frozen_quanta() -> DecisionAccess:
    """Build a `frozen_exact` `DecisionAccess` with `frozen_quanta=None`.

    `DecisionAccess.__post_init__` (via `_validate_decision_mode`) forbids
    exactly this combination for any normally-constructed instance, so the
    only way to reach it is to bypass `__init__`/`__post_init__` the same
    way the sibling suite's own `_unsafe_candidate_decision` does. This
    exists to exercise `_pac_exhaustive_oracle.py`'s defensive
    `if access.frozen_quanta is None: raise OracleDomainTooLargeError(...)`
    branch, which is otherwise dead code reachable only through malformed
    data (see the "surprising finding" reported alongside this suite).
    """
    access = object.__new__(DecisionAccess)
    object.__setattr__(access, "decision_id", "funding:route:unsafe")
    object.__setattr__(access, "family", "funding_transfer")
    object.__setattr__(access, "mode", "frozen_exact")
    object.__setattr__(access, "entity_refs", ())
    object.__setattr__(access, "lower_quanta", 0)
    object.__setattr__(access, "upper_quanta", 100)
    object.__setattr__(access, "baseline_quanta", 0)
    object.__setattr__(access, "frozen_quanta", None)
    return access


# Item 3c: posting families by the side of the plan they round against --
# credits at their floor, debits at their ceiling, exact flows never rounded.
_CREDIT_FAMILIES = frozenset({"fx_credit", "gross_sell_credit"})
_DEBIT_FAMILIES = frozenset({"buy_debit", "buy_fee", "sell_fee", "broker_withheld_tax", "self_reserved_tax"})
_EXACT_FAMILIES = frozenset({"initial_selected", "funding_in", "funding_out", "fx_debit"})
_WHOLE_UNIT_QUANTA = {"EUR": Fraction(1), "USD": Fraction(1)}  # every Item 3c fixture's `currency_quantums`


def _fraction(value: ExactRatio) -> Fraction:
    return Fraction(value.numerator, value.denominator)


def _rounded_against_the_plan(family: str, exact: Fraction, quantum: Fraction) -> Fraction:
    """`exact` rounded against the plan at `quantum`, with plain `Fraction`
    floor division -- never the production rounding helpers: a credit at its
    floor, a debit at its ceiling.
    """
    if family in _CREDIT_FAMILIES:
        return quantum * (exact // quantum)
    return quantum * -((-exact) // quantum)


def _assert_postings_round_against_the_plan(evaluation: ExactEvaluation, point: tuple[int, ...]) -> set[str]:
    """Check every posting of one evaluation; return the rounded families
    seen off a quantum multiple (the evidence that the check had teeth).
    """
    off_quantum: set[str] = set()
    for posting in evaluation.postings:
        exact, posted = _fraction(posting.exact_amount), _fraction(posting.posted_amount)
        if posting.family in _EXACT_FAMILIES:
            assert (posting.quantum, posted) == (None, exact), (point, posting.posting_id)
            continue
        assert posting.family in _CREDIT_FAMILIES | _DEBIT_FAMILIES, (point, posting.posting_id)
        quantum = _WHOLE_UNIT_QUANTA[posting.currency]
        assert _fraction(posting.quantum) == quantum, (point, posting.posting_id)
        assert posted == _rounded_against_the_plan(posting.family, exact, quantum), (point, posting.posting_id, exact, posted)
        assert 0 <= _fraction(posting.accounting_rounding_adjustment) < quantum, (point, posting.posting_id)  # debit-positive: a cost to the plan, under one quantum
        if exact % quantum:
            off_quantum.add(posting.family)
    return off_quantum


def _assert_conversions_never_gain_value(evaluation: ExactEvaluation, point: tuple[int, ...], valuation_currency: str) -> None:
    """Per conversion, the posted credit is at most the exact one, and --
    valued back into the source currency at the approved rate -- at most the
    source debit: a conversion never hands the plan more than it gave up.
    The source currency is the valuation currency, so the debit is its own
    value.
    """
    for conversion in evaluation.fx:
        assert conversion.source_currency == valuation_currency, (point, conversion.decision_id)
        posted = _fraction(conversion.posted_destination_credit)
        assert posted <= _fraction(conversion.exact_destination_credit), (point, conversion.decision_id)
        assert posted / _fraction(conversion.approved_rate) <= _fraction(conversion.source_debit), (point, conversion.decision_id)


# --------------------------------------------------------------------------
# Public API surface: constant + error taxonomy (bonus, ties to the task's
# "Public API surface to test" list)
# --------------------------------------------------------------------------


def test_oracle_public_constant_and_error_taxonomy_are_stable() -> None:
    assert MAX_EXHAUSTIVE_ORACLE_CANDIDATES == 200_000
    assert issubclass(OracleDomainTooLargeError, ExactEvaluatorError)


# --------------------------------------------------------------------------
# Item 8: estimate_oracle_domain_size, hand-built DecisionAccess combinations
# --------------------------------------------------------------------------


def test_estimate_oracle_domain_size_disabled_contributes_one() -> None:
    disabled = DecisionAccess(
        decision_id="disabled",
        family="buy_quantum",
        mode="disabled",
        entity_refs=(),
        lower_quanta=0,
        upper_quanta=0,
        baseline_quanta=0,
        frozen_quanta=None,
    )
    assert estimate_oracle_domain_size(_fake_view(disabled)) == 1


def test_estimate_oracle_domain_size_frozen_exact_contributes_one_regardless_of_bounds() -> None:
    # upper_quanta (2000) is far wider than the single frozen point (777):
    # a frozen_exact decision must contribute exactly one value, never the
    # naive upper-lower+1 span.
    frozen = DecisionAccess(
        decision_id="frozen",
        family="funding_transfer",
        mode="frozen_exact",
        entity_refs=(),
        lower_quanta=0,
        upper_quanta=2000,
        baseline_quanta=777,
        frozen_quanta=777,
    )
    assert estimate_oracle_domain_size(_fake_view(frozen)) == 1


def test_estimate_oracle_domain_size_mutable_is_upper_minus_lower_plus_one() -> None:
    mutable = DecisionAccess(
        decision_id="mutable",
        family="buy_quantum",
        mode="mutable",
        entity_refs=(),
        lower_quanta=0,
        upper_quanta=4,
        baseline_quanta=0,
        frozen_quanta=None,
    )
    assert estimate_oracle_domain_size(_fake_view(mutable)) == 5


def test_estimate_oracle_domain_size_additive_only_is_upper_minus_lower_plus_one() -> None:
    additive_only = DecisionAccess(
        decision_id="additive",
        family="buy_quantum",
        mode="additive_only",
        entity_refs=(),
        lower_quanta=2,
        upper_quanta=6,
        baseline_quanta=2,
        frozen_quanta=None,
    )
    assert estimate_oracle_domain_size(_fake_view(additive_only)) == 5


def test_estimate_oracle_domain_size_is_the_product_across_decisions() -> None:
    disabled = DecisionAccess(
        decision_id="disabled",
        family="buy_quantum",
        mode="disabled",
        entity_refs=(),
        lower_quanta=0,
        upper_quanta=0,
        baseline_quanta=0,
        frozen_quanta=None,
    )
    frozen = DecisionAccess(
        decision_id="frozen",
        family="funding_transfer",
        mode="frozen_exact",
        entity_refs=(),
        lower_quanta=0,
        upper_quanta=2000,
        baseline_quanta=777,
        frozen_quanta=777,
    )
    mutable = DecisionAccess(
        decision_id="mutable",
        family="buy_quantum",
        mode="mutable",
        entity_refs=(),
        lower_quanta=0,
        upper_quanta=4,
        baseline_quanta=0,
        frozen_quanta=None,
    )
    additive_only = DecisionAccess(
        decision_id="additive",
        family="buy_quantum",
        mode="additive_only",
        entity_refs=(),
        lower_quanta=2,
        upper_quanta=6,
        baseline_quanta=2,
        frozen_quanta=None,
    )
    # 1 (disabled) * 1 (frozen_exact) * 5 (mutable 0-4) * 5 (additive_only 2-6)
    assert estimate_oracle_domain_size(_fake_view(disabled, frozen, mutable, additive_only)) == 25


# --------------------------------------------------------------------------
# Item 2: objective ordering contract
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "build_scenario",
    [_pac_scenario, _min_fragmentation_scenario],
    ids=["proportional", "min_fragmentation"],
)
def test_objective_codes_match_view_objectives_sorted_by_ascending_ordinal(
    build_scenario: Callable[[], ExactPlannerScenario],
) -> None:
    """`result.objective_codes` must equal `view.objectives` sorted by
    ordinal — built from the view itself, never a hardcoded cascade
    string, so this stays correct if ordinals are ever renumbered.

    Parametrized across two different PAC policies (different cascades,
    different lengths) so the "sorted by ordinal" claim is not an
    accident of one particular objective list.
    """
    scenario = build_scenario()
    view = build_exact_policy_view(scenario)
    expected = tuple(objective.code for objective in sorted(view.objectives, key=lambda objective: objective.ordinal))
    result = run_exhaustive_oracle(scenario, view)
    assert result.objective_codes == expected


def test_pac_proportional_cascade_matches_documented_contract() -> None:
    """The PAC `proportional` cascade is a real, specific product contract, so unlike the test above, this one is allowed to
    hardcode it: since SLIP of project 67 it is the common one (SLIP-0 §5.2, §6.4), the score then the tie-breaks
    «fewest operations» and «route priority»; the PAC's five stages are retired.
    """
    scenario = _pac_scenario()
    view = build_exact_policy_view(scenario)
    result = run_exhaustive_oracle(scenario, view)
    assert result.objective_codes == (
        "plan_score",
        "operation_count",
        "route_priority",
    )


# --------------------------------------------------------------------------
# Item 1: exhaustive equality, non-circular (independent oracle-of-the-oracle)
# --------------------------------------------------------------------------


def test_exhaustive_equality_matches_independent_lexicographic_scan() -> None:
    """Collect every candidate's evaluation independently (not via
    `run_exhaustive_oracle`), compute the expected lexicographic best with
    a differently-written comparison, and assert the oracle agrees.

    This intentionally does not import or call `_pac_exhaustive_oracle.py`'s private
    `_lexicographic_key`/`_ordered_objective_refs` — the sort key below is
    a separate implementation, so a bug shared between the module and a
    naive copy of its own logic could not hide from this test.
    """
    scenario = _two_asset_pac_scenario()
    view = build_exact_policy_view(scenario)
    decision_a = exact_decision_id("buy_quantum", "route:buy:a")
    decision_b = exact_decision_id("buy_quantum", "route:buy:b")

    # Independently enumerate the full 4x4 domain by hand.
    manual_evaluations = []
    for quanta_a in range(0, 4):
        for quanta_b in range(0, 4):
            candidate = _candidate(
                view,
                {decision_a: quanta_a, decision_b: quanta_b},
                candidate_id=f"manual:{quanta_a}:{quanta_b}",
            )
            evaluation = evaluate_exact_candidate(scenario, view, candidate)
            manual_evaluations.append((candidate, evaluation))

    feasible = [(candidate, evaluation) for candidate, evaluation in manual_evaluations if evaluation.feasible]
    assert len(manual_evaluations) == 16
    assert len(feasible) == 16  # every combination is feasible for this scenario

    ordered_ref_ids = tuple(objective.ref_id for objective in sorted(view.objectives, key=lambda objective: objective.ordinal))

    def independent_sort_key(item: tuple[object, object]) -> tuple[tuple, tuple[int, ...]]:
        _candidate_obj, evaluation = item
        values_by_ref_id = {objective.ref_id: objective.value for objective in evaluation.objectives}
        stage_values = tuple(values_by_ref_id[ref_id] for ref_id in ordered_ref_ids)
        return stage_values, evaluation.canonical_tie_quanta

    best_candidate, best_evaluation = min(feasible, key=independent_sort_key)

    result = run_exhaustive_oracle(scenario, view)
    assert result.enumerated_candidates == 16
    assert result.feasible_candidates == 16
    assert result.best_candidate is not None
    assert result.best_evaluation is not None

    expected_quanta = {decision.decision_id: decision.quanta for decision in best_candidate.decisions}
    actual_quanta = {decision.decision_id: decision.quanta for decision in result.best_candidate.decisions}
    assert actual_quanta == expected_quanta

    # Byte-identical frozen-dataclass equality once candidate_id (which
    # legitimately differs between a hand-built and an oracle-built
    # candidate) is normalized away.
    assert replace(result.best_evaluation, candidate_id="normalized") == replace(best_evaluation, candidate_id="normalized")


# --------------------------------------------------------------------------
# Item 4: domain-too-large
# --------------------------------------------------------------------------


def test_domain_too_large_raises_fast_for_the_funding_fx_scenario_at_default_cap() -> None:
    """The sibling suite's own `_funding_fx_scenario` (cent quantum, free
    funding+FX) has a domain in the ~1.2 billion range — the empirical
    finding this whole suite's coarse fixtures exist to avoid. At the
    default cap, `run_exhaustive_oracle` must refuse it instead of
    enumerating, and must do so fast (it can only be fast if the check
    happens before entering the cartesian-product loop).
    """
    scenario = _funding_fx_scenario()
    view = build_exact_policy_view(scenario)
    domain_size = estimate_oracle_domain_size(view)
    assert domain_size > MAX_EXHAUSTIVE_ORACLE_CANDIDATES
    assert domain_size > 1_000_000_000  # order-of-magnitude check on the ~1.2B empirical finding

    started_at = time.monotonic()
    with pytest.raises(OracleDomainTooLargeError):
        run_exhaustive_oracle(scenario, view)
    elapsed = time.monotonic() - started_at
    assert elapsed < 1.0, "the domain-size cap must be checked before enumeration, not discovered by exhausting it"


def test_domain_too_large_boundary_at_exact_candidate_count() -> None:
    """`max_candidates == domain_size` must succeed; `domain_size - 1` must raise."""
    scenario = _two_asset_pac_scenario()
    view = build_exact_policy_view(scenario)
    domain_size = estimate_oracle_domain_size(view)
    assert domain_size == 16

    result = run_exhaustive_oracle(scenario, view, max_candidates=domain_size)
    assert result.enumerated_candidates == domain_size

    with pytest.raises(OracleDomainTooLargeError):
        run_exhaustive_oracle(scenario, view, max_candidates=domain_size - 1)


# --------------------------------------------------------------------------
# Item 3: multi-decision composition (funding_transfer + fx_debit + buy_quantum)
# --------------------------------------------------------------------------


def test_multi_decision_composition_ties_are_full_length_and_best_is_never_rederived() -> None:
    scenario = _coarse_funding_fx_scenario()
    view = build_exact_policy_view(scenario)

    families = {decision.family for decision in view.decisions}
    assert families == {"funding_transfer", "fx_debit", "buy_quantum"}
    assert all(decision.mode == "mutable" for decision in view.decisions)

    domain_size = estimate_oracle_domain_size(view)
    assert domain_size == 585  # small enough to run in a fraction of a second

    result = run_exhaustive_oracle(scenario, view)
    assert result.enumerated_candidates == domain_size
    assert result.feasible_candidates > 0
    assert result.best_candidate is not None
    assert result.best_evaluation is not None

    # canonical_tie_quanta must be a full permutation of every decision's
    # quanta, for every candidate replayed against this view - not just
    # for the winner.
    zero_candidate = _candidate(view, {}, candidate_id="all-zero")
    upper_candidate = _candidate(
        view,
        {decision.decision_id: decision.upper_quanta for decision in view.decisions},
        candidate_id="all-upper",
    )
    for candidate in (zero_candidate, upper_candidate):
        evaluation = evaluate_exact_candidate(scenario, view, candidate)
        assert len(evaluation.canonical_tie_quanta) == len(view.decisions)
    assert len(result.best_evaluation.canonical_tie_quanta) == len(view.decisions)

    # "Never re-derive": replaying the oracle's own winner through a fresh,
    # direct evaluate_exact_candidate call must reproduce best_evaluation
    # byte-for-byte (same candidate object, so no normalization needed).
    fresh_replay = evaluate_exact_candidate(scenario, view, result.best_candidate)
    assert fresh_replay == result.best_evaluation


# --------------------------------------------------------------------------
# Item 3b: an exact FX-credit tie, posted at its floor, decides the optimum --
# the expected answer is derived by hand, independently of SCIP and of the
# oracle's own search.
# --------------------------------------------------------------------------


def test_exact_fx_credit_tie_optimum_matches_the_hand_derived_one() -> None:
    """On `_credit_tie_fx_scenario(price=2, cap=4)`, by hand:

    * Optimum. The cascade opens with the score (SLIP of project 67),
      `J = (residual² + N²) / R + C` at «Balanced», with `R` = 5 EUR of
      reachable funding. The only asset's target is all of `R`, and `b` units
      at 2 USD are worth `4b/3` EUR at the 3/2 rate, so the residual and the
      uninvested `N` are both `5 - 4b/3` and `D` is twice its square: 50,
      242/9, 98/9, 2 and 2/9 for b = 0..4. 4 units (the route cap) would be
      the unique minimum. They cost 8 USD, and the only USD is the
      conversion of at most 5 EUR (the funding cap): exactly 7.5 USD, a tie
      of the USD quantum, which a credit -- rounded against the plan -- posts
      at its floor, 7 USD. 4 units never fit, so 3 units (6 USD, with
      `fixed_l2 == 1`) are the best. They need a posted credit of at least
      6 USD: fx = 4 (an exact 6, posted 6) or fx = 5 (7.5, posted 7), with
      funding >= fx (the destination's EUR cell cannot go below zero) -- the
      points (funding, fx) = (4, 4), (5, 4) and (5, 5). (5, 5) loses the
      half dollar the floor keeps, 1/3 EUR of `C`; (4, 4) and (5, 4) lose
      nothing, `J = 2/5`, and tie on the three operations and the priority, so
      the canonical tie-break (ascending funding, fx, buy quanta) picks the
      least EUR moved: `{buy: 3, funding: 4, fx: 4}` -- an exact 6 USD credit,
      no rounding at all.
    * Feasible count. A point is feasible iff fx <= funding (destination EUR
      cell) and 2 * buy <= posted(3/2 * fx) (destination USD cell). The
      posted credits for fx = 0..5 are the floors 0, 1, 3, 4, 6 and 7 USD,
      admitting 1, 1, 2, 3, 4 and 4 buy values; summed over fx <= funding for
      funding = 0..5 that is 1 + 2 + 4 + 7 + 11 + 15 = 40.
    """
    scenario = _credit_tie_fx_scenario(price=R(2), cap=R(4))
    view = build_exact_policy_view(scenario)
    funding = exact_decision_id("funding_transfer", "route:funding:eur")
    fx = fx_id(scenario, source="EUR", destination="USD")
    buy = exact_decision_id("buy_quantum", "route:buy:usd")

    # The derivation's premises, read off the view: three free decisions, the
    # buy and funding boxes set by the caps, and the tie point inside the fx box.
    accesses = {access.decision_id: access for access in view.decisions}
    assert set(accesses) == {funding, fx, buy}
    assert all(access.mode == "mutable" and access.lower_quanta == 0 for access in accesses.values())
    assert (accesses[buy].upper_quanta, accesses[funding].upper_quanta) == (4, 5)
    assert accesses[fx].upper_quanta >= 5

    result = run_exhaustive_oracle(scenario, view)
    assert result.enumerated_candidates == estimate_oracle_domain_size(view)
    assert result.feasible_candidates == 40
    assert result.best_candidate is not None
    assert result.best_evaluation is not None

    best = result.best_evaluation
    assert {decision.decision_id: decision.quanta for decision in result.best_candidate.decisions} == {buy: 3, funding: 4, fx: 4}
    assert _objective_map(view, best)["plan_score"] == R(2, 5)

    # The optimum stands on no rounding at all: an exact 6 USD credit, posted 6.
    fx_evaluation = next(item for item in best.fx if item.source_currency == "EUR")
    assert fx_evaluation.exact_destination_credit == R(6)
    assert fx_evaluation.posted_destination_credit == R(6)
    order_evaluation = next(item for item in best.orders if item.route_id == "route:buy:usd")
    assert order_evaluation.posted_cash_amount == R(6)

    usd_cell = next(ledger for ledger in best.ledgers if ledger.broker_id == "broker:destination" and ledger.currency == "USD")
    assert (usd_cell.fx_credit, usd_cell.buy_debit) == (R(6), R(6))
    assert usd_cell.final_spendable == ZERO

    # ... and the cap-limited point the derivation rules out really is out:
    # the whole 5 EUR convert into the 7.5 USD tie, posted at its floor, 7,
    # one dollar short of the 8 USD that 4 units cost.
    tie_point = evaluate_exact_candidate(scenario, view, _candidate(view, {buy: 4, funding: 5, fx: 5}, candidate_id="credit-tie:cap"))
    tie_fx = next(item for item in tie_point.fx if item.source_currency == "EUR")
    assert (tie_fx.exact_destination_credit, tie_fx.posted_destination_credit) == (R(15, 2), R(7))
    tie_usd_cell = next(ledger for ledger in tie_point.ledgers if ledger.broker_id == "broker:destination" and ledger.currency == "USD")
    assert (tie_usd_cell.fx_credit, tie_usd_cell.buy_debit, tie_usd_cell.final_spendable) == (R(7), R(8), R(-1))
    assert tie_point.feasible is False


# --------------------------------------------------------------------------
# Item 3c: every rounded posting of every candidate in a whole small domain is
# rounded against the plan -- re-derived independently, point by point.
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("build_scenario", "off_quantum_families"),
    [
        pytest.param(partial(_credit_tie_fx_scenario, price=R(2), cap=R(4)), {"fx_credit"}, id="credit-ties"),
        pytest.param(_coarse_funding_fx_scenario, {"fx_credit"}, id="fractional-credits"),
        pytest.param(partial(_credit_tie_fx_scenario, price=R(7, 5), cap=R(4), fee_rate=R(1, 10)), {"fx_credit", "buy_debit", "buy_fee"}, id="fractional-debits-and-fees"),
    ],
)
def test_every_rounded_posting_rounds_against_the_plan_over_the_whole_domain(build_scenario: Callable[[], ExactPlannerScenario], off_quantum_families: set[str]) -> None:
    """Over the oracle's whole domain of a small FX fixture, every evaluated
    candidate -- feasible or not -- posts each rounded amount against the
    plan at its currency quantum: an `fx_credit` at `floor(exact)`, a
    `buy_debit` or `buy_fee` at `ceil(exact)`, and the exact flows
    (`initial_selected`, `funding_*`, `fx_debit`) unrounded. The accounting
    adjustment -- debit-positive, a cost to the plan -- therefore lies in
    `[0, q)` for every posting, and no conversion ever credits more value than
    it debits. Floor and ceiling are re-derived here with `Fraction`
    arithmetic, never through the production rounding helpers.

    Each fixture puts one side of the rule to the test, which the
    `off_quantum_families` barrier proves really happened:

    * `credit-ties`: every odd EUR amount converts into an exact `.5` USD tie,
      which a round-half-up credit posted one quantum higher;
    * `fractional-credits`: the coarse fixture's 1.188 effective rate lands
      credits on all kinds of fractions, and round-half-up posted every one
      of at least a half one quantum higher;
    * `fractional-debits-and-fees`: a 1.40 USD price and a 10% fee land the
      odd buy debits (1.4, 4.2 USD) and the fees of one to three units (0.14,
      0.28, 0.42 USD) below a half, where a round-half-up debit posted less
      than the order costs.
    """
    scenario = build_scenario()
    view = build_exact_policy_view(scenario)
    # Every decision is free, so its box is exactly the oracle's value range.
    assert all(access.mode == "mutable" for access in view.decisions)
    decision_ids = tuple(access.decision_id for access in view.decisions)
    boxes = tuple(range(access.lower_quanta, access.upper_quanta + 1) for access in view.decisions)

    evaluated = 0
    seen_off_quantum: set[str] = set()
    for point in product(*boxes):
        candidate = _candidate(view, dict(zip(decision_ids, point, strict=True)), candidate_id=f"grid:{evaluated}")
        evaluation = evaluate_exact_candidate(scenario, view, candidate)
        assert evaluation.candidate_valid is True, point
        evaluated += 1
        seen_off_quantum |= _assert_postings_round_against_the_plan(evaluation, point)
        _assert_conversions_never_gain_value(evaluation, point, scenario.valuation_currency)

    assert evaluated == estimate_oracle_domain_size(view)
    assert off_quantum_families <= seen_off_quantum  # non-vacuity: the rule really met fractional amounts


# --------------------------------------------------------------------------
# Item 5: no-op
# --------------------------------------------------------------------------


def test_no_op_scenario_best_candidate_is_all_zero() -> None:
    """Zero cash means the one buy decision's upper bound collapses to
    zero: the only feasible candidate is the all-zero one, and the domain
    is tiny enough that reaching this result can never trip
    `OracleDomainTooLargeError`.
    """
    scenario = _pac_scenario(cash=ZERO)
    view = build_exact_policy_view(scenario)
    assert len(view.decisions) == 1
    (only_decision,) = view.decisions
    assert only_decision.upper_quanta == 0

    domain_size = estimate_oracle_domain_size(view)
    assert domain_size == 1

    result = run_exhaustive_oracle(scenario, view)  # must not raise OracleDomainTooLargeError
    assert result.enumerated_candidates == 1
    assert result.feasible_candidates >= 1
    assert result.best_candidate is not None
    assert result.best_evaluation is not None
    assert result.best_evaluation.feasible is True

    for decision in result.best_candidate.decisions:
        access = _decision(view, decision.decision_id)
        assert decision.quanta == 0
        assert decision.quanta == access.baseline_quanta


# --------------------------------------------------------------------------
# Item 6: infeasible-exact (real research, not fabricated)
# --------------------------------------------------------------------------


def test_infeasible_exact_asset_minimum_above_reachable_cap_rejects_every_candidate() -> None:
    """Research question: can a PAC-`proportional` *primary* view ever be
    exhaustively infeasible — i.e. is the all-zero/baseline candidate
    always trivially feasible?

    Answer: **no, it is not always trivially feasible.** A minimum on an
    Asset's final value (V5, ``ENTRY_VALUE_WITHIN_LIMITS``) is a hard floor
    that doing nothing does not meet. So setting the Asset's minimum above
    the most the route can ever buy (its cap, here 3 units of EUR10 = EUR30,
    against a minimum of EUR50) makes every candidate in the domain
    infeasible, including zero. It is the construction the route's «required
    minimum» used to give (M19 took that field out of the contract); the
    entry's minimum is what obliges a buy now.
    """
    scenario = replace(_pac_scenario(route_cap=R(3)), target_weights=(ExactTargetWeight("asset:a", R(1), minimum=ExactLimit("amount", R(50))),))
    view = build_exact_policy_view(scenario)
    assert view.purpose == "primary"
    assert scenario.policy == "proportional"
    assert len(view.decisions) == 1
    (only_decision,) = view.decisions
    assert only_decision.lower_quanta == 0
    assert only_decision.upper_quanta == 3

    domain_size = estimate_oracle_domain_size(view)
    assert domain_size == 4

    # Confirm, by direct replay, that every single candidate in the domain
    # (including the all-zero one) fails specifically because of the Asset's
    # limit - not some unrelated, incidental conflict.
    for quanta in range(0, 4):
        candidate = _candidate(view, {only_decision.decision_id: quanta}, candidate_id=f"manual:{quanta}")
        evaluation = evaluate_exact_candidate(scenario, view, candidate)
        assert evaluation.feasible is False
        assert "ENTRY_VALUE_WITHIN_LIMITS" in evaluation.conflict_codes

    result = run_exhaustive_oracle(scenario, view)
    assert result.enumerated_candidates == 4
    assert result.feasible_candidates == 0
    assert result.best_candidate is None
    assert result.best_evaluation is None


# --------------------------------------------------------------------------
# Item 7: checkpoint threading
# --------------------------------------------------------------------------


def test_checkpoint_is_invoked_repeatedly_during_enumeration() -> None:
    scenario = _pac_scenario()
    view = build_exact_policy_view(scenario)
    checkpoint = _CountingCheckpoint()

    result = run_exhaustive_oracle(scenario, view, checkpoint=checkpoint)

    assert checkpoint.calls > 0
    # At least the top-of-function check plus one check per enumerated
    # candidate: proves the checkpoint is threaded through the enumeration
    # loop itself, not just accepted and checked once at entry.
    assert checkpoint.calls >= result.enumerated_candidates + 1


def test_checkpoint_cancellation_before_enumeration_propagates() -> None:
    scenario = _pac_scenario()
    view = build_exact_policy_view(scenario)
    checkpoint = _RaiseAfterCheckpoint(trigger_after=0)  # raises on the very first call

    with pytest.raises(_Cancelled):
        run_exhaustive_oracle(scenario, view, checkpoint=checkpoint)
    assert checkpoint.calls == 1


def test_checkpoint_cancellation_during_candidate_evaluation_propagates() -> None:
    """Raising deep inside the first candidate's `evaluate_exact_candidate`
    replay (not just at the oracle's own top-of-function/per-candidate
    checks) must still propagate all the way out of
    `run_exhaustive_oracle` - there is no try/except anywhere in the
    module that could swallow it.
    """
    scenario = _pac_scenario()
    view = build_exact_policy_view(scenario)
    checkpoint = _RaiseAfterCheckpoint(trigger_after=2)

    with pytest.raises(_Cancelled):
        run_exhaustive_oracle(scenario, view, checkpoint=checkpoint)
    assert checkpoint.calls == 3


# --------------------------------------------------------------------------
# Optional: frozen_exact decision (one value, not upper-lower+1)
# --------------------------------------------------------------------------


def test_frozen_exact_decision_contributes_one_value_not_its_theoretical_range() -> None:
    """`build_exact_policy_view(..., purpose="deployment")` freezes the
    funding decision to whatever the baseline consumed (per its docstring).
    The frozen decision's `upper_quanta` is *not* clamped down to the
    frozen point (it keeps the bound the decision would have had if it
    were still mutable), so a naive `upper - lower + 1` calculation and
    the oracle's real per-decision count diverge sharply here - this is
    exactly the gap `_decision_value_range`'s `frozen_exact` branch exists
    to close.

    The full `run_exhaustive_oracle` enumeration for this fixture (domain
    891) takes a couple of seconds, so this test only exercises
    `estimate_oracle_domain_size` — cheap, precise, and sufficient to
    prove the one-value-not-a-range contract.
    """
    scenario = _invest_and_sell_scenario()
    sell_view = _deployment_over(scenario, {exact_decision_id("buy_quantum", "route:buy:b"): 2})

    funding_decision_id = exact_decision_id("funding_transfer", "route:funding")
    frozen_access = _decision(sell_view, funding_decision_id)
    assert frozen_access.mode == "frozen_exact"
    assert frozen_access.frozen_quanta is not None

    naive_span = frozen_access.upper_quanta - frozen_access.lower_quanta + 1
    real_contribution = estimate_oracle_domain_size(_fake_view(frozen_access))
    assert real_contribution == 1
    assert naive_span > 1  # the whole point: naive span and real contribution disagree
    assert naive_span != real_contribution


def test_frozen_exact_with_missing_frozen_quanta_is_unreachable_via_valid_construction() -> None:
    """`_pac_exhaustive_oracle.py`'s `_decision_value_range` defensively raises
    `OracleDomainTooLargeError` if a `frozen_exact` decision has
    `frozen_quanta is None`. `DecisionAccess.__post_init__` already
    forbids constructing exactly that combination normally, so this
    branch is dead code for every valid view - reachable here only via the same
    `object.__new__`/`object.__setattr__` bypass the sibling suite uses
    for its own "unsafe" fixtures. See the surprising-finding note
    reported alongside this suite.
    """
    unsafe = _unsafe_frozen_exact_access_missing_frozen_quanta()
    with pytest.raises(OracleDomainTooLargeError, match="missing frozen_quanta"):
        estimate_oracle_domain_size(_fake_view(unsafe))


# --------------------------------------------------------------------------
# B1-12 (project 67): the exhaustive oracle confirms the small cases computed by hand
# --------------------------------------------------------------------------


def _small_case(name: str) -> ExactPlannerScenario:
    """The hand-computed cases of specifica §11, cut to the oracle's size (B1 plan, «Peso dell'oracolo»).

    T1 has no cash, so no route: one candidate. T4 and T5 buy in steps of 5 EUR with each route capped at the cash (41 × 41 and
    21 × 21 candidates; the best plans, 195 and 95, are multiples of 5). T6 has one route by whole units and no currency pair.
    """
    if name == "t1":
        return replace(cases.t1(), order_routes=())
    if name == "t4":
        return cases.t4(amount_step=ExactRatio(5), caps={"asset:a": ExactRatio(200), "asset:b": ExactRatio(200)})
    if name == "t5":
        return cases.t5(amount_step=ExactRatio(5), caps={"asset:a": ExactRatio(100), "asset:b": ExactRatio(100)})
    return cases.t6(target_fidelity=ExactTargetFidelity(kind="weighted", distance_weight=ExactRatio(4)))


@pytest.mark.parametrize(
    ("name", "domain", "best", "score"),
    [
        pytest.param("t1", 1, {}, ExactRatio(8, 25), id="t1-no-trade"),
        pytest.param("t4", 41 * 41, {cases.buy_decision("asset:b"): 39}, ExactRatio(1_001, 200), id="t4-buy-195-of-b"),
        pytest.param("t5", 21 * 21, {}, ExactRatio(2), id="t5-idle-cash-wins"),
        pytest.param("t6", 3, {cases.buy_decision("asset:a"): 1}, ExactRatio(3_205), id="t6-one-unit"),
    ],
)
def test_oracle_confirms_the_hand_computed_small_cases(name: str, domain: int, best: dict[str, int], score: ExactRatio) -> None:
    """The oracle enumerates every candidate of the reduced case and picks the plan computed by hand, with its ``J``."""
    scenario = _small_case(name)
    view = build_exact_policy_view(scenario)
    assert estimate_oracle_domain_size(view) == domain

    result = run_exhaustive_oracle(scenario, view)

    assert result.best_candidate is not None
    chosen = {item.decision_id: item.quanta for item in result.best_candidate.decisions if item.quanta}
    assert chosen == best
    score_ref = next(ref for ref in view.objectives if ref.ordinal == 1)
    assert next(item.value for item in result.best_evaluation.objectives if item.ref_id == score_ref.ref_id) == score
