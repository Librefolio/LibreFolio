# ⏮️ Historical Replay

Historical replay applies the movements of a real past episode to the portfolio as it is composed today, asking what
that same episode would do now.

It is the question *what would 2008 do to me?* answered arithmetically rather than by recollection. The value of the
answer depends entirely on understanding [whose portfolio](#whose-portfolio-is-being-replayed) is being put through
that episode. A holding too young for the episode is left out: see
[Holdings Without Enough History](missing-history.md).

---

## 🔢 How the Replay Is Computed {: #how-the-replay-is-computed }

You choose an episode — a date range — and the analysis takes the actual returns of each holding over that range.
Each asset is given one unit of wealth at the start and compounds on its own:

$$
W_i(t) = W_i(t-1) \cdot \left(1 + r_i(t)\right), \qquad W_i(0) = 1
$$

Portfolio wealth at each step is the weighted sum of those asset wealth indices, plus the cash share:

$$
W_p(t) = c + \sum_i w_i \, W_i(t)
$$

and the portfolio return for the period is the change in that wealth:

$$
r_p(t) = \frac{W_p(t)}{W_p(t-1)} - 1
$$

The cash share $c$ defaults to whatever the asset weights leave over, $c = 1 - \sum_i w_i$, and the weights plus cash
are required to sum to $1$. All series must run on one common calendar; returns below $-100\%$ and negative weights are
refused.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="The Dashboard's What if…? block after a historical replay of the Global Financial Crisis preset: a box of one asset left out for having no exchange rate, its share of the value counted as cash at zero return; the total return and amount; and the table of the assets replayed with weight, return, contribution, impact and effect" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

On screen, each holding's **Contribution** is its weight times its own return over the episode, and the contributions
add up to the total: with no rebalancing, $W_p(T) - 1 = \sum_i w_i \, (W_i(T) - 1)$.

---

## 🧭 Nothing Is Rebalanced {: #nothing-is-rebalanced }

The weights $w_i$ multiply asset wealth indices that grow apart. Only the **starting** weights are imposed: from the
second period onward, the effective composition is whatever compounding has made it.

That is deliberate, and it is the meaning of *buy and hold*. Over a crash, the assets that fall hardest shrink as a
share of the portfolio on their own — no rule sells them, and no rule tops them back up. A rebalanced replay would buy
into what has fallen, and report a different outcome for the same episode.

!!! example "Two holdings through a crash"

    50% in a share that falls 40% and 50% in a bond that rises 10%. After the episode the share is worth 0.30 and the
    bond 0.55: the total is −15%, and the share now weighs $0.30 / 0.85 \approx 35\%$ of the portfolio without any
    sale.

!!! info "Cash earns exactly zero"

    The cash share contributes a constant to portfolio wealth in every period. Through a crash, cash holds its value
    and makes the replayed loss shallower than the invested holdings alone would suggest.

    Over a long or inflationary stretch, a zero nominal return is a real loss that the replay does not show, because
    the replay is stated in nominal terms.

---

## ❓ Whose Portfolio Is Being Replayed {: #whose-portfolio-is-being-replayed }

This is the point on which the result is most often misread.

!!! warning "This is not how your portfolio performed"

    The replay projects **today's** holdings backwards. It answers *how would the portfolio I hold now have fared in
    that episode?* — not *how did I fare?* The two coincide only if the composition never changed.

    Actual past performance is a matter of record and is reported elsewhere; this figure is a hypothetical about a
    composition that, in many cases, did not exist on those dates.

There is a second, quieter consequence. The portfolio held today is the one that **survived** every decision taken
since: positions sold because they went badly are not in it.

Projecting it backwards carries that selection along, so a replay of a bad episode can look more comfortable than the
episode was. The arithmetic is right; it is applied to holdings chosen with the benefit of everything that happened
afterwards.

---

## 💡 Interpretation {: #interpretation }

The replay produces a compounded return for the episode, and underneath it a return for each holding it replayed.
Read them as a **conditional statement**: *this composition, through those specific dates, with no rebalancing, cash
flat — and flat with it every holding the engine [left out](missing-history.md#what-takes-its-place) — and a proxy
only where one was chosen*.

On a selection of assets there is no composition to compound and nothing is held flat: the per-asset returns stand
alone, for the assets that could be replayed.

Its strength is that every number in it happened: the drawdown path, the clustering of bad days and the speed of the
recovery are the ones the market delivered, which a distributional summary cannot reproduce. Its weakness is the
mirror image: it is **one** episode, and the next stress will not be a copy of it.

A replay is therefore not a forecast and not a probability. It is a measurement of exposure against a known event — useful because the event is known, and limited for the same reason.

---

## ⚠️ Limitations {: #limitations }

!!! warning "One episode is one sample"

    Replaying a single historical stretch says what that stretch would do. It does not bound what a future stretch
    could do: the worst episode in the record gives the worst case *in the record*.

!!! warning "The composition is fixed at today's"

    Positions opened after the episode, positions since closed, and every change of size in between are absent by
    construction. The further the replay range lies from today, the more the replayed portfolio is a construct rather
    than a history.

!!! warning "Returns are taken as they are measured"

    The replay prepares its return series the way the rest of the analysis does, but over the window of its episode
    and for the assets it replays, each proxy in place of the holding it stands for.

    Those series share one calendar, built as described under
    [Data Quality](../data-quality/alignment.md#alignment-what-missing-data-actually-costs): every date of the window on
    which at least one of those assets has a quote of its own, kept wherever every one of them can be valued, if need
    be at a price carried forward. Gaps, carried-forward prices and currency conversion all reach the replay through
    those series.

---

## 🔗 Related {: #related }

- ⚡ **[Hypothetical Shock](../hypothetical-shock.md)** — the same question with a chosen scenario instead of a historical one
- 📉 **[Max Drawdown](../max-drawdown.md)** — the worst fall along a path, and [how long recovery took](../max-drawdown.md#recovery-time)
- 📍 **[Current Drawdown](../current-drawdown.md)** — where the portfolio stands today, before any scenario is applied
- 🧩 **[Risk Contribution](../risk-contribution.md)** — which holdings carry the risk that an episode would act on
- 🧩 **[Holdings Without Enough History](missing-history.md)** — what the replay leaves out, what it holds flat in their place, and the common period that brings them back
- 🧪 **[Data Quality](../data-quality/index.md)** — the series the replay was run on, and what the analysis reports about them
