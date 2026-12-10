# 🗜️ Sampled Conversions {: #convert-sampling }

A card of the FX list draws a few hundred points at most. `POST /api/v1/fx/currencies/convert` can answer a conversion
with the results of one day a week or a month instead of every day, with the rule of the asset price query
([Sampled Price Series](../../assets/architecture/sampling.md#price-query-sampling)).

## 📝 The fields

`FXConversionRequest` (`backend/app/schemas/fx.py`) takes:

| Field | Value |
|:------|:------|
| `key` | The conversion's name, for `sample_like` |
| `max_points` | 1 … 10,000: the most points the plot takes |
| `resolution` | `daily`, `weekly` or `monthly` |
| `sample_like` | The `key` of another conversion whose step this one takes |

At most one of `max_points`, `resolution` and `sample_like`, none of them with `annotation_requests`. `key` and
`sample_like` take 1 to 64 characters among ASCII letters, digits, `_`, `.`, `:` and `-` (`SAMPLE_KEY_PATTERN`).

## 📐 The step

`plan_conversion_samples()` (`backend/app/services/fx/sampling.py`) plans the steps.

- **The first day F.** A conversion's fill starts on the first day of its cut range that converts: the range's start
  when a rate precedes it, else the pair's first rate in the range.
- **With `max_points`**, the step is `choose_resolution(F, end, max_points)`: the finest of daily, weekly (ISO,
  Monday to Sunday) and monthly whose count fits, monthly the floor. **With `resolution`**, the one asked.
- **A `sample_like` follower** takes the step of the conversion it names, on that conversion's own fill (on its own
  fill when the named one has none), from the later of the two first days.
- **The dates** are `sample_dates()`: the last day of each bucket, the last one cut at the range's end.

## 📤 The answer

- **`results`.** The conversion is still computed day by day, since its signals and the day budget need every day. A
  weekly or monthly one keeps only the daily results on its dates, each unchanged (amount, rate, backward fill). A
  daily one answers every day, a follower from its later first day. Every result carries `request_index`, the
  position of its conversion in the request.
- **`samples`.** One `FXConversionSample` per conversion, in request order: its `resolution` (`daily` by default)
  and, weekly or monthly, `sample_bounds` (`FXSampleBounds`). These are the daily results on F (`first`, the base of a
  card's percentage view and of its line's colour) and on the end (`last`).
- **Nothing to fill.** A conversion with nothing to fill answers no result and a daily step.

## ⚠️ References and signals

- **References.** `resolve_sample_references()` checks every `sample_like` before anything runs. A fault is the price
  query's 422 `{"code": "sample_reference", "reason", "item", "key", "message"}`, `reason` one of `unknown_key`,
  `duplicate_key`, `chained`, `range_mismatch`.
- **Signals.** Computed every day, as without the fields. On a weekly or monthly conversion each series is then
  reduced onto its dates by its output's `aggregation_profile`, and the series of one signal aligned, through
  `sample_signal_result()` (`backend/app/services/signals/sampling.py`), the function the price query uses too.
- **Calendar rolling return.** `ASSET_CALENDAR_ROLLING_RETURN` is offered in the FX domain: its points are the
  elements themselves (`last_with_range`), with their provenance.
- **Budget.** A sampled conversion costs the days of its fill, as the daily one does
  ([request limits](conversion.md#convert-request-limits)).

!!! example "A card and a compared pair"

    A card asks EUR→USD over 10 years with `key: "fx:eur-usd"` and `max_points: 300`. Ten years of days or weeks
    exceed 300, so the step is monthly: about 120 results. A compared pair asks GBP→USD with
    `sample_like: "fx:eur-usd"` and gets the same monthly dates, from the later of the two first days.

## 🌐 Who sends them

The FX list's cards in the rolling-return view send these fields (`frontend/src/lib/utils/reducedFxQuery.ts`): each
card asks one conversion of 1 unit with the calendar rolling return as its signal, named `fx:<slug>`, with the
`max_points` its plot takes. Each FX pair compared on the card asks its own return `sample_like` the card. The page
reads only their signals, never their rates.

## 🧪 Tests

`backend/test_scripts/test_api/test_fx_convert_sampling.py` (`./dev.py test api fx-convert-sampling`, isolation
pure: the handler in process, `convert_bulk()` replaced by a double).
