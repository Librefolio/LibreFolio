"""Order routes, with their minimum and their cap."""

from __future__ import annotations

from decimal import Decimal

from backend.app.schemas.pac_allocator.request import MonetaryAmountCapability, MonetaryAmountMinimum, NoOrderCap, NotionalOrderCap, PlannerOrderRouteInput, WholeQuantityCapability, WholeQuantityMinimum
from backend.app.services.pac_allocator.issues import entity_path, field_path
from backend.app.services.pac_allocator.models import ExactOrderCap, ExactOrderMinimum
from backend.app.services.pac_allocator.normalize.brokers import _BrokerRules
from backend.app.services.pac_allocator.numeric import ExactRatio


class _OrderRules(_BrokerRules):
    """Order routes, minimums and caps."""

    def order_minimum(self, minimum, route: PlannerOrderRouteInput, field: str) -> tuple[ExactRatio, str, str | None]:
        path = field_path("routing", "order_route", route.route_id, field)
        if isinstance(minimum, WholeQuantityMinimum):
            return self.ratio(minimum.quantity, path), "quantity", None
        if isinstance(minimum, MonetaryAmountMinimum):
            return self.money(minimum.amount, path), "notional", minimum.amount.currency
        return ExactRatio(0), "none", None

    def order_cap(self, route: PlannerOrderRouteInput) -> tuple[ExactRatio | None, str, str | None]:
        path = field_path("routing", "order_route", route.route_id, "cap")
        if isinstance(route.cap, NoOrderCap):
            return None, "none", None
        if isinstance(route.cap, NotionalOrderCap):
            return self.money(route.cap.amount, path), "notional", route.cap.amount.currency
        return self.ratio(route.cap.quantity, path), "quantity", None

    def validate_order_routes(self) -> None:
        self.duplicates(
            self.request.order_routes,
            lambda item: item.route_id,
            lambda _item, item_id: field_path("routing", "order_route", item_id, "route_id"),
        )
        for route in self.request.order_routes:
            capability, quote_currency = self.validate_order_route_references(route)
            self.validate_order_route_limits(route, capability, quote_currency)

    def validate_order_route_references(self, route: PlannerOrderRouteInput):
        self.reference(route.asset_id, self.asset_ids, field_path("routing", "order_route", route.route_id, "asset_id"))
        self.reference(route.broker_id, self.broker_ids, field_path("routing", "order_route", route.route_id, "broker_id"))
        self.provenance(route.provenance_id, field_path("routing", "order_route", route.route_id, "provenance_id"))
        if route.priority < 0:
            self.issue("allocation.route_priority_negative", field_path("routing", "order_route", route.route_id, "priority"))
        margin_path = field_path("routing", "order_route", route.route_id, "execution_margin_rate")
        if not self._rate_in_half_open_unit_interval(self.ratio(route.execution_margin_rate, margin_path)):
            self.issue("allocation.execution_margin_rate_out_of_range", margin_path)
        capability = self.capability_by_broker.get(route.broker_id, {}).get(route.capability_id)
        if capability is None:
            self.issue("allocation.reference_not_found", field_path("routing", "order_route", route.route_id, "capability_id"))
        asset = self.asset_by_id.get(route.asset_id)
        quote_currency = asset.quote.currency if asset is not None and asset.quote is not None else None
        if quote_currency is not None:
            self.currency(quote_currency, entity_path("routing", "order_route", route.route_id))
        self.validate_order_route_fee_schedule(route, quote_currency)
        if route.side == "sell" and not any(holding.asset_id == route.asset_id and holding.broker_id == route.broker_id for holding in self.request.holdings):
            # Nothing of the Asset is held at this Broker: there is nothing the route could sell.
            self.issue("allocation.reference_not_found", field_path("routing", "order_route", route.route_id, "asset_id"))
        return capability, quote_currency

    def validate_order_route_fee_schedule(self, route: PlannerOrderRouteInput, quote_currency: str | None) -> None:
        if route.fee_schedule_id is None:
            # Only a BUY route may omit it (the SELL schema requires it): the order pays no fee.
            return
        path = field_path("routing", "order_route", route.route_id, "fee_schedule_id")
        fee_schedule = self.fee_by_broker.get(route.broker_id, {}).get(route.fee_schedule_id)
        if fee_schedule is None:
            code = "portfolio_rebalancer.sell_fee_missing" if route.side == "sell" else "allocation.fee_schedule_missing"
            self.issue(code, path)
            return
        if fee_schedule.side != route.side or fee_schedule.capability_id != route.capability_id:
            self.issue("allocation.reference_not_found", path)
            return
        currencies = self.fee_schedule_currencies(fee_schedule)
        if quote_currency is not None and currencies and currencies[0] != quote_currency:
            self.issue("allocation.currency_mismatch", path)

    def validate_order_route_limits(self, route: PlannerOrderRouteInput, capability, quote_currency: str | None) -> None:
        minimum_if_active, minimum_if_active_kind, minimum_if_active_currency = self.order_minimum(route.minimum_if_active, route, "minimum_if_active")
        cap, cap_kind, cap_currency = self.order_cap(route)
        if minimum_if_active < ExactRatio(0):
            self.issue("allocation.order_minimum_negative", field_path("routing", "order_route", route.route_id, "minimum_if_active"))
        if cap is not None and cap <= ExactRatio(0):
            self.issue("allocation.order_cap_nonpositive", field_path("routing", "order_route", route.route_id, "cap"))
        expected_kind = "quantity" if isinstance(capability, WholeQuantityCapability) else "notional" if isinstance(capability, MonetaryAmountCapability) else None
        self.validate_order_minimum_kind(route, capability, expected_kind, minimum_if_active_kind, minimum_if_active_currency, quote_currency, "minimum_if_active")
        if cap is None:
            return
        if expected_kind is not None and cap_kind != expected_kind:
            self.issue("allocation.reference_not_found", field_path("routing", "order_route", route.route_id, "cap"))
        if cap_currency is not None and isinstance(capability, MonetaryAmountCapability) and quote_currency is not None and cap_currency != quote_currency:
            self.issue("allocation.currency_mismatch", field_path("routing", "order_route", route.route_id, "cap"))
        if minimum_if_active_kind in {"none", cap_kind} and minimum_if_active > cap:
            self.issue("allocation.order_minimum_exceeds_cap", field_path("routing", "order_route", route.route_id, "minimum_if_active"))

    def validate_order_minimum_kind(self, route: PlannerOrderRouteInput, capability, expected_kind: str | None, minimum_kind: str, minimum_currency: str | None, quote_currency: str | None, field: str) -> None:
        if minimum_kind != "none" and expected_kind is not None and minimum_kind != expected_kind:
            self.issue("allocation.reference_not_found", field_path("routing", "order_route", route.route_id, field))
        if minimum_currency is not None and isinstance(capability, MonetaryAmountCapability) and quote_currency is not None and minimum_currency != quote_currency:
            self.issue("allocation.currency_mismatch", field_path("routing", "order_route", route.route_id, field))

    def build_order_minimum(self, minimum) -> ExactOrderMinimum:
        if isinstance(minimum, WholeQuantityMinimum):
            return ExactOrderMinimum(kind="whole_quantity", value=ExactRatio.from_decimal(Decimal(minimum.quantity)), currency=None)
        if isinstance(minimum, MonetaryAmountMinimum):
            return ExactOrderMinimum(kind="monetary_amount", value=ExactRatio.from_decimal(Decimal(minimum.amount.amount)), currency=minimum.amount.currency)
        return ExactOrderMinimum(kind="none", value=ExactRatio(0), currency=None)

    def build_order_cap(self, cap) -> ExactOrderCap | None:
        if isinstance(cap, NoOrderCap):
            return None
        if isinstance(cap, NotionalOrderCap):
            return ExactOrderCap(kind="notional", value=ExactRatio.from_decimal(Decimal(cap.amount.amount)), currency=cap.amount.currency)
        return ExactOrderCap(kind="quantity", value=ExactRatio.from_decimal(Decimal(cap.quantity)), currency=None)
