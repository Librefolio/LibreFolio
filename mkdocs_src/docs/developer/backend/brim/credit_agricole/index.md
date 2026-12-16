# 🏦 Crédit Agricole Importer

`broker_credit_agricole` imports the two Italian exports of Crédit Agricole as one **report set**
(version **2.2.0**):

- the securities movements, *Lista Movimenti Deposito Titoli* (role `securities`);
- the account movements, *Lista Movimenti Conto* (role `account`, optional: a securities export alone is a complete set).

Each export is a CSV or an XLSX, and each may be downloaded several times. The plugin lives in
`backend/app/services/brim_providers/broker_credit_agricole/`. It is a report-set plugin like
[Danske Bank](../danske_bank/index.md) and shares its core with it
([`brim_report_set_core.py`](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-set-core)). Its wizard
integration — a causale registry, evidence tables, blocking and splitting field todos — is the reference of the
[BRIM Plugin Guide](../../../architecture/patterns/brim_plugin_guide/wizard.md#talking-to-the-import-wizard).

The plugin's `docs_url` points to the user's view, [Crédit Agricole](../../../../user/transactions/import/credit_agricole/index.md).

!!! info "Why a set"

    A coupon, a purchase, a fund redemption or a maturity is a row in each export. Read apart, every such fact
    would count twice, and the securities export, which has no cash, would need a counter-entry. The set is paired
    row by row: one transaction per fact, with the cash the account states.

---

## 🗺️ The flow

```mermaid
flowchart LR
    A["Securities exports<br/>(CSV / XLSX)"] --> D["detect_role<br/>describe_member"]
    B["Account exports<br/>(CSV / XLSX)"] --> D
    D --> P["describe_set<br/>(preview: segments, holes, notices)"]
    D --> C["combine → Analysis<br/>merge, classes, pairs,<br/>balances, truth points"]
    C --> F["Combined file<br/>(lf_*, securities:*, account:*)"]
    F --> R["parse → CombinedParser<br/>+ Booking"]
    R --> H["apply_history<br/>(H0, checkpoints kept)"]
    H --> W["Import wizard<br/>review"]
    W --> G["gap-fix<br/>(cash correction, verifications)"]
```

`combine` is a pure function of the files; `parse` reads **only** the combined file.

| Module | Content |
|---|---|
| `plugin.py` | The contract: roles, `detect_role`, `describe_member`, `describe_set`, `combine`, `parse` |
| `_rows.py` | Reading the exports as rows and the XLSX header (*testata*) |
| `_classify.py` | The causale registry and the pure functions that name a row |
| `_report_set.py` | The analysis (`Analysis`): several downloads, classes, pairs, balances, truth points; `describe_member`, `describe_set` |
| `_combined.py` | The combined file (`TableBuilder`) and its parse (`CombinedParser`) |
| `_booking.py` | `Booking`: from one line of the combined file to transactions, todos and notices |

---

## 🔖 Version {: #versions }

- `plugin_version` is **2.2.0**; its comment in `plugin.py` lists what each version changed.
- A file read alone raises `BRIMSetRequiredError` (HTTP 422 `set_required`), naming the required roles it is missing (none for a
  securities export, which is a set by itself; `securities` for an account export).
- The history tag is `credit_agricole`.

??? info "Transactions from an earlier version"

    The single-file plugin (up to 1.5.0) imported each export on its own, the securities export with an automatic
    counter-entry (`auto_cash`) per row. Its transactions carry the same tag, `credit_agricole`, and get no warning
    and no clean-up.

    A set imported with 2.1.0 left out the securities rows before the first account export. 2.2.0 imports them with their
    own cash and the tag `no_account_cover`, but the rows an earlier import already holds are not offered again: to get that
    older history, delete the broker's Crédit Agricole transactions and import again.

---

## 🧪 Samples and tests

- `backend/app/services/brim_providers/broker_credit_agricole/sample_reports/` holds the synthetic members of the
  two sets declared in `test_sample_sets`, beside single exports that other suites read:
    - `credit_agricole-securities.csv` + `credit_agricole-account.xlsx`: a closed month with every kind of fact (a
      coupon with withholding, a purchase, a placement, a fund redemption, a maturity, a transfer in) and a
      securities row with no counterpart;
    - `credit_agricole-gap-securities.xlsx` + `credit_agricole-gap-account-1.xlsx` +
      `credit_agricole-gap-account-2.xlsx`: two account exports with a month in between, which is a hole.
- `backend/test_scripts/test_external/test_brim_credit_agricole.py` (`./dev.py test external brim-credit-agricole`)
  pins the plugin's rules on files written under a temporary folder: reading, detection, several downloads,
  classes, pairing, balances and holes, in-flight cash, zones, `describe_set`, the combined file and its parse.
- The generic suite of report-set plugins (`./dev.py test external brim-providers`) combines every declared set
  and parses the combined file; a member alone must raise `BRIMSetRequiredError`.

---

## 📚 In this guide

- 🗂️ **[Detection and rows](detection.md)** — roles, XLSX header, several downloads, row classes
- 🔗 **[Pairing and balances](pairing_and_balances.md)** — pairs, outcomes, holes, truth points, combined file
- 🧾 **[What the parse writes](parse.md)** — transactions per line, notices and todos
- 💳 **[Account rows on their own](account_rows.md)** — causale registry, linked charges, trades, maturities

## 🔗 Related

- [BRIM Plugin Guide → Multi-report plugins](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-sets)
- [Danske Bank Importer](../danske_bank/index.md)
- [BRIM Architecture](../architecture/index.md)
- [BRIM Providers List](../providers_list.md)
