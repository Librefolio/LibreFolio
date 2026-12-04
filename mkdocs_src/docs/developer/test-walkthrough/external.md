# 🌐 External Services Tests (`external`)

These tests verify integrations with external APIs and data sources. They do **not** require the backend server to be running, but they do require an internet connection (except BRIM, which uses local sample files).

## 🎯 Purpose

To ensure that external providers (like Yahoo Finance, ECB, etc.) are reachable and returning data in the expected format.

## 🔑 Sub-commands

| Sub-command | What It Tests |
|-------------|---------------|
| `fx-providers` | Every registered FX provider: ECB, FED, BOE, SNB, MANUAL, and the MOCKFX test providers |
| `asset-providers` | Asset pricing providers: yfinance, JustETF, CSS Scraper, etc. |
| `justetf-multicurrency` | The JustETF provider in its four currencies (EUR, USD, CHF, GBP): current price, history, search, parameter validation |
| `brim-providers` | Broker Report Import Manager parsers (local sample files, no network) |
| `brim-danske-bank` | The Danske Bank report-set plugin: file roles, combining a set into one file, parsing it (local sample files, no network) |
| `brim-credit-agricole` | Crédit Agricole report-set plugin: roles, rule M, pairing, balances and holes, combining, parsing (local sample files, no network) |
| `brim-degiro` | The DEGIRO plugin: recognition, reading by position, types, FX pairs, numbers, messages, orders list (local sample files, no network) |
| `enrichers` | The enricher plugins against their real source (justETF today): known identifiers read, an unknown one not found, a search; a 429 fails with its reason (network) |
| `brim-traderepublic` | The Trade Republic plugin: recognition, both file shapes, rows left out, linked charges (local sample files, no network) |
| `brim-fineco`, `brim-directa` | Linked charges of the Fineco and Directa plugins: each commission or tax tied to its trade (local sample files, no network) |
| `brim-cointracking`, `brim-delta`, `brim-relai`, `brim-investimental`, `brim-ibkr`, `brim-parqet`, `brim-trading212` | Per-plugin suites: same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version (local sample files, no network) |
| `brim-revolut` | The Revolut plugin: linked charges, plus Revolut X (local sample files, no network) |
| `brim-deblock` | The Deblock plugin: the monthly crypto transactions CSV export (local sample files, no network) |
| `brim-scalable` | The Scalable Capital plugins (broker and overnight account): recognition, refusals, legs, notices, linked charges (local sample files, no network) |
| `brim-xtb` | The XTB plugin: the History report workbook (`.xlsx` only) (local sample files, no network) |
| `brim-row-skips`, `brim-operation-date`, `brim-economic-rows`, `brim-date-order`, `brim-rewards` | Rules shared across BRIM plugins: rows left out, operation date, rows with an economic effect, the generic CSV `date_order` field, rewards in kind (local sample files, no network) |
| `all` | Every sub-command registered above, run in sequence |

`--providers` and `--exclude-providers` (see [Provider Filtering](#provider-filtering)) filter
`fx-providers`, `asset-providers` and `brim-providers`. Every other sub-command (`justetf-multicurrency`,
`enrichers` and all the `brim-*` plugin suites) takes no provider filter: `all` runs them in full whatever the filter says.

## 🚀 Running

```bash
# All external tests
./dev.py test external all

# Single sub-command
./dev.py test external fx-providers
./dev.py test external asset-providers
./dev.py test external brim-providers

# Quiet output (verbose is the default)
./dev.py test -q external asset-providers

# With coverage tracking
./dev.py test --coverage external all
```

## 🔍 Provider Filtering

When an external service is down (e.g., Yahoo Finance outage), you can skip its tests without modifying code.

### Exclude specific providers

```bash
# Skip yfinance tests (Yahoo Finance is down)
./dev.py test external asset-providers --exclude-providers yfinance

# Skip multiple providers
./dev.py test external all --exclude-providers yfinance broker_coinbase
```

### Include only specific providers

```bash
# Only test JustETF
./dev.py test external asset-providers --providers justetf

# Only test ECB and FED
./dev.py test external fx-providers --providers ECB FED
```

### Works with `all` and `all-backend` too

```bash
# Run the full test suite but exclude yfinance
./dev.py test all --exclude-providers yfinance

# Run all backend tests, only test ECB for FX
./dev.py test all-backend --providers ECB justetf
```

### How it works

The `--providers` / `--exclude-providers` flags translate to pytest `-k` expressions:

| Flag | Pytest equivalent |
|------|-------------------|
| `--providers yfinance justetf` | `-k "yfinance or justetf"` |
| `--exclude-providers yfinance` | `-k "not yfinance"` |

!!! tip "Dynamic help"

    Run `./dev.py test external -h` to see all available provider codes, discovered automatically from the source tree.

### Lightweight discovery

Provider codes are discovered by **regex-parsing** the Python source files — the modules are never imported. This avoids heavy side-effects (TTL cache creation, logger initialisation, network client setup) and keeps `./dev.py test -h` instant.

## 🔄 yfinance Retry Logic

The Yahoo Finance provider includes automatic retry with exponential backoff for transient network errors (API instability, timeouts).

| Parameter | Value |
|-----------|-------|
| Attempts | At most 3 (`_YF_MAX_RETRIES`) |
| Delays | 1.5 s, then 3 s |
| Transient keywords | `curl`, `connection`, `timeout`, `reset`, `503`, `ssl`, `broken pipe`, etc. |

**Wrapped operations:** `get_current_value`, `get_history_value`, `search`, `fetch_asset_metadata`.

Non-transient errors (e.g., `INVALID_IDENTIFIER_TYPE`) are raised immediately without retry. So is a
refusal for too many requests (`YFRateLimitError`, or «429», «too many requests», «rate limit» in the
message): it leaves at once as `AssetRateLimitedError` (`RATE_LIMITED`), for the core to pause the
provider (see [Yahoo Finance Provider](../backend/assets/provider_yahoo_finance.md#limitations)).
These tests call the provider directly, not through the core's boundary: a refusal fails the test
with that error, and no pause follows.

!!! note "Thread safety"

    yfinance calls run in dedicated threads (via `_run_provider_in_thread()` in the core), so `time.sleep()` blocks only that thread without affecting the asyncio event loop.

