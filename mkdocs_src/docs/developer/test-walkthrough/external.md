# 🌐 External Services Tests (`external`)

These tests check the provider plugins against their real sources: each external provider (Yahoo Finance, the ECB
and the other central banks, justETF…) is reachable and answers in the expected format. They do **not** need the
backend server. They need an internet connection, except the BRIM suites, which read local sample files.

## 🔑 Sub-commands

| Sub-command | What It Tests |
|-------------|---------------|
| `fx-providers` | Every registered FX provider, the same tests for each (central banks, `MANUAL`, `MOCKFX`); a provider whose required setting has no value, such as BANXICO without its token, is skipped |
| `asset-providers` | Every registered asset pricing provider (yfinance, justETF, CSS Scraper, …) on the `test_cases` it declares; one not configured is skipped |
| `justetf-multicurrency` | The JustETF provider in its four currencies (EUR, USD, CHF, GBP): current price, history, search, parameter validation |
| `brim-providers` | Broker Report Import Manager parsers (local sample files, no network) |
| `brim-danske-bank` | The Danske Bank report-set plugin: file roles, combining a set into one file, parsing it (local sample files, no network) |
| `brim-credit-agricole` | Crédit Agricole report-set plugin: roles, rule M, pairing, balances and holes, combining, parsing (local sample files, no network) |
| `brim-degiro` | The DEGIRO plugin: recognition, reading by position, types, FX pairs, numbers, messages, orders list (local sample files, no network) |
| `enrichers` | Every enricher that is not test-only (justETF, Borsa Italiana, Yahoo Finance, ESMA, CoinGecko) on its `test_cases`: known identifiers recognized and read, an unknown one not found, a search; one not configured is skipped; a 429 fails with its reason (network) |
| `brim-traderepublic` | The Trade Republic plugin: recognition, both file shapes, rows left out, linked charges (local sample files, no network) |
| `brim-fineco`, `brim-directa` | Linked charges of the Fineco and Directa plugins: each commission or tax tied to its trade (local sample files, no network) |
| `brim-cointracking`, `brim-delta`, `brim-relai`, `brim-investimental`, `brim-ibkr`, `brim-parqet`, `brim-trading212` | Per-plugin suites: same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version (local sample files, no network) |
| `brim-revolut` | The Revolut plugin: linked charges, plus Revolut X (local sample files, no network) |
| `brim-bitvavo`, `brim-coinbase`, `brim-schwab` | Fees of the Bitvavo, Coinbase and Schwab plugins: counted once and linked to their operation, sign and rounding guards, a sell below its fee, a Schwab dividend with no ticker, Bitvavo's rows left out (a wrong sign, an unknown type or status, an unreadable row), Coinbase's Convert rows left out, version (local sample files, no network) |
| `brim-avanza`, `brim-swissquote`, `brim-bux`, `brim-freetrade` | The Avanza, Swissquote, BUX and Freetrade plugins: a fee or a tax of the row as its own linked transaction, the operation without it, interest charged as a fee, a dividend withheld in full, a sale below its charges, a sign nothing explains left out, Freetrade's Stamp Duty and FX Fee as a linked tax and fee, version (local sample files, no network) |
| `brim-rabobank`, `brim-saxo` | The Rabobank and Saxo plugins: a sign the type does not explain left out, the file's sign kept, Rabobank's interest charged as a fee and its dividend tax linked to the one dividend of its day and ISIN (invented rows, no network) |
| `brim-etoro` | The eToro plugin: fees and SDRT linked to their position by `Position ID`, free charges by rule, snapshot, reimport (local sample files, no network) |
| `brim-generic-csv` | The Generic CSV plugin's costs: `fee` / `tax` columns and `parent_ref` rows, free costs and their notices, todos, snapshot, reimport (local sample files, no network) |
| `brim-deblock` | The Deblock plugin: the monthly crypto transactions CSV export (local sample files, no network) |
| `brim-scalable` | The Scalable Capital plugins (broker and overnight account): recognition, refusals, legs, notices, linked charges (local sample files, no network) |
| `brim-xtb` | The XTB plugin: the History report workbook (`.xlsx` only) (local sample files, no network) |
| `brim-row-skips`, `brim-operation-date`, `brim-economic-rows`, `brim-date-order`, `brim-rewards` | Rules shared across BRIM plugins: rows left out, operation date, rows with an economic effect, the generic CSV `date_order` field, rewards in kind (local sample files, no network) |
| `brim-row-notices` | The two warnings that keep a code and their values (`io.coded`: `no_valid_transactions`, `row_discarded_quantity`) in Avanza, Bux and Disnat: one wording and one set of keys per code, no plain-text warning and no per-row skip code left in them (local sample files, no network) |
| `brim-values-rounded` | The parse step that rounds a value beyond 15 significant digits and adds the `values_rounded` warning: each field, the count, the evidence table, no issue link, nothing else touched, and that no sample file but Bitvavo's two trailing-digit values triggers it (local sample files, no network) |
| `brim-beta-importers` | The beta rule: `is_beta` on exactly the plugins with a 🧪 card of the user guide, `beta: true` copied by the parse into the notices that ask for a report (and only those, only of beta plugins), the skipped rows of Avanza, Bux, Disnat, Freetrade and Coinbase grouped with `RowSkips`, a row with an amount and no currency left out (Avanza, Bux, Freetrade, Coinbase, Swissquote), and the *🧪 Beta importer problem* issue form (no network) |
| `brim-number-parsing` | What each BRIM plugin reads as a number from a text: a lone separator per broker, symbols and signs, two separators (pure functions, no network) |
| `brim-date-parsing` | What each BRIM plugin reads as a date from a text: accepted and refused formats, suffixes and quotes, impossible dates, the generic CSV date order (pure functions, no network) |
| `brim-shared-helpers` | The helpers several BRIM plugins share: recognition by the header line, sign and asset rules of a row type, coin IDs, combined files, and the header labels each `can_parse` asks for (pure functions and temporary files, no network) |
| `brim-rare-rows` | The `*-rare-rows.csv` samples of Bitvavo, CoinTracking, Delta, Rabobank and Saxo: each transaction, linked and free charges, rows left out with their reason, blank rows passed over in silence (local sample files, no network) |
| `brim-broken-rows` | One broken row never stops the rest of the file, in Bitvavo, CoinTracking, Delta, Rabobank and Saxo: a row shorter than the header, a `NaN` in a cell the plugin reads, a currency that is none are listed with their reason, the rows beside them imported (invented rows, no network) |
| `brim-unknown-currencies` | One row in a currency code that does not exist (`ZZZ`, `NaN`) never refuses the whole file, in seventeen plugins: the row is listed whole with the code, the rows beside it are imported (invented rows, no network) |
| `brim-unreadable-charges` | A fee or a tax the importer cannot read is never lost in silence, in sixteen plugins: the row is listed whole when the charge is money of its own, and imported with a `charge_unreadable` notice when the amount already holds it; an Intesa holding with an unreadable quantity is listed (invented rows, no network) |
| `brim-solana` | «SOL» is Solana, not the old Peruvian sol, in Bitvavo, CoinTracking, Crypto.com and Delta: a trade, a deposit, a withdrawal, a reward and a fee in SOL move units as the same row in ETH does (invented rows, no network) |
| `all` | Every sub-command registered above, run in sequence |

