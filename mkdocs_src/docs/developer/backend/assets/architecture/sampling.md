# 🗜️ Sampled Price Series {: #price-query-sampling }

A card's compact chart (`LineChart` with `compact`, through `PriceChartCompact.svelte`) keeps the daily points while
they are at most 1.3 per pixel of its plot, else the last point of each ISO week while those fit, else the last point of
each calendar month (`chooseStaticResolution()` in `frontend/src/lib/components/charts/LineChart.svelte`, on the buckets
of `mapDateToBucket()` and `aggregateLineSeries()` in `timeSeriesAggregation.ts`).

An item of `POST /assets/prices/query` can ask for that sample instead of its whole daily fill, so the backend reads and
sends only the points the card draws.

## 📝 The fields

Four optional fields of `FAPriceQueryItem` (`backend/app/schemas/prices.py`):

| Field | What the item asks |
|---|---|
| `max_points` | 1 to 10,000, the most points the chart's plot takes: the backend chooses the step on the item's own fill |
| `resolution` | A step, `daily`, `weekly` or `monthly`, whatever the fill's length |
| `sample_like` | The step and buckets of the item of the request whose `key` it gives |
| `key` | A name for the item, unique in the request, for another item's `sample_like`; it changes nothing in its own answer. `key` and `sample_like` take 1 to 64 characters among ASCII letters, digits, `_`, `.`, `:` and `-` (`SAMPLE_KEY_PATTERN`) |

The model validator `validate_sampling()` refuses, with a 422 before the handler runs:

- two of `max_points`, `resolution` and `sample_like` together;
- any of them with `annotation_requests` or `include_events: true`, which need every day.

`signals`, `target_currency` and `include_price` stay allowed.

## 📐 The step

The rule is pure, in `backend/app/services/assets/price_sampling.py`; `_plan_samples()` in `price_query.py` applies it
once the [ceiling](price-query.md#price-query-range-ceiling) has cut the range.

- **The first day F.** The range's start when a stored row precedes it (the fill's seed), else the asset's first row in
  the range.
- **With `max_points`**, `choose_resolution()` takes the finest of daily, weekly and monthly whose count over F … end
  fits (`fill_counts()`: the days, ISO weeks and calendar months the fill touches). Monthly is the floor and may exceed
  it.
- **With `resolution`**, the step asked.
- A daily step gives the ordinary daily fill, without the sampling fields. An item with no seed and no row in the range
  gets an empty series.

!!! example "A card 300 pixels wide"

    The plot takes 390 points (300 × 1.3). Five years of daily prices are about 1,826 days: too many. The same years are
    about 261 ISO weeks: they fit, so the card gets one point a week.

## 📍 The points and the answer

A weekly or monthly series holds the dates of `sample_dates()`: the last day of each ISO week (Monday to Sunday) or
calendar month (`bucket_of()`), from F's bucket to the end's, the last bucket cut at the range end.

