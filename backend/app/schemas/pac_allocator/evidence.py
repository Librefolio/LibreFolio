"""Objective codes and units, the floating solver evidence, and the proof of a ready plan."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import Field, model_validator

from backend.app.schemas.pac_allocator.base import AllocationStrictModel, CurrencyCode, NotProvenReasonCode, PlannerFixedDecimal, PlannerId, PlannerLabel, PlannerLongLabel, PlannerNonNegativeDecimal, PlannerPositiveDecimal, PlannerPositiveInteger
from backend.app.schemas.pac_allocator.exact import fixed_fraction


class CountUnit(AllocationStrictModel):
    kind: Literal["count"]


class ValuationMoneyUnit(AllocationStrictModel):
    kind: Literal["valuation_money"]
    currency_code: CurrencyCode


class ValuationMoneySquaredUnit(AllocationStrictModel):
    kind: Literal["valuation_money_squared"]
    currency_code: CurrencyCode


class OrdinalPenaltyUnit(AllocationStrictModel):
    kind: Literal["ordinal_penalty"]


class MinorUnitsUnit(AllocationStrictModel):
    """Money counted in the smallest unit of each cell's own currency and added up without conversion: the reserve kept
    outside the sales (PN §9.37). A figure in it is wealth, not a number of things."""

    kind: Literal["minor_units"]


class CanonicalKeyUnit(AllocationStrictModel):
    kind: Literal["canonical_key"]


type NumericObjectiveUnit = Annotated[
    Union[CountUnit, ValuationMoneyUnit, ValuationMoneySquaredUnit, OrdinalPenaltyUnit, MinorUnitsUnit],
    Field(discriminator="kind"),
]

ObjectiveCode = Literal[
    "fixed_l2",
    "shortfall",
    "explicit_cost",
    "incremental_cost",
    "split_asset_count",
    "active_order_rows",
    "incremental_order_rows",
    "route_priority",
    # Rebalancer: one score (J = lambda * D / F + (F - W)) with its three parts, and the number of operations (decisioni §2).
    "plan_score",
    "target_distance",
    "wealth_loss",
    "operation_count",
    # «Invest and sell», a declared tax with a choice of cells: the minor units set aside beyond what each cell's own sales owe.
    "reserve_outside_sales",
]
ObjectiveSense = Literal["min", "max"]

_ObjectiveSignDomain = Literal["signed", "nonnegative", "nonnegative_integer"]
# Keep this exhaustive: every future ObjectiveCode must choose its sign domain.
OBJECTIVE_SIGN_DOMAINS: dict[ObjectiveCode, _ObjectiveSignDomain] = {
    "fixed_l2": "nonnegative",
    "shortfall": "signed",
    "explicit_cost": "nonnegative",
    "incremental_cost": "nonnegative",
    "split_asset_count": "nonnegative_integer",
    "active_order_rows": "nonnegative_integer",
    "incremental_order_rows": "nonnegative_integer",
    "route_priority": "nonnegative_integer",
    "plan_score": "nonnegative",
    "target_distance": "nonnegative",
    "wealth_loss": "nonnegative",
    "operation_count": "nonnegative_integer",
    "reserve_outside_sales": "nonnegative_integer",
}


def objective_unit_kind(code: ObjectiveCode) -> str:
    if code in {"fixed_l2", "target_distance"}:
        return "valuation_money_squared"
    if code in {"shortfall", "explicit_cost", "incremental_cost", "plan_score", "wealth_loss"}:
        return "valuation_money"
    if code in {"split_asset_count", "active_order_rows", "incremental_order_rows", "operation_count"}:
        return "count"
    if code == "reserve_outside_sales":
        return "minor_units"
    return "ordinal_penalty"


class SolverSettingEvidence(AllocationStrictModel):
    name: PlannerId
    value: PlannerLongLabel


class SolverToleranceEvidence(AllocationStrictModel):
    feasibility: PlannerNonNegativeDecimal
    integrality: PlannerNonNegativeDecimal
    absolute_gap: PlannerNonNegativeDecimal
    relative_gap: PlannerNonNegativeDecimal


class SolverStageEvidence(AllocationStrictModel):
    """Non-authoritative floating solver report; never an exact objective value.

    ``infeasible`` is SCIP's own verdict on the first, still-global stage, and
    it carries no observation: an infeasible solve has no primal, no dual and
    no gap. No later stage can carry it — a face emptied by earlier pins is an
    anomaly of the pins, not a statement about the scenario — so such a stage
    is reported ``unfinished``.
    """

    kind: Literal["reported_floating"]
    stage: PlannerId
    objective_code: ObjectiveCode
    ordinal: PlannerPositiveInteger
    status: Literal["finished", "unfinished", "infeasible"]
    scope: Literal["global", "incumbent_face"]
    sense: ObjectiveSense
    unit: NumericObjectiveUnit
    primal: PlannerFixedDecimal | None
    dual: PlannerFixedDecimal | None
    absolute_gap: PlannerNonNegativeDecimal | None
    relative_gap: PlannerNonNegativeDecimal | None
    tolerances: SolverToleranceEvidence
    engine: PlannerLabel
    version: PlannerLabel
    settings: list[SolverSettingEvidence]

    @model_validator(mode="after")
    def validate_objective_unit(self) -> SolverStageEvidence:
        if self.unit.kind != objective_unit_kind(self.objective_code):
            raise ValueError("Solver stage unit does not match objective code")
        observations = (self.primal, self.dual, self.absolute_gap, self.relative_gap)
        if self.status == "finished" and any(value is None for value in observations):
            raise ValueError("Finished solver stage evidence requires finite primal, dual, and gaps")
        if self.status == "infeasible":
            if self.ordinal != 1 or self.scope != "global":
                raise ValueError("Only the first, global solver stage can report infeasibility")
            if any(value is not None for value in observations):
                raise ValueError("An infeasible solver stage has no primal, dual, or gap")
        if self.primal is not None and self.dual is not None:
            primal = fixed_fraction(self.primal)
            dual = fixed_fraction(self.dual)
            if (self.sense == "min" and dual > primal) or (self.sense == "max" and primal > dual):
                raise ValueError("Reported bound ordering must match the objective sense")
            if self.absolute_gap is not None and fixed_fraction(self.absolute_gap) < abs(primal - dual):
                raise ValueError("Reported absolute gap must bound the primal-dual difference")
        return self


class ReportedFloatingSolverEvidence(AllocationStrictModel):
    """What SCIP did, stage by stage; every ready result carries it (D-X1)."""

    kind: Literal["reported_floating"]
    stages: Annotated[list[SolverStageEvidence], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_stage_order(self) -> ReportedFloatingSolverEvidence:
        ordinals = [stage.ordinal for stage in self.stages]
        codes = [stage.objective_code for stage in self.stages]
        if ordinals != sorted(ordinals) or len(ordinals) != len(set(ordinals)) or len(codes) != len(set(codes)):
            raise ValueError("Solver stages must have unique codes and ascending ordinals")
        statuses = [stage.status for stage in self.stages]
        # Nothing runs after an infeasible first stage, so nothing is reported after it.
        if "infeasible" in statuses and len(statuses) != 1:
            raise ValueError("An infeasible solver stage must be the only reported stage")
        # «Finished before unfinished» is checked by the ready result, which knows the Rebalancer's rejected tie-breaks
        # (``results._validate_stage_order``, lot CR of project 67).
        return self


class SolverStatusWitness(AllocationStrictModel):
    """SCIP's own status, which is the proof (D-X1).

    Names the objective stages the solver closed — at the optimum for
    ``optimal_proven``, as infeasible for ``infeasibility_proven``. Engine,
    version, tolerances and gaps already live on the solver evidence, which
    the ready result binds to this witness stage by stage.
    """

    kind: Literal["solver_status"]
    objective_codes: Annotated[list[ObjectiveCode], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_objective_codes(self) -> SolverStatusWitness:
        if len(self.objective_codes) != len(set(self.objective_codes)):
            raise ValueError("Solver-status witness objective codes must be unique")
        return self


class ProofMargin(AllocationStrictModel):
    """Lot MG of project 67: how far below the published plan the best plan can still be, by the solver's bounds, in the
    valuation currency, rounded up to its minor unit (never zero)."""

    amount: PlannerPositiveDecimal
    currency: CurrencyCode


class NotProvenProof(AllocationStrictModel):
    kind: Literal["not_proven"]
    reason_code: NotProvenReasonCode
    #: The Rebalancer's margin (lot MG): V − the second-highest usable first-stage bound of its runs. None without two usable
    #: bounds, for a plan of the wide model, and wherever no plan is published.
    margin: ProofMargin | None = None

    @model_validator(mode="after")
    def validate_margin(self) -> NotProvenProof:
        if self.margin is not None and self.reason_code == "allocation.limits_leave_no_rounding_room":
            raise ValueError("A plan of the wide model carries no margin: its bounds belong to another model")
        return self


class InfeasibilityProvenProof(AllocationStrictModel):
    kind: Literal["infeasibility_proven"]
    proof_source: Literal["solver_status"]
    witness: SolverStatusWitness

    @model_validator(mode="after")
    def validate_first_stage_only(self) -> InfeasibilityProvenProof:
        if len(self.witness.objective_codes) != 1:
            raise ValueError("An infeasibility proof names exactly the first objective stage")
        return self


class RebalancerOptimalProvenProof(AllocationStrictModel):
    """The Rebalancer's «optimal proven» (specifica §15 n. 10): about ``J``, or the «Target first» chain. Its tie-breaks, the
    named ones and the fixed-order canonical vector, stand on one level (§6.4) and may stay open: the witness names the
    stages that closed, and ``score.tie_breaks`` says how each tie-break ended. It has no ``tie_break_closed``; the PAC's
    ``OptimalProvenProof`` keeps it (B3 of project 67)."""

    kind: Literal["optimal_proven"]
    proof_source: Literal["solver_status"]
    witness: SolverStatusWitness


type RebalancerReadyPlanProof = Annotated[
    Union[RebalancerOptimalProvenProof, NotProvenProof],
    Field(discriminator="kind"),
]
