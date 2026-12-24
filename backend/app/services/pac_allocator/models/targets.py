"""Exact targets: cash entries and their limits, fidelity levels, target weights."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.app.services.pac_allocator.models.validation import _require_currency, _require_nonnegative, _require_text, _require_unit_interval
from backend.app.services.pac_allocator.numeric import ExactRatio


@dataclass(frozen=True, slots=True)
class ExactLimit:
    """One bound on the final value of an entry (V5): an amount in the valuation currency, or a share of the Tool's reference.

    The reference is the money the plan works with (decisioni M17): in the PAC the funding the plan can reach,
    ``accounting.fixed_reference``; ``pa/limits.py`` resolves a limit to an amount against it.
    """

    kind: Literal["amount", "share"]
    value: ExactRatio

    def __post_init__(self) -> None:
        if self.kind not in {"amount", "share"}:
            raise ValueError("limit kind must be amount or share")
        _require_nonnegative(self.value, "limit value")
        if self.kind == "share" and self.value > ExactRatio(1):
            raise ValueError("a share limit cannot exceed one")


@dataclass(frozen=True, slots=True)
class ExactCashEntry:
    """An entry of the plan for one Broker and currency cell: its target weight and its minimum and maximum final spendable
    cash (V5 on cash). In both Tools a cell with a weight is an entry of the distance
    (specifica §6.1, B1 of project 67). An entry with no weight and no limit says nothing and is refused.
    """

    broker_id: str
    currency: str
    minimum: ExactLimit | None
    maximum: ExactLimit | None
    weight: ExactRatio = ExactRatio(0)

    def __post_init__(self) -> None:
        _require_text(self.broker_id, "cash limit broker_id")
        _require_currency(self.currency, "cash limit currency")
        _require_unit_interval(self.weight, "cash entry weight")
        if self.minimum is None and self.maximum is None and self.weight == ExactRatio(0):
            raise ValueError("a cash entry needs a weight, a minimum or a maximum: otherwise it says nothing")


@dataclass(frozen=True, slots=True)
class ExactOtherCashEntry:
    """«All the cash» (release 1.5): the target weight and the limits of the cash with no target of its own, wherever it is, and
    of the contributions not deposited. One that says nothing is refused, as a cash entry."""

    weight: ExactRatio
    minimum: ExactLimit | None = None
    maximum: ExactLimit | None = None

    def __post_init__(self) -> None:
        _require_unit_interval(self.weight, "other cash weight")
        if self.minimum is None and self.maximum is None and self.weight == ExactRatio(0):
            raise ValueError("the other cash entry needs a weight, a minimum or a maximum: otherwise it says nothing")


@dataclass(frozen=True, slots=True)
class ExactTargetFidelity:
    """How faithful to the target a plan is, in both Tools (specifica §6.3, D7 of the step-2 plan; the PAC since SLIP of
    project 67, with ``R`` in place of ``F``): one of two shapes.

    ``weighted``: one objective ``J = λ·D/F + (F − W)`` with ``distance_weight`` = ``λ`` > 0, the levels «cost-conscious»
    (¼), «balanced» (1), «faithful» (4) or a custom value. ``target_first``: a chain, the distance ``D`` first, then the money
    lost ``F − W``; no ``λ``.
    """

    kind: Literal["weighted", "target_first"]
    distance_weight: ExactRatio | None

    def __post_init__(self) -> None:
        if self.kind == "weighted":
            if self.distance_weight is None or self.distance_weight <= ExactRatio(0):
                raise ValueError("a weighted fidelity needs a positive distance weight")
        elif self.kind == "target_first":
            if self.distance_weight is not None:
                raise ValueError("a target-first fidelity has no distance weight")
        else:
            raise ValueError("fidelity kind must be weighted or target_first")


# The distance weight λ of each fidelity level (specifica §6.3): the one table the normalizer and the scenario preview read.
FIDELITY_LEVEL_WEIGHTS: dict[str, ExactRatio] = {"cost_aware": ExactRatio(1, 4), "balanced": ExactRatio(1), "faithful": ExactRatio(4)}
BALANCED_FIDELITY = ExactTargetFidelity(kind="weighted", distance_weight=FIDELITY_LEVEL_WEIGHTS["balanced"])


@dataclass(frozen=True, slots=True)
class ExactTargetWeight:
    asset_id: str
    weight: ExactRatio
    # A3 (project 67): V5 limits on the Asset's final value. Absent by default, so every target built before A3 keeps its meaning.
    minimum: ExactLimit | None = None
    maximum: ExactLimit | None = None

    def __post_init__(self) -> None:
        _require_unit_interval(self.weight, "target weight")
