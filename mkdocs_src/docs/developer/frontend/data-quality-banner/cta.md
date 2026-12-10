# 🖱️ CTA (Call-to-Action) System

The banner emits intent: it never navigates, opens a dialog or syncs by itself. The parent handles the click:

```typescript
onaction?: (action: string, target: string | null, issue: DataQualityIssue) => void
```

```mermaid
flowchart LR
    B["🛡️ Banner chip or button"] -->|"onaction"| A["PortfolioBannerActions"]
    A -->|"navigate"| G["goto /assets, /fx"]
    A -->|"add pair"| D["BannerFxPairDialog"]
    A -->|"sync"| S["POST …/sync"]
    S --> R["reload report + onDataChanged"]
    R --> N["fx.rates.synced / toasts"]
```

---

## 🎯 Active CTA actions

| Action | Target | Handled by |
|--------|--------|------------|
| `navigate_asset` | asset id | `goto('/assets/' + target)` |
| `navigate_fx` | FX pair slug | `goto('/fx/' + target)`; the asset detail adds `?start=...&end=...` |
| `add_fx_pair` | FX pair slug | Opens `FxPairAddModal` on that pair (in the portfolio view, through `BannerFxPairDialog.svelte`) |
| `sync_fx_pair` | first affected pair, unused | [Sync rates](#sync-rates): every pair in `issue.affected_fx_pairs` (`cta_target` only when that list is empty) |
| `sync_stale_fx` | first stale pair, unused | [Sync rates](#sync-rates), on the `STALE_FX` row |
| `sync_asset_prices` | first affected id, unused | [Sync prices](#sync-prices): every id in `issue.affected_asset_ids` |

The label of an action is `dataQuality.cta.<action>` (`ctaLabel()`), its icon `ctaIcon()`, both in
`frontend/src/lib/components/ui/feedback/dataQualityCta.ts`.

---

## 🧭 Who handles the click

`PortfolioBannerActions` (`frontend/src/lib/features/portfolio-view/portfolioBannerActions.svelte.ts`) holds what the
buttons do. It takes everything from its owner as getters and callbacks (`PortfolioBannerInputs`: the issues now, the
stale pairs, the period end, the reload, `onDataChanged`, …) and an optional `origin` for its `fx.rates.synced` event.

| Owner | `origin` | Actions offered | After a sync |
|-------|----------|-----------------|--------------|
| `PortfolioView` (Dashboard, broker page) | `dashboard-banner` (default) | all six | Reloads its report; `onDataChanged` bumps `refreshVersion` |
| `LotsAnalysisPanel` | `lots-banner` | `add_fx_pair`, `sync_fx_pair`, `sync_stale_fx` (`LOT_BANNER_ACTIONS`) | Its forced reload asks the panel's analyses again and tells the host view to reload its report |

See [Lots Analysis](../components/features/lots-analysis/index.md) for the panel.

**Busy state.** While a sync runs, the owner passes `syncingCode` as the banner's `busyCode`: that issue's CTA button
(`data-quality-cta-{code}`) shows a spinner and stops clicks until the request settles. `busyCode` is keyed by the issue
code alone; the per-item chips take none.

---

## 🔄 Sync rates — `sync_fx_pair`, `sync_stale_fx` {: #sync-rates }

`syncMissingFxRates()` sends `POST /api/v1/fx/currencies/sync`, timeout 120 s (`FX_SYNC_TIMEOUT_MS`). The body is built by
`buildMissingFxRatesSyncRequest` (`frontend/src/lib/utils/sync/syncRange.ts`): `{pairs, start, end}`, the pairs as
alphabetical slugs, the issue's `message_params.date_from`…`date_to` widened by `padSyncRange` to 7 days either side,
the end capped at today (the margin `buildComparisonSyncRange` also uses). Without usable dates: `start: 'min'`,
`end`: today.

!!! example "Missing dates a week either side"

    An issue with `date_from` `2022-11-03` and `date_to` `2023-06-27` sends `start: '2022-10-27'`,
    `end: '2023-07-04'`.

A date is missing only when no rate exists on or before it, so the missing dates precede the pair's first stored rate:
a sync of the period on screen would never reach them.

After the answer — not after a transport error, when the backend may still be writing:

1. The owner's `onDataChanged` runs. In the portfolio view it bumps `refreshVersion`, the signal **Refresh** sends too
   ([How a page uses the cache](../state/domain-state/page-cache.md#how-a-page-uses-the-cache)): an open `LotsAnalysisPanel` asks
   `POST /api/v1/portfolio/lots/analysis` again with `force`, and a mounted `RiskLevelsPanel` (Risk tab) reloads.
2. The owner reloads its report.
3. One notification, `fx.rates.synced`, detail `{origin, pairs, start, end, outcome, stillMissing, stillStale}`. Its
   toast has one line per pair.

| Field | Meaning |
|-------|---------|
| `stillMissing` | The reloaded report still has a `sync_fx_pair` issue covering a requested pair; `null` when the report was not reloaded |
| `stillStale` | On `STALE_FX`: some requested pairs are still in `stale_fx_pairs` (`pairsStillStale()`) |

When the sync answered `ok` or `partial` but a pair is still missing or stale, the toast appends
`dataQuality.missingFxRatesAfterSync` or `dataQuality.staleFxAfterSync`, and a success becomes a warning.

### 🕰️ The `STALE_FX` row {: #stale-fx-row }

The report has no issue for the pairs it valued on the last day from a stored rate older than the threshold: they come
in `data_quality.stale_fx_pairs`. `staleFxIssue()` (`frontend/src/lib/features/dashboard/staleFxIssue.ts`) builds one
warning row for all of them: code `STALE_FX`, message `dataQuality.staleFx`, group `stale_fx`, action `sync_stale_fx`.
Its `message_params.date_from`…`date_to` are the oldest stored rate and today, so its request is the one
`sync_fx_pair` sends.

---

## 💹 Sync prices — `sync_asset_prices` {: #sync-prices }

`POST /api/v1/assets/prices/sync`, one item per affected asset:
`{asset_id, date_range: {start: 'resume', end: <period end>}}`. `'resume'` is the backend sentinel for "the day after the
last stored price" (full history when there is none).

- **After the answer**: one toast per asset result (with several assets, their first-day notes are merged into one info
  toast), then `onDataChanged` and the report reload, as for Sync rates.
- **After a failed request**: one error toast; nothing reloads.

---

## 🔗 Related

- 🧩 **[Component Modes and Severity](component.md)** — where each action is drawn
- 🏷️ **[Issue Codes](issue-codes.md)** — which code carries which action
