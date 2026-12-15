# 📦 BRIM Plugin Guide

A **Broker Report Import Manager** (BRIM) plugin reads one broker's export (CSV, XLSX) and turns it into
LibreFolio transactions. This guide is how to write one for a new broker.

| | |
|---|---|
| **Base class** | `BRIMProvider` (in `backend/app/services/brim/brim_provider.py`) |
| **Plugin folder** | `backend/app/services/brim_providers/<code>/` — the code in `plugin.py`, beside an `__init__.py` holding only its docstring ([Auto-Discovery](contract.md#auto-discovery)) |
| **Registry** | `BRIMProviderRegistry` |

---

## 🤖 Tip: let an LLM write the plugin

Paste this guide (this page, [Import rules](import_rules.md), [The plugin contract](contract.md),
[Signs and pairs](signs_and_pairs.md), [Talking to the import wizard](wizard.md)) plus the
[Generic CSV Provider](../../../backend/brim/generic_csv.md) page into an LLM and use this prompt:

!!! tip "Suggested prompt"

    ```text
    Here is the LibreFolio BRIM plugin specification: [paste the guide pages]
    Here is the Generic CSV reference implementation: [paste generic_csv page]

    I have a broker called [BROKER_NAME]. Here is a sample of their CSV export: [paste header + 3–5 rows]

    Write a complete Python BRIMProvider plugin for this broker. Follow the conventions
    exactly (BRIMParseOutput, BRIMExtractedAssetInfo, sign conventions, @register_provider).
    ```

    Test the result with the probe endpoint, then save it as `brim_providers/<code>/plugin.py`, beside an
    `__init__.py` holding only a docstring, and restart: it is auto-discovered.

---

## 🔄 Flow {: #flow }

The system calls plugin methods in two phases:

```mermaid
graph TD
    subgraph "Phase 1 — Detection (upload, and first read after an update)"
        D1["File uploaded"] --> D2["can_parse(file_path)<br/><small>Quick header/extension check</small>"]
        D0["Original read after an update<br/><small>plugins_signature ≠ app version</small>"] --> D2
        D2 -->|true| D3["Plugin listed as<br/>compatible option"]
        D2 -->|false| D4["Skip"]
    end

    subgraph "Phase 2 — Parsing (user selects plugin)"
        P1["parse(file_path, broker_id)<br/><small>Full parsing</small>"] --> P2["Returns:<br/>• BRIMParseOutput"]
        P2 --> P3["User reviews<br/>in preview UI"]
        P3 --> P4["POST /transactions<br/><small>Core handles persist</small>"]
    end

    D3 ~~~ P1

    style D0 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style D1 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style D2 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style D3 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style P1 fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style P2 fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style P3 fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style P4 fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
```

| | Plugin | Core |
|---|---|---|
| **Does** | Reads the broker-specific format and converts it to standard `TXCreateItem` DTOs | File storage, asset matching, duplicate detection, database persistence |

- **Phase 1** runs when a file is uploaded: every registered plugin is asked whether it can parse the file, and
  the compatible ones are listed for the user. It runs again, once per app version, when an original detected by
  another version is read ([lifecycle](#compatible-plugins-lifecycle)).
- **Phase 2** runs when the user selects a plugin: it parses the file, the user reviews the result and confirms.
- **Report sets.** A bank that splits one account across several exports (Danske Bank: a custody XLSX and a cash
  CSV) adds a step: the exports uploaded together form a set, the plugin combines them, and phase 2 parses the
  combined file ([Multi-report plugins](report_sets.md#report-sets)).

### 🎯 `can_parse` claims only what `parse` reads

A file's `compatible_plugins` are what the import wizard offers for it, so `can_parse` must not claim a file that
`parse` would refuse, fallback plugins included.

- **The Generic CSV** (`broker_generic_csv`, `detection_priority` 0) says `True` only for a `.csv` whose header row
  names both required columns, `date` and `type`, directly or through a multilingual alias of `HEADER_MAPPINGS`
  (`data`, `fecha`, `datum`…; `tipo`, `operazione`, `action`…).
- **A file no plugin recognises** is offered every plugin. Parsing it with a single-file plugin whose `can_parse`
  says no answers 400 `Plugin '<name>' cannot parse file '<file name>'` (the plugin's `provider_name`, the name the
  file was uploaded with), plus `: <reason>` when the plugin says why
  ([`cannot_parse_reason`](refusals.md#cannot-parse-reason)). The file moves to `failed` with that message.

**The one extension.** A plugin may claim a file it recognises as its own broker's even when it cannot import it,
provided `parse` explains what is wrong: no transactions and one `BRIMNotice`, in the file's language, saying what
to upload instead. `cannot_parse_reason` stays `None`, `parse` succeeds, and the file moves to `parsed` with the
notice.

!!! example "DEGIRO's orders list"

    DEGIRO's **Transactions** export lists orders only: no dividends, deposits, withdrawals or currency conversions.
    `broker_degiro` claims it next to the Account Statement (`_layout` tells the two apart); its `parse` returns no
    transactions and the `degiro_orders_list` warning, which asks for the Account Statement.

### ♻️ The lifecycle of `compatible_plugins` {: #compatible-plugins-lifecycle }

A file's `compatible_plugins` is detected once per app version, not once for the file's whole life (`storage.py`).

```mermaid
flowchart LR
    U["Upload"] --> S["Stored list<br/>+ plugins_signature"]
    S --> R{"Read: signature =<br/>running version?"}
    R -->|yes| T["Trust stored list"]
    R -->|no| D["Detect again,<br/>save new list"]
    D --> S
```

1. **At upload**, `save_uploaded_file` asks every plugin (`BRIMProviderRegistry.get_compatible_plugins`) and stores
   the list in the file's sidecar with `plugins_signature`: `detection_signature()`, which is the app version
   (`get_version()`).
2. **On read** — `get_file_info` and `list_files`, so also the wizard's Plugin column, its set grouping
   (`setPluginFor`) and `collect_members` — an original whose stored signature is missing or differs from the
   running version is detected again, on the data file beside its sidecar, whatever its status. The read returns
   the new list and saves it with the current signature.
3. **Kept as stored**: a combined file is never detected again (its list is the plugin that built it). An original
   whose data file is gone, or whose detection fails, keeps its stored list and nothing is saved: the next read
   tries again.

**The effect.** After an update, a plugin added or changed since a file's upload is offered for it, and one that
does not read it any more drops out. Files uploaded together (one `batch_id`) before a
[report-set](report_sets.md#report-sets) plugin could read them from their set, without a new upload.

??? info "Files from an earlier version"

    A sidecar with no `plugins_signature` (a file uploaded before 1.2) is detected again on its next read. Files
    uploaded with 1.1.0 or earlier carry no `batch_id`, so they belong to no set: each is offered the set plugin,
    whose parse answers 422 `set_required`. Upload them again, together.

**For a plugin author** there is nothing to implement, but `can_parse` answers are cached per app version:

- a change to `can_parse` reaches files already uploaded with the next app version, and needs no `plugin_version`
  bump: that version covers what `parse` and `combine` output, not detection;
- a `can_parse` that raises counts as `False` (`get_compatible_plugins` skips the plugin), cached like any other
  answer until the next version: never raise;
- in a development checkout the version is `git describe --tags --always --dirty`, unless `LF_APP_VERSION` is set
  ([Version Stamps](../../../docs/release-pipeline/version-stamps.md#version-stamps)), read once per process. An edited `can_parse`
  reaches files already uploaded only once that string changes (a commit) and the server restarts, or upload the
  file again.

**Locking.** The detection takes no lock, because it only reads the file. The save takes the
[broker metadata lock](#broker-metadata-lock), reads the sidecar again under it and writes only if the sidecar is
still where it was read and still lacks the current signature, changing only `compatible_plugins` and
`plugins_signature`: a move, a deletion or another write made meanwhile is never undone.

Because a read may open the file, the API calls `get_file_info` (from `get_brim_file_with_access` in
`api/v1/brokers/guards.py`) and `list_files` (from `files.py`) through `asyncio.to_thread`.

### 🔒 The broker metadata lock {: #broker-metadata-lock }

Every write of a broker's sidecars holds that broker's lock, `broker_metadata_lock(broker_id)`
(`_broker_metadata_lock` inside `storage.py`). A plugin never takes it: the core does, around its own writes.

| | |
|---|---|
| **In the process** | A re-entrant `threading.RLock` per broker |
| **Across processes** | An advisory `fcntl.flock` on `broker_reports/.locks/broker_<id>.lock` (`broker_none.lock` for the legacy files at the root of a status folder), taken once by the outermost block of a thread and released when that block ends, on an exception too |
| **Why across processes** | A server may run several uvicorn workers (`./dev.py server --workers N`); the Docker image runs one |
| **Holders** | The upload (`save_uploaded_file`, around its sidecar write), `_update_metadata`, `save_combined_file`, `save_parse_result`, `_move_file` (`move_to_parsed`, `move_to_failed`), `delete_file`, and the save of a re-detection |
| **Key** | The broker of the sidecar's folder, `<status>/broker_<id>/`; a move changes only the status folder, so every writer of a file takes the same lock |

- **Reads take no lock**: every write is an atomic rename (`_write_metadata_atomic`), so a reader sees the old
  sidecar or the new one.
- **Never across an `await`**: re-entrant within a thread, the lock would let two coroutines of the event loop in
  together. `combine_set` holds it in a worker thread, from the reuse check to the save
  ([`POST /sets/combine`](report_sets.md#the-set-and-its-api)).

---

## 🧭 Real-world reference plugins

Copy the structure of an existing, well-tested plugin rather than starting from scratch:

| File | Best example of |
|------|-----------------|
| `backend/app/services/brim_providers/broker_directa/plugin.py` | Equity/ETF, index-based columns, Italian types, ISIN grouping, tax/fee linking |
| `backend/app/services/brim_providers/broker_generic_csv/plugin.py` | Column auto-detection, locale-aware number parsing |
| `backend/app/services/brim_providers/broker_coinbase/plugin.py` | Crypto assets (symbol, no ISIN), staking as `REWARD` valued on receipt, separate fee tx |
| `backend/app/services/brim_providers/broker_revolut/plugin.py` | **One plugin, two formats** (invest + crypto) via header detection |
| `backend/app/services/brim_providers/broker_intesa/plugin.py` | CSV/XLSX, two layouts in one plugin; patrimonio snapshot → liquidity `DEPOSIT` when present + per-holding `ADJUSTMENT` seed with per-unit `cost_basis_override` |
| `backend/app/services/brim_providers/broker_credit_agricole/plugin.py` | **Richest wizard integration** and the **second report set** (securities + account exports, each in CSV or XLSX): 4-tier causale registry, evidence tables, `info` notices, blocking and splitting field todos. Read it before designing any `field_todos` |
| ↳ same | Rule M with `most_rows`, pairing on the value date, balances that open the cash and turn a hole into a correction, par-100 bond maturity split, succession rows as cashless `ADJUSTMENT` ([Multi-report plugins](report_sets.md#report-sets)) |
| `backend/app/services/brim_providers/broker_saxo/plugin.py` | Mixed trade/cash rows, verb-in-text events, localized verbs |
| `backend/app/services/brim_providers/broker_danske_bank/plugin.py` | **Report set** (custody XLSX + cash CSV): roles, a pure `combine` with pairing, zones and truth points on segments, the parse of its combined file, notices with codes, in the `_*.py` modules beside `plugin.py` ([Multi-report plugins](report_sets.md#report-sets)) |
| `backend/app/services/brim_providers/broker_degiro/plugin.py` | **One layout in many languages**: the Account Statement read by column position, the notice language picked from the header (`_detect_language`), **linked `FX_CONVERSION` pairs** ([Linked pairs](signs_and_pairs.md#linked-pairs)), and its orders list claimed and answered with one notice ([the extension](#flow)) |

---

## 📚 In this guide

- 🧭 **[Import rules](import_rules.md)** — the mandatory rules: verbatim figures, currencies, dates, rows left out,
  the digits of a figure, the language of warnings, fake asset IDs, several formats in one plugin.
- 📋 **[The plugin contract](contract.md)** — the ABC methods, the base-class helpers, a full example,
  auto-discovery, canonical imports, a plugin with a setting.
- 🗣️ **[Refusals and parse failures](refusals.md)** — saying why a file is refused, with a sentence and a code, and
  how a failed parse reaches the wizard.
- ➕ **[Signs and pairs](signs_and_pairs.md)** — sign conventions per type, per-unit cost basis, bond maturities, tax
  refunds, linked pairs.
- 📡 **[Talking to the import wizard](wizard.md)** — notices, evidence, rows left out, field todos, splits, context
  keys, per-asset notices and the maturity advisory, the opening-date gate.
- 🧺 **[Multi-report plugins](report_sets.md)** — the shared core, roles, the set and its API, `combine`, tags,
  tests.
- 🗺️ **[Report-set zones](report_set_zones.md)** — zones and outcomes, truth points, the history start H0, Crédit
  Agricole vs Danske, `POST /brokers/import/gap-fix`.
- 🧪 **[Registration](registration.md)** — the sample for the tests, the name and description, the favicon, the
  user-facing docs.

---

## 🔗 Related Documentation

- [BRIM Architecture](../../../backend/brim/architecture/index.md) — Full pipeline design
- [Generic CSV Provider](../../../backend/brim/generic_csv.md) — User-configurable CSV mapper (reference implementation)
- [Providers List](../../../backend/brim/providers_list.md) — All supported brokers
- [Registry Pattern Overview](../registry_pattern.md) — How the plugin system works
