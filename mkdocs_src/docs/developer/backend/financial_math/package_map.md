# 🗺️ Package Map {: #package-map }

Every module of `backend/app/services/financial_math/` and what it holds. Look here first, then grep the layer, before
you write a calculation ([Adding a Calculation](layer_rules.md#adding-a-calculation)).

```text
backend/app/services/financial_math/
├── __init__.py              docstring only: the rule and the module map
├── average_cost.py          average purchase cost (WAC): pools, cost steps, missing conversions
├── native_cash.py           cash per broker and currency: balances, daily value, flows, FX result;
│                            the share each broker counts (broker_shares); the first day one broker's
│                            balance in a currency ends below zero (first_negative_cash)
├── change_days.py           the days something can change on: the days an FX reading may change
│                            (reading_change_days), the days it really changes on a calendar
│                            (change_days), days with the day after each (with_next_days)
├── ledger_totals.py         control totals of the ledger for backups: cash per broker and currency,
│                            quantity per position
├── returns.py               simple ROI, TWRR, MWRR (values and daily series; the Dashboard's rules in
│                            period_mwrr*, period_twrr* and period_roi_cash_flows; a flow counts on the first
│                            snapshot on or after it, flows_by_snapshot_date), annualization and its
│                            30-day floor (annualizes), period rebasing, G/L ratio (holding or group),
│                            change ratio, timing effect, realized gain, price return (also as a float
│                            for a return series), observed annualization of a return series
│                            (DAYS_PER_YEAR, its validator, calendar days ↔ observations both ways),
│                            fixed-period changes of a price or rate (1D … 5Y, both orientations) and
│                            its change over a whole range, recovery from a drawdown
├── valuation.py             holding value from quantity, price and quote_base_quantity; the price of
│                            one unit of a quote on its base (price_per_unit, any number type)
├── trade_amount.py          a trade's unit price on the quote's axis, unrounded
│                            (unit_price_on_quote_axis), which the trade marks of price_marks.py read;
│                            amount ↔ unit price on quote_base_quantity, exact or half-even at the
│                            15th significant digit
│                            (the transaction form computes its own in the browser)
├── fx_rates.py              the orientation of a stored FX rate: a pair read from source to
│                            destination, either way (oriented_rate, any number type); the unit rates a
│                            calculation reads by day, as steps answered on the asked days only
│                            (AskedDayRates); a value under the day's unit rate (at_unit_rate)
├── income.py                the income of a transaction in its own currency: a DIVIDEND or INTEREST
│                            earns its cash amount, a REWARD the value of the units on receipt
│                            (income_value, IncomeValue, is_income, is_in_kind_income); none, never
│                            zero, when the value is unknown; read by native_cash.py and the other
│                            readers of income
├── fees.py                  a broker's fee on an order: fixed + clamp(rate × notional, floor, cap),
│                            nothing for a zero notional (calculate_fee, any number type): the fees of
│                            the PAC allocator and the Portfolio rebalancer
├── taxes.py                 the tax on sales, any number type and no country's rule: a sale's gain, the
│                            foreign withholding, the offset of gains and losses in a basket with the
│                            carried losses first (basket_tax), each sale's part of it: the taxes of the
│                            Portfolio rebalancer
├── interest.py              day count conventions (ACT/365, ACT/360, ACT/ACT, 30/360), simple interest
│                            and daily compounding over a span in closed form, at a cost independent of
│                            the span (compound_growth, memoized): the primitives the Scheduled
│                            Investment provider builds its accrual on; a bond's annual coupon from its
│                            period coupon (annual_coupon_rate, which the Borsa Italiana enricher reads);
│                            ACT/ACT ICMA on a bond's coupon periods (act_act_icma_fraction) and a date
│                            whole months from a coupon date, with the end-of-month rule
│                            (anchored_coupon_date): the coupon calendar reads both
├── bond_duration.py         a bond's first-order price change for a parallel move of its yield,
│                            −modified duration × Δy (duration_price_change), up and down alike: the
│                            rates scenario of an asset
├── coupon_calendar.py       a bond's coupon calendar from the rule of its profile (coupon_calendar): dates
│                            counted back from the maturity, amounts per 100 of nominal, redemption and
│                            loyalty bonus, how much of each payment is known; and the holder's figures:
│                            income ↔ payment match, state, totals by month and of the summary
│                            (holder_calendar, payment_lines), the loyalty bonus on the nominal held
│                            since the issue, the taxes linked to an income; no database
├── price_marks.py           daily mark of an asset: MARKET, TRADE_AVG, CARRIED or MISSING; the days with
│                            an observation (observation_dates); an incoming TRANSFER's cost as an
│                            estimated trade observation while the asset has nothing else
├── series_steps.py          series as steps: the point holding a day (value_at), the points of a window
│                            clipped (points_between), the steps of a list of change rows
│                            (steps_from_rows, Decimals compared with their exponent), the mean over
│                            days (daily_mean)
├── yield_on_cost.py         Yield on Cost of holdings, replayed from the transaction ledger
├── weights.py               a sum of parts that may be unknown (none if one is), the sum of the parts
│                            there (sum_absent_as_zero: a group's realized result, income and fees, a
│                            group of holdings as the NAV counts it), a share of a total (none on a
│                            total ≤ 0, any number type), allocation slices (none on a sum ≤ 0, or on
│                            the base given) and their sums by group (amounts_by_group), a base of parts
│                            of either sign (sum_of_sizes), gross weights, concentration
│                            (largest weight, HHI), N_eff, the largest deviation from targets
├── significant_digits.py    the 15 significant digits a stored decimal keeps (REAL_SIGNIFICANT_DIGITS), the
│                            half-even rounding to them (round_to_significant), the count of a value's
│                            digits (digit_counts); standard library only, read by db/ too
├── splits.py                stock splits in the ledger: the ADJUSTMENT rows linked to a SPLIT asset
│                            event (one query), the ids an average-cost replay rescales, the usable-ratio
│                            rule, the incoming adjustments without a cost that a SPLIT retype must not
│                            orphan, the split a share change implies (exact_split_ratio)
├── holding_window.py        how long a position has been held at its broker: oldest open lot, a closed
│                            position's window, its exits, the move that closed it (closing_move);
│                            owned or sold short; the quantity held at the start of a day and the one
│                            held without a break between two days (lowest_quantity_between)
├── fifo/                    the lots, matched in FIFO or LIFO (the package keeps the name fifo/)
│   ├── __init__.py          docstring only
│   ├── models.py            input transactions, events, lots, fragments, closures, result;
│   │                        LotMatchingMethod (FIFO, LIFO)
│   ├── eligibility.py       eligible_income_quantity(): the quantity held at the end of the cutoff day
│   │                        (D-1 eligibility), shared with Yield on Cost
│   ├── engine.py            FifoLotEngine, run_fifo_lot_engine(matching_method=…): one queue per
│   │                        broker, inflows before outflows within a day
│   ├── events.py            FifoEventsMixin: the transactions classified into events, transfer pairs
│   │                        resolved, and the order of a day's events (_EVENT_PHASES)
│   └── economics.py         FifoEconomicsMixin: the economic stage after the replay, income and
│                            asset-linked costs allocated to the lots
├── portfolio/               daily portfolio state and the views derived from it
│   ├── __init__.py          docstring only
│   ├── models.py            classified transactions, daily states, contributions, results
│   │                        (PortfolioCalculationResult.marks: the result's AssetMarks)
│   ├── classifier.py        ScopeAwareTransactionClassifier: internal, external, in transit
│   ├── daily_state.py       DailyStateBuilder: the daily state vector, without I/O
│   ├── daily_state_valuation.py  its valuation half (a mixin): rates and their change days, the days
│   │                        to recompute, positions and foreign cash valued, the quantity in transit
│   ├── daily_state_transfers.py  its internal transfers (a mixin): pairs, flows, value, leg capital
│   ├── marks.py             an asset's mark on a day (marked_price, MarkedPrice) and the result's
│   │                        price reader (AssetMarks)
│   ├── short_positions.py   owned or sold short: when a position is open past the dust (is_open) and
│   │                        its direction, the owned part of each asset (owned_by_asset), the shorts
│   │                        with their total, the base of the shares with shorts, the reserved name
│   │                        «Short» of the histories
│   ├── allocation_parts.py  an asset's classification by country and sector as steps
│   │                        (AssetClassification), the share of a day's value each voice gets
│   ├── cash_pools.py        the pools a deposit, withdrawal or cash transfer draws on
│   ├── derived_views.py     DerivedViewsBuilder (history, P&L, allocation…, the flows of the period's
│   │                        simple ROI: build_roi_cash_flows), cost positions; the type slices summed
│   │                        by family, the inner ring of both allocation pies (type_family_items)
│   ├── data_quality.py      FX pair slug, configured pair sets, build_data_quality_report()
│   ├── period.py            a period's boundary states, its P&L, the identity that closes it and its
│   │                        residual (the AI Export reconciliation); the day's P&L change; the period's
│   │                        realized sales (period_realized_sales)
│   ├── contributions.py     a position's row in the Dashboard's Performance table: its period P&L
│   │                        (position_period_pnl), the one base of its percentages (base_entries: what
│   │                        entered in the period, period_base) and the return on it (return_on_base,
│   │                        annualized_on_base over annualization_window: the
│   │                        whole period when exits_covered says no, none
│   │                        if it was not held at the start), the
│   │                        internal-transfer split (transfer_tract: the tract of one transfer for one
│   │                        broker)
│   ├── asset_groups.py      an asset held at several brokers as one row, the Dashboard's «Globale» view:
│   │                        the sum of its brokers' holdings (group_holdings), Performance rows
│   │                        (group_contributions), Yield on Cost (group_yield_on_cost) and other
│   │                        effects (merge_by_kind); every ratio from the sums, never an average and
│   │                        never a replay as one broker
│   ├── allocation_view.py   the «Allocazione» tab's filtered allocation: the slices of a selection of
│   │                        classes (an asset's class: type_rules.asset_type_content), without the
│   │                        excluded assets and buckets; what stays outside and what is excluded,
│   │                        base + outside + excluded = NAV; the class × dimension matrix of the whole
│   │                        portfolio; the selection's history in steps (build_allocation_view)
│   ├── position_series.py   a position's series, as steps, for the Dashboard's positions chart: P&L
│   │                        since the period's start (the Performance row's, at each day), its base and
│   │                        the percent on it, from the engine's frames of that position
│   ├── weights_on_dates.py  the weights of a perimeter (every broker, some, or a slice) on a list of
│   │                        dates, from the engine's states and frames: an asset's share of the value,
│   │                        none when not held or held without a value (told apart), and the exact
│   │                        share of cash with the value in transit
│   ├── purchase_gain.py     what a day's purchases and short sales gained by the close, minus the
│   │                        day's free costs, read by the TWRR of a day with new money
│   ├── held_spans.py        the days each asset of a perimeter was held, sold ones and transit included;
│   │                        the positions held at the end of a day
│   ├── scope_reads.py       the rows one request asks again and again, read once: rights, movements, the
│   │                        prints of the caches
│   ├── position_money.py    the money each position's movements put in or took out, day by day
│   ├── perimeter_returns.py the daily returns, unrounded, of a perimeter: the whole scope, a broker or a
│   │                        slice of assets
│   └── engine.py            PortfolioCalculationEngine: loads a scope, runs the steps, caches
└── lots/                    lots analysis math, called by lots_analysis_service.py
    ├── __init__.py          docstring only
    ├── prices.py            from the asset's AssetPriceSeries: a lot's reference price at its opening,
    │                        the last day valued at cost
    ├── conversions.py       FxRateResolver (its rates read as steps; read_only_copy(): one per
    │                        matching method, the loaded rates shared, its own gaps), a closure's legs at
    │                        their own dates, and the conversions each view needs
    ├── economic_events.py   income and FEE/TAX as engine inputs, their outputs, what is withheld
    ├── histories.py         value, return and market price histories
    ├── change_days.py       the days the lots' series can change on (price_candidate_days,
    │                        lot_change_days, through the top-level with_next_days), a lazy calendar
    │                        (DayRange) and the series as steps (history_steps)
    ├── cost_basis.py        what each lot's cost is: known, a free reward (an airdrop), not known
    ├── summary.py           a lot's figures: the cost of its open quantity, value and P&L by direction,
    │                        the lot summary, its value per unit with all its P&L (the bubble's height);
    │                        the return of a group by what each lot's cost is (selection_return)
    ├── scope_boundary.py    transfer legs whose partner sits outside the scope, read at its edge: in at
    │                        their cost, out at market
    ├── ownership.py         the replay at the owner's share of each broker: each piece at the share of
    │                        the broker that holds it, as the positions
    ├── reward_groups.py     a broker's REWARD lots as one row of the Lots table, in each variant of its
    │                        «Open | Closed» toggle: their column sums and the returns of the sums,
    │                        a free reward's gain apart
    └── average_cost_lines.py  per-broker and cumulative WAC history points
```

`fifo/models.py` also holds the engine's economic allocations (events, groups, per-lot accumulators);
`portfolio/models.py` holds `ValuationSource`, `EngineEndState` and `PortfolioCalculationResult`.

When you add a module, update this map in the same change, with the other maps listed in
[Adding a Calculation](layer_rules.md#adding-a-calculation).
