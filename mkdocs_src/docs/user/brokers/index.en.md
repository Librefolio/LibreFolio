# 🏦 Brokers

A **broker** is one of your accounts — at a brokerage, a bank or an exchange: the place where your investments and your cash live. Every transaction and every uploaded report belongs to a broker, so you need at least one before you start.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="list" alt="Broker List" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The **Brokers** page shows one card per broker, with its value (**NAV**) in the currency chosen in **Currency** at the top of the page. Click a card to open the broker.

**Gain/Loss** is the NAV minus the capital that went into the broker: your deposits minus withdrawals, plus the cost of securities you brought in without cash, plus what you moved in from your other brokers minus what you moved out, each move valued on the day it arrived. So moving money or securities between two of your brokers is not a gain on one card and a loss on the other, and while a transfer is on its way, its value stays on the sending broker's card. Cash held in another currency is valued at the latest exchange rate, so what the rate does to it counts in Gain/Loss, not in the capital. The percentage in brackets is the gain over that capital: it shows 0.00% when that capital is zero or less, for example when the broker has sent out more than it received. → [Internal transfers](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/broker-lines.md#internal-transfers-broker-lines)

!!! note "Shared brokers show your share on the card"

    On a broker you co-own, the values on its card are **scaled by your ownership share**: a 50% Owner sees half of the account. Editors and Viewers see the full amounts. The broker's own page shows the whole account to everyone — see [The broker page is the Dashboard on one broker](#broker-page-is-dashboard). See [Broker Sharing](sharing.md).

---

## ➕ Create a broker

1. Open **Brokers** from the sidebar and click **Add Broker**.
2. Type a **Name** — the only required field — and set the options you need.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="edit-modal" alt="Broker Edit Form" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

3. Click **Create**: the broker appears in your list, ready for transactions and reports.

