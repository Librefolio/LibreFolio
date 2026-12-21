"""What only the Rebalancer's request leaves implicit: its deposits and the transfer lanes between its Brokers."""

from __future__ import annotations

import hashlib

from backend.app.schemas.pac_allocator.request import ContributionFundingSourceRef, DomainBrokerIdentity, PlannerFundingRouteInput, RebalancerPlannerRequest
from backend.app.services.pac_allocator.models import ExactTransferLane


def _deposit_id(contribution_id: str, broker_id: str) -> str:
    """The ID of a generated deposit: both IDs length-prefixed (they may contain ``:``), as ``broker_transfer_key`` does, so two
    pairs never meet. Past the 128 characters of an ID, the SHA-256 of that same key: still one per pair, and still an ID."""
    key = f"{len(contribution_id)}:{contribution_id}{len(broker_id)}:{broker_id}"
    deposit_id = f"deposit:{key}"
    return deposit_id if len(deposit_id) <= 128 else f"deposit:{hashlib.sha256(key.encode()).hexdigest()}"


def _rebalancer_deposits(request: RebalancerPlannerRequest) -> list[PlannerFundingRouteInput]:
    """The Rebalancer's deposits (specification §15 n. 2): every contribution may go to every Broker that has a buy route, in
    the contribution's currency, with no cap of its own; the plan decides how much goes where. Each carries the provenance of
    its contribution."""
    buying = sorted({route.broker_id for route in request.order_routes if route.side == "buy"})
    return [
        PlannerFundingRouteInput(
            funding_route_id=_deposit_id(item.contribution_id, broker_id),
            source=ContributionFundingSourceRef(kind="contribution", contribution_id=item.contribution_id),
            broker_id=broker_id,
            currency=item.amount.currency,
            provenance_id=item.provenance_id,
        )
        for item in request.contributions
        for broker_id in buying
    ]


def _rebalancer_lanes(request: RebalancerPlannerRequest) -> tuple[ExactTransferLane, ...]:
    """Transfers between every ordered pair of the Brokers that hold cash, buy, or have a cash item, in every currency their
    cash, the contributions, the quotes of their buys or their cash items are in (specification §15 n. 2). Free and instant;
    the score prefers fewer of them only as a tie-break. A cash item on a Broker with no route and no cash is reached this way:
    the deposits go to the Brokers that buy, a lane carries the money on."""
    quote_by_asset = {asset.asset_id: asset.quote.currency for asset in request.assets if asset.quote is not None}
    cash_items = [item for item in request.target_weights if item.kind == "cash"]
    # An inactive Broker keeps its custody but moves nothing (a selected cash or a route there is already an issue).
    inactive = {broker.broker_id for broker in request.brokers if isinstance(broker.identity, DomainBrokerIdentity) and broker.identity.active is False}
    brokers = sorted(({route.broker_id for route in request.order_routes} | {item.broker_id for item in request.existing_cash} | {item.broker_id for item in cash_items}) - inactive)
    currencies = sorted({item.selected.currency for item in request.existing_cash} | {item.amount.currency for item in request.contributions} | {quote_by_asset[route.asset_id] for route in request.order_routes if route.asset_id in quote_by_asset} | {item.currency for item in cash_items})
    return tuple(ExactTransferLane(source_broker_id=source, destination_broker_id=destination, currency=currency) for source in brokers for destination in brokers if source != destination for currency in currencies)
