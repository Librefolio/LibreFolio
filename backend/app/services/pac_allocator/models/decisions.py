"""The solver-neutral policy and decision boundary."""

from __future__ import annotations

from dataclasses import dataclass

from backend.app.services.pac_allocator.models.validation import _require_canonical_tuple, _require_currency, _require_text, _require_unique_values
from backend.app.services.pac_allocator.models.vocabulary import ConstraintEnforcement, ConstraintPhase, DecisionFamily, DecisionMode, ExactConstraintCode, ExactObjectiveCode, ExactPolicyPurpose, ExactUnitKind, ObjectiveSense, PlannerPolicy, PlannerProduct


# Solver-neutral policy/evaluation boundary ---------------------------------
@dataclass(frozen=True, slots=True)
class ExactUnit:
    kind: ExactUnitKind
    currency_code: str | None = None
    asset_id: str | None = None

    def __post_init__(self) -> None:
        currency_kinds = {"native_money", "valuation_money", "valuation_money_squared"}
        if self.kind in currency_kinds:
            if self.currency_code is None:
                raise ValueError(f"{self.kind} requires currency_code")
            _require_currency(self.currency_code, "currency_code")
        elif self.currency_code is not None:
            raise ValueError(f"{self.kind} cannot carry currency_code")
        if self.kind == "asset_quantity":
            if self.asset_id is None:
                raise ValueError("asset_quantity requires asset_id")
        elif self.asset_id is not None:
            raise ValueError(f"{self.kind} cannot carry asset_id")


@dataclass(frozen=True, slots=True)
class EntityRef:
    kind: str
    entity_id: str

    def __post_init__(self) -> None:
        _require_text(self.kind, "entity kind")
        _require_text(self.entity_id, "entity_id")


def _validate_decision_mode(
    *,
    mode: DecisionMode,
    lower_quanta: int,
    upper_quanta: int,
    baseline_quanta: int,
    frozen_quanta: int | None,
) -> None:
    if mode == "disabled":
        if (
            lower_quanta,
            upper_quanta,
            baseline_quanta,
            frozen_quanta,
        ) != (0, 0, 0, None):
            raise ValueError("disabled decisions must be fixed to zero")
    elif mode == "frozen_exact":
        if frozen_quanta is None or not lower_quanta <= frozen_quanta <= upper_quanta:
            raise ValueError("frozen_exact decisions require an in-bounds frozen value")
    elif frozen_quanta is not None:
        raise ValueError("only frozen_exact decisions can carry frozen_quanta")
    if mode == "additive_only" and lower_quanta != baseline_quanta:
        raise ValueError("additive_only lower bound must equal the frozen baseline")


@dataclass(frozen=True, slots=True)
class DecisionAccess:
    decision_id: str
    family: DecisionFamily
    mode: DecisionMode
    entity_refs: tuple[EntityRef, ...]
    lower_quanta: int
    upper_quanta: int
    baseline_quanta: int
    frozen_quanta: int | None

    def __post_init__(self) -> None:
        _require_text(self.decision_id, "decision_id")
        _require_canonical_tuple(
            self.entity_refs,
            lambda item: (item.kind, item.entity_id),
            "decision entity_refs",
        )
        integer_fields = (
            ("lower_quanta", self.lower_quanta),
            ("upper_quanta", self.upper_quanta),
            ("baseline_quanta", self.baseline_quanta),
        )
        if any(isinstance(value, bool) or not isinstance(value, int) for _name, value in integer_fields):
            raise ValueError("decision quanta bounds and baseline must be integers")
        if self.frozen_quanta is not None and (isinstance(self.frozen_quanta, bool) or not isinstance(self.frozen_quanta, int)):
            raise ValueError("frozen_quanta must be an integer")
        if self.lower_quanta < 0 or self.upper_quanta < self.lower_quanta:
            raise ValueError("decision bounds must be finite, ordered, and nonnegative")
        if not self.lower_quanta <= self.baseline_quanta <= self.upper_quanta:
            raise ValueError("baseline_quanta must lie within decision bounds")
        _validate_decision_mode(
            mode=self.mode,
            lower_quanta=self.lower_quanta,
            upper_quanta=self.upper_quanta,
            baseline_quanta=self.baseline_quanta,
            frozen_quanta=self.frozen_quanta,
        )


@dataclass(frozen=True, slots=True)
class ConstraintRef:
    ref_id: str
    code: ExactConstraintCode
    phase: ConstraintPhase
    scope: str
    entity_refs: tuple[EntityRef, ...]
    units: tuple[ExactUnit, ...]
    enforcement: ConstraintEnforcement
    bound_source: str
    public_issue_code: str | None
    explanation_key: str

    def __post_init__(self) -> None:
        _require_text(self.ref_id, "constraint ref_id")
        _require_text(self.code, "constraint code")
        _require_text(self.scope, "constraint scope")
        _require_canonical_tuple(
            self.entity_refs,
            lambda item: (item.kind, item.entity_id),
            "constraint entity_refs",
        )
        if len(self.units) != len(set(self.units)):
            raise ValueError("constraint units must not contain duplicates")
        _require_text(self.bound_source, "constraint bound_source")
        _require_text(self.explanation_key, "constraint explanation_key")