??? info "⚙️ The optional fields — what each one does"

    - **Description** — your own notes.
    - **Default Import Plugin** — the importer that the [Import Wizard](../transactions/import/index.md) proposes for this broker's files.
    - **Portal URL** — the broker's website, opened from the broker page. The broker's icon is, in this order: your **Custom Icon URL**; the icon of the **Default Import Plugin**, when that importer is made for this broker; the website's icon; the icon of a generic importer such as the Generic CSV; otherwise a briefcase.
    - **Account Opened** and **Account Active** — when the account was opened, and whether it is still open. A closed broker shows dimmed in the list.
    - **Trading Options** — **Allow Leveraged Buying** and **Allow Short Selling**, explained in [Trading options](info.md#trading-options).
    - **Initial Balances** (only when creating) — your starting cash. LibreFolio records one **Deposit** per currency, **dated today**: if the money was there earlier, change the date of those deposits on the [Transactions](../transactions/index.md) page.

??? warning "🏷️ “A broker named … already exists” — when it appears"

    Broker names are unique on the whole server, across all its users. Choose a different name, or rename the existing broker if it is yours.

    Brokers of other users that you cannot open are listed under **Other Existing Brokers**. Their share button shows who has access, so you know whom to ask: every signed-in user of this LibreFolio can see it, for any broker.

---

## ✏️ Edit or delete a broker

- **Edit** — the pencil on the broker card, or **Edit** in the broker's toolbar. Owners and Editors can edit a broker.
- **Operating profile** — shown only when you edit a broker, and used by the Tools. Currency by currency, the **Order type**, the **Increment**, the **Purchase fee** and the **Sale fee**; for the whole broker, the **Currency conversion** and the **Tax regime**. The fields are explained in [Brokers](../tools/pac-allocator/scenario.md#brokers) of the PAC allocator; the **Sale fee** and the **Tax regime** count only when the Portfolio rebalancer sells ([Taxes on sales](../tools/portfolio-rebalancer/tax.md)).
- **Delete** — the bin on the broker card. Only an Owner can delete a broker. If it still holds transactions, LibreFolio says how many and offers **Go to transactions** or **Delete broker and transactions**, which deletes them as well. Assets it transferred to another broker, a shared one included, stay there as an opening position at their transfer cost, starting on the transfer date: that broker's gain then also counts what they gained before the transfer. Assets another broker transferred to it leave that broker as an adjustment that takes the units out: it has no value, so the units only leave the quantity and their cost counts as a realized loss there ([Outgoing Adjustments](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)). Cash transfers with another broker become a deposit or a withdrawal there.

---

## 🗂️ Inside a broker

A broker's card opens its page on the **Overview** tab:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="detail" alt="Broker Detail" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

At the top, the header shows the broker's name, its icon and, as a badge, your role and your ownership share. The toolbar below applies to every tab:

- the **date range** and the **Currency** of the figures, with the same list as on the Dashboard, **Create forex** included;
- **Edit** (Owners and Editors) and **Share Broker**, which opens the **Info** tab;
- **AI Export**, which copies a ready-made prompt about this broker to your clipboard — see [Broker AI Export](../ai-export/broker.md);
- **Refresh**, which recalculates the page on demand.

Below it, six tabs:

1. **Overview** — how the account is doing (below).
2. **Positions** — what you hold at this broker (below).
3. **Allocation** — how the broker's holdings are split (see the broker's Allocation tab, below).
4. **Risk** — the Dashboard's risk analysis, limited to this broker (see [Dashboard Risk Tab](../dashboard/index.md#risk-tab)).
5. **Transactions** — the broker's ledger, manual entries, imports and uploaded reports (see [Broker Transactions](import.md)).
6. **Info** — account details, trading options and sharing (see [Configuration & Info](info.md)).

---

## 🧭 The broker page is the Dashboard on one broker {: #broker-page-is-dashboard }

A broker's page is the [Dashboard](../dashboard/index.md) with that broker already chosen, plus the broker's own **Info** tab. The controls, the tabs and their panels work as described in the Dashboard pages; there is no broker filter, because the page is one broker.

What is the same as on the Dashboard:

- **Period, currency and buttons.** The date range, the **Currency** menu, **AI Export** and **Refresh** are the Dashboard's. When you have not used the page for two minutes, the **Refresh** button shows a pause icon and a greyer tone, and its tooltip says the updates are paused: click it to update the prices again (see **Live prices** on the [Assets](../assets/index.md) page).
- **Cash balances follow the period.** They show the cash at the end of the period you picked.
- **Lots.** **Analyze Lots** opens the lot detail below the list; the browser's **Back** button closes it. **See all →** opens the Assets page on the same period.
- **Data-quality banner.** Old prices and missing or old exchange rates are reported here too, with the same **Sync prices** and **Sync rates** buttons ([Data Quality Banner](../dashboard/index.md#data-quality-banner)). Every role sees them, a Viewer included: they update shared prices and exchange rates, not the broker.

What is different:

- **The whole broker.** Every amount on the page, Risk included, is the broker's **whole** amount (100%), also when you own less than 100% of it. The badge in the header shows your role and share. The Dashboard filtered on the same broker shows your share of it.
- **Transactions follow the period.** The Transactions tab lists the transactions of the date range chosen in the toolbar, and **View in Transactions** opens the [Transactions](../transactions/index.md) page with the same period. **Import**, **Add Transaction**, **Edit**, **Clone**, **Delete** and the selection bar are for Owners and Editors; a Viewer sees the table, the import history and **View in Transactions**.

---

## 📈 Overview tab

The **Overview** answers "how is this account doing?" with the same blocks as the [Dashboard Overview](../dashboard/index.md), limited to this broker:

- **KPI cards** — **Period P&L**, **Returns** and **Net Worth** ([KPI Cards](../dashboard/kpi-cards.md)).
- **Cash Balances** — the cash held here at the end of the period, per currency.
- **Growth chart** — the **Abs**, **%** and **P&L** views, with P&L as **Line**, **Candles** or **Income** ([Portfolio Growth Chart](../dashboard/charts/growth.md), [P&L mode](../dashboard/charts/pnl.md)). The view you pick is shared with the Dashboard.
- **Allocation** — by type, sector and geography ([Allocation Panel](../dashboard/charts/allocation-panel.md)); **Analyze** opens the broker's [Allocation tab](../dashboard/allocation.md), where you can keep only some classes and leave assets out of the 100%.
- **Coupon calendar**: when the bonds held here pay, and what was collected ([Coupon Calendar](../dashboard/coupon-calendar.md)). Only when there are bonds.

Coming back to a broker you already opened shows its last figures at once, refreshed in the background if something changed ([Coming back and refreshing](../dashboard/index.md#coming-back-and-refreshing)). **Refresh** recalculates on demand, the **Risk** tab and the lots panel included.

---

## 🔍 Positions tab

The **Positions** tab lists what you hold at this broker, in the same panel as the [Dashboard Positions](../dashboard/positions/index.md):

<div class="lf-screenshot-carousel" data-carousel="carousel-broker-positions" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="positions-holdings-table" data-title="📋 Portfolio (Table)" alt="Broker Portfolio Table View">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="positions-holdings-map" data-title="🗺️ Portfolio (Map / Treemap)" alt="Broker Portfolio Map View">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="positions-performance-table" data-title="📈 Period (Table)" alt="Broker Period Table View">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="positions-performance-map" data-title="📊 Period (Map / Chart)" alt="Broker Period Map View">
</div>

- **Portfolio** shows your holdings (quantity, value, weight); **Period** shows each position's gains and losses over the selected dates. Both come as a **Table** or a **Map**.
- The **YOC** column is each holding's [Yield on Cost](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) at this broker.
- **Analyze Lots** opens the [FIFO Lots Analysis](../dashboard/positions/lots.md) panel below the list: find it in a row's **⋮** menu, or right-click the asset in the table or the map (on a phone, press and hold its row in the table).

---

## 📑 In this section

<div class="lf-screenshot-carousel" data-carousel="broker-sections" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="transactions-tab" data-title="Transactions"
         alt="A broker's Transactions tab: Uploaded Reports, View in Transactions, Import and Add Transaction above the broker's own list of transactions">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="info-tab" data-title="Info"
         alt="A broker's Info tab: the Details card with the account and trading options, and the Share Broker card with the ownership gauge and the Owners, Editors and Viewers">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="sharing-modal" data-title="Sharing"
         alt="The Share Broker window: the ownership gauge, allocated 90 % and available 10 %, then the Owners, Editors and Viewers, and Leave broker">
</div>

- 📥 **[Broker Transactions](import.md)** — add transactions to this broker, import statements and manage its uploaded reports.
- ⚙️ **[Configuration & Info](info.md)** — account details, trading options and the sharing panel.
- 🧠 **[Broker AI Export](../ai-export/broker.md)** — what a broker export contains, and the analyses you can ask an AI for.
- 🤝 **[Broker Sharing](sharing.md)** — roles (Owner, Editor, Viewer) and ownership shares.

The Brokers page, the **Add Broker** form and the broker page each have a short contextual guide: replay them from [Settings → Preferences → Onboarding and guides](../settings/preferences.md#onboarding-and-guides).
