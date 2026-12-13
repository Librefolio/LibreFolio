# ⏳ Page busy: the Refresh button {: #page-busy }

Each page has one **Refresh** button in its own top bar. It spins, greyed and disabled, while the page's «big»
requests are in flight (the ones the page decided to make to (re)build what it shows) and **never for a reload the
user did not ask for**. `lib/stores/app/pageBusy.svelte.ts` (Svelte 5 runes) holds those requests as tokens; its
header comment is the contract. Paths are relative to `frontend/src/` unless they start with `frontend/`.

```mermaid
flowchart LR
    Trigger["user trigger<br>(first load, Refresh, period…)"] -->|"pageBusy.track()"| Store["pageBusy<br>tokens"]
    Panel["panel's own load"] -->|"pageBusy.join()"| Store
    BG["background reload<br>(price catch-up, sync)"] -.->|"no token"| Load["loadAll()"]
    Store -->|"busy"| Button["Refresh button"]
```

---

## 🧰 The API {: #page-busy-api }

| Member | Use |
|:-------|:----|
| `track(label, work, options?)` | Holds a token while `work()` runs, resolves with its value, and ends the token in `finally`, on a rejection or a synchronous throw too. What the pages call. |
| `begin(label, options?)`, `end(token)` | The same by hand. `end` goes by token, not by label, and is idempotent: an unknown, expired or pre-`reset()` token touches nothing, since ids start at 1 and only grow. |
| `join(label, work, options?)` | A load that completes what the page is already doing: `track` while a token is pending, `work()` alone on an idle page. Decided at the call. |
| `reset()` | Drops every token and clears its timer. |
| `busy` | Reactive: at least one token is pending. What the buttons read. |
| `labels` | The pending labels, in begin order: diagnostics and tests. |
| `PAGE_BUSY_TIMEOUT_MS` | `120_000`, the default timeout of a token. |

The pending list is a `$state.raw` replaced on every change, and the writers read it with `untrack`: `track` and
`join` are called from `$effect`s, and an effect that depended on the list would run again at every token, or loop
when it begins one on each run.

---

## 📍 Where `track` and `join` go {: #page-busy-triggers }

**On the trigger, never inside a load function.** The same `loadAll()` (shared by the Dashboard and the broker detail,
in `lib/features/portfolio-view/PortfolioView.svelte`) also reloads the page in background, after a price catch-up or
for a cache a portfolio mutation marked stale, and that reload must not spin the button. So the token wraps the call
where the user's request arrives.

`PortfolioView` builds its labels with `busy(name)`, which prefixes `dashboard-` or `broker-`: `busy('period')` is
`dashboard-period` or `broker-period`, and so on (`dashboard-refresh`, `broker-pnl-candles`, `dashboard-contribution`…).

| Trigger | Examples |
|:--------|:---------|
| The first load, in `onMount` | `dashboard-first-load` and `broker-first-load` (`busy('first-load')`); `asset-first-load` in `routes/(app)/assets/[id]/+page.svelte` |
| The Refresh handler | `handleSync()` of `PortfolioView` → `busy('refresh')`. On an asset's page the token sits on the button's `onrefresh`, `asset-refresh` around `handleUserRefresh()`, because `handleRefresh()` also runs after a sync |
| A change of period, currency, scope, filter or tab | `createDateRangeController(() => void pageBusy.track(busy('period'), () => loadAll()))`, `busy('currency')`. On an asset's page `asset-period`, `asset-currency`, and the chart's view and calendar window, `asset-mode` and `asset-calendar-window` |
| The broker filter | `createScopeReloadDebounce()` (`lib/features/portfolio-view/scopeReloadDebounce.ts`): a `busy('scope-pending')` token spans the 2-second quiet period after the last click, then `busy('scope')` holds the reload, begun before the wait's token ends, so the page is never idle in between |
| A reload after a save in a window | `assets-reload` after a create, an edit or a merge on the Assets list; `asset-reload` after an edit, a new FX pair or the data editor's save on an asset's page: the page rebuilds what the user just changed |
| A panel that opens, changes its inputs, or follows the page's Refresh | `lib/features/brokers/lots/LotsAnalysisPanel.svelte` (`lots-panel-load`, `lots-selection-load`, and `lots-*-refresh` on `refreshVersion`); `lib/features/risk/riskPanelController.svelte.ts` (`risk-load` in `applyBaseSignature()`, `risk-refresh` on `refreshVersion`) |
| The Correlation tab of the Assets list | `AssetSetRiskPanel.reload()` (`lib/features/risk/AssetSetRiskPanel.svelte`) hands each section a new `refreshVersion`, so «Reload All» waits for their `risk-refresh` |
| A load that completes what the page is doing: `join` | The lazy loads a panel asks by itself: `busy('pnl-candles')` and `busy('contribution')`. The Δ over the range on an asset's or an FX pair's page, from an `$effect`: `asset-detail-range-delta`, `fx-detail-range-delta` (`routes/(app)/fx/[pair]/+page.svelte`) |

