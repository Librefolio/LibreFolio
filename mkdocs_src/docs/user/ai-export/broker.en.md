# 🧠 Broker AI Export

Export one broker, with its holdings, cash, costs and lots, to ask an AI for a review, an
explanation of its performance, or ideas about your tax losses. The options and how to paste are
in the [AI Export overview](index.md).

---

## 📍 Where to Find It

On a broker's detail page, select **AI Export** in the toolbar, next to **Refresh**: it works from
any tab. It first opens on **Broker Review**.

The export covers **that broker only**, in the currency the page shows, with the last day of the
page's date range as the export date. You can export any broker you can open, including one
shared with you.

The broker is counted **whole**, as its page shows it: on a broker you co-own, the amounts, the
positions and the lots are the whole broker's, not your share. Your role and your share are in the
data, and the AI is told to apply your share only when your own part is needed. The
[Dashboard export](portfolio.md) counts your share instead.

---

## 📤 Export Data

| Choice | What you get |
| :--- | :--- |
| **Broker Overview & History** | Holdings, cash, concentration, performance, flows, costs, an economic FIFO summary, a compact market context per asset, and drawdown |
| **Broker Asset History** | Detailed prices, returns, indicators, states and events for the assets held at this broker, with coverage |

---

## 🎯 Analyses

| Analysis | What the AI does |
| :--- | :--- |
| **Broker Review** | Reviews holdings, cash, concentration, performance, costs and the economic FIFO summary, with market context, in fixed sections |
| **Broker Performance & Market Drivers** | Explains what drove the broker's result in the period, with dated news it verifies on the web for the movements that matter: use an AI that can search the web |
| **Capital-Loss Offset Strategies** | Shows what this broker's FIFO lots hold for your tax losses, asks what it needs, then compares the ways forward |

**Broker Performance & Market Drivers** and **Capital-Loss Offset Strategies** answer in the short
shape described in the [overview](index.md#short-answers): the answer first, in about a page, then
a few follow-up questions worth asking.

??? note "🧾 Capital-Loss Offset Strategies — it asks first, then compares"

    Your tax losses come from you, never from the data: a loss realized in LibreFolio may already
    be used, may have expired, or may not count for tax. The AI is told not to guess your country
    or tax regime from your currency, your brokers or your language.

    - **Without your tax losses**, the first reply is short: what this broker's lots show, a map
      of the holdings that matter, and up to five questions: your country of tax residence and
      regime; each loss still usable, with its amount, expiry and broker; what you want from them;
      holdings that must not be sold; sales already planned this year.
    - **With them**, it looks up on the web the rules of your country that decide the answer,
      each with its source and date, and compares the ways forward: let the losses expire,
      realize gains to use them, or realize losses on purpose when that is your aim.

    This export holds this broker only: your lots, gains and losses at other brokers are not in
    it. The AI says so, and asks whether your losses sit at this broker, since in many regimes a
    loss meets a gain only at the same intermediary.

    **Transfers look like trades here.** A lot that came from another broker opens on the
    transfer day, and one that left is closed at that day's value. The AI is warned of this: when
    the data shows transfers, it says that some opening dates and realized results may be
    transfers, and asks you which.

    FIFO lots are LibreFolio's economic calculation, not your legal tax position: the AI calls a
    holding a candidate, never deductible, and tells you to confirm the rules with your broker or
    an adviser.

---

## 🔗 Related

- 🧠 **[AI Export overview](index.md)** — options, pasting and privacy
- 🏦 **[Brokers](../brokers/index.md)** — the broker detail page and its tabs