- Each point is the one the daily fill has on that date (`_fill_point()`, shared with the
  [observed series](price-query.md#price-query-observation)): the last stored row on or before it, with its
  `backward_fill_info`.
- F is a sample date only when it closes its bucket or is the end.
- With `target_currency`, `series_points()` converts the sample and the point on F, each on its own date.

`FAPriceQueryResult.resolution` is always present: the step of `prices`, `daily` by default. A weekly or monthly result
also carries `sample_bounds` (`FAPriceSampleBounds`): `first`, the fill's point on F, and `last`, its point on the range
end, also the last point of `prices`.

- A daily result, empty or not, has no `sample_bounds`; `include_price: false` gives neither points nor bounds.
- A **placeholder** (below) still says its step in `resolution`.
- In the OpenAPI document, the description of `FAPricePoint` has single quotes where its docstring has backticks
  (`_description_without_backticks()`): openapi-zod-client writes it into a template literal, which a backtick would
  close.

## 🔗 `sample_like`

`sample_like` puts an item on the buckets of another item of the request, as a comparison drawn on a card needs.

- The follower takes the step of the item it names, chosen on that item's own fill (daily when it has neither
  `max_points` nor `resolution`).
- It starts from the later of the two first days: its points are its own fill's on the bucket dates from that day's
  bucket on, and `sample_bounds.first` is its point on that day.
- When the named item has nothing to fill, the follower is sampled on its own fill by that item's `max_points` or
  `resolution`.

`resolve_sample_references()` checks every reference on the whole request, before the ceiling cut and any read, and
refuses at the first fault. The route turns `SampleReferenceError` into a 422
`{"code": "sample_reference", "reason", "item", "key", "message"}` (`sample_reference_detail()`), `item` the position of
the item at fault and `key` its own `key`:

| `reason` | The item at fault |
|---|---|
| `unknown_key` | Gives in `sample_like` a key no item carries |
| `duplicate_key` | Carries a `key` an earlier item carries |
| `chained` | Names an item that has a `sample_like` itself, itself included: one level only, so no cycle |
| `range_mismatch` | Names an item with another `date_range`, an absent `end` counting as its `start` (`DateRangeModel`'s single day) |

## 📚 The reads

Weekly and monthly items without `signals` stay out of the day-by-day read.

1. `_plan_samples()` reads only the seed and the first row in the range of each asset, and, for a follower that starts
   later, its last row on or before that day. The sample dates are then known, and counted against the
   [day budget](price-query.md#item-days) (the points plus two for `sample_bounds`) before any bucket row is read.
2. `_read_samples()` reads the points. An asset another item already loads whole on a range that holds the sampled one
   (a daily item, a signal's comparison series) is sampled from those rows.
3. The others are read by one statement per range and step for every asset of the group (`_bucket_last_rows()`): SQLite
   groups by asset and ISO week or month and, through its bare-column rule for `max()`, returns the last row of each
   bucket. No daily fill is built.

**Placeholders.** An item with `max_points`, `resolution` or `sample_like`, no `signals` and `include_price: false` only
gives its step (`placeholders` in `get_prices_bulk()`). `_plan_samples()` still plans it, and a `sample_like` naming it
takes its step and first day; but no price row is read for it past its plan, and it counts nothing against the budget.
So a card's comparison can send the card's item without its prices, beside the target that follows it.

## 📈 Signals on a sample

An item with a sampling field and `signals` is read day by day: its fill starts at the signals' warm-up, its signals are
computed, and it counts the days of that fill (comparison series included), not its points. It is neither a bucket read
nor a placeholder, even with `include_price: false`; `get_prices_bulk()` holds it in `signal_samples`, out of `sample_plans` and `placeholders`.

Once the result is cut to the range, a weekly or monthly plan reduces it in memory (`_reduce_signal_sample()`); a daily
plan, or nothing to fill, answers as without the field.

- `prices` are the daily answer's points on the plan's dates; `sample_bounds` and `resolution` as without signals.
- With `include_price: false`, `prices` stay empty, `sample_bounds` is `None`, and the step is still said.
- A follower is reduced on its own plan, from the later first day: its signal points before that day's bucket are
  dropped.

### ✂️ How a signal series is reduced

`sample_signal_series(series, profile, resolution, render_dates)` (`backend/app/services/signals/aggregation.py`, the
module of the [`aggregation_profile` rule](../../../architecture/patterns/signal_plugin_guide/contract.md#plugin-contract))
reduces each series. `render_dates` are the plan's dates; the profile is that of the output spec the series' `key`
names, read from the plugin class in `SignalPluginRegistry` (`sample_signal_result()` in `signals/sampling.py`, as AI
Export reads it). A series no output spec describes stays daily, with a warning; none exists today.

The function is pure and reproduces the browser's `downsampleRenderedSignal()` (`timeSeriesAggregation.ts`), after
`backendRenderer.ts` (`frontend/src/lib/features/signals/`) splits a line or area into runs at points without a value.

- **Daily**: the series itself.
- **Line and area**, one run at a time: a bucket's representative is the element itself (`select_point()`) re-dated at
  the bucket's price date, so `ASSET_CALENDAR_ROLLING_RETURN` (`last_with_range`) keeps its `provenance`. Between two
  runs a gap marker (value `None`) stands on the day after the first run's last representative, when that day comes
  before the next run.
- **Bar**: points without a value are dropped; each bucket keeps one representative.
- **Band** (`band_envelope`): complete points only; each bucket keeps the lowest `lower`, the last `middle`, the highest
  `upper`.

A point whose bucket has no price date (before the plan's first bucket) is dropped. A profile that does not fit the
series' kind raises `ValueError`, the series unchanged.

### 🧷 Series on the same dates

A `SignalResult` wants the series of one signal on identical dates. Reduced alone they may differ: a warm-up that ends
inside the range (ADX's `plus_di` and `minus_di` are valued before `adx`), or a gap only one series has.

`align_signal_series()` gives every reduced series of a signal the union of the dates the reductions left, with a point
without a value (`value: null`; a band: `lower`, `middle`, `upper` null) where a series has none. `sample_signal_result()`
aligns only the series it reduced (`_align_reduced()`). The browser draws leading and trailing points without a value as
nothing, so a series is drawn as before alignment, except in residue R5 below.

**The step is the answer's.** `resolution` says the item's step; a client never deduces it from the density of a signal
series. A series comes back daily inside a weekly or monthly answer when no output spec describes it or the reduction
keeps no point; it is then not aligned.

**What the browser adds.** A reduced point carries its bucket's price date and, for the calendar rolling return, its
`provenance`. The browser, reducing a daily series itself, also adds the representative's real day and the bucket's day
count. A card that needs either reads the daily series.

### ⚠️ Accepted residues

Five cases where the reduction is not the browser's to the point:

| | Case |
|---|---|
| R1 | Where two runs meet in a bucket, the reduction shows the later run's point; the browser draws two |
| R2 | A line with styled value regions is split by style in the browser on the reduced points, where daily points are split before reduction |
| R3 | Two runs on consecutive days at the very end of the range get no marker: there is no day between them |
| R4 | Past `MAX_LINE_RUNS` (30) runs the browser joins the gaps of an unstyled line, and counts the reduced runs, not the daily ones |
| R5 | A gap marker of one series is a date the others have no point on: aligned, they get a point without a value there, which ends a run of theirs |

R1 and R3 are cases of the shared table with `browser_parity: false`, each with a note; R5 is a `series_sets` entry with
`browser_parity: false`. R2 and R4 follow from the browser's own rendering and are not in the table.

## 🖥️ The web app {: #the-web-app }

The grid of the Assets list sends these fields.

- **Each card** sends its own item with `key` `asset:<id>` and the `max_points` its measured plot takes
  (`compactMaxPoints(plotWidthPx)` in `timeSeriesAggregation.ts`: the width at 1.3 points per pixel).
- **Each comparison target** is an item `sample_like` that key, on the same range, so it comes on the card's buckets
  (`buildReducedQuery()` in `utils/reducedPriceQuery.ts`).
- **Batches**: `bulkBatches.ts` cuts the request between cards, never between a card and its targets: a `sample_like`
  whose named item is in another request is refused (422 `sample_reference`).
- **Cache**: answers go to the reduced price cache (`features/assets/reducedPriceCache.ts`), beside the daily one. An
  entry answers a width only if the step that width asks, from the entry's own counts of days and weeks
  (`stepForMaxPoints()`), is the entry's; otherwise the card is read again (`cardsOfAnotherStep()`). A weekly sample is
  never re-aggregated into months nor turned back into days.
- **Drawing**: the chart draws `prices` as they are. The percentage view, the line's colour and a comparison's base read
  `sample_bounds.first` (`derived.base`), the point on the fill's first day, not `prices[0]`.

`POST /fx/currencies/convert` takes the same fields ([Sampled conversions](../../fx/architecture/sampling.md#convert-sampling)).

## 🧪 Tests

- **The step rule**: `frontend/src/lib/components/charts/__tests__/compactDensityCases.json` holds cases of the chart's
  rule at 1.3 points per pixel (first day, end, plot width, days, weeks, `max_points`, step).
  `test_price_query_sampling.py` checks `fill_counts()` and `choose_resolution()` against every case;
  `compactDensity.test.ts` ties `compactMaxPoints()`, `fillCounts()` and the step to it.
- **The backend**: `test_price_query_sampling.py` (`./dev.py test services price-query-sampling`, pure: a private SQLite
  file) pins the rule, buckets, references, budget, reads, and the signals on a sample with five real plugins.
- **The route**: `test_assets_prices.py` (`./dev.py test api assets-price`) checks the 422s, the OpenAPI document, the
  sampled answers, and an SMA reduced on a monthly and a weekly sample.
- **Signal reduction**: `test_signal_aggregation.py` (`./dev.py test services signal-aggregation`) pins
  `sample_signal_series()` on every case of `backend/test_scripts/fixtures/signals/signal_sampling_cases.v1.json`, and
  `align_signal_series()` on its `series_sets`. `frontend/src/lib/components/charts/__tests__/timeSeriesAggregation.test.ts`
  (Vitest) draws its `browser_parity` cases through `downsampleRenderedSignal()`, so the two reductions are tied, as
  `aggregation_profiles.v1.json` ties the per-bucket rule.
