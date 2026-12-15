# 🏦 Danske Bank Importer

`broker_danske_bank` imports the **equity savings account** (*osakesäästötili*) of Danske Bank
Finland from two exports that only make sense together: the custody transactions (XLSX) and the
cash statement (CSV). It is LibreFolio's reference **report-set plugin**.

- **Code** — `backend/app/services/brim_providers/broker_danske_bank/` (the modules are in the table below), `plugin_version`
  1.2.1, 🔬 Alpha: built from the exports of one account, shared in
  [issue #26](https://github.com/Librefolio/LibreFolio/issues/26).
- **Shared core** — `backend/app/services/brim/brim_report_set_core.py` (`core` in this guide):
  merging, pairing, segments and zones, shared with Crédit Agricole.
- **User view** — [Danske Bank](../../../../user/transactions/import/danske-bank/index.md): the
  plugin's `docs_url` points there, and so do the set card's *How to export it* links.

This guide covers what is specific to Danske Bank. The generic machinery — membership by upload
batch, `/sets/preview` and `/sets/combine`, the history start (H0), `/gap-fix` — is in the pages
under [Related](#danske-related).

```mermaid
flowchart LR
    K["custody XLSX"] --> A["_Analysis<br/>read · merge files · classes<br/>pairs · zones · proofs"]
    C["cash CSV"] --> A
    A --> T["_TableBuilder<br/>combined CSV"]
    T --> P["_CombinedParser<br/>transactions · todos<br/>notices · truth points"]
    P --> H["apply_history<br/>H0"]
    H --> G["wizard review,<br/>then /gap-fix"]
```

| Module | Content |
|---|---|
| `plugin.py` | The provider: roles, detection, `describe_set`, `combine`, `parse` |
| `_common.py` | Constants, the logger, text, number and date helpers |
| `_rows.py` | The source rows of the two exports and how they are read |
| `_classify.py` | The class of a custody row and of a cash row |
| `_pairing.py` | Pairing, segments and zones, the balance chain, the position proofs |
| `_analysis.py` | `_Analysis` |
| `_table.py` | `_TableBuilder` |
| `_parse.py` | `_CombinedParser`, its notices and todos |

`describe_set` and `combine` both build an `_Analysis` of the members; `combine` writes it out
through `_TableBuilder`, and `parse` reads back only the combined file (`_CombinedParser`). A
custody or cash file parsed alone raises `BRIMSetRequiredError`, naming the other role.

## 📚 In this guide

- 🗂️ **[Exports, detection and row classes](detection_and_rows.md)** — roles, detection, row
  classes, what the parse writes.
- 🔗 **[Pairing, zones and the combined file](pairing_and_zones.md)** — pairs, segments, outcomes.
- 📍 **[Truth points](truth_points.md)** — checkpoints, trades in flight, the `gap_fix` corrections.
- 💶 **[Charges, demergers and notices](charges_and_notices.md)** — commission split, linked tax,
  demergers, notices.

---

## 🚦 Set statuses

| Where | Status | For a Danske set |
|---|---|---|
| `/sets/preview`, per role | `present`, `missing`, `excess` | `excess` never occurs: both roles are `multiple` |
| `/sets/preview`, `complete` | every required role present, no excess, no mixed accounts | mixed accounts can only come from custody files |
| `/sets/preview`, `missing` | the period a missing export must cover | a missing cash statement: from the eve of the first custody trade date to the last one; a missing custody export: no period |
| Step `upload` | after an upload, **Next** stays once on `upload` while a set of the session is incomplete | names the missing export, its extension and its period |
| Set card (`data-set-status`) | `loading` *Checking…*, `complete` *Complete*, `incomplete` *A file is missing* or *Cannot be combined*, `error` *Check failed* | *Cannot be combined* means mixed accounts; *Already analysed* is added when a parsed combined file of exactly these members exists |
| Files table | **Set of ‹date›**, **Incomplete**, **Combined**, **Used in a combined file**, **To re-combine** | [Import Wizard → Badges](../../../frontend/components/features/import-wizard/report-sets.md#report-set-badges) |

The cash role's coverage warnings (`must_cover: custody`) never block the set:

- `coverage_starts_late` — the statement starts after the eve of the first custody trade date. The
  set still opens on that eve ([A cash statement that starts later](truth_points.md#a13-opening)).
- `coverage_ends_early` — the statement ends before the last custody trade date.

How the user changes a set (*Read as*, *Remove from the set*) is generic:
[Import Wizard → How a set is read](../../../frontend/components/features/import-wizard/set-reading.md#set-read-as).

---

## 🧪 Samples and tests

- `backend/app/services/brim_providers/broker_danske_bank/sample_reports/` holds the **main** set
  (`danske_bank-custody.xlsx`, `danske_bank-cash.csv`) and the **gap** set
  (`danske_bank-gap-custody-1.xlsx`, `danske_bank-gap-custody-2.xlsx`, `danske_bank-gap-cash.csv`):
  synthetic values on the real column layout, declared in `test_sample_sets` (the folder holds no
  README).
- `./dev.py test external brim-danske-bank` (`test_external/test_brim_danske_bank.py`) pins the
  plugin's own rules. `TestOperationDateTruths` covers the operation date, the truths in flight and
  the opening of a cash statement that starts later, end to end through the gap-fix of a first
  import; `TestLinkedCharges` covers the commission split and the linked tax.
- The generic suites are listed in
  [Testing a report-set plugin](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-set-tests).

## 🔗 Related {: #danske-related }

- [Danske Bank — user guide](../../../../user/transactions/import/danske-bank/index.md)
- [BRIM Architecture → Report sets](../architecture/workflow.md#report-sets)
- [BRIM Plugin Guide → Multi-report plugins (report sets)](../../../architecture/patterns/brim_plugin_guide/report_sets.md#report-sets)
- [Import Wizard → Report sets](../../../frontend/components/features/import-wizard/report-sets.md#report-sets)
- [BRIM Providers List](../providers_list.md)
