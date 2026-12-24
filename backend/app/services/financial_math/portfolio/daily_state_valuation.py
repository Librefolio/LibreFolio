"""The valuation half of :class:`~backend.app.services.financial_math.portfolio.daily_state.DailyStateBuilder`: rates and
their change days, the days to recompute, positions and foreign cash valued, the quantity in transit.

Lane K8 of 1.5 cut it out of ``daily_state.py``, bodies unchanged.
"""

from __future__ import annotations

from datetime import date as date_type
from datetime import timedelta
from decimal import Decimal

from backend.app.db.models import TransactionType
from backend.app.services.financial_math.average_cost import (
    CostStep,
)
from backend.app.services.financial_math.change_days import change_days, reading_change_days
from backend.app.services.financial_math.fx_rates import AskedDayRates, at_unit_rate
from backend.app.services.financial_math.portfolio.allocation_parts import _classification_change_days
from backend.app.services.financial_math.portfolio.cash_pools import _cash_transfer_pools, _deposit_pools, _withdrawal_pools
from backend.app.services.financial_math.portfolio.marks import marked_price
from backend.app.services.financial_math.portfolio.models import (
    ClassifiedTransaction,
    ValuationResult,
    ValuationSource,
)
from backend.app.services.financial_math.valuation import compute_holding_value
from backend.app.services.platform.data_quality_thresholds import STALE_PRICE_THRESHOLD_DAYS, first_stale_day, is_stale


def _valued_at_cost(cost_value: Decimal) -> ValuationResult:
    """A holding with no price at all, counted at its book cost: a declared estimate, not a price (J-17)."""
    return ValuationResult(
        market_value=cost_value,
        source=ValuationSource.ESTIMATED_AT_COST,
        effective_unit_price=None,
        effective_currency=None,
        reference_date=None,
        reference_unit_price=None,
        reference_currency=None,
    )


