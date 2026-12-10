# 📥 BRIM Architecture

**BRIM (Broker Report Import Manager)** imports transactions from broker export files: CSV, XLSX, PDF, or any other
format a plugin reads. Each broker format is a plugin; the wizard shows what the plugin read before anything is saved.

## 🔄 The workflow

```mermaid
graph TD
    A["1. Upload broker files<br/>(one batch_id per wizard session)"] --> B{"2. Plugin detection<br/>(can_parse of every plugin)"}
    B -->|Single-file plugin| C["3. Parse & preview"]
    B -->|Report-set plugin| S["3a. Combine the set<br/>(or reuse its combined file)"]
    B -.->|No plugin recognises the file| R["Every plugin offered:<br/>the parse guard refuses it (400)"]
    S --> C
    C --> E["4. Unify assets"]
    E --> X["5. Fix flagged rows"]
    X --> I{"6. Duplicate check"}
    I --> F{"7. Opening-date gate"}
    F --> G["8. Review & confirm"]
    G -->|Report set with truth points| Z["9. Align with the bank<br/>(gapFix)"]
    G --> H["Bulk transaction editor"]
    Z --> H
    H --> DB[(Database)]

    subgraph User Actions
        A
        E
        X
        F
        G
        Z
    end
```

The wizard steps are `upload → select → analyze → assets → fix → duplicates → review → gapFix`. **`assets`, `fix`,
`duplicates` and `gapFix` are conditional**: each is skipped when it has nothing to ask, so a clean single-file import
is a three-click flow. What each step does: [Workflow](workflow.md).

## 📚 In this guide

- 🪜 **[Workflow](workflow.md)** — the nine steps, report sets, the duplicate check
- 📂 **[Files](files.md)** — where a report file lives, its sidecar, who may reach it
- ⚡ **[Concurrency](concurrency.md)** — the parse process pool, its warm-up, the browser's connection limit
- 📤 **[Parse contract](parse_contract.md)** — what a plugin returns, rows left out, linked charges, the plugin folder
- 🎛️ **[Settings](settings.md)** — plugin settings in BRIM, and the contract of a field
- 🗒️ **[Plugin notes](plugin_notes.md)** — DEGIRO, Intesa Sanpaolo and eToro behind their user pages
- 🏛️ **[Fineco](fineco.md)** — the Fineco plugin in detail

## 🔗 Related

- **[Crédit Agricole Importer](../credit_agricole/index.md)** — Report set (securities + account), pairing, balances and holes, causale registry, account trades and maturities
- **[Generic CSV Provider](../generic_csv.md)** — Format reference + sign conventions + LLM tip
- **[Providers List](../providers_list.md)** — All currently supported brokers
- **[BRIM Plugin Guide](../../../architecture/patterns/brim_plugin_guide/index.md)** — How to write a new broker plugin
- **[Multi-report plugins (report sets)](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-sets)** — The report-set contract, its API and the gap-fix
