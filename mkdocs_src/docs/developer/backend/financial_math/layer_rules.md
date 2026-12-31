# 🧱 Layer Rules {: #layer-rules }

The layer sits between its callers and the infrastructure. The [guards](guards_and_tests.md) enforce rules 2, 4, 5
and 6.

```mermaid
flowchart LR
    subgraph Callers["Callers"]
        Services["portfolio_service<br/>broker_service<br/>lots_analysis_service"]
        Others["AI Export<br/>risk · PAC planner"]
        Columns["db/<br/>column precision"]
    end
    subgraph Layer["financial_math/"]
        Math["the calculations"]
    end
    subgraph Infra["Infrastructure"]
        FX["fx.conversion.convert_bulk()"]
        Settings["settings_service<br/>base currency"]
        Thresholds["data_quality_thresholds"]
        Cache["utils/runtime/cache<br/>TTL cache"]
        DB[("Database<br/>named read points")]
    end
    Services --> Math
    Others --> Math
    Columns -->|"significant_digits"| Math
    Math --> FX
    Math --> Settings
    Math --> Thresholds
    Math --> Cache
    Math --> DB
```

---

## 📏 The Six Rules {: #six-rules }

1. **A calculation owns its whole problem.** It takes the plain data of the problem — movements, currencies, dates —
   and calls the infrastructure it needs: `fx.conversion.convert_bulk()` for conversions, the base currency from
   `settings_service`, the thresholds of `data_quality_thresholds`, the cache. Its caller does not prepare values for
   it: `compute_average_costs()` receives the amounts actually paid and converts each acquisition itself, at its own
   date, in one batched call.

    A calculation reads its own data from the database only at named points:

    - the portfolio engine (`portfolio/engine.py`), with [the reads of one request](portfolio_engine.md#one-set-of-reads)
      (`portfolio/scope_reads.py`) and `load_configured_fx_pair_sets()` in
      `portfolio/data_quality.py` for the configured FX routes;
    - the Yield on Cost loaders (`yield_on_cost.py`);
    - the [ledger control totals](ledger_totals.md#ledger-totals) (`compute_control_totals()`, through the session it
      is given);
    - the split links: `splits.load_split_links()` and `splits.split_linked_ids()`, the rows of the transactions it is
      given; `splits.costless_incoming_split_adjustments()`, the rows linked to the events it is given.

2. **Callers call the layer, never the other way round.** The layer never imports the orchestration services
   (`portfolio_service`, `broker_service`, `transaction_service`, `lots_analysis_service`), the API, AI Export, risk,
   PAC or signals: they call it.
3. **No silent fallback.** A missing rate, price or cost is reported — `MissingConversion` (average cost),
   `MissingCashConversion` (native cash), `PortfolioCalculationResult.missing_fx` (portfolio engine), a data-quality
   issue — and the value is unavailable: never a number, never the unconverted amount.
4. **No re-exports.** Every `__init__.py` of the layer holds only its docstring. Import a name from the module that
   defines it:

    ```python
    # ✅ From the module that defines the name
    from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
    from backend.app.services.financial_math.fifo.models import FifoLot
    from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine

    # ❌ Not from the package: its __init__.py exports nothing
    from backend.app.services.financial_math.portfolio import PortfolioCalculationEngine
    ```

    Tests replace module globals — `convert_bulk` above all — on the module that reads them. `from … import …` binds
    the name in the importing module when it loads: replacing it anywhere else, in the FX service or in a package that
    re-exported it, leaves that binding untouched, and the patch is mute.

5. **One implementation** ([The Rule](index.md#rule)). Call an existing calculation with parameters when your case
   differs: `cumulative_to_annualized(total_return, days, min_days=…)` takes its 30-day floor as a parameter.
6. **The frontend computes none of these quantities.** It shows the fields the backend computes. The only exceptions
   are interactive measures, each declared where it lives ([below](#frontend-exceptions)).

---

## 🖥️ The Frontend's Exceptions {: #frontend-exceptions }

**Where the line is.** A small sum or product on the numbers the user types stays in the browser; anything with a
series, a date, a rate or a rule is the backend's. In one sentence (DEC-4 of release 1.5): a calculation stays in the
frontend only if the user sees it change in real time as they type or choose; if it waits for the backend's data
anyway, it belongs to the backend.

**How an exception is declared.** The tag `@financial-math-exception` in the file's leading JSDoc block, followed by
what the exception computes and why it stays in the browser. The
[gate](guards_and_tests.md#frontend-exceptions-gate) (`frontend/src/financialMathExceptions.gate.test.ts`) holds the
list of declared files: adding an exception means extending that list on purpose; otherwise, use the backend's field.

| Exception | File | What it computes |
|---|---|---|
| The chart measuring tool | `frontend/src/lib/features/signals/MeasureSignal.ts` | Δ, Δ% and the annualized change between the two points the user picks |
| The what-if curves of the [synthetic benchmarks](../../../financial-theory/technical-analysis/synthetic-benchmarks/index.md) | `CompoundSignal.ts`, `LinearSignal.ts`, `SineSignal.ts` (same folder) | compound and linear growth at the rate the user sets, a sine of the amplitude and period they set |
| The lots table footer | `frontend/src/lib/features/brokers/lots/unifiedLotsTableHelpers.ts` | sums, weighted averages and returns over the selection, else the filtered rows; the return of a selection is one rule, `selectionReturn`, shared with the chart: Σ gains ÷ Σ costs of the lots with a real cost, a free reward's gain apart, «—» with a lot whose cost is not known |
| The lot comparison chart | `lotComparisonChartHelpers.ts` (same folder) | the aggregate of the selected lots, its return by the table's `selectionReturn`, and the same figures after the fees and taxes the backend allocates to each lot (the **Net** line) |
| The WAC chart's percentage view | `lotWacPriceChartHelpers.ts` (same folder) | the value series rebased on its first known value |
| The return chart of the positions the user ticks | `frontend/src/lib/features/dashboard/positionsSeries.ts` | the backend's fraction shown in «base 100», and the Dashboard's history moved to the left edge of the user's window: a unit and a shift, not a new calculation |
| The trade amount of the transaction form | `frontend/src/lib/features/transactions/form/txTradeAmount.ts` | the amount from the unit price the user types, or the reverse, `quantity / quote_base_quantity × price`; and the total of a parent with its linked charges, «Addebito totale» / «Netto incassato» |
| The Rebalancer's table «Maximum acceptable cost» | `frontend/src/lib/features/tools/pac-allocator/planner/acceptableCost.ts` | `2·λ·d²/F` per fidelity level, and the «Custom» `λ` from the euros the user types |
| The summary row of the Targets step | `frontend/src/lib/features/tools/pac-allocator/planner/limitSums.ts` | the minimums typed together and the maximums typed together |
| The value of a position on the Rebalancer's Assets step | `frontend/src/lib/features/tools/pac-allocator/planner/positionValue.ts` | quantity × price ÷ quote base, in the price's currency, with no conversion, while the user types the quantity or the price; the product is the transaction form's (`txTradeAmount.ts`); developer decision of 22/12/2026 |
| The info tooltip of an FX_CONVERSION pair, in the transaction form and the bulk editor | `frontend/src/lib/features/fx/fxConversionHelper.ts` | the implied rate, the amount received ÷ the amount given, and its spread from the market rate already on the page, exact on the amounts' decimal text (15 significant digits, never a float); «—» without a usable market rate. The import's preview reads the rate its parse computed (`fx_rates.implied_rate`, `pair_rates`), and computes it the same way once the user changed a leg's amount |
| The value proposed for «Create event» from a dividend or an interest | `frontend/src/lib/features/transactions/events/eventValue.ts` | the income ÷ the quantity held at the start of the day × the quote base (PF-D49), both numbers sent by the backend (`POST /transactions/event-value-basis`, PF-D50), exact on the decimal text, six decimals; developer decision of 15/12/2026, so the field fills as the window opens |
| The split of an imported row into a trade and its charges | `frontend/src/lib/features/transactions/import/splitRowCharges.ts` | the trade leg, the row's amount less the charges the user types, so the legs add back up to the row |
| The weights of a distribution while typed (countries, sectors) | `frontend/src/lib/utils/core/distributionWeights.ts` | a typed percentage as its share, to four decimals, the total of the percentages and the check that they make 100 % |
| The charts' change from a base | `frontend/src/lib/utils/core/changePct.ts` | `(value − base) ÷ base` of the series on screen, in percent; no value on a zero base |
| The charts' flows by bucket | `frontend/src/lib/components/charts/timeSeriesAggregation.ts` | `aggregateSumSeries`: the income, costs and deposits of the days a chart groups into a week, a month or a year, summed at the resolution the user's zoom and the chart's width choose (DEC-4 of release 1.5); the days and their amounts are the backend's |
| The moving risk/return chart between two instants | `frontend/src/lib/components/charts/scatterTrajectory.ts` | while the user moves the time bar, a point's position, size, error bars and line slope are mixed from the two neighbouring instants, for the animation only; every written figure is that of an instant the backend published |

??? info "Details of the exceptions"

    - **Measuring tool.** It takes the backend's annualization floor: `MIN_ANNUALIZATION_DAYS` in `MeasureSignal.ts`
      is held to `_MIN_ANNUALIZATION_DAYS` of `returns.py` by a parity test in
      `frontend/src/lib/features/signals/__tests__/measureSignal.test.ts`, so changing one without the other fails
      that test.
    - **One Δ% rule.** `changePct` (null on a zero start: the move is then unknown, not 0 %) is defined in
      `frontend/src/lib/utils/core/changePct.ts`, with `rebasePoint`, the same rule for a chart point. The measuring
      tool, the chart tooltip's `buildDeltaHtml`, the percentage view of the price chart and of the candles, and
      every overlay signal's percentage view read it: none keeps a copy. The sign is `(v − base) ÷ base`, not the
      backend's `change_ratio` (`÷ |base|`): the file's comment says why.
    - **Trade amount.** Exact decimals (`BigInt`), the result exact or rounded half-even at its 15th significant
      digit, as the backend's `trade_amount.py`; no float and no library: one product or quotient does not deserve a
      route. The linked-charges total is one exact
      sum per currency, never across currencies.
    - **Maximum acceptable cost.** The rows are misplaced money at 1/5, 1/2, 1 and 2 times a reference, the
      `base unit × 10^x` nearest to 5 % of the plan's total, from 10 to 10 000 base units. The base unit is 100 times
      the currency's smallest unit from the browser's CLDR data, never below 1. The «Custom» `λ` is `x·F / (2·d²)` to
      six significant digits, on exact rationals (`BigInt`).
    - **Where its numbers come from.** The preview gives `F` and the levels' `λ` (`FIDELITY_LEVEL_WEIGHTS` of
      `pac_allocator/models/targets.py`, which the plan reads too); the page combines them, so a level chosen or a figure typed
      changes the table at once, with no call. The plan reads `λ`, never the table, so the table has no backend copy.
    - **Targets summary.** An amount counts as typed, a percentage as its share of the preview's total, on exact
      rationals. It is drawn only: whether the minimums are too many is the backend's verdict (`limit_problems`), which
      counts a cash entry's trapped cash. With «All the cash», which holds the cash entries at 0 %, only the larger of
      their minimums together and its own counts, and its maximum, when typed, stands for theirs.
    - **FX conversion tooltip.** The spread reads a market rate, but one the page already holds, and changes as the user
      types the two amounts. With a market rate of 0, missing or not a number there is no spread (`computeSpread` gives
      null and the tooltip writes «—»): a spread of 0 % would read as «converted at the market rate».

---

## ➕ Adding a Calculation {: #adding-a-calculation }

1. **Search.** Look in the [package map](package_map.md#package-map) and grep the layer, for example
   `grep -rn "annualiz" backend/app/services/financial_math/`.
2. **Place it.** Put it next to the calculations it relates to. A new problem gets a new module; a large engine becomes
   a sub-package with one module per step, like `fifo/` and `portfolio/`.
3. **Keep the boundaries.** Import only the infrastructure and the layer's own modules, and report what cannot be
   computed instead of returning a number ([the six rules](#six-rules)).
4. **Test it.** Write its unit tests, pure where possible: no database, the session `None`, and the FX function
   replaced on the module that reads it: `convert_bulk`, or `unit_rate_steps` for a module that reads its rates as
   steps, as the lots resolver does. Adapted from `TestFxRateResolverLoad` in
   `backend/test_scripts/test_services/test_lots_analysis_pure.py`:

    ```python
    from datetime import date
    from decimal import Decimal

    import pytest

    import backend.app.services.financial_math.lots.conversions as conversions_module
    from backend.app.services.financial_math.lots.conversions import FxRateResolver


    class NoSteps:
        """A unit-rate reader with no step: the pair has no published rate."""

        days = ()
        values = ()

        def at(self, day):
            return None


    @pytest.mark.asyncio
    async def test_a_day_with_no_published_rate_is_left_unresolved(monkeypatch):
        async def fake_unit_rate_steps(_session, requests):
            return {pair: NoSteps() for pair in requests}

        # Replaced where conversions.py reads it, not in backend.app.services.fx.conversion
        monkeypatch.setattr(conversions_module, "unit_rate_steps", fake_unit_rate_steps)
        resolver = FxRateResolver("EUR")
        resolver.need("USD", date(2024, 1, 10))
        await resolver.load(None)
        assert resolver.convert(Decimal("100"), "USD", date(2024, 1, 10)) is None
    ```

    The modules that read `convert_bulk` are `average_cost.py`, `native_cash.py` and `yield_on_cost.py`; those that
    read `unit_rate_steps` are `native_cash.py`, `portfolio/engine.py` and `lots/conversions.py`. A pure test of a
    layer module can live in `backend/test_scripts/test_services/test_financial_math/`, which `services financial-math`
    runs as a whole, as a pure unit.

5. **Update the maps.** The module map in the docstring of `financial_math/__init__.py` (and of the sub-package, for a
   module of `fifo/`, `portfolio/` or `lots/`), the table in `.claude/rules/financial-math.md`, the
   map in `.claude/rules/backend.md` (section «Financial Math — One Home»), and the
   [package map](package_map.md#package-map) of this guide.
6. **Look for copies** of what you changed, and report them ([The Rule](index.md#rule)).
