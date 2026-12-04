# 💱 Front-FX Tests

Frontend E2E and unit tests for the FX (Foreign Exchange) module.

## 🔍 What's Tested

The FX module has the most extensive frontend test coverage, with 14 Playwright spec files, plus the `fx-unit` Vitest action:

| Test Suite | Description |
|------------|-------------|
| **FX List** | Currency pair list page, filtering, sync-all button |
| **FX Detail** | Detail page chart, data view, measure/signal panels |
| **Add Pair** | Add-pair modal, currency search, route selection |
| **Data Editor** | Inline rate editing, delete, date picker |
| **Sync** | Individual pair sync, provider fallback |
| **FX API** | Backend API integration (rates, routes, providers) |
| **FX Chart Settings** | Chart interval, granularity (action `fx-settings`) |
| **FX Detail Rolling Return** | Rolling-return mode in the detail chart: toggle, window presets, saved mode |
| **FX CSV Import** | CSV upload, preview, import |
| **FX Sync (mock providers)** | Sync against MOCKFX/MOCKFX_FAIL: tallies, mixed batch, retry-failed |
| **FX Bulk Actions** | List-view selection toolbar, bulk sync/invert/delete |
| **FX Destructive Routes** | Pair delete, bulk refresh, manual rate delete, swap-while-editing confirm |
| **FX Flag Font** | Which font draws a flag, read through CDP |
| **FX Provider Not Configured** | Route picker with a provider not configured, PluginNotConfiguredModal |
| **FX Unit Tests** | Vitest: EditBuffer, TimeSeriesStore, fxStoreRegistry, currencyGraphStore, route-search worker, flag font gate |

## 🚀 Running

```bash
# Run all front-fx tests
./dev.py test front-fx all

# List the units (actions), each with its description
./dev.py test front-fx --help

# List the Playwright tests of every unit, without running them (Vitest files are not listed)
./dev.py test front-fx all --list

# Run a specific test file
./dev.py test front-fx fx-detail

# Run with Playwright UI mode (interactive)
./dev.py test front-fx all --ui
```

## 📂 Test Location

```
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

