# ⏳ Fresh and Held-Over Prices

A price or an exchange rate held over from an earlier date is ordinary: weekends, holidays and instruments quoted on
their own market calendars leave gaps all the time. This page says when a held-over value starts to count against a
figure, and which stored prices are held-over values in disguise.

---

## ⏳ The Staleness Threshold {: #staleness-threshold }

A held-over value becomes **stale** once it is more than **seven calendar days** older than the date it stands in for.
Only a stale one counts against the per-asset series of an analysis: it is recorded as a carried-forward price or FX
point, and a single one is enough for `carried_forward`.

A younger one degrades nothing, but it is not invisible. A held-over price still gives a period return of zero, and
that return enters the sample (see [Limitations](index.md#limitations)). The threshold decides what counts as an
imperfection, not how many imperfections are tolerable.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="The correlation laboratory of the Assets page with five assets selected: a notice says some results are partial because prices are older than 7 days for one asset, RE Loan Roma, and lists the measurements affected — bad day, bad month, per-asset drawdowns, per-asset risk and return, per-asset risk KPIs" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Seven calendar days is the project's single staleness threshold. The
[correlation laboratory](../../../../user/assets/correlation/index.md) of the Assets page and the historical replay judge
the age of a price by the same seven days, and the warnings that report stale prices or exchange rates quote it, as
the notice above does for one asset.

---

## 🔁 Stored Carries {: #stored-carries }

Not every held-over price arrives as a gap. Some sources deliver a row for every calendar day, repeating the last close
on the days their market is closed: justETF, for one, repeats Friday's close on Saturday and Sunday. Read as quotes,
those rows would add a return of zero that no market produced.

So a stored price is a **carry**, not a quote, when both of these hold:

- it is dated on a Saturday or a Sunday, or on a weekday that is a holiday on at least one of the main exchanges — the
  union of the calendars QuantLib provides for TARGET, Borsa Italiana, Xetra, Euronext Paris, the London Stock
  Exchange, Switzerland and the NYSE;
- its close, in the asset's own currency, is **exactly** the close of the row before it, with no tolerance.

Three kinds of row stay quotes:

- the first price of a series, which has no row before it;
- an unchanged price on an ordinary weekday, because a flat day of a bond or a money-market fund is real;
- a price that moved on a weekend or a holiday, as a crypto-asset's does.

!!! example "A weekend in a justETF series"

    The source stores 100.00 on Friday, 100.00 on Saturday, 100.00 on Sunday and 101.00 on Monday. Saturday and
    Sunday repeat Friday exactly, on a weekend: both are carries. Monday moved, so it is a quote, and its return is
    +1.00% over Friday.

The union of the exchanges is safe because the rule also demands the exact repeat. An instrument that traded while
another exchange was closed has almost always moved, and a price that moved stays a quote. At worst, a genuinely flat
day on such a date is read as a carry.

??? info "When the holiday table is missing"

    The holiday table is built when the server starts. If it could not be built, weekends alone apply until a later
    attempt succeeds.

### 🧾 What a Carry Changes {: #what-a-carry-changes }

A carry is the last genuine quote held over, dated from that quote: over an ordinary weekend it is a day or two old,
well inside the staleness threshold. Its date is not a quote date of the asset, so it adds:

- no candidate to the [shared calendar](alignment.md#alignment-what-missing-data-actually-costs);
- no observation day to a portfolio's return series (see [Coverage](alignment.md#coverage));
- nothing to the quotes that decide whether an asset can take part in an analysis of a set of assets — at least 20 in
  the period, the fewest the statistical analytics accept;
- nothing to a [historical replay](../historical-replay/index.md), which needs the asset priced at both ends of its
  window.

Where another asset's quote puts the date on a shared calendar anyway, the asset is valued there at its last genuine
quote. That point counts as held over in the freshness measure under [Coverage](alignment.md#coverage).
