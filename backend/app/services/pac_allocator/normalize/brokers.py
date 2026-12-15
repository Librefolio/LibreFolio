"""Brokers, their order capabilities and their fee schedules."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from backend.app.schemas.pac_allocator.base import PlannerMoneyInput
from backend.app.schemas.pac_allocator.issues import TextIssueParam
from backend.app.schemas.pac_allocator.request import AmountFeeCap, DomainBrokerIdentity, WholeQuantityCapability
from backend.app.services.pac_allocator.issues import field_path
from backend.app.services.pac_allocator.models import ExactBroker, ExactFeeSchedule, ExactMoney, ExactOrderCapability
from backend.app.services.pac_allocator.normalize.base import _NormalizerBase
from backend.app.services.pac_allocator.numeric import ExactRatio


class _BrokerRules(_NormalizerBase):
    """Brokers, capabilities and fee schedules."""

    def validate_brokers(self) -> None:
        self.broker_ids = self.duplicates(
            self.request.brokers,
            lambda item: item.broker_id,
            lambda _item, item_id: field_path("brokers", "broker", item_id, "broker_id"),
        )
        self.duplicate_groups(
            (item for item in self.request.brokers if isinstance(item.identity, DomainBrokerIdentity)),
            lambda item: item.identity.source_broker_id,
            lambda item: item.broker_id,
            lambda item: field_path("brokers", "broker", item.broker_id, "identity.source_broker_id"),
            lambda source_broker_id: (TextIssueParam(kind="text", name="source_broker_id", value=source_broker_id),),
        )
        executable_broker_ids = {item.broker_id for item in self.funding_routes}
        executable_broker_ids.update(item.broker_id for item in self.request.order_routes)
        executable_broker_ids.update(item.broker_id for item in self.request.existing_cash if self.ratio(item.selected.amount, field_path("cash", "cash", item.cash_id, "selected")) > ExactRatio(0))
        for broker in self.request.brokers:
            self.provenance(broker.provenance_id, field_path("brokers", "broker", broker.broker_id, "provenance_id"))
            capability_ids = self.duplicates(
                broker.capabilities,
                lambda item: item.capability_id,
                lambda _item, _item_id, broker_id=broker.broker_id: field_path("brokers", "broker", broker_id, "capabilities.capability_id"),
            )
            capability_map = {item.capability_id: item for item in broker.capabilities}
            self.capability_by_broker[broker.broker_id] = capability_map
            self.duplicates(
                broker.fee_schedules,
                lambda item: item.fee_schedule_id,
                lambda _item, _item_id, broker_id=broker.broker_id: field_path("brokers", "broker", broker_id, "fee_schedules.fee_schedule_id"),
            )
            self.fee_by_broker[broker.broker_id] = {item.fee_schedule_id: item for item in broker.fee_schedules}
            if isinstance(broker.identity, DomainBrokerIdentity) and broker.identity.active is False and (broker.capabilities or broker.broker_id in executable_broker_ids):
                self.issue("allocation.broker_inactive", field_path("brokers", "broker", broker.broker_id, "active"))
            for capability in broker.capabilities:
                self.validate_capability(broker, capability)
            for fee in broker.fee_schedules:
                self.validate_fee_schedule(broker, fee, capability_ids)

    def validate_capability(self, broker, capability) -> None:
        capability_path = field_path("brokers", "broker", broker.broker_id, "capabilities.quantity_step")
        if isinstance(capability, WholeQuantityCapability):
            if self.ratio(capability.quantity_step, capability_path) <= ExactRatio(0):
                self.issue("allocation.nonpositive_quantity_step", capability_path)
            return
        step_path = field_path("brokers", "broker", broker.broker_id, "capabilities.order_amount_step")
        step = self.money(capability.order_amount_step, step_path)
        if step <= ExactRatio(0):
            self.issue("allocation.nonpositive_order_amount_step", step_path)

    @staticmethod
    def fee_schedule_currencies(fee) -> tuple[str, ...]:
        """Currencies of the money fields present on a fee schedule, in field order.

        An absent money field is zero. A schedule without any money field has no
        currency of its own: it is priced in the quote currency of each route using it.
        """
        present = [fee.fixed_fee, fee.variable_floor]
        if isinstance(fee.variable_cap, AmountFeeCap):
            present.append(fee.variable_cap.amount)
        return tuple(dict.fromkeys(money.currency for money in present if money is not None))

    def validate_fee_schedule(self, broker, fee, capability_ids: set[str]) -> None:
        fee_path = field_path("brokers", "broker", broker.broker_id, "fee_schedules")
        if fee.capability_id not in capability_ids:
            self.issue("allocation.reference_not_found", field_path("brokers", "broker", broker.broker_id, "fee_schedules.capability_id"))
        fixed_fee = ExactRatio(0) if fee.fixed_fee is None else self.money(fee.fixed_fee, fee_path)
        variable_floor = ExactRatio(0) if fee.variable_floor is None else self.money(fee.variable_floor, fee_path)
        rate = self.ratio(fee.rate, fee_path)
        cap = self.money(fee.variable_cap.amount, fee_path) if isinstance(fee.variable_cap, AmountFeeCap) else None
        money_values = (fixed_fee, variable_floor) if cap is None else (fixed_fee, variable_floor, cap)
        if any(value < ExactRatio(0) for value in money_values):
            self.issue("allocation.negative_fee_amount", fee_path)
        if not self._ratio_in_unit_interval(rate):
            self.issue("allocation.fee_rate_out_of_range", fee_path)
        if cap is not None and variable_floor > cap:
            self.issue("allocation.fee_floor_exceeds_cap", fee_path)
        if len(self.fee_schedule_currencies(fee)) > 1:
            self.issue("allocation.currency_mismatch", fee_path)

    def build_fee_schedule(self, fee_schedule_id: str, fee, currency: str) -> ExactFeeSchedule:
        def money_or_zero(value: PlannerMoneyInput | None) -> ExactMoney:
            return ExactMoney(amount=ExactRatio(0), currency=currency) if value is None else self.build_money(value)

        return ExactFeeSchedule(
            fee_schedule_id=fee_schedule_id,
            capability_id=fee.capability_id,
            side=fee.side,
            fixed_fee=money_or_zero(fee.fixed_fee),
            proportional_rate=ExactRatio.from_decimal(Decimal(fee.rate)),
            minimum_fee=money_or_zero(fee.variable_floor),
            maximum_fee=self.build_money(fee.variable_cap.amount) if isinstance(fee.variable_cap, AmountFeeCap) else None,
        )

    def build_fee_instances(self) -> tuple[dict[str, tuple[ExactFeeSchedule, ...]], dict[str, str]]:
        """Give every ready order route one single-currency fee schedule.

        A schedule with money fields keeps the caller's ID. A schedule without any
        becomes one instance per quote currency of the routes using it
        (``{id}~{CUR}``); an unused one produces none. A BUY route without a schedule
        gets the implicit zero instance ``~zero~{capability_id}~{CUR}``. ``~`` is not
        in the planner ID alphabet, so an instance ID cannot collide with a caller ID.
        Returns the schedules per Broker in canonical order and the schedule of each route.
        """
        schedules: dict[str, dict[str, ExactFeeSchedule]] = defaultdict(dict)
        for broker in self.request.brokers:
            for fee in broker.fee_schedules:
                currencies = self.fee_schedule_currencies(fee)
                if currencies:
                    schedules[broker.broker_id][fee.fee_schedule_id] = self.build_fee_schedule(fee.fee_schedule_id, fee, currencies[0])
        route_fee_ids: dict[str, str] = {}
        for route in self.request.order_routes:
            broker_schedules = schedules[route.broker_id]
            currency = self.asset_by_id[route.asset_id].quote.currency
            if route.fee_schedule_id is None:
                instance_id = f"~zero~{route.capability_id}~{currency}"
                if instance_id not in broker_schedules:
                    zero = ExactMoney(amount=ExactRatio(0), currency=currency)
                    broker_schedules[instance_id] = ExactFeeSchedule(
                        fee_schedule_id=instance_id,
                        capability_id=route.capability_id,
                        side="buy",
                        fixed_fee=zero,
                        proportional_rate=ExactRatio(0),
                        minimum_fee=zero,
                        maximum_fee=None,
                    )
            elif route.fee_schedule_id in broker_schedules:
                instance_id = route.fee_schedule_id
            else:
                instance_id = f"{route.fee_schedule_id}~{currency}"
                if instance_id not in broker_schedules:
                    fee = self.fee_by_broker[route.broker_id][route.fee_schedule_id]
                    broker_schedules[instance_id] = self.build_fee_schedule(instance_id, fee, currency)
            route_fee_ids[route.route_id] = instance_id
        ordered = {broker_id: tuple(sorted(rows.values(), key=lambda row: (row.capability_id, row.side, row.fee_schedule_id))) for broker_id, rows in schedules.items()}
        return ordered, route_fee_ids

    def build_brokers(self, fee_schedules: dict[str, tuple[ExactFeeSchedule, ...]]) -> tuple[ExactBroker, ...]:
        result = []
        for broker in sorted(self.request.brokers, key=lambda value: value.broker_id):
            capabilities = []
            for capability in sorted(broker.capabilities, key=lambda value: value.capability_id):
                if isinstance(capability, WholeQuantityCapability):
                    step = ExactRatio.from_decimal(Decimal(capability.quantity_step))
                else:
                    step = ExactRatio.from_decimal(Decimal(capability.order_amount_step.amount))
                capabilities.append(
                    ExactOrderCapability(
                        capability_id=capability.capability_id,
                        kind=capability.kind,
                        order_step=step,
                    )
                )
            result.append(
                ExactBroker(
                    broker_id=broker.broker_id,
                    identity_kind="domain" if isinstance(broker.identity, DomainBrokerIdentity) else "manual",
                    source_broker_id=broker.identity.source_broker_id if isinstance(broker.identity, DomainBrokerIdentity) else None,
                    name=broker.identity.name,
                    active=broker.identity.active if isinstance(broker.identity, DomainBrokerIdentity) else None,
                    provenance_id=broker.provenance_id,
                    capabilities=tuple(capabilities),
                    fee_schedules=fee_schedules.get(broker.broker_id, ()),
                    conversion_mode=broker.conversion_mode,
                )
            )
        return tuple(result)
