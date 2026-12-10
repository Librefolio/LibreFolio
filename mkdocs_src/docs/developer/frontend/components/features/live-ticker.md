# 📡 Live Prices

LibreFolio shows **live current prices** on three screens: the Assets list, the asset detail page and the portfolio
view (the Dashboard and a broker's page). Each polls the bulk current-price endpoint itself, through one shared poller
that pauses while nobody uses the page and waits longer after a failure. There is no ticker component.

The same poller drives the notice **Updating prices…**, which the web app shows while the server catches up on prices,
and the silent reload of the views on screen once the catch-up is over.

```mermaid
flowchart LR
    Poller["startActivePolling()"] --> List["Assets list"]
    Poller --> Detail["Asset detail"]
    Poller --> Portfolio["Portfolio view"]
    Poller --> Refresh["priceRefresh.ts"]
    List --> API["POST /assets/prices/current"]
    Detail --> API
    Portfolio --> API
    Refresh --> Status["GET /system/price-refresh"]
    Refresh --> Bus["portfolio bus: prices"]
    Bus --> Views["views on screen reload"]
```

## 📚 Pages

- 🔁 **[Where prices are polled](live-ticker/polling.md)** — the shared service, the three polls, and why each poll is still a
  write.
- 🔎 **[Asset detail](live-ticker/asset-detail.md)** — one poll for the price summary and the chart, the price flash, the chart
  head.
- ⏸️ **[Pause, resume and backoff](live-ticker/active-polling.md)** — the activity tracker, `startActivePolling()`, the wait
  after failures and provider pauses, the «Updates paused» pill.
- 🔄 **[Updating prices…](live-ticker/price-refresh.md)** — the header, the status questions, the notice, what a `4xx` stops.
- 🔁 **[The reload of the views on screen](live-ticker/price-refresh-reload.md)** — what each view reloads after a catch-up, in
  silence.
- 🧪 **[How it is tested](live-ticker/testing.md)** — the Vitest files and the Playwright specs, with their runner actions.
- ⚙️ **[Backend](live-ticker/backend.md)** — what `POST /api/v1/assets/prices/current` does, and why it is a write.

## 🔄 Updating prices… {: #price-refresh }

The notice **Updating prices…** and the status questions behind it: see
[Updating prices…](live-ticker/price-refresh.md#price-refresh).

## 🔁 The reload of the views on screen {: #price-refresh-reload }

What each view reloads, in silence, once the catch-up is over: see
[The reload of the views on screen](live-ticker/price-refresh-reload.md#price-refresh-reload).

## 🔗 Related

- 📡 [Bulk Current Price Endpoint](../../../api/overview.md#post-apiv1assetspricescurrent-bulk-current-price)
- 💰 [Asset Architecture](../../../backend/assets/architecture/index.md) — Sync pipeline and pricing
- ⏸️ [Provider Pauses](../../../backend/assets/architecture/provider-calls.md#provider-pauses) — The backend's pauses after «too
  many requests», behind `RATE_LIMITED`
- 🛠️ [Provider Pauses](../../../../admin/settings/index.md) — The administrator's side: the two variables, and what
  each page shows during a pause
- 🧠 [Domain state](../../state/domain-state.md) — The portfolio caches and the mutation signal
- ⏱️ [Scheduler](../../../backend/scheduler/index.md) — The server-side current-price refresh
- ⏳ [Catch-up Progress](../../../backend/scheduler/catch_up_progress.md#price-refresh) — The server's side of **Updating prices…**:
  the tracker, the header and the route
- 📢 [Instance notices](../../state/app-state/instance-notices.md#instance-notices) — The registry that shows the notice
- 🎨 [Styling](../../styling.md#utility-classes) — The `.lf-price-flash-*` classes
