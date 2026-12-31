# 🗂️ Snapshot Data Tables

`snapshotDataRenderer.ts` turns each component envelope of a snapshot into the compact text of the prompt's Snapshot
Data. This page says when a component prints compactly, how unavailable values and removed columns read, how the lot,
price and ratio tables print, and how the Additional Data guidance is written. `snapshotDataRenderer.ts` is the entry; the
modules under `templates/snapshot/` write the tables, one per concern, and `componentVersions.ts` holds the versions
that print compactly.

## 📐 Compact or YAML {: #snapshot-data-tables }

A component renders compactly when its envelope has schema version 1 and its component version is listed for it in
`COMPACT_COMPONENT_VERSIONS` (version 1 alone for a component without an entry). Any other version renders as
`PAYLOAD YAML FALLBACK`.

!!! warning "A version bump must reach the map"

    A backend version bump whose payload the compact renderer still prints must be added to
    `COMPACT_COMPONENT_VERSIONS` in the same change, or the component silently falls back to YAML.

The generic compact renderer (`renderGenericPayload()`) serves every component without a dedicated technical renderer,
the lot and FIFO components included. It prints a `null` leaf as the literal `null`, which the format preamble
declares as `null=explicitly unavailable`.

## 🫥 Removed Columns and the `omitted_null_columns` Line

A table column that is empty or `null` in every row is removed:

- the renderer diagnostics count it in `empty_columns_removed`;
- also in `empty_parent_columns_removed` when it is the parent of nested columns: an amount object that is `null` in
  some rows sits next to the `.code` / `.amount` columns of the rows that have it, and those columns read `null` in
  the other rows.

A removed column does not vanish silently. The line right after the table's last row, `omitted_null_columns=a,b`,
names the removed columns that held an explicit `null` — the backend's "unavailable" — as their header cells would
have been written. The preamble states the rule, and the diagnostics count the names in `null_columns_declared`.

### 🙈 Columns That Are Not Named

Three kinds of removed column are not named:

- a parent column, whose values live on in its `parent.child` columns;
- a column that is empty only because the renderer has nothing for that scope (`undefined`, such as
  `portfolio_weight_percent` in the price series of one Asset): that column is "not applicable", not "unavailable";
- a column whose `null` means "none for this row".

The backend writes every `None` as `null` (`model_dump(mode="json")`), also where nothing of that kind exists. So the
renderer reads these columns from one list, `NULL_MEANS_NONE_COLUMNS` in `snapshot/tables.ts`. A name that could
carry a real value elsewhere is bound to its table, its component, or both:

