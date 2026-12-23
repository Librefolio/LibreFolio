"""The tax facts of the sales (contract §5.4): baskets, Assets, Brokers, carried losses and cost bases."""

from __future__ import annotations

from decimal import Decimal

from backend.app.schemas.pac_allocator.request import RebalancerPlannerRequest, RebalancerTaxInput
from backend.app.services.pac_allocator.issues import field_path
from backend.app.services.pac_allocator.models import ExactAssetTax, ExactBrokerTax, ExactCarriedLoss, ExactCostBasis, ExactSellContext, ExactTaxBasket
from backend.app.services.pac_allocator.normalize.base import _NormalizerBase
from backend.app.services.pac_allocator.numeric import ExactRatio


class _TaxRules(_NormalizerBase):
    """The ``tax`` section, read only when the plan may sell: a request with no sale route needs no tax fact."""

    def _tax(self) -> RebalancerTaxInput | None:
        request = self.request
        if isinstance(request, RebalancerPlannerRequest) and request.policy == "invest_and_sell" and any(route.side == "sell" for route in request.order_routes):
            return request.tax
        return None

    def validate_tax(self) -> None:
        tax = self._tax()
        if tax is None:
            return
        basket_ids = self.duplicates(tax.baskets, lambda item: item.basket_id, lambda _item, _item_id: self._scenario_path("baskets.basket_id"))
        for basket in tax.baskets:
            self._tax_rate(basket.reference_rate, self._scenario_path("baskets.reference_rate"))
        self._validate_asset_taxes(tax, basket_ids)
        self.duplicates(tax.brokers, lambda item: item.broker_id, lambda _item, item_id: field_path("brokers", "broker", item_id, "tax.broker_id"))
        for row in tax.brokers:
            self.reference(row.broker_id, self.broker_ids, field_path("brokers", "broker", row.broker_id, "tax.broker_id"))
            self.provenance(row.provenance_id, field_path("brokers", "broker", row.broker_id, "tax.provenance_id"))
        self._validate_carried_losses(tax, basket_ids)
        self._validate_cost_bases(tax)
        self._require_facts_of_every_sale(tax)

    def _scenario_path(self, field: str):
        return field_path("policy", "scenario", self.request.snapshot.snapshot_id, f"tax.{field}")

    def _tax_rate(self, text: str, path) -> None:
        if not self._ratio_in_unit_interval(self.ratio(text, path)):
            self.issue("portfolio_rebalancer.tax_rate_out_of_range", path)

    def _basket(self, basket_id: str | None, basket_ids: set[str], path) -> None:
        if basket_id is not None and basket_id not in basket_ids:
            self.issue("portfolio_rebalancer.tax_basket_unknown", path)

    def _fiscal_amount(self, value, negative_code, path) -> None:
        """An amount the taxes are counted on: never negative, always in the valuation currency (specification §8)."""
        if self.money(value, path) < ExactRatio(0):
            self.issue(negative_code, path)
        if value.currency != self.request.valuation_currency:
            self.issue("allocation.currency_mismatch", path)

    def _validate_asset_taxes(self, tax: RebalancerTaxInput, basket_ids: set[str]) -> None:
        self.duplicates(tax.assets, lambda item: item.asset_id, lambda _item, item_id: field_path("assets", "asset", item_id, "tax.asset_id"))
        for row in tax.assets:

            def path(field: str, asset_id: str = row.asset_id):
                return field_path("assets", "asset", asset_id, f"tax.{field}")

            self.reference(row.asset_id, self.asset_ids, path("asset_id"))
            self.provenance(row.provenance_id, path("provenance_id"))
            self._tax_rate(row.tax_rate, path("tax_rate"))
            self._tax_rate(row.foreign_withholding_rate, path("foreign_withholding_rate"))
            self._basket(row.gain_basket_id, basket_ids, path("gain_basket_id"))
            self._basket(row.loss_basket_id, basket_ids, path("loss_basket_id"))

    def _validate_carried_losses(self, tax: RebalancerTaxInput, basket_ids: set[str]) -> None:
        def path_of(row):
            return field_path("brokers", "broker", row.scope.broker_id, "tax.carried_losses") if row.scope.kind == "broker" else self._scenario_path("carried_losses")

        self.duplicates(tax.carried_losses, lambda item: f"{item.scope.kind}:{getattr(item.scope, 'broker_id', '')}:{item.basket_id}", lambda item, _item_id: path_of(item))
        declarative = {row.broker_id for row in tax.brokers if row.tax_regime == "declarative"}
        for row in tax.carried_losses:
            path = path_of(row)
            if row.scope.kind == "broker" and (row.scope.broker_id not in self.broker_ids or row.scope.broker_id in declarative):
                # A Broker that withholds nothing keeps no losses of its own: they belong to the declared income.
                self.issue("allocation.reference_not_found", path)
            self._basket(row.basket_id, basket_ids, path)
            self._fiscal_amount(row.amount, "portfolio_rebalancer.carried_loss_negative", path)
            self.provenance(row.provenance_id, path)

    def _validate_cost_bases(self, tax: RebalancerTaxInput) -> None:
        self.duplicates(tax.cost_bases, lambda item: item.holding_id, lambda _item, item_id: field_path("holdings", "holding", item_id, "tax.holding_id"))
        for row in tax.cost_bases:
            self.reference(row.holding_id, self.holding_ids, field_path("holdings", "holding", row.holding_id, "tax.holding_id"))
            self.provenance(row.provenance_id, field_path("holdings", "holding", row.holding_id, "tax.provenance_id"))
            self._fiscal_amount(row.average_unit_cost, "portfolio_rebalancer.cost_basis_negative", field_path("holdings", "holding", row.holding_id, "tax.average_unit_cost"))

    def _require_facts_of_every_sale(self, tax: RebalancerTaxInput) -> None:
        """A sale needs the Asset's rate, the Broker's regime and the cost of what it sells. The engine has no default for them
        (M25 of project 67): it asks, naming the Asset, the Broker or the holding."""
        sales = [route for route in self.request.order_routes if route.side == "sell"]
        taxed_assets = {row.asset_id for row in tax.assets}
        for asset_id in sorted({route.asset_id for route in sales} - taxed_assets):
            self.issue("portfolio_rebalancer.tax_data_missing", field_path("assets", "asset", asset_id, "tax.tax_rate"))
        taxed_brokers = {row.broker_id for row in tax.brokers}
        for broker_id in sorted({route.broker_id for route in sales} - taxed_brokers):
            self.issue("portfolio_rebalancer.tax_data_missing", field_path("brokers", "broker", broker_id, "tax.tax_regime"))
        costed_holdings = {row.holding_id for row in tax.cost_bases}
        sold = {(route.asset_id, route.broker_id) for route in sales}
        for holding in self.request.holdings:
            if (holding.asset_id, holding.broker_id) in sold and holding.holding_id not in costed_holdings:
                self.issue("allocation.wac_missing", field_path("holdings", "holding", holding.holding_id, "tax.average_unit_cost"))

    def build_sell_context(self) -> ExactSellContext | None:
        """The exact fiscal facts of «Invest and sell», empty when nothing can be sold; ``None`` for a plan that only buys."""
        if self.request.policy != "invest_and_sell":
            return None
        tax = self._tax()
        if tax is None:
            return ExactSellContext()
        return ExactSellContext(
            cost_basis=tuple(ExactCostBasis(holding_id=row.holding_id, average_unit_cost=self.build_money(row.average_unit_cost), provenance_id=row.provenance_id) for row in sorted(tax.cost_bases, key=lambda value: value.holding_id)),
            baskets=tuple(ExactTaxBasket(basket_id=row.basket_id, reference_rate=ExactRatio.from_decimal(Decimal(row.reference_rate))) for row in sorted(tax.baskets, key=lambda value: value.basket_id)),
            asset_tax=tuple(
                ExactAssetTax(
                    asset_id=row.asset_id,
                    gain_basket_id=row.gain_basket_id,
                    loss_basket_id=row.loss_basket_id,
                    tax_rate=ExactRatio.from_decimal(Decimal(row.tax_rate)),
                    foreign_withholding_rate=ExactRatio.from_decimal(Decimal(row.foreign_withholding_rate)),
                    provenance_id=row.provenance_id,
                )
                for row in sorted(tax.assets, key=lambda value: value.asset_id)
            ),
            broker_tax=tuple(ExactBrokerTax(broker_id=row.broker_id, tax_regime=row.tax_regime, provenance_id=row.provenance_id) for row in sorted(tax.brokers, key=lambda value: value.broker_id)),
            carried_losses=tuple(
                sorted(
                    (ExactCarriedLoss(broker_id=row.scope.broker_id if row.scope.kind == "broker" else None, basket_id=row.basket_id, amount=self.build_money(row.amount), provenance_id=row.provenance_id) for row in tax.carried_losses),
                    key=lambda value: (value.broker_id or "", value.basket_id),
                )
            ),
        )
