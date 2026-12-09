# 💱 Front-FX Tests

Frontend E2E and unit tests for the FX (Foreign Exchange) module.

## 🔍 What's Tested

The category holds 14 Playwright spec files, one action each, plus the `fx-unit` Vitest action:

| Action | Description |
|--------|-------------|
| `fx-list` | Currency pair list page, cards, filtering, sync-all button |
| `fx-detail` | Detail page chart, data view, measure and signal panels, swap |
| `fx-add-pair` | Add-pair modal, currency search, route selection |
| `fx-editor` | Inline rate editing, save, cancel, delete, date picker |
| `fx-sync` | Sync modal, providers, results, the sync-all overwrite warning |
| `fx-api` | Backend API routes through Playwright (rates, routes, providers) |
| `fx-settings` | Chart interval, granularity |
| `fx-detail-rolling-return` | Rolling-return mode in the detail chart: toggle, window presets, saved mode |
| `fx-csv-import` | CSV upload, preview, import |
| `fx-sync-mock` | Sync against `MOCKFX` and `MOCKFX_FAIL`: tallies, mixed batch, retry-failed, on disposable pairs with no network |
| `fx-bulk` | List-view selection toolbar, bulk sync/invert/delete, second currency filter |
| `fx-destructive` | Pair delete, bulk refresh, manual rate delete, swap-while-editing confirm |
| `fx-flag-font` | Which font draws a flag, read through CDP (desktop Chromium) |
| `fx-provider-not-configured` | Route picker with a provider not configured, `PluginNotConfiguredModal` |
| `fx-unit` | Vitest: `EditBuffer`, `TimeSeriesStore`, `fxStoreRegistry`, `countedQueue`, `currencyGraphStore`, the route-search worker and its pool, the flag font gate |

## 🚀 Running

```bash
# Run all front-fx tests
./dev.py test front-fx all

# List the units (actions), each with its description
./dev.py test front-fx --help

# List the Playwright tests of every unit, without running them (Vitest files are not listed)
./dev.py test front-fx all --list

# Run a single action
./dev.py test front-fx fx-detail

# Run with Playwright UI mode (interactive)
./dev.py test front-fx all --ui
```

## 📂 Test Location

```text
frontend/e2e/fx/
├── fx-list.spec.ts                   # FX pair list page
├── fx-detail.spec.ts                 # FX detail chart & data
├── fx-detail-rolling-return.spec.ts  # Rolling return in the detail chart
├── fx-add-pair.spec.ts               # Add pair modal
├── fx-data-editor.spec.ts            # Data editor inline editing (action fx-editor)
├── fx-csv-import.spec.ts             # CSV import
├── fx-sync.spec.ts                   # Sync modal
├── fx-sync-mock.spec.ts              # Sync against mock providers
├── fx-api.spec.ts                    # Backend API calls
├── fx-chart-settings.spec.ts         # Chart interval & granularity (action fx-settings)
├── fx-bulk.spec.ts                   # Bulk actions
├── fx-destructive.spec.ts            # Destructive routes
├── fx-flag-font.spec.ts              # Flag font (CDP)
├── fx-provider-not-configured.spec.ts # Provider not configured
└── fx-helpers.ts                     # Shared helpers (not a spec)
```

