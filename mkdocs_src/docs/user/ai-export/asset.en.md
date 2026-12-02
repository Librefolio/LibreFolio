# 🧠 Asset AI Export

Export one asset, with its market history and, if you hold it, your position, to ask an AI about
the asset or about your position in it. The options and how to paste are in the
[AI Export overview](index.md).

---

## 📍 Where to Find It

On an asset's detail page, select **AI Export** in the page toolbar. It first opens on
**Asset Market Analysis**.

The export covers the asset open on the page, in the currency the page shows, with the last day
of the page's date range as the export date. Your position counts the brokers you own with a
share above 0%, each at **your share**, in the holdings and in the FIFO lots alike; brokers only
shared with you are left out. The
[FIFO Lots Analysis](../dashboard/positions.md#fifo-lots-analysis) panel of the app shows each
broker's whole amounts instead, so its lots and the export's can differ on a broker you co-own.

If you own no broker, the exports that read your position stop with a message that says so;
**Market History Only (no holdings)** and **Asset Market Analysis** still work.

---

## 📤 Export Data

| Choice | What you get |
| :--- | :--- |
| **Position & Market History (full)** | Your holdings in the asset (cost, value, P&L, performance, FIFO lots), a compact market context, and drawdown |
| **Market History Only (no holdings)** | Prices, returns, indicators, states, events and drawdown, without your holdings |

---

## 🎯 Analyses

| Analysis | What the AI does |
| :--- | :--- |
| **Position Review** | Reviews your position's value, cost, P&L, brokers and lots, with market context; it needs a position in the asset |
| **Asset Market Analysis** | Analyzes price history, returns, trend, momentum, volatility, drawdown and events |

---

## 🔗 Related

- 🧠 **[AI Export overview](index.md)** — options, pasting and privacy
- 🔍 **[Asset Detail Page](../assets/detail/index.md)** — where the export starts