class DailyStateValuationMixin:
    """Rates, the days to recompute and the value of positions, cash and transfers in transit."""

    def _read_rate(self, currency: str, day: date_type) -> Decimal | None:
        """The rate the day reads from the pre-loaded map: the exact day's, or None."""
        return self.fx_rate_map.get((currency, self.target_currency, day))

    def _collect_dirty_days(self, movement_days: set[date_type], fx_days: set[date_type]) -> set[date_type]:
        """The days from the replay's start to date_to whose state must be computed; any other day carries the last one.

        A movement (cash, position, external or internal flow); a rate change of a held foreign currency (its cash is
        revalued) or of a rate the day reads for its securities or its cash in transit; an in-transit boundary; a market
        quote (it sets the day's mark and restarts the price's age); the day a carried price turns stale (only when no
        newer observation of its mark comes first); the day a rate read for the securities turns stale; a split; the day
        an asset's countries or sectors change (plan 68, D2); the first replayed day, date_from and the period's start.
        A quote, and the day a price turns stale, count from their asset's first movement on (``first_movements``, L10).
        """
        start, end = self._replay_from, self.date_to
        dirty_days = {day for day in movement_days if day >= start}
        dirty_days.update(fx_days)
        dirty_days.update(self._valuation_rate_change_days())
        for interval in self.in_transit_intervals:
            boundaries = {interval.start_date, interval.end_date}
            if interval.end_date < end:
                boundaries.add(interval.end_date + timedelta(days=1))
            dirty_days.update(day for day in boundaries if day >= start)
        for asset_id, prices in self.price_map.items():
            held_from = max(start, self.first_movements.get(asset_id, start))
            dirty_days.update(dt for dt, _close, _currency in prices if held_from <= dt <= end)
        dirty_days.update(day for day in self._stale_turn_days() if start <= day <= end)
        for history in self.split_history.values():
            dirty_days.update(split.date for split in history if start <= split.date <= end)
        dirty_days.update(day for day in _classification_change_days(self.asset_classifications) if start <= day <= end)
        dirty_days.add(start)
        for day in (self.date_from, self.period_start):
            if start <= day <= end:
                dirty_days.add(day)
        return dirty_days

    @staticmethod
    def _apply_pool_rule(
        ctxn: ClassifiedTransaction,
        amount: Decimal,
        K: dict[int, Decimal],
        R: dict[int, Decimal],
        withdrawn: Decimal,
        transfer_splits: dict[int, tuple[Decimal, Decimal]] | None = None,
    ) -> tuple[Decimal, Decimal, Decimal]:
        """The K/R/W pool rule of one cash movement that is not a position reduction; ``amount`` is in the target currency.

        Returns the withdrawn pool after it, and what a BUY drew from K and from R. A deposit first restores withdrawn
        returns; a withdrawal takes capital first; income (signed) feeds R; a fee or tax comes out of R, then of K; a BUY
        spends R first. A linked-internal cash transfer or currency conversion leaves R first, and its arrival brings back
        what the departure took from each pool, the gap between the two legs booked as a result (J2, D-MF4):
        ``transfer_splits`` keeps each departure's ``(from R, amount)`` by its id until its arrival takes it up. An arrival
        whose departure is unknown arrives in K. A cash transfer or currency conversion leg whose partner is outside the
        scope, or an orphan, moves the pools as a deposit (incoming) or a withdrawal (outgoing) — the external flow the
        capital baseline counts it as (B3, MF-J3).
        """
        zero = Decimal("0")
        tx = ctxn.tx
        bid = tx.broker_id
        buy_from_k = buy_from_r = zero
        if tx.type == TransactionType.DEPOSIT:
            withdrawn = _deposit_pools(bid, amount, K, R, withdrawn)
        elif tx.type == TransactionType.WITHDRAWAL:
            withdrawn = _withdrawal_pools(bid, amount, K, R, withdrawn)
        elif tx.type in (TransactionType.DIVIDEND, TransactionType.INTEREST):
            # Signed: preserve a legacy negative correction (plan §4.4). `amount` is abs(tx.amount) converted through
            # the same (sign-agnostic) FX rate — flip its sign to match the original tx.amount instead of re-querying.
            R[bid] += amount if tx.amount >= 0 else -amount
        elif tx.type in (TransactionType.FEE, TransactionType.TAX):
            R[bid] -= amount
            if R[bid] < zero:
                K[bid] += R[bid]
                R[bid] = zero
        elif tx.type == TransactionType.BUY and tx.asset_id:
            buy_from_r = min(amount, max(R[bid], zero))
            R[bid] -= buy_from_r
            buy_from_k = amount - buy_from_r
            K[bid] -= buy_from_k
        elif tx.type in (TransactionType.CASH_TRANSFER, TransactionType.FX_CONVERSION):
            withdrawn = _cash_transfer_pools(ctxn, amount, K, R, withdrawn, transfer_splits)
        return withdrawn, buy_from_k, buy_from_r

    def _stale_turn_days(self) -> set[date_type]:
        """The days a price or an exchange rate the valuation reads turns stale (D-P4).

        A price turns stale STALE_PRICE_THRESHOLD_DAYS + 1 days after the last observation of its mark (a quote or a
        trade), only when no newer observation comes first: no Friday + 8 behind Monday's quote. A rate read for the
        securities turns stale the same way: its stored row grows older than the threshold before a newer step comes.
        """
        turns: set[date_type] = set()
        for asset_id, series in self.mark_series.items():
            held_from = self.first_movements.get(asset_id)
            observed = series.observation_dates
            for index, day in enumerate(observed):
                first_stale = first_stale_day(day)
                if index + 1 < len(observed) and observed[index + 1] <= first_stale:
                    continue
                # L10: a price that turns stale before its asset is held makes no day dirty; the first movement's day is
                # dirty anyway (a movement), and reads the price's age there.
                if held_from is None or first_stale >= held_from:
                    turns.add(first_stale)
        if isinstance(self.fx_rate_map, AskedDayRates):
            for currency in self._valuation_currencies():
                turns.update(self.fx_rate_map.stale_turn_days(currency, self.target_currency, STALE_PRICE_THRESHOLD_DAYS))
        return turns

    def _valuation_currencies(self) -> set[str]:
        """The currencies other than the report's that value the securities: the assets' and their quotes'."""
        currencies = {currency for prices in self.price_map.values() for _day, _close, currency in prices if currency}
        currencies.update(currency for currency in self.asset_currencies.values() if currency)
        currencies.discard(self.target_currency)
        return currencies

    def _stale_fx_pair(self, currency: str | None, day: date_type) -> tuple[str, date_type] | None:
        """``("CCY/TARGET", row date)`` when the day values a security in ``currency`` with a stored rate older than the
        stale threshold."""
        if not currency or currency == self.target_currency or not isinstance(self.fx_rate_map, AskedDayRates):
            return None
        rate_day = self.fx_rate_map.rate_day_at(currency, self.target_currency, day)
        if rate_day is None or not is_stale(rate_day, day):
            return None
        return f"{currency}/{self.target_currency}", rate_day

    def _valuation_rate_change_days(self) -> set[date_type]:
        """Frame days on which a rate the day reads to value it changes from the day before.

        The currencies of prices and assets are read every day (securities held and in transit, the exchange part
        of the unrealized result); the currency of cash in transit on the days of its transit. Same reading as the
        valuation: the exact day's rate, so one that appears or disappears counts.
        """
        changed: set[date_type] = set()
        currencies = self._valuation_currencies()
        # Each calendar holds only the days a reading can change on (_reading_calendar): a row stored centuries back never
        # makes a calendar of every day since, so the calendars start at the replay's start (no date floor, MF-PAV-L1).
        replay_from = self._replay_from
        if currencies:
            changed.update(day for day in change_days(self._read_rate, currencies, self._reading_calendar(currencies, replay_from, self.date_to)) if day >= replay_from)
        for interval in self.in_transit_intervals:
            currency = interval.departure_leg.currency
            start, end = max(interval.start_date, replay_from), min(interval.end_date, self.date_to)
            if interval.tx_type != "cash" or not currency or currency == self.target_currency or start > end:
                continue
            changed.update(day for day in change_days(self._read_rate, {currency}, self._reading_calendar({currency}, start, end)) if day >= start)
        return changed

    def _reading_calendar(self, currencies: set[str], first: date_type, last: date_type) -> list[date_type]:
        """The days of ``[first − 1, last]`` on which the day's rate of ``currencies`` may differ from the day before.

        A reader of the exact day's rate (:meth:`_read_rate`) sees a change only on such a day, so ``change_days`` on
        these days, with the day before each, finds exactly the changes of the whole calendar. On an ``AskedDayRates``
        they are its steps and window bounds (``reading_change_days``); on a plain map, each key's day and the day after.
        No day before ``date.min``: there a rate counts as a change, as on a calendar's first day.
        """
        candidates: set[date_type] = set()
        for currency in currencies:
            candidates.update(reading_change_days(self.fx_rate_map, currency, self.target_currency))
        days: set[date_type] = {first - timedelta(days=1)} if first > date_type.min else set()
        for day in candidates:
            if first <= day <= last:
                days.add(day)
                if day > date_type.min:
                    days.add(day - timedelta(days=1))
        return sorted(days)

    def _convert(self, amount: Decimal, from_ccy: str, dt: date_type) -> Decimal | None:
        """Convert amount from from_ccy to target_currency using pre-loaded FX map."""
        if from_ccy == self.target_currency:
            return amount
        return at_unit_rate(amount, self.fx_rate_map.get((from_ccy, self.target_currency, dt)))

    def _convert_movement(self, amount: Decimal, from_ccy: str, dt: date_type) -> Decimal | None:
        """Convert a movement's amount at its own date; a missing rate is recorded with that date."""
        converted = self._convert(amount, from_ccy, dt)
        if converted is None:
            self._missing_fx[f"{from_ccy}/{self.target_currency}"].add(dt)
        return converted

    def _revalue_foreign_cash(self, day: date_type, cash_by_broker: dict[int, Decimal], capital_pool: dict[int, Decimal], returns_pool: dict[int, Decimal]) -> list[Decimal]:
        """Revalue every broker's foreign cash at the rate of ``day``; return each exchange result booked.

        The replay holds each cash movement at the rate of its own date. The native cash holds
        the balances in their own currencies, valued at the rate of ``day``: the difference is
        the exchange result on cash. It goes to the broker's cash and returns pool; a loss larger
        than the returns comes out of capital, as a FEE does. The capital baseline never moves:
        an exchange result is a result, not a contribution.
        """
        zero = Decimal("0")
        values = self.native_cash.value_at(day)
        booked: list[Decimal] = []
        for broker_id in sorted(self.native_cash.foreign_cash_broker_ids):
            value = values.get(broker_id)
            if value is None:
                continue
            exchange_result = value - cash_by_broker.get(broker_id, zero)
            if exchange_result == 0:
                continue
            cash_by_broker[broker_id] = cash_by_broker.get(broker_id, zero) + exchange_result
            returns_pool[broker_id] = returns_pool.get(broker_id, zero) + exchange_result
            if returns_pool[broker_id] < zero:
                capital_pool[broker_id] = capital_pool.get(broker_id, zero) + returns_pool[broker_id]
                returns_pool[broker_id] = zero
            booked.append(exchange_result)
        return booked

    def _value_held_position(
        self,
        asset_id: int,
        broker_id: int,
        qty: Decimal,
        dt: date_type,
        cost_pool: dict[tuple[int, int], CostStep],
        *,
        compute_ohlc: bool = False,
    ) -> ValuationResult:
        """Value one held position: by its price mark, or at its book cost when it has no price at all.

        The resolver's answer (:meth:`_market_value_for`) when it has one. With no observation on or before
        ``dt`` (MISSING) and the position's cost known in the report currency, the holding counts at that
        cost — the acquisitions converted at their own dates — as a declared estimate, not a price: no
        effective unit price, no unrealized result (developer's decision, J-17). With its cost unknown it stays
        MISSING. A missing exchange rate is not this case: the mark exists, only its conversion fails.
        """
        valuation = self._market_value_for(asset_id, qty, dt, compute_ohlc=compute_ohlc)
        if valuation.source != ValuationSource.MISSING:
            return valuation
        cost_value = self._book_cost_value(cost_pool.get((asset_id, broker_id)), qty)
        if cost_value is None:
            return valuation
        return _valued_at_cost(cost_value)

    def _priced_value(self, position: tuple[int, int], qty: Decimal, dt: date_type, cost_pool: dict[tuple[int, int], CostStep]) -> Decimal | None:
        """What ``qty`` units of a held position (asset, broker) are worth by a price; None when they count at cost or have
        no value."""
        valuation = self._value_held_position(*position, qty, dt, cost_pool)
        return None if valuation.source == ValuationSource.ESTIMATED_AT_COST else valuation.market_value

    @staticmethod
    def _book_cost_value(position_cost: CostStep | None, qty: Decimal) -> Decimal | None:
        """The report-currency book cost of ``qty`` units of a pool, or None when the pool's cost is not known."""
        if position_cost is None or not position_cost.report_complete or position_cost.quantity == 0:
            return None
        if position_cost.quantity < 0 and position_cost.cost_report == 0:
            return None
        return position_cost.cost_report_for(qty)

    def _market_value_for(
        self,
        asset_id: int,
        qty: Decimal,
        dt: date_type,
        *,
        compute_ohlc: bool = False,
    ) -> ValuationResult:
        """Value one holding via the unified price resolver — the single valuation brain.

        ``mark_series`` holds a per-asset :class:`AssetPriceSeries` fed with *both* asset-system
        quotes and observed trades in the asset's *native* currency, so a single ``resolve(dt)``
        answers the whole valuation at once: a real quote (exact or carried forward) →
        ``MARKET_PRICE``; a trade-derived mark (BUY/SELL, same-day average, LOCF with staleness) →
        ``LAST_TRADE_PRICE``. The mark is converted to the reporting currency
        **here**, at the valuation date ``dt`` (never at the observation date), so a carried mark
        tracks the current FX rather than a frozen one. When the resolver has no observation on/before
        ``dt`` the holding is ``MISSING`` (no legacy price-map / last-buy / last-seed cascade — those
        tiers are subsumed by the resolver's trade observations); :meth:`_value_held_position` then
        counts a held position of known cost at that cost.

        ``compute_ohlc`` (G1b, default False — stays off the ordinary hot path per plan §4.1's
        "expensive OHLC work stays off ordinary reports") additionally resolves
        ``market_value_open/high/low`` through the exact same conversion as ``market_value``,
        when the mark carries a same-day OHLC triple (never for CARRIED/TRADE_AVG/MISSING).
        """
        quote_base = self.quote_base_map.get(asset_id)
        priced = marked_price(self.mark_series.get(asset_id), self.split_history.get(asset_id, ()), quote_base, dt, self.target_currency)
        if priced is not None:
            mark = priced.mark
            days_back = mark.price_backward_fill.days_back if mark.price_backward_fill else 0
            native_ccy = priced.currency
            native_effective = priced.unit_price
            display_ref = priced.reference_unit_price
            split_adjusted = priced.split_adjusted
            source = priced.source
            holding_value = compute_holding_value(qty, native_effective, quote_base)
            # G1b: OHLC is only ever present on a mark.estimated=False exact MARKET day (see
            # price_marks — CARRIED/TRADE_AVG always report None), so it never needs the
            # split-restatement above (real quotes already sit on the current-unit axis).
            holding_open = holding_high = holding_low = None
            if compute_ohlc and mark.open is not None and mark.high is not None and mark.low is not None:
                holding_open = compute_holding_value(qty, mark.open, quote_base)
                holding_high = compute_holding_value(qty, mark.high, quote_base)
                holding_low = compute_holding_value(qty, mark.low, quote_base)
            is_stale = days_back > STALE_PRICE_THRESHOLD_DAYS
            if native_ccy == self.target_currency:
                return ValuationResult(
                    market_value=holding_value,
                    source=source,
                    effective_unit_price=native_effective,
                    effective_currency=native_ccy,
                    reference_date=mark.as_of_date,
                    reference_unit_price=display_ref,
                    reference_currency=native_ccy,
                    stale=is_stale,
                    split_adjusted=split_adjusted,
                    market_value_open=holding_open,
                    market_value_high=holding_high,
                    market_value_low=holding_low,
                )
            # Foreign mark: convert to the reporting currency at the *valuation date* dt (never at
            # the observation date) so a carried mark tracks the current FX, not a frozen one.
            rate = self.fx_rate_map.get((native_ccy, self.target_currency, dt))
            return ValuationResult(
                market_value=at_unit_rate(holding_value, rate),
                source=source,
                effective_unit_price=native_effective,
                effective_currency=native_ccy,
                reference_date=mark.as_of_date,
                reference_unit_price=display_ref,
                reference_currency=native_ccy,
                stale=is_stale,
                split_adjusted=split_adjusted,
                missing_fx_pair=f"{native_ccy}/{self.target_currency}" if rate is None else None,
                market_value_open=at_unit_rate(holding_open, rate),
                market_value_high=at_unit_rate(holding_high, rate),
                market_value_low=at_unit_rate(holding_low, rate),
            )

        return ValuationResult(
            market_value=None,
            source=ValuationSource.MISSING,
            effective_unit_price=None,
            effective_currency=None,
            reference_date=None,
            reference_unit_price=None,
            reference_currency=None,
        )

    def _compute_in_transit(self, dt: date_type, missing_fx: set[str], it_by_broker: dict[int, Decimal] | None = None, it_by_asset: dict[int, Decimal | None] | None = None) -> tuple[Decimal, Decimal, Decimal]:  # noqa: C901 — TODO(P2-refactor): nested per-interval valuation with FX/cost fallbacks
        """Compute in_transit_cash, in_transit_asset_mv, in_transit_asset_cb.

        `it_by_broker`, if given, is mutated in place with each interval's NAV
        contribution (cash + asset market value, no cost basis) attributed to
        the departure broker — the broker whose portfolio the in-transit value
        stays with for the whole transit window (plan §3.2). `it_by_asset`, too, with
        the value of each asset in transit, None when a part of it has no value.
        """
        zero = Decimal("0")
        it_cash = zero
        it_asset_mv = zero
        it_asset_cb = zero

        for interval in self.in_transit_intervals:
            if not (interval.start_date <= dt <= interval.end_date):
                continue

            if interval.tx_type == "cash":
                dep = interval.departure_leg
                cash_amount = abs(dep.amount) if dep.amount else zero
                if dep.currency:
                    converted = self._convert(cash_amount, dep.currency, dt)
                    if converted is not None:
                        contribution = converted * interval.share
                        it_cash += contribution
                        if it_by_broker is not None:
                            it_by_broker[dep.broker_id] += contribution
                    else:
                        missing_fx.add(f"{dep.currency}/{self.target_currency}")
            else:
                # Frozen cost is per unit. Convert total cost once, then use it as a
                # valuation only when neither a market price nor a visible BUY exists.
                authoritative_cost_value: Decimal | None = None
                if interval.asset_id is not None:
                    dep = interval.departure_leg
                    qty = abs(dep.quantity) if dep.quantity else zero
                    if qty > 0:
                        has_authoritative_cost = interval.cost_basis_amount is not None and interval.cost_basis_currency is not None
                        if has_authoritative_cost:
                            # Historical cost: converted at the arrival date, as the destination
                            # pool books it, not re-converted every day of the transit.
                            authoritative_cost_value = self._convert_movement(interval.cost_basis_amount * qty, interval.cost_basis_currency, interval.arrival_leg.date)
                            if authoritative_cost_value is not None:
                                it_asset_cb += authoritative_cost_value * interval.share

                        valuation = self._market_value_for(interval.asset_id, qty, dt)
                        value_in_transit: Decimal | None = None
                        if valuation.market_value is not None:
                            contribution = value_in_transit = valuation.market_value * interval.share
                            it_asset_mv += contribution
                            if it_by_broker is not None:
                                it_by_broker[dep.broker_id] += contribution
                        elif valuation.source == ValuationSource.MISSING and authoritative_cost_value is not None:
                            contribution = value_in_transit = authoritative_cost_value * interval.share
                            it_asset_mv += contribution
                            if it_by_broker is not None:
                                it_by_broker[dep.broker_id] += contribution
                        if it_by_asset is not None:
                            before = it_by_asset.get(interval.asset_id, zero)
                            it_by_asset[interval.asset_id] = None if before is None or value_in_transit is None else before + value_in_transit
                        if valuation.missing_fx_pair:
                            missing_fx.add(valuation.missing_fx_pair)

        return it_cash, it_asset_mv, it_asset_cb
