"""What every rule group of the normalizer shares: the request's state, the issue list and the readers of wire values."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from babel.numbers import get_currency_precision

from backend.app.schemas.pac_allocator.base import PlannerIssueCode, PlannerMoneyInput
from backend.app.schemas.pac_allocator.exact import ExactNumber as WireExactNumber
from backend.app.schemas.pac_allocator.exact import ExactRatio as WireExactRatio
from backend.app.schemas.pac_allocator.exact import FiniteDecimal
from backend.app.schemas.pac_allocator.issues import PlannerIssue, PlannerIssueParam, PlannerIssuePath
from backend.app.schemas.pac_allocator.request import PacPlannerRequest, RebalancerPlannerRequest
from backend.app.services.pac_allocator.issues import make_issue, normalizer_issue_definition
from backend.app.services.pac_allocator.models import ExactMoney
from backend.app.services.pac_allocator.normalize.rebalancer import _rebalancer_deposits
from backend.app.services.pac_allocator.numeric import ExactRatio

# Shared by v2: these were defined inside the P1 block removed on 2026-09-21.
type _PlannerV2Request = PacPlannerRequest | RebalancerPlannerRequest

_RATIO_WIRE_INTEGER_CHARS = 192


def exact_number_to_ratio(value: WireExactNumber) -> ExactRatio:
    """Map a validated public exact number without float or Decimal rounding."""
    if isinstance(value, FiniteDecimal):
        return ExactRatio.from_decimal(Decimal(value.value))
    if isinstance(value, WireExactRatio):
        return ExactRatio(int(value.numerator), int(value.denominator))
    raise TypeError(f"Unsupported exact-number branch: {type(value).__name__}")


def currency_minor_unit(currency: str) -> ExactRatio:
    """ISO 4217 minor unit from CLDR via babel.

    Codes CLDR does not list follow its own ``DEFAULT`` rule (2 digits): that is
    the standard's fallback, not a planner default.
    """
    return ExactRatio(1, 10 ** get_currency_precision(currency))


class _NormalizerBase:
    """State of one normalization and the field readers that record an issue instead of inventing a fact."""

    def __init__(self, request: _PlannerV2Request, source_issues: tuple[PlannerIssue, ...]) -> None:
        self.request = request
        self.issues = list(source_issues)
        # The PAC declares its funding routes; the Rebalancer's deposits are generated (specification §15 n. 2).
        self.funding_routes = list(request.funding_routes) if isinstance(request, PacPlannerRequest) else _rebalancer_deposits(request)
        self.currency_references: dict[str, PlannerIssuePath] = {}
        self.provenance_ids: set[str] = set()
        self.asset_ids: set[str] = set()
        self.asset_by_id: dict[str, object] = {}
        self.broker_ids: set[str] = set()
        self.holding_ids: set[str] = set()
        self.cash_ids: set[str] = set()
        self.contribution_ids: set[str] = set()
        self.capability_by_broker: dict[str, dict[str, object]] = {}
        self.fee_by_broker: dict[str, dict[str, object]] = {}
        self.reported_fx_rate_missing: set[str] = set()
        self.reported_fx_rate_inconsistent: set[str] = set()

    def issue(self, code: PlannerIssueCode, path: PlannerIssuePath, *, params: tuple[PlannerIssueParam, ...] = ()) -> None:
        self.issues.append(make_issue(normalizer_issue_definition(code), path, params=params))

    def ratio(self, text: str, path: PlannerIssuePath) -> ExactRatio:
        value = ExactRatio.from_decimal(Decimal(text))
        if len(str(abs(value.numerator))) > _RATIO_WIRE_INTEGER_CHARS or len(str(value.denominator)) > _RATIO_WIRE_INTEGER_CHARS:
            self.issue("allocation.coefficient_envelope_unsupported", path)
        return value

    def currency(self, currency: str, path: PlannerIssuePath) -> None:
        self.currency_references.setdefault(currency, path)

    def provenance(self, provenance_id: str, path: PlannerIssuePath) -> None:
        if provenance_id not in self.provenance_ids:
            self.issue("allocation.provenance_not_found", path)

    def reference(self, reference_id: str, valid_ids: set[str], path: PlannerIssuePath) -> None:
        if reference_id not in valid_ids:
            self.issue("allocation.reference_not_found", path)

    def money(self, value: PlannerMoneyInput, path: PlannerIssuePath) -> ExactRatio:
        self.currency(value.currency, path)
        return self.ratio(value.amount, path)

    def duplicates(self, values, identifier, path) -> set[str]:
        counts: dict[str, int] = defaultdict(int)
        first: dict[str, object] = {}
        for value in values:
            item_id = identifier(value)
            counts[item_id] += 1
            first.setdefault(item_id, value)
        for item_id in sorted(item_id for item_id, count in counts.items() if count > 1):
            self.issue("allocation.duplicate_id", path(first[item_id], item_id))
        return set(counts)

    def duplicate_groups(self, values, key, anchor, path, params) -> None:
        groups: dict[object, list[object]] = defaultdict(list)
        for value in values:
            groups[key(value)].append(value)
        for group_key, members in sorted(groups.items(), key=lambda item: repr(item[0])):
            if len(members) < 2:
                continue
            canonical = min(members, key=anchor)
            self.issue("allocation.duplicate_id", path(canonical), params=params(group_key))

    @staticmethod
    def _ratio_in_unit_interval(value: ExactRatio) -> bool:
        return ExactRatio(0) <= value <= ExactRatio(1)

    @staticmethod
    def _rate_in_half_open_unit_interval(value: ExactRatio) -> bool:
        return ExactRatio(0) <= value < ExactRatio(1)

    @staticmethod
    def timestamp(value: str) -> datetime:
        return datetime.fromisoformat(value.removesuffix("Z") + "+00:00")

    @staticmethod
    def build_money(value: PlannerMoneyInput) -> ExactMoney:
        return ExactMoney(amount=ExactRatio.from_decimal(Decimal(value.amount)), currency=value.currency)
