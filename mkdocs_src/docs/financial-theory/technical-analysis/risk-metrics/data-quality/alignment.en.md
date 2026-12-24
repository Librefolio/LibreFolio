# 🧮 Shared Calendar and Coverage

An analysis that spans several holdings — a correlation matrix, a risk-contribution breakdown — is computed on a
**single shared calendar**. Building that calendar is where missing data turns into a visible cost; the coverage ratios
then say how much of what could have been observed actually was.

---

## 🧮 Alignment: What Missing Data Actually Costs {: #alignment-what-missing-data-actually-costs }

1. **Candidates.** A date is a candidate if at least one holding had a fresh quote on it; a
   [stored carry](freshness.md#stored-carries) does not count. The candidates are the union of the holdings' quote
   calendars over the requested window.
2. **Every holding valued.** A candidate enters the analysis only if **every** holding could be valued on it. A price
   or an exchange rate carried forward from an earlier date counts, with no age limit, so in practice the test fails
   only before a holding's first usable price, or where its conversion into the target currency could not be resolved.
3. **The baseline.** The baseline is the last date before the requested start on which all holdings were valuable. If
   there is none, the analysis starts inside the window, on the first date on which every holding can be valued, and
   the holdings responsible for the late start are named.

```mermaid
flowchart LR
    Q{"Any holding<br/>quoted that day?"} -->|no| X["not a candidate"]
    Q -->|yes| V{"Every holding<br/>valued?"}
    V -->|yes| K["an observation"]
    V -->|no, before the calendar starts| S["late start:<br/>window shorter"]
    V -->|no, after it started| I["incomplete date:<br/>result partial"]
```

The consequence is worth stating plainly: **one holding that starts late shortens the window for everyone**. A gap
inside a history shortens nothing, because the missing price or exchange rate is held over. Nothing is interpolated:
a held-over value is the last one known.

!!! example "A holding listed in March"

    You analyse a fund quoted since January together with a share listed on 1 March. Every date before 1 March fails
    step 2, so the shared calendar starts there for both: two months of the fund's history are not used.

A holding is never partially included: either the date works for all of them or it is not an observation. The two
ways of losing a date are reported differently:

- **A late start** does not make the result `partial`. The dates it costs are not listed as incomplete; the report
  names the holdings responsible in its `short_history` entries, and the loss shows in the observation count and in
  the shared calendar's coverage below.
- **A date lost after the calendar has started** is listed as incomplete, and it makes the result `partial`.

A held-over value past the [staleness threshold](freshness.md#staleness-threshold) is a matter for the
`carried_forward` status, not for the length of the window. A younger one does not degrade the status, but every
held-over price, whatever its age, counts against the freshness measure below.

---

## 📏 Coverage {: #coverage }

Several different ratios go by the name *coverage*. They share no denominator, and they do not all measure the same
kind of thing: two of them count observations, the third counts holdings and contains no observation at all.

| Question | The ratio | What a low value points to |
|---|---|---|
| **How much did the shared calendar cost?** | Of the candidate dates, the share on which every holding could be valued | A holding whose history begins well after the requested start, or conversions that could not be resolved — rarely gaps, since gaps are carried forward |
| **How much of the data is genuinely fresh?** | Across holdings × observations, the share of points whose price was quoted on that date rather than held over | Held-over prices of any age |
| **How much of the portfolio could be classified?** | Of the holdings in scope, the share whose sector or geography is known instead of falling into `Other` | Missing asset metadata: no price or date enters it. A [hypothetical shock](../hypothetical-shock.md) reports this ratio |

The freshness ratio uses a stricter bar than the `carried_forward` status: every held-over price counts against it,
however young, where the status counts only those past the staleness threshold. It also counts prices only: a fresh
quote converted with a carried-forward exchange rate still counts as fresh, because carried-forward conversions are a
signal of their own.

So a freshness below 100% does not by itself mean `carried_forward`, and a freshness of 100% does not by itself rule
it out — nor, therefore, a `partial` result.

### 🗓️ The Denominator Depends on the Path {: #the-denominator-depends-on-the-path }

For an analysis built from instrument quotes, the density denominator is the candidate quote dates. A lower figure
there points to dates the shared calendar actually lost — a late start, or a conversion that could not be resolved —
never to a closed market:

- a date on which nothing was quoted, or on which the only prices stored were carries, is not a candidate;
- on a date on which only some holdings were quoted, the others are carried forward and still valued, so the closure
  shows in the freshness measure instead.

For a portfolio series it is the portfolio's **observation days**. The analysis reads the portfolio's own
[time-weighted return](../../performance-metrics/portfolio-engine/twrr.md) only on the days on which at least one
asset held that day had a quote of its own, and chain-links the return of every other day into the next one.
What moves the value after the last of those days, such as a sale or an exchange rate, counts on the day of the last such
move.

The denominator counts those days across the span — or every calendar day spanned, if no asset held had a quote of its
own. In a stretch in cash, or in assets not quoted yet or not quoted any more for over a week, the days on which an
asset you held in the period was quoted count: the portfolio stood still while the market was open.

On a portfolio series that figure is high by construction. The portfolio history has a point for every calendar day,
carrying the last known value forward where nothing was quoted, so the figure certifies nothing about the prices behind
it.

The question *were these prices quoted or carried forward?* is answered by the freshness measure, not by the figure a
result carries under the name *coverage*.

!!! warning "A coverage with nothing observed is a classification ratio"

    When a result reports `n_observations = 0` and `calendar_days = 0` next to a non-zero coverage, that coverage is
    not about data density: nothing was observed. It is reporting how much of the portfolio was classified.

    The two call for different actions. A coverage of 80% read as density says *a fifth of the prices are missing*;
    as classification it says *a fifth of the sector or geography labels are missing* — a gap in asset metadata, not
    in market data.

See [Observed Annualization](../observed-annualization.md) for how the span and the observation count also produce
the annualization factor.