@dataclass(frozen=True, slots=True)
class ObjectiveRef:
    ref_id: str
    code: ExactObjectiveCode
    ordinal: int
    sense: ObjectiveSense
    unit: ExactUnit
    freeze_rule: str
    report_field: str
    closure_rule: str

    def __post_init__(self) -> None:
        _require_text(self.ref_id, "objective ref_id")
        _require_text(self.code, "objective code")
        if self.ordinal < 0:
            raise ValueError("objective ordinal must be nonnegative")
        _require_text(self.freeze_rule, "objective freeze_rule")
        _require_text(self.report_field, "objective report_field")
        _require_text(self.closure_rule, "objective closure_rule")


@dataclass(frozen=True, slots=True)
class TieBreakRef:
    ref_id: str
    code: str
    ordinal: int
    unit: ExactUnit
    decision_ids: tuple[str, ...]
    sense: ObjectiveSense = "min"

    def __post_init__(self) -> None:
        _require_text(self.ref_id, "tie-break ref_id")
        _require_text(self.code, "tie-break code")
        if self.ordinal < 0:
            raise ValueError("tie-break ordinal must be nonnegative")
        _require_unique_values(
            self.decision_ids,
            "tie-break decision IDs",
        )
        for decision_id in self.decision_ids:
            _require_text(decision_id, "tie-break decision ID")


def _validate_tie_break_coverage(
    tie_breaks: tuple[TieBreakRef, ...],
    decision_by_id: dict[str, DecisionAccess],
) -> None:
    # Which cell pays a tax is no tie-break: the same tax, split another way, is the same plan of orders (PN-C2).
    expected_decision_ids = {decision_id for decision_id, access in decision_by_id.items() if access.family != "tax_share"}
    for tie_break in tie_breaks:
        if set(tie_break.decision_ids) != expected_decision_ids:
            raise ValueError("every tie-break must cover the complete decision vector, its tax shares aside")


@dataclass(frozen=True, slots=True)
class ExactPolicyView:
    view_id: str
    scenario_fingerprint: str
    product: PlannerProduct
    policy: PlannerPolicy
    purpose: ExactPolicyPurpose
    phase: ConstraintPhase
    decisions: tuple[DecisionAccess, ...]
    constraints: tuple[ConstraintRef, ...]
    objectives: tuple[ObjectiveRef, ...]
    tie_breaks: tuple[TieBreakRef, ...]

    def __post_init__(self) -> None:
        _require_text(self.view_id, "view_id")
        _require_text(self.scenario_fingerprint, "scenario_fingerprint")
        if self.purpose not in {"primary", "deployment"}:
            raise ValueError("unknown exact policy purpose")
        if self.phase != "exact":
            raise ValueError("ExactPolicyView must use the exact phase")
        if (self.product == "pac") != (self.policy in {"proportional", "min_fragmentation"}):
            raise ValueError("ExactPolicyView product and policy must be compatible")
        _require_canonical_tuple(self.decisions, lambda item: item.decision_id, "decisions")
        decision_by_id = {item.decision_id: item for item in self.decisions}
        _require_canonical_tuple(self.constraints, lambda item: item.ref_id, "constraints")
        objective_ordinals = tuple(item.ordinal for item in self.objectives)
        if objective_ordinals != tuple(range(1, len(self.objectives) + 1)):
            raise ValueError("objectives must use unique contiguous ordinals from one")
        _require_unique_values(
            tuple(item.ref_id for item in self.objectives),
            "objective ref_ids",
        )
        _require_unique_values(
            tuple(item.code for item in self.objectives),
            "objective codes",
        )
        tie_ordinals = tuple(item.ordinal for item in self.tie_breaks)
        if tie_ordinals != tuple(sorted(set(tie_ordinals))):
            raise ValueError("tie_breaks must use unique ordinal order")
        _require_unique_values(
            tuple(item.ref_id for item in self.tie_breaks),
            "tie-break ref_ids",
        )
        _validate_tie_break_coverage(
            self.tie_breaks,
            decision_by_id,
        )


@dataclass(frozen=True, slots=True)
class CandidateDecision:
    decision_id: str
    quanta: int

    def __post_init__(self) -> None:
        _require_text(self.decision_id, "candidate decision_id")
        if isinstance(self.quanta, bool) or not isinstance(self.quanta, int):
            raise ValueError("candidate decision quanta must be an integer")
        if self.quanta < 0:
            raise ValueError("candidate decision quanta must be nonnegative")


@dataclass(frozen=True, slots=True)
class CandidateActionVector:
    view_id: str
    candidate_id: str
    decisions: tuple[CandidateDecision, ...]

    def __post_init__(self) -> None:
        _require_text(self.view_id, "candidate view_id")
        _require_text(self.candidate_id, "candidate_id")
        _require_canonical_tuple(self.decisions, lambda item: item.decision_id, "candidate decisions")


@dataclass(frozen=True, slots=True)
class ExactConflict:
    code: str
    entity_refs: tuple[EntityRef, ...]

    def __post_init__(self) -> None:
        _require_text(self.code, "conflict code")
        _require_canonical_tuple(
            self.entity_refs,
            lambda item: (item.kind, item.entity_id),
            "conflict entity_refs",
        )
