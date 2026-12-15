"""The exact scenario built from a request whose checks passed."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from backend.app.schemas.pac_allocator.request import PacPlannerRequest, RebalancerPlannerRequest
from backend.app.services.pac_allocator.models import ExactCashEntry, ExactContribution, ExactCurrencySpec, ExactExistingCash, ExactFundingRoute, ExactFxRate, ExactOrderRoute, ExactPlannerScenario, ExactSnapshot, ExactTargetWeight
from backend.app.services.pac_allocator.normalize.assets import _AssetRules
from backend.app.services.pac_allocator.normalize.base import currency_minor_unit
from backend.app.services.pac_allocator.normalize.funding import _FundingRules
from backend.app.services.pac_allocator.normalize.holdings import _HoldingRules
from backend.app.services.pac_allocator.normalize.orders import _OrderRules
from backend.app.services.pac_allocator.normalize.rebalancer import _rebalancer_lanes
from backend.app.services.pac_allocator.normalize.targets import _TargetRules, exact_fidelity
from backend.app.services.pac_allocator.numeric import ExactRatio


class _ScenarioAssembly(_AssetRules, _OrderRules, _HoldingRules, _FundingRules, _TargetRules):
    """Puts the exact records of every rule group into one scenario."""

    def build_scenario(self, *, neutral_weights: bool = False) -> ExactPlannerScenario:
        """The exact scenario. ``neutral_weights`` (the preview's counted scenario of targets that do not sum to one, F3a step 8
        of project 67): every entry gets an equal share, so the scenario's invariants hold (the weights sum to one, a cash entry
        says something); the entries themselves, their limits and today's facts are the request's. Nothing the preview answers
        reads a weight; the plan never receives such a scenario."""
        asset_entries = sorted((value for value in self.request.target_weights if value.kind == "asset"), key=lambda value: value.asset_id)
        rebalancer = isinstance(self.request, RebalancerPlannerRequest)
        cash_items = [item for item in sorted((value for value in self.request.target_weights if value.kind == "cash"), key=lambda value: (value.broker_id, value.currency)) if item.minimum is not None or item.maximum is not None or (rebalancer and Decimal(item.weight) != 0)]

        weighted = len(asset_entries) + (len(cash_items) if rebalancer else 0)
        neutral = ExactRatio(1, weighted) if neutral_weights and weighted > 0 else ExactRatio(0)

        def weight_of(item) -> ExactRatio:
            return neutral if neutral_weights else ExactRatio.from_decimal(Decimal(item.weight))

        fx_rates = tuple(
            ExactFxRate(
                pair_first=pair.partition("/")[0],
                pair_second=pair.partition("/")[2],
                rate=ExactRatio.from_decimal(Decimal(rate)),
            )
            for pair, rate in sorted(self.request.fx_rates.items())
        )
        existing_cash = tuple(
            ExactExistingCash(
                cash_id=item.cash_id,
                broker_id=item.broker_id,
                available=self.build_money(item.available),
                selected=self.build_money(item.selected),
                provenance_id=item.provenance_id,
            )
            for item in sorted(self.request.existing_cash, key=lambda value: value.cash_id)
        )
        contributions = tuple(
            ExactContribution(
                contribution_id=item.contribution_id,
                label=item.label,
                amount=self.build_money(item.amount),
                provenance_id=item.provenance_id,
            )
            for item in sorted(self.request.contributions, key=lambda value: value.contribution_id)
        )
        funding_routes = tuple(
            ExactFundingRoute(
                route_id=item.funding_route_id,
                broker_id=item.broker_id,
                source_kind=item.source.kind,
                source_id=item.source.cash_id if item.source.kind == "existing_cash" else item.source.contribution_id,
                currency=item.currency,
                transfer_cap=self.build_transfer_cap(item),
                priority=item.priority,
                provenance_id=item.provenance_id,
            )
            for item in sorted(self.funding_routes, key=lambda value: value.funding_route_id)
        )
        fee_schedules, route_fee_ids = self.build_fee_instances()
        order_routes = tuple(
            ExactOrderRoute(
                route_id=item.route_id,
                broker_id=item.broker_id,
                asset_id=item.asset_id,
                capability_id=item.capability_id,
                fee_schedule_id=route_fee_ids[item.route_id],
                side=item.side,
                minimum_if_active=self.build_order_minimum(item.minimum_if_active),
                cap=self.build_order_cap(item.cap),
                execution_margin_rate=ExactRatio.from_decimal(Decimal(item.execution_margin_rate)),
                priority=item.priority,
                provenance_id=item.provenance_id,
            )
            for item in sorted(self.request.order_routes, key=lambda value: value.route_id)
        )
        return ExactPlannerScenario(
            snapshot=ExactSnapshot(
                snapshot_id=self.request.snapshot.snapshot_id,
                draft_revision=self.request.snapshot.draft_revision,
                captured_at=self.timestamp(self.request.snapshot.captured_at),
            ),
            product="pac" if isinstance(self.request, PacPlannerRequest) else "rebalancer",
            policy=self.request.policy,
            as_of_date=date.fromisoformat(self.request.as_of),
            valuation_currency=self.request.valuation_currency,
            currency_specs=tuple(ExactCurrencySpec(currency=currency, minor_unit=currency_minor_unit(currency)) for currency in sorted(self.currency_references)),
            provenance=self.build_provenance(),
            fx_rates=fx_rates,
            fx_spread_rate=ExactRatio.from_decimal(Decimal(self.request.fx_spread_rate)),
            assets=self.build_assets(),
            brokers=self.build_brokers(fee_schedules),
            holdings=self.build_holdings(),
            existing_cash=existing_cash,
            contributions=contributions,
            funding_routes=funding_routes,
            order_routes=order_routes,
            target_weights=tuple(ExactTargetWeight(asset_id=item.asset_id, weight=weight_of(item), minimum=self.build_limit(item.minimum), maximum=self.build_limit(item.maximum)) for item in asset_entries),
            # Sales and their tax facts enter with C1 and C2 (project 67): the request carries no sale before then.
            sell_context=None,
            # Transfers between Brokers: none in the PAC, whose funding routes stay as the user declares them; the Rebalancer
            # moves cash between every pair of its Brokers (specification §15 n. 2, B3 of project 67).
            transfer_lanes=_rebalancer_lanes(self.request) if isinstance(self.request, RebalancerPlannerRequest) else (),
            # A cash entry with no weight, no minimum and no maximum says nothing: it is left out. The PAC's weight is zero.
            cash_entries=tuple(ExactCashEntry(broker_id=item.broker_id, currency=item.currency, minimum=self.build_limit(item.minimum), maximum=self.build_limit(item.maximum), weight=weight_of(item) if rebalancer else ExactRatio(0)) for item in cash_items),
            # Both requests carry it: the Rebalancer's since B3, the PAC's since SLIP-A2 (project 67).
            target_fidelity=exact_fidelity(self.request.target_fidelity),
        )

    def _counted_with_neutral_weights(self) -> ExactPlannerScenario | None:
        """The preview's counted scenario of targets that do not sum to one; ``None`` when even neutral weights cannot make a
        scenario (no target entry at all): the preview then answers the refusal, as before."""
        try:
            return self.build_scenario(neutral_weights=True)
        except ValueError:
            # A model invariant the request breaks beyond its weights: the refusal already in `issues` is the answer.
            return None
