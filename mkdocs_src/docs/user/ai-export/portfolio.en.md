# 🧠 Portfolio AI Export

Export your whole portfolio, as the Dashboard shows it, to ask an AI about its structure, its
performance, a recurring investment plan, your tax losses, or how to manage its risk. The options
and how to paste are in the [AI Export overview](index.md).

---

## 📍 Where to Find It

On the **Dashboard**, select **AI Export** in the toolbar, next to **Refresh**. It first opens on
**Recurring Investment Plan**.

The export follows the [Dashboard](../dashboard/index.md):

- the brokers you **own** with a share above 0%, narrowed by the broker filter when it is on;
  brokers shared with you as an Editor or a Viewer are left out. With a filter on, the prompt
  still names every broker you own, those left out included (see
  [Privacy](index.md#privacy));
- **your share** of each broker, in the positions, the cash and the FIFO lots: on a broker you
  co-own at 50%, the export counts half of it. The
  [FIFO Lots Analysis](../dashboard/positions/lots.md) panel of the app shows the
  broker's whole amounts instead, so its lots and the export's can differ;
- the Dashboard currency, with the last day of its date range as the export date.

The button turns on once the Dashboard has loaded your brokers, and stays off if you own none
with a share above 0%.

---

## 📤 Export Data

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="The AI Export panel open on the Dashboard: Export Data chosen, Portfolio Overview &amp; History as the dataset, the Standard detail level, the 3M AI period and the Copy AI Export button" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Choice | What you get |
| :--- | :--- |
| **Portfolio Overview & History** | Positions, cash, allocations, performance, flows, income, recorded costs, an economic FIFO summary, a compact market context per asset, and drawdown |
| **Portfolio Asset History** | Detailed prices, returns, indicators, states and events for each asset you hold, with coverage |

---

## 🎯 Analyses

Every analysis on this page answers in the short shape described in the
[overview](index.md#short-answers): the answer first, in about a page,
then a few follow-up questions worth asking.

| Analysis | What the AI does |
| :--- | :--- |
| **Recurring Investment Plan** | Plans recurring investments from your figures: where new money does the most good, all at once or in stages, and the plan that follows |
| **Portfolio Rebalancing** | Measures how far your portfolio is from the targets you give, whether moving is worth its cost now, and how |
| **Portfolio Performance & Market Drivers** | Explains what drove your result in the period, with dated news it verifies on the web for the movements that matter: use an AI that can search the web |
| **Capital-Loss Offset Strategies** | Shows what your FIFO lots hold for your tax losses, asks what it needs, then compares the ways forward |
| **Protection Strategies** | Says whether protecting the portfolio makes sense now and, only if it does, with which protection, on which part and how large |
| **Market Regime and Risk Management** | Says which phase the most exposed part of the portfolio is in and which course of risk management makes most sense now |

??? note "📅 Recurring Investment Plan — what the AI will ask you"

    The AI starts from your data and from what you tell it, and is told not to guess your budget,
    goal, horizon, targets or risk tolerance from your figures.

    When something is missing, it is asked to still give one baseline plan built on the most cautious
    assumptions and say what it assumed. Then it asks up to five questions that would change the plan:
    the amount available now, your goal and horizon, your emergency reserve, the largest fall you can
    bear, and whether sales are allowed.

    It compares investing at once with investing in stages. The number of units and the orders are
    left to LibreFolio's PAC allocator (see [below](#calculate-it-in-librefolio)).

??? note "🧾 Capital-Loss Offset Strategies — it asks first, then compares"

    Your tax losses come from you, never from the data: a loss realized in LibreFolio may already
    be used, may have expired, or may not count for tax. The AI is told not to guess your country
    or tax regime from your currency, your brokers or your language.

    - **Without your tax losses**, the first reply is short: what your lots show, and a map of the
      holdings that matter (at a gain, which could absorb a loss; at a loss). Then up to five
      questions: your country of tax residence and regime; each loss still usable, with its
      amount, expiry and broker; what you want from them; holdings that must not be sold; sales
      already planned this year.
    - **With them**, it looks up on the web the rules of your country that decide the answer,
      each with its source and date.
    - **Then it compares the ways forward**: let the losses expire, realize gains to use them, or
      realize losses on purpose when that is your aim. For each, it says what it uses or creates, by
      which date, what it costs and what it changes in your portfolio.

    FIFO lots are LibreFolio's economic calculation, not your legal tax position: the AI calls a
    holding a candidate, never deductible, and tells you to confirm the rules with your broker or
    an adviser. A tax saving is one reason among others, and letting a loss expire can be the
    reasonable course.

??? note "🛡️ Protection Strategies — the risk facts it carries"

    The AI first answers yes or no: does protection make sense now? It judges from how far the
    portfolio and each holding have fallen from their peaks, their trend, how much of the
    portfolio is really exposed, your free cash, and the current volatility of the market closest
    to your exposed holdings, which it looks up on the web.

    Only if the answer is yes does it say
    which protection, on which part, how large and at what cost compared with your free cash,
    weighing simple moves (trimming, building a cash buffer, rebalancing bands) before any hedging
    instrument, and only instruments your own brokers offer.

    The export carries LibreFolio's own risk measures:

    - each holding's **share of the portfolio's risk** next to its weight;
    - the **loss of a bad month** (95% confidence, 30-day horizon);
    - the **holdings that move together**: the most correlated pairs, and the least correlated ones.

    All cover the 12 months up to the export date, whatever AI period you choose. The bad month
    comes twice:

    - **on today's holdings**, as if you had held them all along: what a bad month could cost now;
    - **on the portfolio's own history**, with the holdings and cash you really had each day: what
      you have been through.

    The AI decides on the first. A holding without a usable price series is left out of the
    measures on today's holdings, and the data says which.

    !!! example "Shares bought two months ago"

        You held almost only cash, then put most of it into shares 60 days ago. On your history the
        bad month is a loss of 0.7%; on today's holdings it is 5.8%.

    The [Risk tab](../dashboard/risk/index.md) shows the one on the portfolio's history, over the
    Dashboard period, so its figure can differ.

??? note "🧭 Market Regime and Risk Management — the phase and the course"

    The AI finds the group of holdings that carries most of the portfolio's risk and says which
    phase it is in: complacency or euphoria, healthy uptrend, early correction, advanced
    sell-off, rebound, or mixed.

    It gives the two facts that best support the phase and the one
    against it. Then it picks one of four courses, and the levels that would change the answer:

    - **do nothing** (no tactical action, the default);
    - **rebalance, or set weight bands**;
    - **hold cash in stages**, investing it in tranches at levels fixed in advance;
    - **hedge** the exposed group (which hedge and how large is the job of Protection Strategies).

    The export carries the same risk measures as Protection Strategies and the **recent volatility
    over the last 60 days** next to the one over up to a year: for each holding, and for the
    portfolio both on today's holdings and on its own history. The AI reads the phase from today's
    holdings, because the history also moves when you buy, sell or deposit.

    Market levels such as the VIX are **not** provided by LibreFolio: the AI looks them up
    on the web, so use an assistant that can search. Without it, the AI is asked to say so in its
    first line and to call the phase provisional.

    This analysis asks the AI for financial suggestions: before it is prepared, LibreFolio shows
    the [acceptance notice](index.md#acceptance-notice).

---

## 🧮 Calculate It in LibreFolio {: #calculate-it-in-librefolio }

Some analyses carry a section after the data, **Calculate it in LibreFolio**, that points the AI, and so you,
to LibreFolio's own tools. It is written in your interface language, with the labels you see in
the app.

| Analysis | Points to |
| :--- | :--- |
| **Recurring Investment Plan** | The [PAC allocator](../tools/pac-allocator/index.md), with the values to enter step by step. The AI is asked not to work out units and orders itself |
| **Portfolio Rebalancing** | The [Portfolio rebalancer](../tools/portfolio-rebalancer/index.md), with the values to enter step by step and the target-fidelity setting that suits the plan |
| **Market Regime and Risk Management** | In short, the Portfolio rebalancer, the PAC allocator and the Protection Strategies analysis: their names and where to find them. The AI points you only to the one its course needs |

The other analyses carry no pointer.

---

## 🔗 Related

- 🧠 **[AI Export overview](index.md)** — options, pasting and privacy
- 📊 **[Dashboard](../dashboard/index.md)** — the scope this export follows
- 🛠️ **[Tools](../tools/index.md)** — the PAC allocator and the Portfolio rebalancer
