"""The economic stage of a lot replay, run after it: income, linked charges, FEE and TAX allocated to the lots,
with quantities, fragments and closures left untouched.

A mixin of :class:`~backend.app.services.financial_math.fifo.engine.FifoLotEngine` (lane K8 of 1.5 cut it out of that
module, bodies unchanged): it reads the replay's lots, fragment intervals and closures and the engine's inputs
(``economic_events``, ``transactions``, ``asset_id``, ``replay_until``).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Sequence

from backend.app.services.financial_math.fifo.eligibility import eligible_income_quantity, income_cutoff
from backend.app.services.financial_math.fifo.models import (
    AllocationContext,
    AllocationRule,
    EconomicAllocationGroup,
    EconomicEvent,
    EconomicLotAllocation,
    EconomicType,
    FifoDataQualityIssue,
    FifoInputTransaction,
    FragmentInterval,
    LotEconomicAccumulators,
    RewardAllocation,
    TargetOperationAllocation,
)
from backend.app.services.financial_math.income import CASH_INCOME_TYPES, IN_KIND_INCOME_TYPES, INCOME_TYPES, is_in_kind_income
from backend.app.utils.datetime_utils import day_before

# The income types the economic stage allocates to the lots held the day before (D-1): cash income, and a REWARD's value
# at receipt (income in kind, financial_math.income). A charge linked to a REWARD follows that income (``_linked_reward``).
_INCOME_ECONOMIC_TYPES = INCOME_TYPES


@dataclass(slots=True)
class _EconomicStageResult:
    """Internal carrier for the post-replay economic allocation outputs."""

    groups: list[EconomicAllocationGroup] = field(default_factory=list)
    accumulators: dict[int, LotEconomicAccumulators] = field(default_factory=dict)
    orphan_income: Decimal = Decimal("0")
    orphan_fees: Decimal = Decimal("0")
    orphan_taxes: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class _IncomeParent:
    """Project 66 (M2, M2b): the income a charge is linked to, as step 0 needs it — from the engine's income event, or
    from the facts the service read when the engine has no event for it (an income of amount 0, M2b)."""

    transaction_id: int
    broker_id: int
    date: date


#: A linked charge's step-0 placement: (event, rule, operations, waiting parent date, income parent). Operations None with
#: an income parent is a charge orphan with its income (D12).
_LinkedCharge = tuple[EconomicEvent, AllocationRule, list[TargetOperationAllocation] | None, date | None, _IncomeParent | None]


class FifoEconomicsMixin:
    """Allocate income and asset-linked costs to the lots the replay left (``_allocate_economics``)."""

    # ------------------------------------------------------------------
    # Economic allocation stage (post-replay): income now, FEE/TAX later.
    # Quantities, fragments and closures are never mutated here.
    # ------------------------------------------------------------------

    def _allocate_economics(self) -> _EconomicStageResult:
        stage = _EconomicStageResult()
        if not self.economic_events:
            return stage
        fragments_by_lot: dict[int, list[FragmentInterval]] = defaultdict(list)
        for fragment in self._intervals:
            fragments_by_lot[fragment.lot_id].append(fragment)
        mutable_accumulators: dict[int, dict[str, Decimal]] = {}

        income_events = [event for event in self.economic_events if event.economic_type in _INCOME_ECONOMIC_TYPES]
        stage.orphan_income += self._allocate_income_pools(income_events, fragments_by_lot, stage.groups, mutable_accumulators)

        fee_events = [event for event in self.economic_events if event.economic_type == "FEE"]
        stage.orphan_fees += self._allocate_cost_pools(fee_events, "FEE", "allocated_fees", fragments_by_lot, stage.groups, mutable_accumulators)

        tax_events = [event for event in self.economic_events if event.economic_type == "TAX"]
        stage.orphan_taxes += self._allocate_cost_pools(tax_events, "TAX", "allocated_taxes", fragments_by_lot, stage.groups, mutable_accumulators)

        stage.accumulators = {lot_id: LotEconomicAccumulators(lot_id=lot_id, **values) for lot_id, values in mutable_accumulators.items()}
        return stage

    def _allocate_income_pools(
        self,
        income_events: Sequence[EconomicEvent],
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: list[EconomicAllocationGroup],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> Decimal:
        """Allocate DIVIDEND/INTEREST/REWARD income to lots eligible as of D-1 within the paying broker.

        A REWARD's income is its value on receipt (income in kind), allocated as the dividend of the DIVIDEND + BUY pair
        it stands for: to the lots held the day before; only when there are none (Q-D: an airdrop, a learning reward),
        to the lot it opens itself (``REWARD_OWN_LOT``), never as orphan income.

        A cash income (DIVIDEND, INTEREST) paid when the broker held no lot the day before goes to the lots it held at
        the end of the last day it held any, by the same quantity rule, when the payment is at most 90 days after that day
        (``ASSET_INCOME_LAST_HOLDINGS``, ``eligibility.income_cutoff``): the right to it came at an ex-date before the
        position closed. Further back it is orphan.

        Pool key = (broker, date, economic_type, native_currency, target_currency). Eligibility
        (open LONG quantity on ``date - 1``) is shared across the income types since it is a
        function of holdings, but the two remain distinct audit groups by economic_type. A pool sums the
        signed amounts, as the Dashboard does: a negative correction lowers the income. It is
        allocated entirely (running-remainder conserves the total) or, when no lot is eligible,
        recorded entirely as orphan income (returned to the caller for the asset-level total).
        """
        orphan_total = Decimal("0")
        pools: dict[tuple[int, date, str, str | None, str], list[EconomicEvent]] = defaultdict(list)
        for event in income_events:
            pools[(event.broker_id, event.date, event.economic_type, event.native_currency, event.target_currency)].append(event)
        for key in sorted(pools, key=lambda item: (item[1], item[0], str(item[2]), str(item[3] or ""))):
            broker_id, event_date, economic_type, native_currency, target_currency = key
            pool_events = pools[key]
            # MF-SEC8-2b: an event on date.min has no day before, so no lot was held then: orphan, never an OverflowError.
            cutoff, after_close = self._cash_income_cutoff(broker_id, event_date) if economic_type in CASH_INCOME_TYPES else (day_before(event_date), False)
            eligible: list[tuple[int, Decimal]] = []
            for lot_id, lot in self._lots.items():
                if lot.direction != "LONG" or cutoff is None:
                    continue
                quantity = eligible_income_quantity(fragments_by_lot.get(lot_id, ()), broker_id, cutoff)
                if quantity > Decimal("0"):
                    eligible.append((lot_id, quantity))
            eligible.sort(key=lambda item: item[0])
            native_pool = sum((event.native_amount for event in pool_events), Decimal("0"))
            target_pool = sum((event.target_amount for event in pool_events), Decimal("0"))
            source_ids = tuple(sorted(event.transaction_id for event in pool_events))
            # Project 79, Q-D: a reward with no lot held the day before (an airdrop, a learning reward) earns its income on
            # the lot it opens itself, never as orphan income: a normal case, not a data error.
            if not eligible and economic_type in IN_KIND_INCOME_TYPES and (own_lot_group := self._own_lot_group(key, pool_events, source_ids, accumulators)) is not None:
                groups.append(own_lot_group)
                continue
            if not eligible:
                orphan_total += target_pool
                self._issues.append(
                    FifoDataQualityIssue(
                        code="ASSET_INCOME_NO_ELIGIBLE_LOTS",
                        transaction_id=source_ids[0] if source_ids else None,
                        broker_id=broker_id,
                        params={
                            "economic_type": economic_type,
                            "as_of_date": event_date.isoformat(),
                            "target_amount": target_pool,
                            "target_currency": target_currency,
                        },
                    )
                )
                groups.append(
                    EconomicAllocationGroup(
                        economic_type=economic_type,
                        asset_id=self.asset_id,
                        broker_id=broker_id,
                        date=event_date,
                        native_currency=native_currency,
                        target_currency=target_currency,
                        rule="ASSET_INCOME_HOLDINGS",
                        source_transaction_ids=source_ids,
                        native_pool_total=native_pool,
                        target_pool_total=target_pool,
                        operation_allocations=(),
                        native_orphan=native_pool,
                        target_orphan=target_pool,
                    )
                )
                continue
            total_quantity = sum((quantity for _lot_id, quantity in eligible), Decimal("0"))
            lot_allocations: list[EconomicLotAllocation] = []
            remaining_target = target_pool
            remaining_native = native_pool
            for index, (lot_id, quantity) in enumerate(eligible):
                if index == len(eligible) - 1:
                    allocated_target = remaining_target
                    allocated_native = remaining_native
                else:
                    allocated_target = target_pool * quantity / total_quantity
                    allocated_native = native_pool * quantity / total_quantity
                    remaining_target -= allocated_target
                    remaining_native -= allocated_native
                accumulator = accumulators.setdefault(lot_id, _new_economic_accumulator())
                accumulator["gross_income"] += allocated_target
                lot_allocations.append(
                    EconomicLotAllocation(
                        lot_id=lot_id,
                        weight=quantity / total_quantity,
                        native_amount=allocated_native,
                        target_amount=allocated_target,
                    )
                )
            groups.append(
                EconomicAllocationGroup(
                    economic_type=economic_type,
                    asset_id=self.asset_id,
                    broker_id=broker_id,
                    date=event_date,
                    native_currency=native_currency,
                    target_currency=target_currency,
                    rule="ASSET_INCOME_LAST_HOLDINGS" if after_close else "ASSET_INCOME_HOLDINGS",
                    source_transaction_ids=source_ids,
                    native_pool_total=native_pool,
                    target_pool_total=target_pool,
                    operation_allocations=(
                        TargetOperationAllocation(
                            context="HOLDING",
                            operation_transaction_id=None,
                            weight=Decimal("1"),
                            lot_allocations=tuple(lot_allocations),
                        ),
                    ),
                )
            )
        return orphan_total

    def _own_lot_group(
        self,
        key: tuple[int, date, str, str | None, str],
        pool_events: Sequence[EconomicEvent],
        source_ids: tuple[int, ...],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> EconomicAllocationGroup | None:
        """The pool of rewards ``key`` names, each on the LONG lot it opened itself (Q-D, rule ``REWARD_OWN_LOT``); None
        when one of them opened none (its units all covered a short), and the whole pool then follows the orphan rule.
        Fills ``accumulators`` only when it returns a group."""
        lots = [self._lots.get(event.transaction_id) for event in pool_events]
        if any(lot is None or lot.direction != "LONG" for lot in lots):
            return None
        broker_id, event_date, economic_type, native_currency, target_currency = key
        native_pool = sum((event.native_amount for event in pool_events), Decimal("0"))
        target_pool = sum((event.target_amount for event in pool_events), Decimal("0"))
        operations: list[TargetOperationAllocation] = []
        for event in sorted(pool_events, key=lambda item: item.transaction_id):
            accumulator = accumulators.setdefault(event.transaction_id, _new_economic_accumulator())
            accumulator["gross_income"] += event.target_amount
            weight = event.target_amount / target_pool if target_pool != Decimal("0") else Decimal("1") / len(pool_events)
            operations.append(
                TargetOperationAllocation(
                    context="OPENING",
                    operation_transaction_id=event.transaction_id,
                    weight=weight,
                    lot_allocations=(EconomicLotAllocation(lot_id=event.transaction_id, weight=Decimal("1"), native_amount=event.native_amount, target_amount=event.target_amount),),
                )
            )
        return EconomicAllocationGroup(
            economic_type=economic_type,  # type: ignore[arg-type]  # a pool key's type is an EconomicType
            asset_id=self.asset_id,
            broker_id=broker_id,
            date=event_date,
            native_currency=native_currency,
            target_currency=target_currency,
            rule="REWARD_OWN_LOT",
            source_transaction_ids=source_ids,
            native_pool_total=native_pool,
            target_pool_total=target_pool,
            operation_allocations=tuple(operations),
        )

    # ------------------------------------------------------------------
    # FEE/TAX allocation (asset-linked costs).
    # Step 0 (project 66, M1): a charge the user linked to a BUY/SELL the engine replayed goes, alone, to the lots
    #         that trade opened and closed (rule LINKED_TRADE, its own audit group dated on the charge). M2: a charge
    #         linked to a DIVIDEND/INTEREST the engine allocated — or, M2b, one of amount 0 the engine knows only by its
    #         facts — goes, alone, to the lots that earned it (rule LINKED_INCOME, the income's D-1 eligibility); when no
    #         lot earned it, the charge stays orphan with it, in
    #         its own empty LINKED_INCOME group, with an ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS issue. A charge linked
    #         to a REWARD the engine replayed goes where that reward's income goes (LINKED_INCOME, ``_linked_reward``):
    #         the lots of its income group, the lots that took its units in the MERGED view, else its own lot. A charge
    #         whose parent of its own broker lies after ``replay_until`` waits (M1b): orphan, in its own empty group
    #         (LINKED_TRADE or LINKED_INCOME, by the parent's kind), with an ASSET_COST_LINKED_PARENT_AFTER_RANGE issue.
    #         Any other charge — unlinked, or linked to a parent the engine neither replays nor knows the facts of —
    #         follows the ladder, unchanged.
    # Deterministic matching order of the ladder
    # (§4.3): FEE  = same-day trades -> previous-day trades -> holdings fallback -> orphan;
    #         TAX  = same-day income -> same-day trades -> previous-day income ->
    #                previous-day trades -> holdings fallback -> orphan.
    # Native and target totals are conserved by running-remainder at every split.
    # ------------------------------------------------------------------

    def _allocate_cost_pools(
        self,
        cost_events: Sequence[EconomicEvent],
        economic_type: EconomicType,
        accumulator_field: str,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: list[EconomicAllocationGroup],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> Decimal:
        """Allocate FEE or TAX: the linked charges first (step 0), then the pools of the rest; returns the orphaned
        target total (the charges waiting for their parent, and the unallocatable pools)."""
        pooled, orphan_total = self._allocate_linked_charges(cost_events, economic_type, accumulator_field, fragments_by_lot, groups, accumulators)
        pools: dict[tuple[int, date, str | None, str], list[EconomicEvent]] = defaultdict(list)
        for event in pooled:
            pools[(event.broker_id, event.date, event.native_currency, event.target_currency)].append(event)
        for key in sorted(pools, key=lambda item: (item[1], item[0], str(item[2] or ""))):
            broker_id, event_date, native_currency, target_currency = key
            pool_events = pools[key]
            native_pool = sum((abs(event.native_amount) for event in pool_events), Decimal("0"))
            target_pool = sum((abs(event.target_amount) for event in pool_events), Decimal("0"))
            source_ids = tuple(sorted(event.transaction_id for event in pool_events))
            operations, rule = self._match_cost_operations(
                economic_type=economic_type,
                broker_id=broker_id,
                event_date=event_date,
                native_pool=native_pool,
                target_pool=target_pool,
                fragments_by_lot=fragments_by_lot,
                groups=groups,
            )
            if operations is None:
                orphan_total += target_pool
                self._issues.append(
                    FifoDataQualityIssue(
                        code="ASSET_COST_NO_ELIGIBLE_LOTS",
                        transaction_id=source_ids[0] if source_ids else None,
                        broker_id=broker_id,
                        params={
                            "economic_type": economic_type,
                            "as_of_date": event_date.isoformat(),
                            "target_amount": target_pool,
                            "target_currency": target_currency,
                        },
                    )
                )
                groups.append(
                    EconomicAllocationGroup(
                        economic_type=economic_type,
                        asset_id=self.asset_id,
                        broker_id=broker_id,
                        date=event_date,
                        native_currency=native_currency,
                        target_currency=target_currency,
                        rule=rule,
                        source_transaction_ids=source_ids,
                        native_pool_total=native_pool,
                        target_pool_total=target_pool,
                        operation_allocations=(),
                        native_orphan=native_pool,
                        target_orphan=target_pool,
                    )
                )
                continue
            for operation in operations:
                for allocation in operation.lot_allocations:
                    accumulator = accumulators.setdefault(allocation.lot_id, _new_economic_accumulator())
                    accumulator[accumulator_field] += allocation.target_amount
            groups.append(
                EconomicAllocationGroup(
                    economic_type=economic_type,
                    asset_id=self.asset_id,
                    broker_id=broker_id,
                    date=event_date,
                    native_currency=native_currency,
                    target_currency=target_currency,
                    rule=rule,
                    source_transaction_ids=source_ids,
                    native_pool_total=native_pool,
                    target_pool_total=target_pool,
                    operation_allocations=tuple(operations),
                )
            )
        return orphan_total

    def _allocate_linked_charges(
        self,
        cost_events: Sequence[EconomicEvent],
        economic_type: EconomicType,
        accumulator_field: str,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: list[EconomicAllocationGroup],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> tuple[list[EconomicEvent], Decimal]:
        """Step 0 (project 66, M1, M1b, M2 and M2b): each charge linked to a trade the engine replayed goes alone to that
        trade's lots (``LINKED_TRADE``); each charge linked to an income — the engine's event, or the facts of one of
        amount 0 (M2b) — goes alone to the lots that earned it (``LINKED_INCOME``), or stays orphan with it; each charge whose parent lies after
        ``replay_until`` waits, orphan. Every one gets its own group, in one list sorted by charge date, then id.
        Returns the other events, for the pools, and the target total of the orphan linked charges (waiting, or linked
        to an orphan income)."""
        pooled: list[EconomicEvent] = []
        linked: list[_LinkedCharge] = []
        for event in cost_events:
            entry = self._linked_charge(event, fragments_by_lot, groups)
            if entry is None:
                pooled.append(event)
            else:
                linked.append(entry)
        orphan_total = Decimal("0")
        for event, rule, operations, parent_date, income in sorted(linked, key=lambda item: (item[0].date, item[0].transaction_id)):
            if parent_date is not None:
                orphan_total += self._wait_for_parent(event, economic_type, parent_date, rule, groups)
                continue
            if operations is None and income is not None:
                orphan_total += self._orphan_with_income(event, economic_type, income, groups)
                continue
            for operation in operations or ():
                for allocation in operation.lot_allocations:
                    accumulator = accumulators.setdefault(allocation.lot_id, _new_economic_accumulator())
                    accumulator[accumulator_field] += allocation.target_amount
            groups.append(
                EconomicAllocationGroup(
                    economic_type=economic_type,
                    asset_id=self.asset_id,
                    broker_id=event.broker_id,
                    date=event.date,
                    native_currency=event.native_currency,
                    target_currency=event.target_currency,
                    rule=rule,
                    source_transaction_ids=(event.transaction_id,),
                    native_pool_total=abs(event.native_amount),
                    target_pool_total=abs(event.target_amount),
                    operation_allocations=tuple(operations or ()),
                )
            )
        return pooled, orphan_total

    def _linked_charge(self, event: EconomicEvent, fragments_by_lot: dict[int, list[FragmentInterval]], groups: Sequence[EconomicAllocationGroup]) -> _LinkedCharge | None:
        """The step-0 placement of ``event``, or ``None`` for the pools: it waits for a parent after the end, follows a
        trade (``LINKED_TRADE``), a REWARD or a cash income (``LINKED_INCOME``), in that order."""
        waiting = self._waiting_parent(event)
        if waiting is not None:
            parent_date, rule = waiting
            return (event, rule, [], parent_date, None)
        operations = self._linked_trade_operations(event)
        if operations is not None:
            return (event, "LINKED_TRADE", operations, None, None)
        native = abs(event.native_amount)
        target = abs(event.target_amount)
        reward = self._linked_reward(event)
        if reward is not None:
            return (event, "LINKED_INCOME", self._reward_charge_operations(reward, native, target, fragments_by_lot, groups), None, _IncomeParent(reward.id, reward.broker_id, reward.date))
        income = self._linked_income_parent(event)
        if income is None:
            return None
        income_operations = self._holding_operations(income.broker_id, self._cash_income_cutoff(income.broker_id, income.date)[0], native, target, fragments_by_lot, "INCOME", operation_transaction_id=income.transaction_id)
        return (event, "LINKED_INCOME", income_operations, None, income)

    def _waiting_parent(self, event: EconomicEvent) -> tuple[date, AllocationRule] | None:
        """Project 66 (M1b, M2): the date of the parent ``event`` waits for and the rule of its group, or ``None`` when
        it does not wait.

        A charge waits when the engine has an end (``replay_until``) and its parent — read from the engine's own
        transactions, else from its income events, else from the facts the service read (``event.parent``) — is a
        BUY/SELL (``LINKED_TRADE``) or an income, a DIVIDEND, INTEREST or REWARD (``LINKED_INCOME``), of the charge's
        broker dated after that end. A parent at another broker can only be one edited after the link, and keeps the
        ladder, never named."""
        if self.replay_until is None or event.parent_transaction_id is None:
            return None
        replayed = self._tx_by_id.get(event.parent_transaction_id)
        income = self._income_by_id.get(event.parent_transaction_id)
        if replayed is not None:
            parent_date, parent_type, parent_broker = replayed.date, replayed.type, replayed.broker_id
        elif income is not None:
            parent_date, parent_type, parent_broker = income.date, income.economic_type, income.broker_id
        elif event.parent is not None:
            parent_date, parent_type, parent_broker = event.parent.date, event.parent.type, event.parent.broker_id
        else:
            return None
        if parent_date <= self.replay_until or parent_broker != event.broker_id:
            return None
        if parent_type in ("BUY", "SELL"):
            return parent_date, "LINKED_TRADE"
        if parent_type in INCOME_TYPES:
            return parent_date, "LINKED_INCOME"
        return None

    def _wait_for_parent(self, event: EconomicEvent, economic_type: EconomicType, parent_date: date, rule: AllocationRule, groups: list[EconomicAllocationGroup]) -> Decimal:
        """Project 66 (M1b): leave ``event`` orphan until the analysis reaches its parent: its own empty group (``rule``
        follows the parent's kind), all of it orphan, and one ``ASSET_COST_LINKED_PARENT_AFTER_RANGE`` issue. Returns
        its target amount."""
        target = abs(event.target_amount)
        self._issues.append(
            FifoDataQualityIssue(
                code="ASSET_COST_LINKED_PARENT_AFTER_RANGE",
                transaction_id=event.transaction_id,
                broker_id=event.broker_id,
                params={
                    "economic_type": economic_type,
                    "as_of_date": event.date.isoformat(),
                    "target_amount": target,
                    "target_currency": event.target_currency,
                    "parent_transaction_id": event.parent_transaction_id,
                    "parent_date": parent_date.isoformat(),
                },
            )
        )
        groups.append(self._orphan_linked_group(event, economic_type, rule))
        return target

    def _orphan_with_income(self, event: EconomicEvent, economic_type: EconomicType, income: _IncomeParent, groups: list[EconomicAllocationGroup]) -> Decimal:
        """Project 66 (M2, D12): ``event`` is linked to an income no lot earned, so it stays orphan with it: its own
        empty ``LINKED_INCOME`` group, all of it orphan, and one ``ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS`` issue
        dated on the charge. Returns its target amount."""
        target = abs(event.target_amount)
        self._issues.append(
            FifoDataQualityIssue(
                code="ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS",
                transaction_id=event.transaction_id,
                broker_id=event.broker_id,
                params={
                    "economic_type": economic_type,
                    "as_of_date": event.date.isoformat(),
                    "target_amount": target,
                    "target_currency": event.target_currency,
                    "parent_transaction_id": income.transaction_id,
                    "parent_date": income.date.isoformat(),
                },
            )
        )
        groups.append(self._orphan_linked_group(event, economic_type, "LINKED_INCOME"))
        return target

    def _orphan_linked_group(self, event: EconomicEvent, economic_type: EconomicType, rule: AllocationRule) -> EconomicAllocationGroup:
        """The empty group of one orphan linked charge, dated on the charge: all of it orphan."""
        native = abs(event.native_amount)
        target = abs(event.target_amount)
        return EconomicAllocationGroup(
            economic_type=economic_type,
            asset_id=self.asset_id,
            broker_id=event.broker_id,
            date=event.date,
            native_currency=event.native_currency,
            target_currency=event.target_currency,
            rule=rule,
            source_transaction_ids=(event.transaction_id,),
            native_pool_total=native,
            target_pool_total=target,
            operation_allocations=(),
            native_orphan=native,
            target_orphan=target,
        )

    def _linked_trade_operations(self, event: EconomicEvent) -> list[TargetOperationAllocation] | None:
        """Step 0 (project 66, M1): the lots of the trade ``event`` is linked to, or ``None`` when it is not linked to
        a trade the engine replayed.

        The charge goes alone on ``_split_trade_cost`` of its parent: the lots that trade opened (by original quantity)
        and closed (by closed quantity, in the run's matching order), whatever the charge's date (rule 4: the date is
        never judged). ``None`` — the charge then tries its income parent (M2), else joins its day's pool, as before
        the link — when:

        - it has no parent;
        - the engine does not see the parent: not among its transactions, or after ``replay_until`` (a BUY/SELL of the
          charge's broker after the end never reaches here: it waits, ``_waiting_parent``, M1b);
        - the parent is not a BUY/SELL of the charge's broker (an income parent is ``_linked_income_parent``, M2;
          another broker can only be a parent edited after the link);
        - the parent opened and closed nothing (``_split_trade_cost`` is empty): this branch never makes an empty
          group (the only empty ``LINKED_TRADE`` group is a waiting charge's, M1b).
        """
        if event.parent_transaction_id is None:
            return None
        parent = self._tx_by_id.get(event.parent_transaction_id)
        # Not seen by the engine (out of the period or the scope, and not waiting): back to the ladder.
        if parent is None or (self.replay_until is not None and parent.date > self.replay_until):
            return None
        # Not a trade of the charge's broker: the ladder.
        if parent.type not in ("BUY", "SELL") or parent.broker_id != event.broker_id:
            return None
        native = abs(event.native_amount)
        target = abs(event.target_amount)
        return self._split_trade_cost(parent, native, target, target) or None

    def _linked_reward(self, event: EconomicEvent) -> FifoInputTransaction | None:
        """The REWARD ``event`` is linked to, or ``None``: a REWARD the engine replayed, of the charge's broker and not
        after ``replay_until`` (one after the end never reaches here: it waits, ``_waiting_parent``). Another broker's
        reward, or one the engine does not see, keeps the ladder, never named."""
        if event.parent_transaction_id is None:
            return None
        parent = self._tx_by_id.get(event.parent_transaction_id)
        if parent is None or parent.type != "REWARD" or parent.broker_id != event.broker_id:
            return None
        if self.replay_until is not None and parent.date > self.replay_until:
            return None
        return parent

    def _reward_charge_operations(
        self,
        reward: FifoInputTransaction,
        native: Decimal,
        target: Decimal,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: Sequence[EconomicAllocationGroup],
    ) -> list[TargetOperationAllocation] | None:
        """Where a charge linked to ``reward`` goes: where the reward's income goes, by the same weights. ``None`` when
        that income is orphan: the charge stays orphan with it.

        - The MERGED view: the lots that took its units, by the units each took; with none, the lot of its own the
          reward keeps at no cost.
        - The OWN_LOT view: the lots of its income group — the lots held at its broker the day before (the income's
          eligibility), or its own lot (``REWARD_OWN_LOT``). A reward of unknown value has no income group: the
          charge goes where its income would, the lots held the day before, else its own lot.

        Every operation names the reward (``operation_transaction_id``)."""
        if self.reward_allocation is RewardAllocation.MERGED:
            merged = sorted((merge.lot_id, merge.added_quantity) for merge in self._reward_merges if merge.transaction_id == reward.id)
            if merged:
                return [self._lot_operation("INCOME", reward.id, merged, native, target, target)]
            return self._own_lot_operations(reward, native, target)
        income = next((group for group in groups if group.economic_type in IN_KIND_INCOME_TYPES and reward.id in group.source_transaction_ids), None)
        if income is not None and income.rule == "REWARD_OWN_LOT":
            return self._own_lot_operations(reward, native, target)
        # With an income group, no lot held the day before means the income is orphan, and the charge with it
        holdings = self._holding_operations(reward.broker_id, day_before(reward.date), native, target, fragments_by_lot, "INCOME", operation_transaction_id=reward.id)
        if holdings is not None or income is not None:
            return holdings
        return self._own_lot_operations(reward, native, target)

    def _own_lot_operations(self, reward: FifoInputTransaction, native: Decimal, target: Decimal) -> list[TargetOperationAllocation] | None:
        """The whole charge on the lot ``reward`` opened itself; ``None`` when it opened no LONG lot (its units covered a
        short)."""
        lot = self._lots.get(reward.id)
        if lot is None or lot.direction != "LONG":
            return None
        return [self._lot_operation("OPENING", reward.id, [(reward.id, Decimal("1"))], native, target, target)]

    def _linked_income_parent(self, event: EconomicEvent) -> _IncomeParent | None:
        """Step 0 (project 66, M2, M2b): the income ``event`` is linked to, or ``None`` for the ladder.

        The parent is one of the engine's DIVIDEND/INTEREST events; else, when the engine has no event for it, the
        facts the service read (``event.parent``) of a DIVIDEND/INTEREST — an income of amount 0, which the service's
        income loader leaves out (M2b). The engine's event wins over the facts. Either must be of the charge's broker
        and not after ``replay_until`` (one after the end never reaches here: it waits, ``_waiting_parent``). The
        charge then goes on the lots open the day before that income — or, paid after the position closed, on the last
        day held (``_cash_income_cutoff``) — by quantity: the eligibility of the income itself
        (``_allocate_income_pools``) and of the TAX on it (``SAME_DAY_INCOME``); the amount of the income plays no
        part. Another broker's income, or a parent with no event and no facts, keeps the ladder, never named."""
        if event.parent_transaction_id is None:
            return None
        income = self._income_by_id.get(event.parent_transaction_id)
        if income is not None:
            parent = _IncomeParent(income.transaction_id, income.broker_id, income.date)
        elif event.parent is not None and event.parent.type in CASH_INCOME_TYPES:
            parent = _IncomeParent(event.parent_transaction_id, event.parent.broker_id, event.parent.date)
        else:
            return None
        if parent.broker_id != event.broker_id:
            return None
        if self.replay_until is not None and parent.date > self.replay_until:
            return None
        return parent

    def _match_cost_operations(  # noqa: C901 — ordered matching-level fallback chain, early returns per level
        self,
        *,
        economic_type: EconomicType,
        broker_id: int,
        event_date: date,
        native_pool: Decimal,
        target_pool: Decimal,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: Sequence[EconomicAllocationGroup],
    ) -> tuple[list[TargetOperationAllocation] | None, AllocationRule]:
        """Resolve a pool to target operations following the matching order (§4.3).

        Returns ``(operations, rule)``; ``operations is None`` means the pool is orphan and
        ``rule`` records the level that failed (e.g. ``SAME_DAY_INCOME`` when a taxed income pool
        was itself orphan -> the whole TAX pool is orphan, no mixed allocated/orphan).
        """
        # MF-SEC8-2b: None on date.min (no day before): every D-1 rule finds nothing, the same-day ones still apply.
        previous_day = day_before(event_date)
        if economic_type == "TAX":
            # TAX follows the income it taxes, a reward's included (_income_day_operations). If that income was orphan
            # (no eligible lot) the whole TAX pool is orphan -> stop here.
            is_income_day, ops = self._income_day_operations(broker_id, event_date, native_pool, target_pool, fragments_by_lot, groups)
            if is_income_day:
                return ops, "SAME_DAY_INCOME"
            same_day_trades = self._trades_on(broker_id, event_date)
            if same_day_trades:
                ops = self._trade_operations(same_day_trades, native_pool, target_pool)
                if ops is not None:
                    return ops, self._trade_rule(same_day_trades)
            if previous_day is not None:
                is_income_day, ops = self._income_day_operations(broker_id, previous_day, native_pool, target_pool, fragments_by_lot, groups)
                if is_income_day:
                    return ops, "PREVIOUS_DAY_INCOME"
            previous_day_trades = self._trades_on(broker_id, previous_day) if previous_day is not None else []
            if previous_day_trades:
                ops = self._trade_operations(previous_day_trades, native_pool, target_pool)
                if ops is not None:
                    return ops, "PREVIOUS_DAY_TRADES"
            ops = self._holding_operations(broker_id, previous_day, native_pool, target_pool, fragments_by_lot, "HOLDING")
            return ops, "OPEN_LOTS_FALLBACK"

        # FEE
        same_day_trades = self._trades_on(broker_id, event_date)
        if same_day_trades:
            ops = self._trade_operations(same_day_trades, native_pool, target_pool)
            if ops is not None:
                return ops, self._trade_rule(same_day_trades)
        previous_day_trades = self._trades_on(broker_id, previous_day) if previous_day is not None else []
        if previous_day_trades:
            ops = self._trade_operations(previous_day_trades, native_pool, target_pool)
            if ops is not None:
                return ops, "PREVIOUS_DAY_TRADES"
        ops = self._holding_operations(broker_id, previous_day, native_pool, target_pool, fragments_by_lot, "HOLDING")
        return ops, "OPEN_LOTS_FALLBACK"

    def _income_day_operations(
        self,
        broker_id: int,
        income_day: date,
        native_pool: Decimal,
        target_pool: Decimal,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: Sequence[EconomicAllocationGroup],
    ) -> tuple[bool, list[TargetOperationAllocation] | None]:
        """Whether ``broker_id`` earned income on ``income_day`` (``financial_math.income``: cash, or a REWARD in kind),
        and where a TAX pool taxing it goes (``None``: that income is orphan, and the pool with it).

        - Cash income (an engine event): the lots held the day before, or on the last day held when it is paid after the
          position closed — the income's own eligibility (§4.2, ``_cash_income_cutoff``).
        - A REWARD the engine replayed, in either view and of known value or not: where its income goes, as a charge
          linked to it (``_rewards_operations``). Read from the replayed rows: in the MERGED view, and with an unknown
          value, a reward has no income event. A day of both keeps the cash rule, the rewards' only with no lot held."""
        rewards = self._rewards_on(broker_id, income_day)
        if any(event.economic_type in CASH_INCOME_TYPES and event.broker_id == broker_id and event.date == income_day for event in self.economic_events):
            operations = self._holding_operations(broker_id, self._cash_income_cutoff(broker_id, income_day)[0], native_pool, target_pool, fragments_by_lot, "INCOME")
            if operations is not None or not rewards:
                return True, operations
        elif not rewards:
            return False, None
        return True, self._rewards_operations(rewards, native_pool, target_pool, fragments_by_lot, groups)

    def _cash_income_cutoff(self, broker_id: int, income_date: date) -> tuple[date | None, bool]:
        """The day whose holdings earn a cash income of ``broker_id`` paid on ``income_date`` (the day before, or the last
        day held within 90 days, ``eligibility.income_cutoff``) and whether it is the last day held: one rule for the
        income, the charges linked to it and a free TAX of its day or the day after."""
        return income_cutoff(self._intervals, broker_id, income_date)

    def _rewards_on(self, broker_id: int, on_date: date) -> list[FifoInputTransaction]:
        return sorted((tx for tx in self._tx_by_id.values() if is_in_kind_income(tx) and tx.broker_id == broker_id and tx.date == on_date), key=lambda tx: tx.id)

    def _rewards_operations(
        self,
        rewards: Sequence[FifoInputTransaction],
        native_pool: Decimal,
        target_pool: Decimal,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: Sequence[EconomicAllocationGroup],
    ) -> list[TargetOperationAllocation] | None:
        """A TAX pool on the day of rewards: each reward's share, by the units it brought (one asset, one day: one unit
        value), goes where its income goes (``_reward_charge_operations``). A reward whose income is orphan takes no
        share; with all of them orphan, ``None``: the pool is orphan too."""
        placed = [reward for reward in rewards if self._reward_charge_operations(reward, Decimal("1"), Decimal("1"), fragments_by_lot, groups) is not None]
        if not placed:
            return None
        units = [abs(reward.quantity) for reward in placed]
        if not any(units):
            units = [Decimal("1")] * len(placed)
        total_units = sum(units, Decimal("0"))
        operations: list[TargetOperationAllocation] = []
        remaining_native, remaining_target = native_pool, target_pool
        for index, (reward, reward_units) in enumerate(zip(placed, units, strict=True)):
            if index == len(placed) - 1:
                native, target = remaining_native, remaining_target
            else:
                native, target = native_pool * reward_units / total_units, target_pool * reward_units / total_units
                remaining_native -= native
                remaining_target -= target
            weight = (target / target_pool) if target_pool else Decimal("1")
            operations.extend(replace(operation, weight=operation.weight * weight) for operation in self._reward_charge_operations(reward, native, target, fragments_by_lot, groups) or ())
        return operations

    def _trades_on(self, broker_id: int, on_date: date) -> list[FifoInputTransaction]:
        """BUY/SELL of the broker on ``on_date`` (ADJUSTMENT/TRANSFER excluded), sorted by id."""
        return sorted(
            (tx for tx in self.transactions if tx.broker_id == broker_id and tx.date == on_date and tx.type in ("BUY", "SELL")),
            key=lambda tx: tx.id,
        )

    @staticmethod
    def _trade_rule(trades: Sequence[FifoInputTransaction]) -> AllocationRule:
        kinds = {tx.type for tx in trades}
        return "SAME_DAY_MIXED_TRADES" if "BUY" in kinds and "SELL" in kinds else "SAME_DAY_TRADES"

    @staticmethod
    def _trade_target_value(tx: FifoInputTransaction) -> Decimal:
        """Target-currency controvalue used as the pooling weight (§3.5).

        Falls back to the native amount when the service did not resolve a target (single-currency
        pools -> weights are ratios, so native and target give identical shares).
        """
        return abs(tx.target_amount) if tx.target_amount is not None else abs(tx.amount)

    def _trade_operations(
        self,
        trades: Sequence[FifoInputTransaction],
        native_pool: Decimal,
        target_pool: Decimal,
    ) -> list[TargetOperationAllocation] | None:
        """Distribute a cost pool over trades by target controvalue, then split each trade's quota
        into its OPENING and CLOSURE lots (crossing-safe). ``None`` when total trade value is zero."""
        values = [(tx, self._trade_target_value(tx)) for tx in trades]
        total_value = sum((value for _tx, value in values), Decimal("0"))
        if total_value <= Decimal("0"):
            return None
        operations: list[TargetOperationAllocation] = []
        remaining_native = native_pool
        remaining_target = target_pool
        for index, (tx, value) in enumerate(values):
            if index == len(values) - 1:
                trade_native = remaining_native
                trade_target = remaining_target
            else:
                trade_target = target_pool * value / total_value
                trade_native = native_pool * value / total_value
                remaining_target -= trade_target
                remaining_native -= trade_native
            operations.extend(self._split_trade_cost(tx, trade_native, trade_target, target_pool))
        return operations

    def _split_trade_cost(
        self,
        tx: FifoInputTransaction,
        native_share: Decimal,
        target_share: Decimal,
        pool_target: Decimal,
    ) -> list[TargetOperationAllocation]:
        """Split one trade's cost quota between the lots it opened (OPENING) and closed (CLOSURE).

        ``q = q_close + q_open`` (§5): ``Cost_close = share * q_close / q`` to closed lots by closed
        quantity; ``Cost_open`` (remainder) to opened lots by original quantity. Pure BUY -> OPENING
        only; pure SELL -> CLOSURE only; a crossing trade splits across both.
        """
        closed_by_lot: dict[int, Decimal] = defaultdict(Decimal)
        for closure in self._closures:
            if closure.transaction_id == tx.id:
                closed_by_lot[closure.lot_id] += closure.quantity
        opened_by_lot: dict[int, Decimal] = defaultdict(Decimal)
        for lot in self._lots.values():
            if lot.opening_transaction_id == tx.id:
                opened_by_lot[lot.lot_id] += lot.original_quantity
        q_close = sum(closed_by_lot.values(), Decimal("0"))
        q_open = sum(opened_by_lot.values(), Decimal("0"))
        total_q = q_close + q_open
        operations: list[TargetOperationAllocation] = []
        if total_q <= Decimal("0"):
            return operations
        open_target = target_share * q_open / total_q
        open_native = native_share * q_open / total_q
        close_target = target_share - open_target
        close_native = native_share - open_native
        if q_open > Decimal("0"):
            operations.append(self._lot_operation("OPENING", tx.id, sorted(opened_by_lot.items()), open_native, open_target, pool_target))
        if q_close > Decimal("0"):
            operations.append(self._lot_operation("CLOSURE", tx.id, sorted(closed_by_lot.items()), close_native, close_target, pool_target))
        return operations

    def _holding_operations(
        self,
        broker_id: int,
        cutoff: date | None,
        native_pool: Decimal,
        target_pool: Decimal,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        context: AllocationContext,
        *,
        operation_transaction_id: int | None = None,
    ) -> list[TargetOperationAllocation] | None:
        """Distribute the whole pool over LONG lots open at ``cutoff`` (D-1 holdings). ``None`` when
        no lot is eligible (orphan), or without a cutoff (an event on ``date.min``: no day before).
        Reused for the FEE/TAX holdings fallback, for TAX-on-income (same D-1 eligibility as the
        income, ``context=INCOME``) and for a charge linked to an income (M2), whose operation names that income
        (``operation_transaction_id``)."""
        if cutoff is None:
            return None
        eligible: list[tuple[int, Decimal]] = []
        for lot_id, lot in self._lots.items():
            if lot.direction != "LONG":
                continue
            quantity = eligible_income_quantity(fragments_by_lot.get(lot_id, ()), broker_id, cutoff)
            if quantity > Decimal("0"):
                eligible.append((lot_id, quantity))
        if not eligible:
            return None
        eligible.sort(key=lambda item: item[0])
        return [self._lot_operation(context, operation_transaction_id, eligible, native_pool, target_pool, target_pool)]

    def _lot_operation(
        self,
        context: AllocationContext,
        operation_transaction_id: int | None,
        lot_weights: Sequence[tuple[int, Decimal]],
        native_share: Decimal,
        target_share: Decimal,
        pool_target: Decimal,
    ) -> TargetOperationAllocation:
        """Build one audit operation, distributing ``*_share`` over lots by weight (running-remainder)."""
        total_weight = sum((weight for _lot_id, weight in lot_weights), Decimal("0"))
        lot_allocations: list[EconomicLotAllocation] = []
        remaining_native = native_share
        remaining_target = target_share
        for index, (lot_id, weight) in enumerate(lot_weights):
            if index == len(lot_weights) - 1 or total_weight <= Decimal("0"):
                allocated_target = remaining_target
                allocated_native = remaining_native
            else:
                allocated_target = target_share * weight / total_weight
                allocated_native = native_share * weight / total_weight
                remaining_target -= allocated_target
                remaining_native -= allocated_native
            lot_allocations.append(
                EconomicLotAllocation(
                    lot_id=lot_id,
                    weight=(weight / total_weight) if total_weight > Decimal("0") else Decimal("0"),
                    native_amount=allocated_native,
                    target_amount=allocated_target,
                )
            )
        operation_weight = (target_share / pool_target) if pool_target and pool_target != Decimal("0") else Decimal("1")
        return TargetOperationAllocation(
            context=context,
            operation_transaction_id=operation_transaction_id,
            weight=operation_weight,
            lot_allocations=tuple(lot_allocations),
        )


def _new_economic_accumulator() -> dict[str, Decimal]:
    return {
        "original_cost": Decimal("0"),
        "sale_proceeds": Decimal("0"),
        "gross_income": Decimal("0"),
        "allocated_fees": Decimal("0"),
        "allocated_taxes": Decimal("0"),
        "open_value": Decimal("0"),
    }
