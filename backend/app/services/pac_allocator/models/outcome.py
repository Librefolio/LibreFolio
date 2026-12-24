"""The exact outcome of a replayed plan: what is held, what it costs, what it satisfies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.app.services.financial_math.taxes import BasketTax
from backend.app.services.pac_allocator.models.decisions import ExactConflict
from backend.app.services.pac_allocator.models.flows import ExactBrokerLedgerEvaluation, ExactFundingSourceEvaluation, ExactFundingTransferEvaluation, ExactFxEvaluation, ExactLedgerPosting, ExactOrderEvaluation
from backend.app.services.pac_allocator.models.validation import _require_canonical_tuple, _require_currency, _require_nonnegative, _require_positive, _require_text, _require_unique_values, _require_unit_interval
from backend.app.services.pac_allocator.numeric import ExactRatio


@dataclass(frozen=True, slots=True)
class ExactHoldingEvaluation:
    asset_id: str
    broker_id: str
    initial_quantity: ExactRatio
    buy_quantity: ExactRatio
    sell_quantity: ExactRatio
    final_quantity: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.asset_id, "holding asset_id")
        _require_text(self.broker_id, "holding broker_id")
        _require_nonnegative(self.initial_quantity, "initial_quantity")
        _require_nonnegative(self.buy_quantity, "buy_quantity")
        _require_nonnegative(self.sell_quantity, "sell_quantity")
        if self.final_quantity != self.initial_quantity + self.buy_quantity - self.sell_quantity:
            raise ValueError("holding final_quantity does not reconcile")


@dataclass(frozen=True, slots=True)
class ExactAssetEvaluation:
    asset_id: str
    target_weight: ExactRatio
    current_value: ExactRatio
    target_value: ExactRatio
    buy_mid_value: ExactRatio
    sell_mid_value: ExactRatio
    final_value: ExactRatio
    residual: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.asset_id, "Asset evaluation asset_id")
        _require_unit_interval(self.target_weight, "target_weight")
        for field in (
            "current_value",
            "target_value",
            "buy_mid_value",
            "sell_mid_value",
        ):
            _require_nonnegative(getattr(self, field), field)
        if self.final_value != self.current_value + self.buy_mid_value - self.sell_mid_value:
            raise ValueError("Asset final_value does not reconcile")
        if self.residual != self.final_value - self.target_value:
            raise ValueError("Asset residual does not reconcile")


@dataclass(frozen=True, slots=True)
class ExactCashTargetEvaluation:
    """A cash cell with a target (Rebalancer, specifica §6.1): its spendable cash at the end, in the valuation currency,
    against ``weight · F``."""

    broker_id: str
    currency: str
    target_weight: ExactRatio
    target_value: ExactRatio
    final_value: ExactRatio
    residual: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.broker_id, "cash target broker_id")
        _require_currency(self.currency, "cash target currency")
        _require_unit_interval(self.target_weight, "cash target weight")
        _require_nonnegative(self.target_value, "cash target value")
        if self.residual != self.final_value - self.target_value:
            raise ValueError("cash target residual does not reconcile")


@dataclass(frozen=True, slots=True)
class ExactOtherCashEvaluation:
    """«All the cash» after the plan (release 1.5): the spendable cash with no target of its own and the contributions not
    deposited, in the valuation currency, against ``weight · R``. The money lost is not in it."""

    target_weight: ExactRatio
    target_value: ExactRatio
    final_value: ExactRatio
    residual: ExactRatio

    def __post_init__(self) -> None:
        _require_unit_interval(self.target_weight, "other cash target weight")
        _require_nonnegative(self.target_value, "other cash target value")
        if self.residual != self.final_value - self.target_value:
            raise ValueError("other cash residual does not reconcile")


@dataclass(frozen=True, slots=True)
class ExactAccountingEvaluation:
    current_invested: ExactRatio
    selected_funding: ExactRatio
    reachable_funding: ExactRatio
    trapped_funding: ExactRatio
    fixed_reference: ExactRatio
    final_invested: ExactRatio
    shortfall: ExactRatio
    free_cash: ExactRatio
    physical_reserves: ExactRatio
    economic_losses: ExactRatio
    rounding_adjustment: ExactRatio
    rounding_bound: ExactRatio
    identity_delta: ExactRatio
    # SLIP of project 67 (the developer's decision (b), 02/12/2026): what the cash that reaches no buy lost in the plan, the
    # spread and rounding of its conversions. That cash is outside the base and counted at its final value, so the base's
    # free cash never pays its cost: ``shortfall = free + reserves + losses + rounding − trapped_loss``.
    trapped_loss: ExactRatio
    # What the cells and the contributions with no road are worth at the end, the ``V`` of that rule: ``trapped_loss = max(0,
    # trapped − V)``. The value «as the solver sees it» moves it by its reserves (``evaluation.solver_view``).
    no_road_value: ExactRatio
    # B1 (project 67), specifica §5-§6: the wealth the plan starts from and ends with, the money lost on the way, and what is
    # neither in an Asset nor in a cash cell with a target. ``F`` counts every selected cash, trapped or not.
    initial_wealth: ExactRatio
    final_wealth: ExactRatio
    wealth_loss: ExactRatio
    uninvested: ExactRatio

    def __post_init__(self) -> None:
        for field in (
            "current_invested",
            "selected_funding",
            "reachable_funding",
            "trapped_funding",
            "fixed_reference",
            "physical_reserves",
            "rounding_bound",
            "initial_wealth",
            "trapped_loss",
        ):
            _require_nonnegative(getattr(self, field), field)
        self._require_trapped_loss()
        if self.trapped_funding != self.selected_funding - self.reachable_funding:
            raise ValueError("trapped funding must equal selected less reachable")
        if self.fixed_reference != self.current_invested + self.reachable_funding:
            raise ValueError("fixed reference must equal current invested plus reachable funding")
        if self.shortfall != self.fixed_reference - self.final_invested:
            raise ValueError("shortfall must equal fixed reference less final invested")
        expected_delta = self.shortfall - (self.free_cash + self.physical_reserves + self.economic_losses + self.rounding_adjustment - self.trapped_loss)
        if self.identity_delta != expected_delta:
            raise ValueError("accounting identity_delta does not reconcile")
        if self.initial_wealth != self.current_invested + self.selected_funding:
            raise ValueError("initial wealth must equal current invested plus selected funding")
        if self.wealth_loss != self.initial_wealth - self.final_wealth:
            raise ValueError("wealth loss must equal initial less final wealth")
        # The same identity as ``identity_delta``, read on the whole wealth: trapped cash enters both sides and cancels.
        if self.wealth_loss != self.physical_reserves + self.economic_losses + self.rounding_adjustment + self.identity_delta:
            raise ValueError("wealth loss does not reconcile with reserves, losses and rounding")

    def _require_trapped_loss(self) -> None:
        # What the base lost (SLIP of project 67) is the plan's money lost less the share of the cash that reaches no buy: that
        # cash cannot lose more than itself, nor more than the whole plan.
        if self.trapped_loss != max(ExactRatio(0), self.trapped_funding - self.no_road_value):
            raise ValueError("the loss of the cash that reaches no buy must be what is missing from its final value")
        if self.trapped_loss > min(self.trapped_funding, self.wealth_loss):
            raise ValueError("the loss of the cash that reaches no buy cannot exceed that cash or the plan's money lost")


@dataclass(frozen=True, slots=True)
class ExactCostEvaluation:
    buy_fees: ExactRatio
    sell_fees: ExactRatio
    fx_spread_loss: ExactRatio
    execution_margin_loss: ExactRatio
    broker_withheld_tax: ExactRatio
    self_reserved_tax: ExactRatio
    explicit_cost: ExactRatio
    foreign_withholding_tax: ExactRatio = ExactRatio(0)

    def __post_init__(self) -> None:
        for field in (
            "buy_fees",
            "sell_fees",
            "execution_margin_loss",
            "broker_withheld_tax",
            "self_reserved_tax",
            "foreign_withholding_tax",
        ):
            _require_nonnegative(getattr(self, field), field)
        expected = self.buy_fees + self.sell_fees + self.fx_spread_loss + self.execution_margin_loss + self.foreign_withholding_tax + self.broker_withheld_tax + self.self_reserved_tax
        if self.explicit_cost != expected:
            raise ValueError("explicit cost does not reconcile")


@dataclass(frozen=True, slots=True)
class ExactTaxBasketEvaluation:
    """One basket of one scope on a plan, in the valuation currency (``financial_math.taxes.BasketTax``). ``gain_currencies``:
    the quote currencies of the sales whose gain it taxed."""

    basket_id: str
    result: BasketTax[ExactRatio]
    gain_currencies: tuple[str, ...]

    @property
    def offsets_across_currencies(self) -> bool:
        """Whether a loss lowered a tax that several cells could have paid: which one did is the plan's choice, and a Broker that
        withholds may make another."""
        return self.result.carried_used + self.result.losses_used > ExactRatio(0) and len(self.gain_currencies) > 1


@dataclass(frozen=True, slots=True)
class ExactTaxScopeEvaluation:
    """The taxes of one scope on a plan: a Broker that withholds, or ``None``, the declared income. ``loose_gains`` are
    the gains no basket takes, less what a foreign source kept of them, and ``loose_tax`` their tax."""

    broker_id: str | None
    baskets: tuple[ExactTaxBasketEvaluation, ...]
    loose_gains: ExactRatio
    loose_tax: ExactRatio


@dataclass(frozen=True, slots=True)
class ExactConstraintEvaluation:
    ref_id: str
    satisfied: bool
    value: ExactRatio
    lower_bound: ExactRatio | None
    upper_bound: ExactRatio | None

    def __post_init__(self) -> None:
        _require_text(self.ref_id, "constraint evaluation ref_id")
        if self.lower_bound is not None and self.upper_bound is not None and self.lower_bound > self.upper_bound:
            raise ValueError("constraint evaluation bounds must be ordered")


@dataclass(frozen=True, slots=True)
class ExactObjectiveEvaluation:
    ref_id: str
    value: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.ref_id, "objective evaluation ref_id")


@dataclass(frozen=True, slots=True)
class ExactEvaluation:
    view_id: str
    candidate_id: str
    feasible: bool
    constraints: tuple[ExactConstraintEvaluation, ...]
    objectives: tuple[ExactObjectiveEvaluation, ...]
    conflict_codes: tuple[str, ...]
    candidate_valid: bool = True
    conflicts: tuple[ExactConflict, ...] = ()
    postings: tuple[ExactLedgerPosting, ...] = ()
    funding_transfers: tuple[ExactFundingTransferEvaluation, ...] = ()
    funding_sources: tuple[ExactFundingSourceEvaluation, ...] = ()
    fx: tuple[ExactFxEvaluation, ...] = ()
    orders: tuple[ExactOrderEvaluation, ...] = ()
    ledgers: tuple[ExactBrokerLedgerEvaluation, ...] = ()
    holdings: tuple[ExactHoldingEvaluation, ...] = ()
    assets: tuple[ExactAssetEvaluation, ...] = ()
    cash_targets: tuple[ExactCashTargetEvaluation, ...] = ()
    other_cash: ExactOtherCashEvaluation | None = None
    tax_scopes: tuple[ExactTaxScopeEvaluation, ...] = ()
    accounting: ExactAccountingEvaluation | None = None
    costs: ExactCostEvaluation | None = None
    canonical_tie_decision_ids: tuple[str, ...] = ()
    canonical_tie_quanta: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        _require_canonical_tuple(self.constraints, lambda item: item.ref_id, "constraint evaluations")
        _require_canonical_tuple(self.objectives, lambda item: item.ref_id, "objective evaluations")
        if self.conflict_codes != tuple(sorted(set(self.conflict_codes))):
            raise ValueError("conflict_codes must be unique and sorted")
        _require_canonical_tuple(
            self.conflicts,
            lambda item: (
                item.code,
                tuple((ref.kind, ref.entity_id) for ref in item.entity_refs),
            ),
            "conflicts",
        )
        _require_canonical_tuple(self.postings, lambda item: item.posting_id, "postings")
        _require_canonical_tuple(
            self.funding_transfers,
            lambda item: item.route_id,
            "funding transfers",
        )
        _require_canonical_tuple(
            self.funding_sources,
            lambda item: (item.source_kind, item.source_id),
            "funding sources",
        )
        _require_canonical_tuple(self.fx, lambda item: (item.broker_id, item.source_currency, item.destination_currency), "FX evaluations")
        _require_canonical_tuple(self.orders, lambda item: item.route_id, "order evaluations")
        _require_canonical_tuple(
            self.ledgers,
            lambda item: (item.broker_id, item.currency),
            "ledger evaluations",
        )
        _require_canonical_tuple(
            self.holdings,
            lambda item: (item.asset_id, item.broker_id),
            "holding evaluations",
        )
        _require_canonical_tuple(self.assets, lambda item: item.asset_id, "Asset evaluations")
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 0 for value in self.canonical_tie_quanta):
            raise ValueError("canonical tie quanta must be nonnegative integers")
        _require_unique_values(
            self.canonical_tie_decision_ids,
            "canonical tie decision IDs",
        )
        if len(self.canonical_tie_decision_ids) != len(self.canonical_tie_quanta):
            raise ValueError("canonical tie decision IDs and quanta must align")
        if self.feasible and (not self.candidate_valid or self.accounting is None or self.costs is None):
            raise ValueError("feasible exact evaluations require a valid complete economic evaluation")
        expected_conflict_codes = tuple(sorted({item.code for item in self.conflicts}))
        if self.conflict_codes != expected_conflict_codes:
            raise ValueError("conflict_codes must equal the canonical conflict catalogue")
        expected_feasible = self.candidate_valid and all(item.satisfied for item in self.constraints) and not self.conflicts
        if self.feasible != expected_feasible:
            raise ValueError("feasible must match candidate, constraint, and conflict state")
        if self.candidate_valid and (self.accounting is None or self.costs is None):
            raise ValueError("valid candidates require complete accounting and costs")
        if not self.candidate_valid and any(
            (
                self.constraints,
                self.objectives,
                self.postings,
                self.funding_transfers,
                self.funding_sources,
                self.fx,
                self.orders,
                self.ledgers,
                self.holdings,
                self.assets,
                self.accounting is not None,
                self.costs is not None,
                self.canonical_tie_decision_ids,
                self.canonical_tie_quanta,
            )
        ):
            raise ValueError("invalid candidate contracts cannot carry economic results")


@dataclass(frozen=True, slots=True)
class ExactRoundingTopUp:
    """Cash one pool (broker x currency) lacks because the replay rounds every posting against the plan.

    ``amount`` is the pool's negative final spendable balance, in the pool's own
    currency; ``rounded_postings`` counts the pool's postings that carry a
    quantum, the ones whose rounding can explain the deficit; and
    ``valuation_amount`` is ``amount`` in the scenario's valuation currency.
    """

    broker_id: str
    currency: str
    amount: ExactRatio
    rounded_postings: int
    valuation_amount: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.broker_id, "top-up broker_id")
        _require_currency(self.currency, "top-up currency")
        _require_positive(self.amount, "top-up amount")
        if isinstance(self.rounded_postings, bool) or not isinstance(self.rounded_postings, int) or self.rounded_postings < 1:
            raise ValueError("top-up rounded_postings must be a positive integer")
        _require_positive(self.valuation_amount, "top-up valuation_amount")


@dataclass(frozen=True, slots=True)
class ExactCashLimitOvershoot:
    """A cash limit a plan of the wide model misses by its rounding (lot ZB of project 67, specification §16.16).

    The wide model holds the cell's exact cash inside the limit; the replay rounds every posting against the plan, so the
    posted cash may end beyond it by at most the reserves of the cell's postings that happened (``posting_reserve``).
    ``amount`` is that miss in the cell's own currency, in whole minor units (rounded up where the limit, set in the
    valuation currency, does not convert to a whole number of them); ``side`` says which limit; ``reserved_postings``
    counts the postings whose reserve allowed it. «All the cash» has no Broker (None), and its currency is the valuation's.
    """

    broker_id: str | None
    currency: str
    side: Literal["minimum", "maximum"]
    amount: ExactRatio
    reserved_postings: int

    def __post_init__(self) -> None:
        if self.broker_id is not None:
            _require_text(self.broker_id, "overshoot broker_id")
        _require_currency(self.currency, "overshoot currency")
        _require_positive(self.amount, "overshoot amount")
        if isinstance(self.reserved_postings, bool) or not isinstance(self.reserved_postings, int) or self.reserved_postings < 1:
            raise ValueError("overshoot reserved_postings must be a positive integer")
