"""Financial math layer: LibreFolio's financial calculations.

Every financial calculation has one implementation, and it lives here. Search this
package before writing a calculation, add a new one next to the calculations it relates
to, and never keep a local or partial copy elsewhere.

A calculation here owns its whole problem. It takes the plain data of the problem
(movements, currencies, dates) and calls the infrastructure it needs to complete it — the
FX service for conversions, the base currency from the settings service, the shared
data-quality thresholds, the cache — instead of receiving values prepared by its caller.
Where a calculation needs its own data from the database, it reads it at named points:
the portfolio engine, with the reads its request shares (``portfolio/scope_reads.py``) and the
configured FX pairs its data-quality report names, the Yield on Cost loaders, the ledger totals and the split links.

Engines, services and API handlers call this layer; it does not depend on them. It never
imports orchestration services (``portfolio_service``, ``broker_service``,
``transaction_service``, ``lots_analysis_service``), the API, AI Export, risk, PAC or
signals. A missing rate, price or cost is reported, never turned into a number. Packages
re-export nothing: import a name from the module that defines it, so that a test patches
the object the code actually reads.

Modules:

* ``average_cost`` — average cost of positions: historical cost in the report and asset
  currencies, the pool after every movement, the unit cost each movement carried, and the
  conversions that could not be made.
* ``native_cash`` — every broker's cash in the currencies it was recorded in: the balances,
  their value in the report currency on any day, and the period flows by type and position (income in kind, a
  REWARD, as a flow only, never a balance); the first
  day a broker's balance in a currency ends below zero.
* ``income`` — the income of a transaction in its own currency: a DIVIDEND's or INTEREST's cash, a REWARD's value
  on receipt (income in kind, no cash), unknown when the value is missing; the income types every reader takes.
* ``change_days`` — the days something can change on: the days a reading of an FX pair can differ from
  the day before, the days a reading really changes on a calendar, and days with the day after each.
* ``ledger_totals`` — the control totals of the transaction ledger, with no price, rate or
  cost: cash per broker and currency and quantity per broker and asset, which a backup
  writes and a restore checks.
* ``returns`` — simple ROI, TWRR and MWRR, as point values and daily series (the
  Dashboard's MWRR rule, one for the card and every point of the line, in
  ``period_mwrr`` and ``period_mwrr_series``, its TWRR rule in ``period_twrr`` and
  ``period_twrr_series``, the days whose value is not known and the chain across them in
  ``is_observation`` and ``observations``, and the flows its simple ROI counts as capital), the conversion between cumulative and annualized returns, a period's start (rebasing), the
  net return of a holding, a gain or loss as a fraction of its base (of one holding or a
  group), a change as a fraction of its base (and a holding's one-day change in percent), the timing effect (MWRR −
  TWRR), the gain or loss a
  disposal realizes, the return between two prices (also as a float for a return series, and of a chart line from
  its first value), the
  observed annualization factor of a return series (with ``DAYS_PER_YEAR``, its validator and
  the conversions between calendar days and observations), the change of a price or rate over the
  fixed periods of the Assets and FX tables, and the gain that recovers a drawdown.
* ``valuation`` — the value of a holding from its quantity, price and quote base quantity; the price of one unit of a
  quote on its base (``price_per_unit``, generic on the number type: the planner's too).
* ``trade_amount`` — a trade's unit price on the quote's axis (the trade marks of ``price_marks``), the quantity an
  amount buys at a unit price (``quantity_for_amount``), and amount ↔ unit price on the quote base at a given scale (the transaction form computes its own in the browser since W5-9).
* ``fx_rates`` — the orientation of a stored FX rate: a pair read from source to destination,
  either way; and the unit rates a calculation reads by day, kept as steps and answered on the asked days only
  (``AskedDayRates``, P3); a value under the day's unit rate (``at_unit_rate``).
* ``fees`` — the broker fee formula, ``fixed + clamp(rate * notional, floor, cap)`` and nothing for a zero
  notional, generic on the number type (``Decimal``, ``Fraction``, the PAC's exact rational).
* ``interest`` — the time fraction between two dates under a day count convention (ACT/365, ACT/360, ACT/ACT,
  30/360), simple interest and daily compounding over a span in closed form: the primitives the Scheduled
  Investment provider builds its accrual on; a bond's annual coupon from its period coupon, ACT/ACT ICMA on its
  coupon periods, and a date whole months from a coupon date (the end-of-month rule).
* ``coupon_calendar`` — a bond's coupon calendar from the rule of its profile: the payments counted back from the
  maturity, their amount per 100 of nominal and how certain it is, the next one from a reference day; and the
  holder's figures (the amount for a nominal, how an income finds its payment, its state, the totals by month), and
  the holder's calendar of the portfolio report: payment days with their nominal and state, the loyalty bonus on the
  nominal held since the issue, the redemption apart;
  the taxes linked to each income, at their broker's share.
* ``price_marks`` — the daily mark of an asset for valuation: the market quote, the
  same-day trade average (for an asset with nothing else yet, an incoming transfer's cost, as an
  estimate), or the last observation carried forward.
* ``yield_on_cost`` — Yield on Cost of holdings, replayed from the transaction ledger.
* ``bond_duration`` — a bond's first-order price change for a move of its yield, from its modified duration
  (−D_mod × Δy), which the rates scenario of an asset's «What if…?» reads.
* ``series_steps`` — series as steps: one point per stretch of days with no change, the value of a day and the steps
  of a list of changes, for the report, lots and positions series and every backend reader of them; the mean over
  days of a series (``daily_mean``).
* ``significant_digits`` — the 15 significant digits a stored decimal keeps, the half-even rounding of a computed or an
  imported value to them, and how the digits of a value are counted: standard library only, read by the database's
  columns and input limits too.
* ``splits`` — the ADJUSTMENT rows linked to a SPLIT asset event, loaded with one query, the ids
  an average-cost replay marks as a rescale, and the rule for a usable split ratio.
* ``weights`` — a sum of parts that may be unknown (none as soon as one is), the sum of the parts there, an absent
  one counting as zero (a group's realized result, income and fees; a group of holdings as the NAV counts it), a
  part's share of a total (none on a total at or below zero, generic on the number type), the slices of an allocation
  (none on a sum at or below zero, or on the base given), the base of parts of either sign, gross weights, concentration
  (largest weight, Herfindahl index), and the effective number of positions (10 000 over the index of the weights
  renormalized on their own sum).
* ``holding_window`` — how long a position has been held at its broker: the oldest lot still
  open and a closed position's flight time, owned or sold short, from its quantity stream (a split rescales the lots); the quantity held
  at the start of a day, the one held without a break between two days, and the stretches it is held.
* ``fifo`` — FIFO lots: custody fragments, closures, transfers, and the allocation of
  income and costs to lots (``models``, ``eligibility``, ``engine``, ``events``, ``economics``).
* ``portfolio`` — the daily portfolio state (NAV, capital, P&L, per-broker contributions)
  and the views derived from it (``models``, ``classifier``, ``daily_state`` — the replay, its valuation
  and internal transfers in ``daily_state_valuation`` and ``daily_state_transfers`` —, ``marks`` — the price of an
  asset on a day as the replay values it, ``AssetMarks`` on the engine's result —, ``short_positions`` — owned or sold short, and
  what each reader takes from it —, ``allocation_parts``, ``cash_pools``,
  ``derived_views``, ``data_quality``, ``period``, ``contributions``, ``asset_groups``, ``allocation_view`` — the
  «Allocazione» tab's filtered allocation —, ``weights_on_dates`` — each asset's weight and the share of cash on a
  list of dates —, ``purchase_gain`` — what the purchases of a day gained from the price paid, for the TWRR —,
  ``held_spans`` — the days each asset was held, and the positions held on a day —, ``position_money`` — the money each position's movements moved —,
  ``perimeter_returns`` — the daily returns of the whole scope, a broker or a slice of assets —, ``engine``).
* ``lots`` — the math of the lots analysis: price lookups, conversions (a closure's legs,
  each at its own date), economic events, lot histories and average cost lines (``prices``, ``conversions``, ``economic_events``,
  ``histories``, ``average_cost_lines``, ``reward_groups`` — a broker's REWARD lots as one row of the Lots table).
"""
