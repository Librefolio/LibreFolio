# 🧩 Holdings Without Enough History {: #holdings-without-enough-history }

An episode from 2008 cannot be replayed on a fund launched in 2019: there are no returns to apply. The analysis
neither fills the gap with an assumption nor stops: it **leaves the holding out** and replays the others.

Each holding is judged on its own quotes, not on the shared calendar. It takes part only if it is priced at both ends
of the window, give or take the seven calendar days of the
[staleness threshold](../data-quality/freshness.md#staleness-threshold):

- **at the start**, a quote in the seven days before the window begins — or, for a history that begins inside the
  window, a first quote no more than seven days after the window begins;
- **at the end**, a last quote no more than seven days before the window ends.

The test runs before the return series are prepared, and the order matters. The replayed series share one calendar
(see [Limitations](index.md#limitations)): a holding that starts late, kept in, would move the start of that calendar
and shorten the replay of every other holding to fit its own.

---

## 🏷️ Why a Holding Is Left Out {: #why-a-holding-is-left-out }

Every holding left out carries exactly one reason:

| Reason | What the holding's quotes show |
|---|---|
| No prices in the period | No quote inside the window, and none in the seven days before it begins. |
| First quoted after the period began | Its history begins inside the window, more than seven days after the start. |
| No recent price when the period began | It was quoted before the window, but not in the seven days before it begins — a gap in an older history, or a sparse rhythm such as a monthly NAV. |
| No recent price at the end of the period | No price in the last seven days of the window. Quotes are read only up to the window's end, so a gap and a delisting look the same there and share this reason. |
| No exchange rate to your currency | No exchange rate from its currency into the currency the analysis is stated in. |
| A price of zero in the period | A quote inside the window, or the one it starts from, is zero: no return can be computed from it. |
| Left out by you | The reader left it out by hand, where that is possible — see [Proxies](#proxies). |

---

## ⚖️ What Takes Its Place {: #what-takes-its-place }

What becomes of a holding left out depends on whether the replay has weights.

**On a portfolio** — the Risk tab of the Dashboard or of a broker's page — the holding leaves the replay, but its
weight does not. The excluded weight is added to the cash share $c$: it is replayed as **earning exactly zero** for the
whole episode.

That zero belongs to the total, not to the holding. The holding gets no return of its own, and the per-holding returns
list only the holdings that were replayed: a zero among them would state a return that nobody measured.

!!! warning "A holding left out is held flat"

    Leaving a holding out does not make the portfolio smaller; it makes that fraction of the portfolio flat. In an
    episode where everything fell, a 10% position held flat is an implicit claim that it would have been the best thing
    you owned.

    The engine applies it on its own, which is why the result names every holding it left out, with its reason and its
    share of the value.

**On a selection of assets without weights** — the [Correlation tab](../../../../user/assets/correlation/index.md) of the
Assets page — there is no cash share to hold anything.

The asset is simply omitted: it gets no return at all, not a return of zero. A selection has no composition to add up,
so the per-asset returns of the assets replayed are the whole answer.

---

## 🔎 What the Result Shows {: #what-the-result-shows }

On those three tabs, the replay says what it left out before the figures it reports.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="What if…? on the Correlation tab after Run replay: the box of assets left out, as badges grouped by reason, with the common-period button, above the table of the assets replayed, with Return and Effect" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **More than half of the portfolio's value left out**: a warning above everything else states the share the result
  still covers. Past that point the total speaks for a minority of the portfolio, with the rest held flat beside it.
- **At least one holding left out**: a box above the total and the table lists them, grouped by reason. On a portfolio
  each carries its share of the value, under a line stating how much of the value counts as cash at zero return. The
  [common period](#the-common-period), when there is one, is offered in the same box.
- **Every holding left out**: no figure. The result says there is **nothing to replay**, and lists the reasons.

The table lists only the holdings that were **replayed**, worst first; a click on a column title sorts by it.

| Column | What it holds |
|---|---|
| **Weight** | Its weight in today's composition (portfolio only) |
| **Return** | Its own return over the period |
| **Contribution** | The weight times that return: the contributions add up to the total (portfolio only) |
| **Impact** | The amount gained or lost (portfolio only) |
| **Effect** | A bar from a zero line in the middle — losses to the left in red, gains to the right in green — on one scale shared by every row, the largest magnitude reaching the edge: the contribution on a portfolio, the return on a selection. Drag the edge of its title to widen it |

A column with nothing to show is left out, not filled with dashes: a selection of assets has no weights, contributions
or money, so its table shows just **Return** and **Effect**. A holding left out has
[no return of its own](#what-takes-its-place), so it gets no row, not a row at zero.

---

## 📆 The Common Period {: #the-common-period }

When the window's edges are what left holdings out — a late start, a gap before the window, no recent price at its
end — the analysis proposes the part of the window in which they are priced as well:

- it **begins** the day after the latest first quote, inside the window, of a holding without a price at the start,
  so that this quote becomes its starting price;
- it **ends** at the earliest last quote of a holding without a recent price at the end.

Before it is offered, a second reading of the quotes over that shorter window confirms it: every holding it brings
back, and every holding the window already covered, must be priced at both of its ends, or nothing is proposed.

A holding left out for having no prices in the window, or no exchange rate, is never part of it: no shorter window
would bring it back.

!!! example "A loan first quoted in January"

    You replay 9 November 2025 to 9 November 2026, and a loan's first quote is on 8 January 2026. The proposal is
    *Replay from 9 January 2026 to 9 November 2026*: the loan's first quote becomes its starting price, and it comes
    back.

On those tabs, the proposal is a button inside the box of what was left out: it shows its dates and how many holdings
it brings back, and one click replays it — also when nothing at all could be replayed over the original window.

!!! info "A common period inside a built-in crisis"

    When the replay ran over one of the built-in crises and the proposal is shorter, it is marked as covering only part
    of the crisis. You get the holdings back, but whatever the market did outside that stretch is left out of the
    answer.

    Choosing **No preset**, a quick range or a date of your own sets the crisis aside: the next replay is of a period,
    and carries no such mark.

---

## 🎭 Proxies {: #proxies }

A proxy lets another asset's return series stand in for a holding without the history. The backend accepts a proxy for
a holding, or its exclusion, as parameters of the request; no replay in the app sends either, on the three tabs above
or on the **Risk & Scenarios** tab of an asset's detail page.

A proxied holding is replayed on its proxy's returns instead of being left out. A proxy with no usable returns over the
window is refused as an invalid choice, never quietly dropped.

!!! warning "A proxy is a choice, not a fact"

    A proxied result no longer says what would have happened to that position; it says what would have happened **if
    that position had behaved like its substitute** over that episode.

    That condition is part of the answer: a broad index proxying a concentrated holding will understate how that
    holding would have moved, and no part of the arithmetic can detect the mismatch. The result records which holdings
    were proxied.
