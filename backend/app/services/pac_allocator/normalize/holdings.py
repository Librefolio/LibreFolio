"""Holdings and the current portfolio they add up to."""

from __future__ import annotations

from decimal import Decimal

from backend.app.schemas.pac_allocator.issues import IdIssueParam
from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.services.financial_math.valuation import price_per_unit
from backend.app.services.pac_allocator.issues import field_path, section_path
from backend.app.services.pac_allocator.models import ExactHolding
from backend.app.services.pac_allocator.normalize.base import _RATIO_WIRE_INTEGER_CHARS
from backend.app.services.pac_allocator.normalize.fx import _FxRules
from backend.app.services.pac_allocator.numeric import ExactRatio


class _HoldingRules(_FxRules):
    """Holdings and current portfolio, valued through the FX rates."""

    def validate_holdings(self) -> None:
        if isinstance(self.request, PacPlannerRequest):
            self.holding_ids = set()
            return
        self.holding_ids = self.duplicates(
            self.request.holdings,
            lambda item: item.holding_id,
            lambda _item, item_id: field_path("holdings", "holding", item_id, "holding_id"),
        )
        self.duplicate_groups(
            self.request.holdings,
            lambda item: (item.asset_id, item.broker_id),
            lambda item: item.holding_id,
            lambda item: field_path("holdings", "holding", item.holding_id, "asset_id.broker_id"),
            lambda key: (
                IdIssueParam(kind="id", name="asset_id", value=key[0]),
                IdIssueParam(kind="id", name="broker_id", value=key[1]),
            ),
        )
        if not self.request.holdings:
            self.issue("portfolio_rebalancer.holdings_missing", section_path("holdings"))
        for item in self.request.holdings:
            self.reference(item.asset_id, self.asset_ids, field_path("holdings", "holding", item.holding_id, "asset_id"))
            self.reference(item.broker_id, self.broker_ids, field_path("holdings", "holding", item.holding_id, "broker_id"))
            self.provenance(item.provenance_id, field_path("holdings", "holding", item.holding_id, "provenance_id"))
            custody = self.ratio(item.custody_quantity, field_path("holdings", "holding", item.holding_id, "custody_quantity"))
            share = self.ratio(item.economic_share, field_path("holdings", "holding", item.holding_id, "economic_share"))
            planning = self.ratio(item.planning_quantity, field_path("holdings", "holding", item.holding_id, "planning_quantity"))
            if custody < ExactRatio(0):
                self.issue("allocation.negative_inventory_unsupported", field_path("holdings", "holding", item.holding_id, "custody_quantity"))
            if not self._ratio_in_unit_interval(share):
                self.issue("allocation.economic_share_out_of_range", field_path("holdings", "holding", item.holding_id, "economic_share"))
            if planning < ExactRatio(0):
                self.issue("allocation.planning_quantity_negative", field_path("holdings", "holding", item.holding_id, "planning_quantity"))
            economic_quantity = custody * share
            if len(str(abs(economic_quantity.numerator))) > _RATIO_WIRE_INTEGER_CHARS or len(str(economic_quantity.denominator)) > _RATIO_WIRE_INTEGER_CHARS:
                self.issue("allocation.coefficient_envelope_unsupported", field_path("holdings", "holding", item.holding_id, "economic_share"))

    def validate_current_portfolio(self) -> None:
        if isinstance(self.request, PacPlannerRequest) or not self.request.holdings:
            return
        total = ExactRatio(0)
        complete = True
        for holding in self.request.holdings:
            asset = self.asset_by_id.get(holding.asset_id)
            if asset is None or asset.quote is None:
                complete = False
                continue
            quantity = self.ratio(holding.planning_quantity, field_path("holdings", "holding", holding.holding_id, "planning_quantity"))
            price = self.ratio(asset.quote.amount, field_path("assets", "asset", asset.asset_id, "quote.amount"))
            basis = self.ratio(asset.quote.quote_base_quantity, field_path("assets", "asset", asset.asset_id, "quote.quote_base_quantity"))
            if quantity < ExactRatio(0) or price <= ExactRatio(0) or basis <= ExactRatio(0):
                complete = False
                continue
            rate = self.fx_rate(asset.quote.currency, self.request.valuation_currency)
            if rate is None or rate <= ExactRatio(0):
                complete = False
                continue
            total += quantity * price_per_unit(price, basis) * rate
        if complete:
            if len(str(abs(total.numerator))) > _RATIO_WIRE_INTEGER_CHARS or len(str(total.denominator)) > _RATIO_WIRE_INTEGER_CHARS:
                self.issue("allocation.coefficient_envelope_unsupported", section_path("holdings"))
            if total <= ExactRatio(0):
                self.issue("portfolio_rebalancer.nonpositive_current_portfolio", section_path("holdings"))

    def build_holdings(self) -> tuple[ExactHolding, ...]:
        if isinstance(self.request, PacPlannerRequest):
            return ()
        result = []
        for item in sorted(self.request.holdings, key=lambda value: value.holding_id):
            custody = ExactRatio.from_decimal(Decimal(item.custody_quantity))
            share = ExactRatio.from_decimal(Decimal(item.economic_share))
            result.append(
                ExactHolding(
                    holding_id=item.holding_id,
                    asset_id=item.asset_id,
                    broker_id=item.broker_id,
                    custody_quantity=custody,
                    economic_share=share,
                    economic_quantity=custody * share,
                    planning_quantity=ExactRatio.from_decimal(Decimal(item.planning_quantity)),
                    provenance_id=item.provenance_id,
                )
            )
        return tuple(result)