The other pages follow the same pattern with their own prefixes: `brokers-*`, `fx-*`, `tx-*`, `files-*`, `tools-*`,
`tool-*`.

Inside an `$effect`, read the inputs tracked and start the load untracked, as the lots panel does:

```ts
$effect(() => {
    if (!(open && assetId != null && ready)) return;
    const [currentAssetId, currentBrokerIds, currentCurrency] = [assetId, brokerIds, currency];
    untrack(() => void pageBusy.track('lots-panel-load', () => loadMain(currentAssetId, currentBrokerIds, currentCurrency)));
});
```

### 🚫 Never a token {: #page-busy-never }

- the live-price poller;
- an action with an indicator of its own: price and FX sync, the PAC's «Calcola», the import wizard, a save in a
  modal;
- per-card and per-row refreshes, and the small background reads;
- a background reload: on `{kind: 'prices'}` from the portfolio bus (the end of a price catch-up),
  `reloadAfterPriceCatchUp()` of `PortfolioView` calls `loadAll()` without a token;
- the other views on screen (the risk controller, the lots panel, the Assets and FX pages), which reload the same way
  through `onPricesCaughtUp()`, and the risk controller's own sync, `handleSynced()`. See
  [How a page uses the cache](../domain-state/page-cache.md#how-a-page-uses-the-cache);
- the reload after a sync on an asset's page: `handlePageSyncComplete()` and `handleFxPairCreationSynced()` call
  `handleRefresh()` without a token.

A sync can still make the button wait for a panel: the banner syncs of the Dashboard and the broker detail bump
`refreshVersion` (`onDataChanged` in `PortfolioView.svelte`), and the asset page's `handleRefresh()` bumps
`riskRefreshVersion`, so an open lots panel or Risk tab reloads under its own token. The risk panels have no refresh
button of their own: the page's Refresh bumps `refreshVersion`, and the risk controller and the lots panel reload with
`force` under their own tokens.

### 🔗 `join`: loads that follow the page {: #page-busy-join }

A new report drops the P&L candles of the growth chart and the contribution of the positions panel, and a panel left
on that view asks for them again at once.

- After the user's period, currency, scope or Refresh the page is busy, so that load takes a token of its own and the
  button waits for it too.
- After a background reload the page is idle: the load runs without a token, and the button stays still.
- A retry after a failed load ([Lazy sections after a failure](../domain-state/lazy-retry.md#lazy-report-retry)) calls the same
  `join` seconds after the failure, on a page normally idle by then: no token.
- The Δ over the range on an asset's or an FX pair's page joins too. It waits under the user's Refresh, a change of
  period and, on an asset's page, a change of asset or the first load; after a sync it runs without a token.

??? info "Limit: three loads that start before their trigger's token"

    In a flush, the Δ's `$effect` runs before the effect that begins `asset-currency` on an asset's page, before
    `onMount`'s `fx-detail-first-load` on an FX pair's page and, on a change of pair, before the one that begins
    `fx-detail-orientation`. Those three loads find the page idle and run without a token: the button may stop a
    moment before the figure lands.

---

## 🧭 Page scope and timeout {: #page-busy-scope }

- **Scoped to the page.** `routes/(app)/+layout.svelte` calls `pageBusy.reset()` in `onNavigate` when the route id
  changes, before the new page mounts; a change of parameter on the same route (one asset to another) keeps the
  tokens.
- `reset` is also a client-session reset (`registerClientSessionReset('pageBusy', reset)`): signing out or switching
  account drops every token. A request of the old page that lands later ends a token that is gone: nothing happens.
- **Timeout.** A token that never ends is dropped after `PAGE_BUSY_TIMEOUT_MS` or its own `timeoutMs` (a positive,
  finite number; anything else falls back to the default, `timeoutOf()`), with one `console.warn` naming its label.
  The request is not cancelled: only the button stops waiting for it.

---

## 🔘 The button contract {: #page-busy-button }

Every Refresh button publishes `data-busy` from `pageBusy.busy` and is off while it is true:

- The Dashboard's and the broker detail's (`lib/features/portfolio-view/PortfolioToolbar.svelte`) is a hand-written
  `<button>` that reads it three times: `disabled`, `data-busy`, and the spin of its icon.
- The others are the standard `Button` with `busy={pageBusy.busy}` (`aria-busy`, `aria-disabled`, the spinner) and
  `data-busy`.

```svelte
<button onclick={handleSync} disabled={pageBusy.busy} data-busy={pageBusy.busy ? 'true' : 'false'} data-testid="sync-button">
    <RefreshCw size={14} class={pageBusy.busy ? 'animate-spin' : ''} />
</button>
```

| Page | Test id | Where |
|:-----|:--------|:------|
| Dashboard | `sync-button` | `lib/features/portfolio-view/PortfolioToolbar.svelte`, id from `DASHBOARD_TESTIDS` (`portfolioScopeProfile.ts`) |
| Broker detail | `broker-refresh` | `lib/features/portfolio-view/PortfolioToolbar.svelte`, id from `BROKER_TESTIDS` (`portfolioScopeProfile.ts`) |
| Brokers list | `brokers-refresh` | `routes/(app)/brokers/+page.svelte` |
| Transactions | `tx-refresh-button` | `routes/(app)/transactions/+page.svelte` |
| Files | `files-refresh-button` | `routes/(app)/files/+page.svelte` |
| FX list | `fx-refresh-all-button` | `routes/(app)/fx/+page.svelte` |
| FX detail | `fx-detail-refresh-btn` | `routes/(app)/fx/[pair]/+page.svelte` |
| Asset detail | `asset-detail-refresh-btn` | `lib/features/assets/detail/AssetDetailToolbarActions.svelte`, with `busy={pageBusy.busy}` from `routes/(app)/assets/[id]/+page.svelte` |
| Assets list | `assets-refresh-button` | `routes/(app)/assets/+page.svelte` |
| Assets list, Correlation tab | `risk-reload-button` («Reload All») | `routes/(app)/assets/+page.svelte`, in place of the list's button on that tab |
| Tools hub | `tools-hub-refresh` | `lib/features/tools/ToolsHub.svelte` |
| Tool page | `tool-host-refresh` | `lib/features/tools/ToolHost.svelte` |

The two Tools buttons are also disabled while their own load runs or the user is signed out.

**The page root** keeps its own `data-busy` (`dashboard-page`, `broker-detail-page`, `brokers-page`, `files-page`, …):
it follows the page's own loading flags, not the tokens, and it is what `waitForSettled()`
(`frontend/e2e/fixtures/app-events.ts`) waits on. After a price catch-up both stay `false`: the button because the
reload holds no token, the root because the shared view runs it as `loadAll(false, false, {background: true})`
(step 5 of [How a page uses the cache](../domain-state/page-cache.md#how-a-page-uses-the-cache)). The Dashboard and the broker
detail share the root of `PortfolioView`.

---

## 🧪 Testing it {: #page-busy-tests }

**The store**: `lib/stores/app/pageBusy.test.ts` (Vitest, `./dev.py test front-portfolio store-unit`) pins the
tokens, the timeout under fake timers with its single warning, `track` on a rejection and on a synchronous throw,
`busy` re-read by an effect, `join` on an idle and on a busy page, and that no writer called from an `$effect` makes
that effect depend on the store. Its `// @vitest-environment jsdom` docblock is load-bearing: under `node`, `$effect`
never runs and the «does not run again» cases would pass vacuously.

**The pages**: `frontend/e2e/portfolio/page-busy.spec.ts` (`./dev.py test front-portfolio page-busy`). A localhost
answer lands before an assertion can look, so each case owns the busy state by holding the request that causes it:

1. `hold()` parks, through `page.route`, the request the trigger sends (picked by method, path and body) and lets
   every other one through. `heldRequest()` fails by name when the trigger never reaches the network. `release()` lets
   the request go with `route.fallback()`, not `continue()`, so it still crosses the page's other routes; `dispose()`
   runs in `finally`.
2. `expectBusy()` and `expectIdle()` read only `data-busy` and `disabled`: never the spin class, a colour or a text.
3. For a request the button must **not** wait for, `recordBusy()` keeps every value the button's `data-busy` takes,
   through a `MutationObserver` in the page, so «it never waited» means never, not «not when the test looked».
   `simulateCatchUp()` stubs the catch-up status so the tracker sends `{kind: 'prices'}`.
4. Then the **control**, in the same page under the same recording: a period change (the 6M preset) must make the
   button wait, and the record must now contain `true`. Without it, the silence of step 3 proves nothing.
5. The `join` cases also hold the cascaded P&L candles or contribution: after a background reload the button stays
   idle while they are held; after a period change it waits for them once the period's own report is back.
6. The asset pages' cases: an asset's Refresh and a period change hold the chart's price query; the reload after the
   page's own Sync (answered in the browser, nothing written) must leave the button idle, with a period change as its
   control; on the Correlation tab, «Reload All» holds the sections' base wave.
