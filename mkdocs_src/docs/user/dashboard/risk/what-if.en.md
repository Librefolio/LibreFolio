# 🔮 What If…? {: #what-if }

What would a past crisis, or a shock you imagine, do to the portfolio you hold today — and what could lie ahead? The block starts closed: click its title to open it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="The What if…? block open: the Historical replay: Partial notice, Add: Hypothetical shock and Simulation, and the Historical replay box after Run replay, with the Global Financial Crisis preset and its period, the box of the asset left out, the total sentence, and the table with Weight, Return, Contribution, Impact and Effect" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Historical replay** — a real past period, applied to your portfolio as it is today → [Historical Replay](../../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
- **Hypothetical shock** — a fall or a rise you assume for each asset class, sector or geography → [Hypothetical Shock](../../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- **Simulation** — a range of possible futures, built from your own history → [Simulation Modes](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md)

**How to read it**

- **Add a tool** with the **Add:** buttons; its **×** closes it and drops its result. The tools you leave open come back next time, in this browser.
- **Historical replay**: pick a crisis in **Preset**, or your own **Period**, then **Run replay**. Holdings with no prices for that period are left out, and a button may offer a period in which they all have prices.
- **Hypothetical shock**: click a scenario, such as *Equity crash*, to run it; **Show the shock per bucket** lets you change its assumptions.
- **Simulation**: pick a mode — *Reshuffled history* is recommended — and a horizon, in days or as years, months and days (`2y3m5d`), then **Simulate**. Read the cone as a range of possibilities, not a forecast.

!!! note "The simulation depends on the history it reads"

    - **Not the page's period**: by default it uses all the history your holdings share, up to today. The result says which dates and how many observations.
    - **A period I choose**, under **Days drawn from**, picks a calmer or a rougher stretch of that shared history, never before it and never after today. A start too early moves to where the shared history begins, and the result says so.
    - **A holding with less history than the horizon** stays out: its weight counts as cash, and the result names it.
    - **Unless none of them reaches the horizon**: then all take part, and an amber line says their shared history is shorter than the horizon → [How Much History the Simulation Reads](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta)

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="The What if…? Simulation box: the model warning, the five modes with Reshuffled history recommended, horizon, paths and seed, and after Simulate the terminal figures, the cone and What this simulation assumed" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

*[⬅️ Back to the Risk Tab](index.md)*