| Column | Table | Component | Its `null` means |
|--------|-------|-----------|------------------|
| `closing_date` | any | any | an open lot: it has not closed |
| `reason_code` | any | any | a row with nothing to report |
| `conversion_reason` | any | any | an amount converted at a known rate |
| `component` | `OUTPUT DEFINITIONS` | any | a scalar output, not one component of a band |
| `minimum`, `maximum` | `OUTPUT DEFINITIONS` | any | an output without that bound |
| `asset_ref` | any | `portfolio.income_timeline` | income not tied to an asset, such as interest on cash |
| `units` | any | `portfolio.income_timeline` | cash income (a dividend or interest): no units received |
| `portfolio_weight_percent`, `technical_normalized_weight_percent` | `PERIOD SUMMARY` | `asset.indicators`, `fx.indicators` | one Asset or FX pair: there is no portfolio to weigh it in |
| `direction` | any | the eleven components of [Positions Sold Short](#positions-sold-short) | nothing in the table is sold short |

`partial_reason_code` is not on the list: ENTITY STATUS shows only partial results, so a `null` there is a reason
nobody knows, and it is named.

- **Mixed columns.** A column on that list with a value in some rows keeps printing `null` in the others, as every
  column does: only the declaration of an all-`null` column changes.
- **A new entry** needs the backend's evidence that the field is `None` only when nothing of that kind exists, and a
  test of its own in `snapshotDataRenderer.test.ts`.

### 📍 Where the Line Goes

- **After the table, never its title.** Every reader that takes the rows right after a title — the probe's table audit
  and scope checks, the test helpers — keeps reading the same table.
- **Field fall-back.** When a fixed-header table falls back from one payload field to another (the price series'
  `latest_close`, then `latest_rate`), the first field the payload carries wins, `null` included, so an unavailable
  value is never read as an absent one.
- **Labels.** The preamble labels these tables `compact_pipe_tables_v2` and `generic_pipe_tables_v2`.

## 🔢 Counts in SUMMARY Rows

SUMMARY rows — the payload's scalar fields outside its tables, in a `field|value` table — are never removed, but for the
few whose `null` means "none here" (`NULL_MEANS_NONE_FIELDS`: the fields on shorts and on an FX exposure without a value, below). So a fact that has to be
counted rather than named belongs in a scalar field.

That is the role of `unavailable_amount_lot_count` in `asset.lot_detail`, `portfolio.fifo_lots` and
`broker.fifo_lots`:

- always present, 0 included, it counts the lots with at least one amount that cannot be valued in the target currency
  (a missing FX rate);
- those amounts are `null` — never 0, never the native amount;
- when every lot's amount is unknown, its column is removed and named on the `omitted_null_columns` line, and the count
  says how many lots.

### 🧮 Strict FIFO Summaries

The FIFO summaries (`portfolio.fifo_summary`, `broker.fifo_summary`) are strict too:

- An Asset's original cost, residual cost basis, proceeds, realized P&L, income, fees, taxes, total P&L and net total
  P&L are `null` as soon as one lot's part is unknown (a missing FX rate, or no market value). So is
  `total_residual_cost_basis`.
- Only the market-value totals — open value, unrealized P&L, potential gain and loss — sum the valued open lots, whose
  open value and unrealized P&L are both known. All four sum that same set, the one `valued_open_lot_count` counts.
- **Orphan amounts** (66 M3). A fee, tax or income recorded on an asset when no lot was open to carry it is in no lot
  row. The Asset's summary row gives it as `orphan_fees`, `orphan_taxes` and `orphan_income`, a FIFO/LIFO pair read
  from the lots analysis (`asset_orphan_*`), over the asset's whole history as the lot amounts are; `null` when its
  pool has no rate, never 0. `asset.lot_detail` gives the same three pairs, `null` whole when the reconstruction
  FAILED. One sentence says what they are, `ORPHAN_AMOUNTS_SEMANTICS` (`payloads/lot_methods.py`), at the end of each
  payload's `cost_allocation_semantics`. An Asset with a row per direction has them on the first one; the other says 0,
  since `null` would mean "not known". Example: an asset sold whole on 3 January, then a fee of 4 € on 5 January:
  `orphan_fees` 4 €, its lot row's fees unchanged.
- Their coverage is stated in `value_coverage_status`, `valued_open_lot_count` and `unavailable_open_lot_count`.

## 🧱 Failed Lot Reconstructions

An Asset whose lots analysis is `FAILED` — its replay hit a quantitative failure, such as a sale beyond the quantity
held — has wrong lot figures, so the lot components declare it instead of exporting them.

- **Multi-Asset components** (`portfolio.fifo_summary`, `broker.fifo_summary`, `portfolio.fifo_lots`,
  `broker.fifo_lots`): it has no row in `assets` and no lot in `lots`. It is a row of `failed_lot_reconstructions` —
  `asset_id`, `asset_name`, `asset_ticker` and `failure_codes`, never a figure — counted by
  `failed_reconstruction_asset_count`, always present, 0 included.
- **Unknown totals.** Its part of the scope is unknown, so while one Asset failed the summaries' `total_open_lots`,
  `total_partial_lots`, `total_closed_lots` and `total_residual_cost_basis` are `null`, and `asset_count` counts the
  Assets that have a row.
- **Single Asset.** `asset.lot_detail` states `lot_reconstruction_status` (`COMPLETE`, `DEGRADED`, `FAILED`) and
  `failure_codes`; a `FAILED` reconstruction exports no lot.

The codes are those of the analysis' issues that carry `fails_analysis` (`analysis_failure_codes()`, see
[A Failed Reconstruction](../../../backend/transactions/lots_analysis_service/pipeline.md#failed-reconstruction)). The compact
renderer prints the failed Asset by its prompt ref, in the Broker FIFO components from version 3, the Portfolio ones
from version 4 and `asset.lot_detail` from version 5.

## 📉 Positions Sold Short {: #positions-sold-short }

A position sold short has a negative quantity, value and weight; its lots have sizes instead, never negative. The
export says which is which (`components/payloads/short_positions.py`):

- **`direction`** (`LONG`, `SHORT`) on the rows of the positions, the period performance and the lots: in `*.positions`,
  `*.performance`, `*.fifo_summary`, `asset.position_scope`, `asset.positions_by_broker`, `asset.cost_value_pl` and
  `asset.lot_detail`. It is written on every row of a table that holds a short, and is `null` on every row of the others.
- **`short_positions`**, the total and one item per Asset, and `currency_coverage.short_position_count`, in
  `portfolio.allocations_cash` and `broker.concentration_context`. A total nobody can value prints `null`.
- **Two texts for the reader**: `short_positions_semantics` beside the positions, also for a short closed inside the
  period, and `short_lots_semantics` beside the lots.

**An export without a short reads as if these fields did not exist**: they are all `null`, and the renderer drops them
without a word.

What is summed, and how:

- the currency slices and the rest of `currency_coverage` count what is owned; the percentages divide by the net value,
  shorts included;
- the lot summary has one row per Asset and direction, and `asset_count` counts the Asset once;
- `total_residual_cost_basis` takes the `SHORT` rows off, as the engine's `open_cost_basis` does;
- `total_period_pnl_percent` of `asset.performance` is the asset's return over its brokers, on the sizes of
  their start values plus what entered the asset in the period; what moved between two of them counts once.

!!! example "Owned and short together"

    An ETF worth 2 000 €, a share worth 1 000 €, 500 € sold short and 1 500 € of cash. The EUR slice is 3 000 €, 120 % of
    the net 2 500 €. The costs are 1 800 € and 800 €, and the short sale brought in 480 €: the residual cost basis is
    2 120 €.

## 💱 FX Exposure Without a Value {: #fx-exposure-without-a-value }

Part of what links the user to a pair may have no known value in the export's currency: a position that arrived without
a price, or an amount whose exchange rate is not in the app. The export comes out and says what is missing
(`fx.exposure_base_quote`, `components/fx_payloads.py`):

- **`unvalued_positions`** lists the positions, owned or sold short: asset, broker, currency and kind of link.
  `native_amount` is there when only the rate is missing, `null` when the price is.
- **`unconverted_cash`** lists the cash balances without a rate: broker, currency and amount in that currency.
- **Neither is in `rows`** or in a row count. The totals of their currency are `null` in the summary, since the sum of
  the other rows would read as the whole. `unvalued_position_count` and `unconverted_cash_count` say how many they are,
  and the other currency keeps its totals.
- **`has_direct_exposure` stays true**, and *FX Exposure Impact* is offered even when they are the only link.
- **Two texts for the reader**: `unvalued_positions_semantics`, and `missing_rate_semantics` for the amounts that miss
  only a rate. The AI tells the user, and may look the rate up with its source and date, apart from the totals.

A position can have a value although the currency it is linked to has no rate: it is priced in another one. Its row
stays, with the `engine_valuation` basis, and `fx.exposure_provenance` does not list that rate.

When nothing is missing the prompt says nothing of this: the texts and the counts are `null`, the lists are empty. Only a
missing rate or price is missing data. A value that is not a finite number, or a conversion that fails for another
reason, still stops the export.

!!! example "One of two USD positions has no price"

    On EUR/USD, a USD share is worth 800 € and a USD bond has no price; EUR cash is 500 €. The USD totals are `null`, with
    one position listed; the EUR totals are 500 €.

!!! example "No rate for the pounds"

    On GBP/USD, with the app in euro and no EUR/GBP rate, 1 000 pounds of cash are in `unconverted_cash`, and the GBP totals
    are `null`. The USD totals are in euro as usual.

## ⚖️ FIFO and LIFO Side by Side {: #fifo-and-lifo-side-by-side }

Which matching method the user's tax rules use depends on their country, so the lot components give both. In
`portfolio.fifo_summary` and `portfolio.fifo_lots` from version 5, `broker.fifo_summary` and `broker.fifo_lots` from
version 4 and `asset.lot_detail` from version 6:

- **One row per lot**, identified by the purchase that opened it. `matching_methods` names the methods given
  (`FIFO`, `LIFO`). No tax regime is in the data: the analysis asks the user.
- **Pairs.** What does not depend on the method (the opening, the original quantity and cost) appears once. A field a
  method can change is a pair `{fifo, lifo}`; in the multi-Asset components an amount is `{code, fifo, lifo}`, its
  currency once.
- **Columns.** The renderer (`templates/snapshot/methodPairs.ts`) prints a pair as adjacent columns
  `<field>.code`, `<field>.fifo`, `<field>.lifo`; each side prints as the field itself would, so `broker_ids` reads
  `broker_refs.fifo` and `broker_refs.lifo`, never database ids.
- **`=`.** A lifo cell that prints the same value as its fifo cell prints `=`, and one line of the format preamble,
  `method_pairs=…`, explains it when a lot component is in the snapshot. A `null` side stays `null`: an unknown value is
  never `=`. The payload keeps both values; `=` is presentation only.

Example, 10 units bought at 100, 10 at 120, 10 sold at 130:

| lot_ref | open_quantity.fifo | open_quantity.lifo | realized_pnl.fifo | realized_pnl.lifo |
|---|---|---|---|---|
| L1 | 0 | 10 | 300 | 0 |
| L2 | 10 | 0 | 0 | 100 |

An Asset never sold has the same lots in both methods, so its lifo cells read `=`.

- **Which lots.** A lot closed before the period in both methods stays out; closed before it in one method only, it
  stays in. So the FIFO side can show a lot that FIFO closed before the period, beside its open LIFO side.
- **Failures.** An Asset is `FAILED` when either method fails, or when the two methods do not give the same lots
  (`LOT_SET_MISMATCH`); its failure codes are those of both methods.

## 🚫 Assets Without a Price Series

The price series renderer, `renderContinuousSeries()`, prints the eligible assets without a price series (the payload
fields: [Assets Without a Price Series](technical_projections.md#assets-without-a-price-series)).

In `portfolio.technical_prices` and `broker.technical_prices`, the `SERIES` table is followed by a table titled
`ASSETS WITHOUT PRICE SERIES`:

- it lists them by prompt ref (`entity`, `portfolio_weight_percent`, `reason_code`), then one `<code>=<meaning>` line
  per distinct code present, sorted by code;
- when at least one row is `no_price_in_period`, the table gains `currency`, `last_price` and `last_price_date` (the
  payload's `currency`, `last_close`, `last_close_date`), filled on the rows of that code and empty (`undefined`, never
  `null`) on the others;
- without such a row it keeps its three columns, byte for byte: the `null`s the backend writes in those fields for the
  other two codes are never printed.

Without a series, `asset.ohlc_returns` gains a `reason_code` row in its SUMMARY table, after `price_basis`, and its
`<code>=<meaning>` line follows that table. The `null` `latest_value` and `latest_date` columns leave `SERIES` and are
named on its `omitted_null_columns=` line, and so is `currency` for the two codes that leave it `null`.

The meanings come from a local allow-list, `PRICE_SERIES_GAP_MEANINGS`, as the frontend never takes presentation text
from the backend. An unknown code, or an `uncovered_assets` that is not a list of records, sends the section to the
generic renderer, with its raw values and no meaning invented.

## 🕳️ Gap Tables

`BUCKETS` lists only the buckets with an observation. Right after it, only when a series has a
[gap](technical_projections.md#series-gaps), comes a gap table:

| Table | Component | Columns | Meaning line |
| --- | --- | --- | --- |
| `PRICE GAPS` | the three price components | `entity`, `from`, `to`, `days`, `last_price`, `last_price_date` | `price_gap=` |
| `RATE GAPS` | `fx.rate_ohlc` | the same, with `last_rate` and `last_rate_date` | `rate_gap=` |

- **Rows.** One row per gap, series by series, then one meaning line from a second local allow-list,
  `SERIES_GAP_MEANINGS`.
- **No value before.** A gap with no value stored before it has empty last-value cells (`undefined`, not `null`). When
  no gap has one, the two columns leave the table silently, with no `omitted_null_columns=` line.
- **Unknown shape.** A gap list or record the renderer does not recognise sends the section to the generic renderer,
  as an unknown code does.
- **Versions.** `COMPACT_COMPONENT_VERSIONS` lists versions 1 and 2 of the three price components and of
  `fx.rate_ohlc`; a section with no reason code and no gap renders exactly as its version 1.

## 🎯 Technical Coverage, One Row per Asset

`portfolio.technical_coverage` and `broker.technical_coverage` print their SUMMARY as it is, then `entities` with one
row per asset (`templates/snapshot/coverage.ts`):

| entity_ref | coverage | reason | available_start | available_end | observation_count | staleness_days |
|---|---|---|---|---|---|---|
| A1 | complete | | 2026/01/02 | 2026/12/14 | 250 | 0 |
| A2 | partial | incomplete_warmup 12/20; insufficient_history 2/20 | 2026/01/02 | 2026/12/14 | 250 | 0 |

- **`coverage`.** `none` when no signal was included, `partial` when one is partial or omitted, `complete` otherwise.
- **`reason`.** Each partial reason, then each omission reason, as `<code> <count>/<requested>`, where `<requested>` is
  the number of signal instances asked for that asset; empty for a complete asset.
- **One place per asset.** An asset in `excluded_current_entities` is not repeated in `entities`.
- **No `signals` table.** The count of each instance over the universe is left out. The single-entity coverage of
  an asset or an FX pair keeps its `signals` table: there it is the detail of that one entity.

The payload and the component version do not change: this is presentation only. At Compact, the `compact_signal_set`
line of `portfolio.technical_indicators` and `broker.technical_indicators` says so: for the instances it does not list,
the coverage gives each asset's coverage, not each instance's status.

## 📖 One Legend for Event Descriptions

In `portfolio.asset_market_context` and `broker.asset_market_context`, the `latest_events` rows leave out
`semantic_description`, which repeats its signal's text on every row. Right after them, `latest_events_legend` gives
one row per event `key`, with its description, sorted by key (`templates/snapshot/marketContext.ts`).

- **The join.** `key` is a column the event rows already carry, so a reader joins the two tables without guessing.
- **One key, two texts.** If one key had two descriptions the legend could not stand for them: the rows keep their
  descriptions and no legend is printed. So does a section with no event.

## ⚖️ Reconciliation

`portfolio.reconciliation` and `broker.reconciliation` state:

- `residual`, the exact period P&L minus its components;
- `reconciled`: `null` if a term is missing, true below `CONVERSION_DUST` (`1e-9`) in absolute value, since
  `period_other_result` closes the decomposition up to `Decimal` rounding.

A residual under the currency's minor unit prints as `0` (`monetary_residuals_zeroed`), so `reconciled` true beside
`0` is normal.

## 💯 Ratio Field Names

The generic compact renderer prints ratio fields under public names. `PUBLIC_RATIO_FIELD_NAMES`, applied by
`genericFieldName()` to SUMMARY rows and table columns, turns `portfolio_weight_ratio` into `portfolio_weight_percent`,
`coverage_ratio` into `coverage_percent`, and so on.

- **Field references.** A value that references a payload field goes through the same map, so it names the column as
  the prompt shows it. These are the keys in `FIELD_REFERENCE_KEYS`: a `field` leaf, as in `asset.position_scope`
  `portfolio_role.unavailable[].field`, or an item of `missing_fields`, as in `coverage.omitted[].missing_fields`.
- **Free text** such as `reason` is never rewritten, and the backend payload keeps the canonical codes.

The conversion is an allow-list, not a suffix rule:

- a `*_ratio` field becomes a percentage only when `NORMALIZED_RATIO_FIELDS` names it, with its public name in
  `PUBLIC_RATIO_FIELD_NAMES`;
- when it may leave 0–100 %, it also needs its entry in `SIGNED_NORMALIZED_RATIO_FIELDS` or
  `UNBOUNDED_NORMALIZED_RATIO_FIELDS`;
- a new ratio that is in none of them prints as a raw decimal under its `_ratio` name.

A field that is not a share (the diversification ratio of the [Risk Evidence](risk_evidence.md#risk-evidence), a
multiple of at least 1) is named without `_ratio` on purpose.

!!! example "A ratio in the prompt"

    The payload has `portfolio_weight_ratio: 0.25`. The prompt column is `portfolio_weight_percent` and the cell shows
    25 %. A new field `example_ratio: 0.25`, not yet in the allow-list, prints as `example_ratio` with the raw `0.25`.

## 🧭 Localized Additional Data Guidance {: #localized-additional-data-guidance }

For Request Analysis prompts, the frontend renders only the catalog suggestions declared by that Analysis and not
already present in the manifest. Each block contains:

- localized public dataset label and description;
- localized reason;
- localized LibreFolio UI path;
- recommended period and detail;
- required/optional status;
- no internal dataset ID.

The renderer does not decide which financial or technical data is useful; it only presents the backend contract.