`--providers` and `--exclude-providers` (see [Provider Filtering](#provider-filtering)) filter `fx-providers`,
`asset-providers` and `brim-providers`. The other sub-commands (`justetf-multicurrency`, `enrichers` and the `brim-*`
plugin suites) take no provider filter: `all` runs them in full whatever the filter says.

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

### ➖ Exclude specific providers

```bash
# Skip yfinance tests (Yahoo Finance is down)
./dev.py test external asset-providers --exclude-providers yfinance

# Skip multiple providers
./dev.py test external all --exclude-providers yfinance broker_coinbase
```

### ➕ Include only specific providers

```bash
# Only test JustETF
./dev.py test external asset-providers --providers justetf

# Only test ECB and FED
./dev.py test external fx-providers --providers ECB FED
```

### 🏃 Works with `all` and `all-backend` too

```bash
# Run the full test suite but exclude yfinance
./dev.py test all --exclude-providers yfinance

# Run all backend tests, testing only ECB among FX providers and justetf among asset providers
./dev.py test all-backend --providers ECB justetf
```

### ⚙️ How it works

The `--providers` / `--exclude-providers` flags translate to pytest `-k` expressions:

| Flag | Pytest equivalent |
|------|-------------------|
| `--providers yfinance justetf` | `-k "yfinance or justetf"` |
| `--exclude-providers yfinance broker_coinbase` | `-k "not yfinance and not broker_coinbase"` |

!!! tip "Dynamic help"

    Run `./dev.py test external -h` to see all available provider codes, discovered automatically from the source tree.

### 🪶 Lightweight discovery

Provider codes are discovered by **regex-parsing** each plugin's `plugin.py` (`_discover_provider_codes()` in
`scripts/test_runner/_backend_external.py`): the modules are never imported. This avoids heavy side effects (TTL cache
creation, logger initialisation, network client setup) and keeps `./dev.py test -h` instant.

## 🔄 yfinance Retry Logic

The Yahoo Finance provider includes automatic retry with exponential backoff for transient network errors (API instability, timeouts).

| Parameter | Value |
|-----------|-------|
| Attempts | At most 3 (`_YF_MAX_RETRIES`) |
| Delays | 1.5 s, then 3 s |
| Transient keywords | `curl`, `connection`, `timeout`, `reset`, `503`, `ssl`, `broken pipe`, etc. (`_TRANSIENT_KEYWORDS`) |

**Wrapped operations** (`_yf_with_retry`): the current value, single and bulk, the history, the search and the
metadata read.

Non-transient errors (e.g., `INVALID_IDENTIFIER_TYPE`) are raised at once, without retry.

A refusal for too many requests is not retried either: `YFRateLimitError`, or «429», «too many requests», «rate
limit» in the message. It leaves at once as `AssetRateLimitedError` (`RATE_LIMITED`), for the core to pause the
provider (see [Yahoo Finance Provider](../backend/assets/provider_yahoo_finance.md#limitations)).

These tests call the provider directly, not through the core's boundary: a refusal fails the test with that error,
and no pause follows.

!!! note "Thread safety"

    yfinance calls run in dedicated threads (via `_run_provider_in_thread()` in the core), so `time.sleep()` blocks only that thread without affecting the asyncio event loop.

