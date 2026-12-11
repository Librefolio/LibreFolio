# 🧩 Am I as Diversified as I Think? {: #diversification }

Owning many holdings is not the same as being diversified. This block shows which holdings really carry your risk, and which move together so closely that they are the same bet.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="The Am I as diversified as I think? block: the sentence under the title; the cards How many independent bets do I really hold?, Did spreading the money achieve anything? and How much of me is not measured here?; the holdings with weight, risk contribution and the two-sided bar; and Which of these are the same bet?, with its matrix, The most alike and The ones that offset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **How many independent bets do I really hold?** — the effective number of positions: how evenly your money is spread among the positions that have a price — cash and holdings without prices are left out, so it never exceeds their count → [Concentration](../../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **Did spreading the money achieve anything?** — how much your holdings cushion each other: 1 means no benefit, higher means more, up to about √N for N positions → [Concentration](../../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **How much of me is not measured here?** — cash, plus holdings without usable prices → [Data Quality](../../../financial-theory/technical-analysis/risk-metrics/data-quality/exclusions.md#excluded-weight)
- **Weight** and **risk contribution** — each holding's share of your money, and of your risk → [Risk Contribution](../../../financial-theory/technical-analysis/risk-metrics/risk-contribution.md)
- **Which of these are the same bet?** — how closely each pair of holdings moves together → [Correlation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)

**How to read it**

- **A long red bar** to the right marks a holding that carries more of your risk than its weight suggests; when one stands out, the sentence under the title names it.
- **In the matrix**, blue pairs move together, so holding both adds little; red pairs move in opposite directions and cushion each other. Its five order buttons — by similarity, type, sector, region and name — are always there; one your holdings have no data for is greyed out and says why when tapped.
- **Hover a square** for its value in words. The lists *The most alike* and *The ones that offset* pick out the pairs worth a look.

---

*[⬅️ Back to the Risk Tab](index.md)*
