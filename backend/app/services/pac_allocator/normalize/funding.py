"""Money a plan may spend and how it reaches a Broker: cash, contributions, selected funding and funding routes."""

from __future__ import annotations

from backend.app.schemas.pac_allocator.request import RebalancerPlannerRequest
from backend.app.services.pac_allocator.issues import field_path, section_path
from backend.app.services.pac_allocator.models import ExactMoney
from backend.app.services.pac_allocator.normalize.base import _NormalizerBase
from backend.app.services.pac_allocator.numeric import ExactRatio


class _FundingRules(_NormalizerBase):
    """Cash, contributions, selected funding and funding routes."""

    def validate_cash_and_contributions(self) -> None:
        self.cash_ids = self.duplicates(
            self.request.existing_cash,
            lambda item: item.cash_id,
            lambda _item, item_id: field_path("cash", "cash", item_id, "cash_id"),
        )
        cash_by_id = {item.cash_id: item for item in self.request.existing_cash}
        for item in self.request.existing_cash:
            self.validate_cash(item)
        self.contribution_ids = self.duplicates(
            self.request.contributions,
            lambda item: item.contribution_id,
            lambda _item, item_id: field_path("contributions", "contribution", item_id, "contribution_id"),
        )
        contribution_by_id = {item.contribution_id: item for item in self.request.contributions}
        for item in self.request.contributions:
            self.validate_contribution(item)
        self.validate_funding_routes(cash_by_id, contribution_by_id)
        self.validate_selected_funding()

    def validate_cash(self, item) -> None:
        self.reference(item.broker_id, self.broker_ids, field_path("cash", "cash", item.cash_id, "broker_id"))
        self.provenance(item.provenance_id, field_path("cash", "cash", item.cash_id, "provenance_id"))
        available = self.money(item.available, field_path("cash", "cash", item.cash_id, "available"))
        selected = self.money(item.selected, field_path("cash", "cash", item.cash_id, "selected"))
        if item.available.currency != item.selected.currency:
            self.issue("allocation.currency_mismatch", field_path("cash", "cash", item.cash_id, "selected"))
        negative = False
        for amount, field in ((available, "available"), (selected, "selected")):
            if amount < ExactRatio(0):
                self.issue("allocation.negative_cash_unsupported", field_path("cash", "cash", item.cash_id, field))
                negative = True
        if not negative and selected > available:
            self.issue("allocation.cash_selection_invalid", field_path("cash", "cash", item.cash_id, "selected"))

    def validate_contribution(self, item) -> None:
        self.provenance(item.provenance_id, field_path("contributions", "contribution", item.contribution_id, "provenance_id"))
        amount = self.money(item.amount, field_path("contributions", "contribution", item.contribution_id, "amount"))
        if amount < ExactRatio(0):
            self.issue("allocation.negative_contribution", field_path("contributions", "contribution", item.contribution_id, "amount"))

    def validate_selected_funding(self) -> None:
        funding_values = [self.ratio(item.selected.amount, field_path("cash", "cash", item.cash_id, "selected")) for item in self.request.existing_cash]
        funding_values.extend(self.ratio(item.amount.amount, field_path("contributions", "contribution", item.contribution_id, "amount")) for item in self.request.contributions)
        # A plan that only buys needs money to invest; «Invest and sell» can fund itself by selling. The Rebalancer's
        # preview counts with none (PN-SENZA-CASSA): it opens on «Invest only», and the strategy is chosen after the
        # targets it previews. A step does not stop on a choice made later; the plan still asks for the money.
        previews_holdings = isinstance(self.request, RebalancerPlannerRequest) and self.request.operation == "preview"
        if not funding_values and self.request.policy != "invest_and_sell" and not previews_holdings:
            self.issue("allocation.no_selected_funding", section_path("funding"))

    def validate_funding_routes(self, cash_by_id: dict[str, object], contribution_by_id: dict[str, object]) -> None:  # noqa: C901 — flat per-route field checks plus one source lookup per source kind
        self.duplicates(
            self.funding_routes,
            lambda item: item.funding_route_id,
            lambda _item, item_id: field_path("funding", "funding_route", item_id, "funding_route_id"),
        )
        for item in self.funding_routes:
            route_path = field_path("funding", "funding_route", item.funding_route_id, "transfer_cap")
            self.reference(item.broker_id, self.broker_ids, field_path("funding", "funding_route", item.funding_route_id, "broker_id"))
            self.provenance(item.provenance_id, field_path("funding", "funding_route", item.funding_route_id, "provenance_id"))
            self.currency(item.currency, route_path)
            if item.transfer_cap is not None:
                if self.money(item.transfer_cap, route_path) < ExactRatio(0):
                    self.issue("allocation.funding_cap_negative", route_path)
                if item.transfer_cap.currency != item.currency:
                    self.issue("allocation.currency_mismatch", route_path)
            if item.priority < 0:
                self.issue("allocation.route_priority_negative", field_path("funding", "funding_route", item.funding_route_id, "priority"))
            source = None
            if item.source.kind == "existing_cash":
                source = cash_by_id.get(item.source.cash_id)
                if source is None:
                    self.issue("allocation.reference_not_found", field_path("funding", "funding_route", item.funding_route_id, "source.cash_id"))
                else:
                    source_currency = source.selected.currency
                    if source_currency != item.currency:
                        self.issue("allocation.currency_mismatch", field_path("funding", "funding_route", item.funding_route_id, "currency"))
            else:
                source = contribution_by_id.get(item.source.contribution_id)
                if source is None:
                    self.issue("allocation.reference_not_found", field_path("funding", "funding_route", item.funding_route_id, "source.contribution_id"))
                else:
                    source_currency = source.amount.currency
                    if source_currency != item.currency:
                        self.issue("allocation.currency_mismatch", field_path("funding", "funding_route", item.funding_route_id, "currency"))

    def build_transfer_cap(self, item) -> ExactMoney:
        """An absent cap is the whole selected amount of the source."""
        if item.transfer_cap is not None:
            return self.build_money(item.transfer_cap)
        if item.source.kind == "existing_cash":
            return self.build_money(next(cash.selected for cash in self.request.existing_cash if cash.cash_id == item.source.cash_id))
        return self.build_money(next(row.amount for row in self.request.contributions if row.contribution_id == item.source.contribution_id))
