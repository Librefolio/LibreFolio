"""Targets, cash entries and their limits."""

from __future__ import annotations

from decimal import Decimal

from backend.app.schemas.pac_allocator.base import PlannerMoneyInput
from backend.app.schemas.pac_allocator.issues import MoneyIssueParam, PlannerIssue
from backend.app.services.pac_allocator.evaluation.limits import entries_with_limits
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.issues import field_path, make_issue, normalizer_issue_definition, section_path
from backend.app.services.pac_allocator.limits import check_maximum_below_current, check_minimum_above_maximum, check_minimums_exceed_reference, check_weighted_cash, other_cash_is_unreachable, plan_reference_of, trapped_cash_by_cell, trapped_funding_of
from backend.app.services.pac_allocator.models import FIDELITY_LEVEL_WEIGHTS, ExactLimit, ExactPlannerScenario, ExactTargetFidelity
from backend.app.services.pac_allocator.normalize.base import _RATIO_WIRE_INTEGER_CHARS, _NormalizerBase
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.wire_numbers import ratio_to_display_decimal


def exact_fidelity(fidelity) -> ExactTargetFidelity:
    """The request's target fidelity as the exact one: a level reads its ``λ`` off ``FIDELITY_LEVEL_WEIGHTS``, the one table the
    scenario preview also reads (B4); a custom ``λ`` is taken as it is; «Target first» has none."""
    if fidelity.kind == "level":
        return ExactTargetFidelity(kind="weighted", distance_weight=FIDELITY_LEVEL_WEIGHTS[fidelity.level])
    if fidelity.kind == "custom":
        return ExactTargetFidelity(kind="weighted", distance_weight=ExactRatio.from_decimal(Decimal(fidelity.lambda_)))
    return ExactTargetFidelity(kind="target_first", distance_weight=None)


