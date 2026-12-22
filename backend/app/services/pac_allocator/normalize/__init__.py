"""Normalize bounded PAC and rebalancing drafts without inventing facts."""

from __future__ import annotations

from dataclasses import dataclass

from backend.app.schemas.pac_allocator.issues import PlannerIssue
from backend.app.schemas.pac_allocator.request import PacPlannerRequest, RebalancerPlannerRequest
from backend.app.services.pac_allocator.issues import PlannerAvailability, canonicalize_issues, normalization_availability
from backend.app.services.pac_allocator.models import ExactPlannerScenario
from backend.app.services.pac_allocator.normalize.assembly import _ScenarioAssembly
from backend.app.services.pac_allocator.normalize.assets import _AssetRules
from backend.app.services.pac_allocator.normalize.base import _PlannerV2Request, currency_minor_unit, exact_number_to_ratio
from backend.app.services.pac_allocator.normalize.brokers import _BrokerRules
from backend.app.services.pac_allocator.normalize.funding import _FundingRules
from backend.app.services.pac_allocator.normalize.fx import _FxRules
from backend.app.services.pac_allocator.normalize.holdings import _HoldingRules
from backend.app.services.pac_allocator.normalize.orders import _OrderRules
from backend.app.services.pac_allocator.normalize.rebalancer import _deposit_id as _deposit_id
from backend.app.services.pac_allocator.normalize.targets import _TargetRules, exact_fidelity
from backend.app.services.pac_allocator.normalize.taxes import _TaxRules

# The issues that keep a plan from running but not the preview from counting (F3a step 8 of project 67): the weights the
# user is still typing. A ready preview leaves them out of its issues: the screen shows the control total itself.
COUNTED_ANYWAY = frozenset({"allocation.target_total_not_one"})


@dataclass(frozen=True, slots=True)
class PlannerV2NormalizationResult:
    """The normalizer's answer. ``limit_problems`` are the three cross checks of the limits (M1, T12) that made it
    ``invalid`` (they are in ``issues`` too), and ``counted`` the scenario they were found on: the preview counts on it
    (B4, consultant's Q2), the plan never reads it."""

    availability: PlannerAvailability
    issues: tuple[PlannerIssue, ...]
    normalized: ExactPlannerScenario | None
    limit_problems: tuple[PlannerIssue, ...] = ()
    counted: ExactPlannerScenario | None = None

    @property
    def ready(self) -> bool:
        return self.availability == "ready"

    @property
    def scenario(self) -> ExactPlannerScenario | None:
        return self.normalized


class _PlannerV2Normalizer(
    _ScenarioAssembly,
    _AssetRules,
    _OrderRules,
    _BrokerRules,
    _HoldingRules,
    _FxRules,
    _FundingRules,
    _TargetRules,
    _TaxRules,
):
    """One normalization: every rule group of the package, run in one fixed order."""

    def run(self) -> PlannerV2NormalizationResult:
        self.validate_snapshot_and_provenance()
        self.validate_assets()
        self.validate_brokers()
        self.validate_holdings()
        self.validate_cash_and_contributions()
        self.validate_order_routes()
        self.validate_tax()
        self.validate_fx_rates()
        self.validate_targets()
        self.validate_current_portfolio()
        self.validate_fx_pair_closure()
        self.validate_fx_coherence()
        issues = canonicalize_issues(self.issues)
        availability = normalization_availability(issues)
        normalized = self.build_scenario() if availability == "ready" else None
        # Targets that do not sum to one yet (F3a step 8 of project 67): the plan refuses them, as before (this branch is the
        # preview's only); the preview counts on the scenario anyway, because the total, today's items and the table do not
        # depend on the weights the user is still typing. As with the limits' cross checks, the scenario travels as `counted`.
        if normalized is None and self.request.operation == "preview" and availability == "invalid" and normalization_availability([issue for issue in issues if issue.code not in COUNTED_ANYWAY]) == "ready":
            counted = self._counted_with_neutral_weights()
            if counted is not None and not self.refuses_cash_weights(counted):
                limit_issues = self.check_limits(counted)
                self.issues.extend(limit_issues)
                return PlannerV2NormalizationResult(availability=availability, issues=canonicalize_issues(self.issues), normalized=None, limit_problems=canonicalize_issues(limit_issues), counted=counted)
        if normalized is not None and self.refuses_cash_weights(normalized):
            normalized = None
        issues = canonicalize_issues(self.issues)
        availability = normalization_availability(issues)
        if normalized is not None:
            limit_issues = self.check_limits(normalized)
            if limit_issues:
                self.issues.extend(limit_issues)
                issues = canonicalize_issues(self.issues)
                return PlannerV2NormalizationResult(
                    availability=normalization_availability(issues),
                    issues=issues,
                    normalized=None,
                    limit_problems=canonicalize_issues(limit_issues),
                    counted=normalized,
                )
        return PlannerV2NormalizationResult(availability=availability, issues=issues, normalized=normalized)

    def refuses_cash_weights(self, scenario: ExactPlannerScenario) -> bool:
        """Whether the PAC refuses a cash weight of ``scenario`` (``check_cash_weights``), its issues added. Unlike a limit's
        problem it stops the preview too: the total would count money the plan cannot place."""
        found = self.check_cash_weights(scenario)
        self.issues.extend(found)
        return bool(found)


def normalize_planner_request(request: _PlannerV2Request, *, source_issues: tuple[PlannerIssue, ...] = ()) -> PlannerV2NormalizationResult:
    """Normalize one frozen Planner v2 request into immutable exact facts."""
    if not isinstance(request, (PacPlannerRequest, RebalancerPlannerRequest)):
        raise TypeError(f"Unsupported Planner v2 request: {type(request).__name__}")
    return _PlannerV2Normalizer(request, source_issues).run()


def normalize_pac_plan(request: PacPlannerRequest, *, source_issues: tuple[PlannerIssue, ...] = ()) -> PlannerV2NormalizationResult:
    """Normalize one frozen PAC v2 request without changing P1 behavior."""
    if not isinstance(request, PacPlannerRequest):
        raise TypeError(f"Expected PacPlannerRequest, got {type(request).__name__}")
    return normalize_planner_request(request, source_issues=source_issues)


def normalize_rebalancer_plan(request: RebalancerPlannerRequest, *, source_issues: tuple[PlannerIssue, ...] = ()) -> PlannerV2NormalizationResult:
    """Normalize one frozen Rebalancer v2 request without changing P1 behavior."""
    if not isinstance(request, RebalancerPlannerRequest):
        raise TypeError(f"Expected Rebalancer Planner request, got {type(request).__name__}")
    return normalize_planner_request(request, source_issues=source_issues)


__all__ = [
    "COUNTED_ANYWAY",
    "PlannerV2NormalizationResult",
    "currency_minor_unit",
    "exact_fidelity",
    "exact_number_to_ratio",
    "normalize_pac_plan",
    "normalize_planner_request",
    "normalize_rebalancer_plan",
]
