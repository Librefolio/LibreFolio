"""The exact scenario the normalizer builds and every later stage reads."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from backend.app.services.pac_allocator.models.fiscal import ExactSellContext
from backend.app.services.pac_allocator.models.inputs import ExactAsset, ExactBroker, ExactContribution, ExactCurrencySpec, ExactExistingCash, ExactFundingRoute, ExactFxRate, ExactHolding, ExactOrderRoute, ExactProvenance, ExactSnapshot, ExactTransferLane
from backend.app.services.pac_allocator.models.targets import ExactCashEntry, ExactOtherCashEntry, ExactTargetFidelity, ExactTargetWeight
from backend.app.services.pac_allocator.models.validation import _require_canonical_tuple, _require_currency, _require_unique_values
from backend.app.services.pac_allocator.models.vocabulary import PlannerPolicy, PlannerProduct
from backend.app.services.pac_allocator.numeric import ExactRatio


def _validate_product_shape(scenario: ExactPlannerScenario) -> None:
    """What a product and its policy allow: holdings, SELL context, a target fidelity."""
    if (scenario.product == "pac") != (scenario.policy in {"proportional", "min_fragmentation"}):
        raise ValueError("PAC product requires a PAC policy and vice versa")
    if scenario.product == "pac" and (scenario.holdings or scenario.sell_context is not None):
        raise ValueError("PAC scenarios cannot contain holdings or SELL context")
    if scenario.policy == "invest_only" and scenario.sell_context is not None:
        raise ValueError("invest-only scenarios cannot contain SELL context")
    if scenario.policy == "invest_and_sell" and scenario.sell_context is None:
        raise ValueError("invest-and-sell scenarios require SELL context")
    if scenario.target_fidelity is None and scenario.policy != "min_fragmentation":
        raise ValueError(f"a {'Rebalancer' if scenario.product == 'rebalancer' else 'PAC'} scenario requires a target fidelity")


@dataclass(frozen=True, slots=True)
class ExactPlannerScenario:
    snapshot: ExactSnapshot
    product: PlannerProduct
    policy: PlannerPolicy
    as_of_date: date
    valuation_currency: str
    currency_specs: tuple[ExactCurrencySpec, ...]
    provenance: tuple[ExactProvenance, ...]
    fx_rates: tuple[ExactFxRate, ...]
    fx_spread_rate: ExactRatio
    assets: tuple[ExactAsset, ...]
    brokers: tuple[ExactBroker, ...]
    holdings: tuple[ExactHolding, ...]
    existing_cash: tuple[ExactExistingCash, ...]
    contributions: tuple[ExactContribution, ...]
    funding_routes: tuple[ExactFundingRoute, ...]
    order_routes: tuple[ExactOrderRoute, ...]
    target_weights: tuple[ExactTargetWeight, ...]
    sell_context: ExactSellContext | None
    transfer_lanes: tuple[ExactTransferLane, ...] = ()
    cash_entries: tuple[ExactCashEntry, ...] = ()
    # B1 (project 67): the target fidelity, required in the Rebalancer; the PAC's request carries it since SLIP-A2.
    target_fidelity: ExactTargetFidelity | None = None
    # Release 1.5: «all the cash», the target and the limits of the cash with no target of its own.
    other_cash: ExactOtherCashEntry | None = None

    @property
    def other_cash_weight(self) -> ExactRatio:
        return ExactRatio(0) if self.other_cash is None else self.other_cash.weight

    @property
    def own_cash_cells(self) -> frozenset[tuple[str, str]]:
        """The Broker and currency cells with a target of their own: «all the cash» is every other one."""
        return frozenset((item.broker_id, item.currency) for item in self.cash_entries if item.weight != ExactRatio(0))

    def __post_init__(self) -> None:
        _validate_product_shape(self)
        _require_currency(self.valuation_currency, "valuation_currency")
        _require_canonical_tuple(self.currency_specs, lambda item: item.currency, "currency_specs")
        _require_canonical_tuple(self.provenance, lambda item: item.provenance_id, "provenance")
        _require_canonical_tuple(self.fx_rates, lambda item: (item.pair_first, item.pair_second), "fx_rates")
        if not ExactRatio(0) <= self.fx_spread_rate < ExactRatio(1):
            raise ValueError("FX spread must lie in the half-open unit interval")
        _require_canonical_tuple(self.assets, lambda item: item.asset_id, "assets")
        _require_canonical_tuple(self.brokers, lambda item: item.broker_id, "brokers")
        _require_canonical_tuple(self.holdings, lambda item: item.holding_id, "holdings")
        _require_unique_values(tuple(item.source_asset_id for item in self.assets if item.identity_kind == "domain"), "domain asset source identities")
        _require_unique_values(tuple(item.source_broker_id for item in self.brokers if item.identity_kind == "domain"), "domain broker source identities")
        _require_unique_values(tuple((item.asset_id, item.broker_id) for item in self.holdings), "holding Asset×Broker identities")
        _require_canonical_tuple(self.existing_cash, lambda item: item.cash_id, "existing_cash")
        _require_canonical_tuple(self.contributions, lambda item: item.contribution_id, "contributions")
        _require_canonical_tuple(self.funding_routes, lambda item: item.route_id, "funding_routes")
        _require_canonical_tuple(self.order_routes, lambda item: item.route_id, "order_routes")
        _require_canonical_tuple(self.target_weights, lambda item: item.asset_id, "target_weights")
        _require_canonical_tuple(self.transfer_lanes, lambda item: (item.source_broker_id, item.destination_broker_id, item.currency), "transfer_lanes")
        _require_canonical_tuple(self.cash_entries, lambda item: (item.broker_id, item.currency), "cash_entries")
        if self.valuation_currency not in {item.currency for item in self.currency_specs}:
            raise ValueError("valuation currency requires a currency spec")
        if sum((item.weight for item in (*self.target_weights, *self.cash_entries)), self.other_cash_weight) != ExactRatio(1):
            raise ValueError("target weights of the Assets and the cash cells must total exactly one")
        if {item.asset_id for item in self.target_weights} != {item.asset_id for item in self.assets}:
            raise ValueError("target weights must cover every normalized Asset exactly once")