class _TargetRules(_NormalizerBase):
    """Target weights, cash entries and limits."""

    def validate_limit(self, limit, entity_kind: str, entity_id: str, field: str) -> None:
        """One limit of a target entry: an amount in the valuation currency and not negative, or a share from 0 to 1."""
        if limit is None:
            return
        path = field_path("targets", entity_kind, entity_id, field)
        if limit.kind == "amount":
            if limit.amount.currency != self.request.valuation_currency:
                self.issue("allocation.currency_mismatch", path)
            if self.ratio(limit.amount.amount, path) < ExactRatio(0):
                self.issue("allocation.target_weight_out_of_range", path)
        elif not self._ratio_in_unit_interval(self.ratio(limit.share, path)):
            self.issue("allocation.target_weight_out_of_range", path)

    def validate_targets(self) -> None:
        asset_entries = [item for item in self.request.target_weights if item.kind == "asset"]
        cash_entries = [item for item in self.request.target_weights if item.kind == "cash"]
        target_ids = self.duplicates(
            asset_entries,
            lambda item: item.asset_id,
            lambda _item, item_id: field_path("targets", "asset", item_id, "asset_id"),
        )
        valid_values: list[ExactRatio] = []
        references_valid = True
        values_valid = True
        for item in asset_entries:
            path = field_path("targets", "asset", item.asset_id, "weight")
            if item.asset_id not in self.asset_ids:
                references_valid = False
                self.issue("allocation.reference_not_found", field_path("targets", "asset", item.asset_id, "asset_id"))
            weight = self.ratio(item.weight, path)
            valid_values.append(weight)
            if not self._ratio_in_unit_interval(weight):
                values_valid = False
                self.issue("allocation.target_weight_out_of_range", path)
            self.validate_limit(item.minimum, "asset", item.asset_id, "minimum")
            self.validate_limit(item.maximum, "asset", item.asset_id, "maximum")
        missing_targets = sorted(self.asset_ids - target_ids)
        for asset_id in missing_targets:
            self.issue("allocation.target_weight_missing", field_path("targets", "asset", asset_id, "weight"))
        cash_weights = self.validate_cash_entries(cash_entries)
        other_weights = self.validate_other_cash([item for item in self.request.target_weights if item.kind == "other_cash"])
        values_valid = values_valid and cash_weights is not None and other_weights is not None
        if not missing_targets and references_valid and values_valid and len(target_ids) == len(asset_entries):
            # The weights of every entry, Assets and cash, sum to one (contract §5.2), in both Tools.
            total = sum((*valid_values, *(cash_weights or ()), *(other_weights or ())), ExactRatio(0))
            if len(str(abs(total.numerator))) > _RATIO_WIRE_INTEGER_CHARS or len(str(total.denominator)) > _RATIO_WIRE_INTEGER_CHARS:
                self.issue("allocation.coefficient_envelope_unsupported", section_path("targets"))
            if total != ExactRatio(1):
                self.issue("allocation.target_total_not_one", section_path("targets"))

    def validate_cash_entries(self, entries) -> list[ExactRatio] | None:
        """Cash entries (contract 2.0.0): one per Broker and currency cell, a known Broker, a weight and limits as for
        an Asset, in both Tools (the PAC's weight since release 1.5). Returns the weights, ``None`` when one is out of range."""
        weights: list[ExactRatio] | None = []
        seen: set[tuple[str, str]] = set()
        for item in entries:
            cell = f"{item.broker_id}:{item.currency}"
            if (item.broker_id, item.currency) in seen:
                self.issue("allocation.duplicate_id", field_path("targets", "cash", cell, "broker_id"))
            seen.add((item.broker_id, item.currency))
            if item.broker_id not in self.broker_ids:
                self.issue("allocation.reference_not_found", field_path("targets", "cash", cell, "broker_id"))
            weight_path = field_path("targets", "cash", cell, "weight")
            weight = self.ratio(item.weight, weight_path)
            # An entry with no weight and no limit says nothing: its currency needs no rate.
            if item.minimum is not None or item.maximum is not None or weight != ExactRatio(0):
                self.currency(item.currency, field_path("targets", "cash", cell, "currency"))
            if not self._ratio_in_unit_interval(weight):
                self.issue("allocation.target_weight_out_of_range", weight_path)
                weights = None
            elif weights is not None:
                weights.append(weight)
            self.validate_limit(item.minimum, "cash", cell, "minimum")
            self.validate_limit(item.maximum, "cash", cell, "maximum")
        return weights

    def validate_other_cash(self, entries) -> list[ExactRatio] | None:
        """«All the cash» (release 1.5): one entry at most, a weight and limits as for a cash. Returns the weights, ``None`` when
        one is out of range."""
        if len(entries) > 1:
            self.issue("allocation.duplicate_id", field_path("targets", "other_cash", "other_cash", "kind"))
        weights: list[ExactRatio] = []
        for item in entries:
            path = field_path("targets", "other_cash", "other_cash", "weight")
            weights.append(self.ratio(item.weight, path))
            if not self._ratio_in_unit_interval(weights[-1]):
                self.issue("allocation.target_weight_out_of_range", path)
            self.validate_limit(item.minimum, "other_cash", "other_cash", "minimum")
            self.validate_limit(item.maximum, "other_cash", "other_cash", "maximum")
        return weights if all(self._ratio_in_unit_interval(weight) for weight in weights) else None

    @staticmethod
    def build_limit(limit) -> ExactLimit | None:
        if limit is None:
            return None
        if limit.kind == "amount":
            return ExactLimit(kind="amount", value=ExactRatio.from_decimal(Decimal(limit.amount.amount)))
        return ExactLimit(kind="share", value=ExactRatio.from_decimal(Decimal(limit.share)))

    @staticmethod
    def check_cash_weights(scenario: ExactPlannerScenario) -> list[PlannerIssue]:
        """The PAC's two refusals of a cash weight (``limits.check_weighted_cash``), on the built scenario, each naming its cell;
        and, in both Tools, a weight on «all the cash» that no money can take (``limits.other_cash_is_unreachable``)."""
        definition = normalizer_issue_definition("pac_allocator.cash_weight_unreachable")
        other = [make_issue(definition, field_path("targets", "other_cash", "other_cash", "weight"))] if other_cash_is_unreachable(scenario) else []
        return other + [make_issue(normalizer_issue_definition(f"pac_allocator.{code}"), field_path("targets", "cash", f"{entry.broker_id}:{entry.currency}", "weight")) for code, entry in check_weighted_cash(scenario)]

    def check_limits(self, scenario: ExactPlannerScenario) -> list[PlannerIssue]:
        """The three checks before the calculation (M1, T12), on the built scenario; each names the entries that cause it.

        A scenario with no limit has nothing to check and the replay of the do-nothing plan is not run.
        """
        if not entries_with_limits(scenario):
            return []
        reference = plan_reference_of(scenario)
        problems = [
            *check_minimum_above_maximum(scenario, reference),
            *check_minimums_exceed_reference(scenario, reference, trapped_cash_by_cell(scenario), trapped_funding_of(scenario)),
            *check_maximum_below_current(scenario, build_scenario_index(scenario), reference),
        ]
        found: list[PlannerIssue] = []
        for problem in problems:
            # The sum of the minimums names the two figures it compared (TL-4 of project 67): the sentence says them.
            params = () if problem.sums is None else tuple(MoneyIssueParam(kind="money", name=name, value=PlannerMoneyInput(amount=ratio_to_display_decimal(value), currency=scenario.valuation_currency)) for name, value in zip(("minimums", "reference"), problem.sums, strict=True))
            for entry in problem.entries:
                # The minimums inside «all the cash» meet its maximum: there the entry's own field is that one.
                above_them = problem.code == "bound_min_above_max" and entry.kind == "other_cash" and len(problem.entries) > 1
                field = "maximum" if problem.code == "bound_max_below_current" or above_them else "minimum"
                found.append(make_issue(normalizer_issue_definition(f"allocation.{problem.code}"), field_path("targets", entry.kind, entry.entity_id, field), params=params))
        return found
