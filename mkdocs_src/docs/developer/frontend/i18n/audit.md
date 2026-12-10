# 🔍 Audit and Gates

`./dev.py i18n audit` reports translation coverage, key usage and, optionally, duplicate values across the four
languages; the gates hold the rules in the test suite.

## 📋 Run the Audit

The audit reads the sources merged per language without the English fallback, so a translation a source lacks is
reported missing. It starts with the strict check of the sources (*Checking the sources (strict)*).

```bash
# Default: warnings only, on the terminal (no full translation table)
./dev.py i18n audit

# Include the duplicate-value analysis
./dev.py i18n audit --duplicates

# Full Markdown report (adds the complete translation table), on the terminal
./dev.py i18n audit --format md

# Excel workbook: i18n-audit.xlsx in the current directory
./dev.py i18n audit --format xlsx

# Markdown and Excel files in a chosen directory
./dev.py i18n audit --format both --output ./reports/

# Markdown report to a chosen file
./dev.py i18n audit --format md --output i18n-report.md
```

| Flag | Description |
|------|-------------|
| `--format`, `-f` | `none` (default): warnings only, on the terminal. `md`: the full Markdown report, on the terminal or, with `--output`, in a file. `xlsx`: an Excel workbook. `both`: the `md` and `xlsx` files. |
| `--output`, `-o` | Directory or file path for file output (default: the current directory). A directory receives `i18n-audit.md` / `i18n-audit.xlsx`; a path ending in `.md` or `.xlsx` is used as given. |
| `--duplicates`, `-d` | Also report keys sharing the same value (case-insensitive), grouped by how many of the four languages share it: 🔴 all four, 🟠 three, 🟡 two, 🟢 one. |

- **Markdown only**: the key-usage verdicts below appear in the Markdown output (terminal or `.md` file).
- **The workbook** holds the translation table, the missing translations, a coverage summary and, with
  `--duplicates`, one sheet per tier.
- **Exit status 1** when a key the backend assigns in a metadata field (`message_i18n_key="…"`, `label_key="…"`, an
  `x-i18n-key` or `x-tooltip-key` schema entry) is missing from the catalogue, or when the sources break a rule of the
  strict check (*Source problems* in the summary). Unused keys never fail it.

## 🧾 What the Audit Reports {: #what-the-audit-reports }

Besides coverage and the optional duplicates, the audit gives every catalogue key one of three verdicts. The
classifier is `classify()` in `scripts/i18n_usage.py`, called by `generate_unused_keys_report()` in
`frontend/scripts/i18n-audit.py`.

| Verdict | Meaning | Report section |
|---------|---------|----------------|
| **used** | Proven by the evidence below. | not listed |
| **not verified** | Under a real dynamic family, or only under a legacy truncated prefix (listed as *Dynamic prefixes detected*): the final segment is built at runtime and named nowhere. **Not evidence of death.** | 🔵 Not Verified |
| **dead** | No evidence anywhere. The only actionable list. | ❌ Likely Unused |

### 🧪 How the Evidence Is Gathered

- **Product sources only**: `*.svelte`, `*.ts` and `*.js` under `frontend/src/`, plus the Python sources of
  `backend/app/`. Tests prove nothing: `*.test.ts`, `*.spec.ts` (and their `.js` twins), anything under `__tests__/`
  or `__mocks__/`.
- **Generated clients are skipped**, even where imported: `./dev.py api sync` writes `generated.ts`,
  `generated-tools.ts` and `*.generated.ts` into `frontend/src/lib/api/`, ignored by git, so a verdict resting on them
  would change on a fresh clone. The backend they come from is read directly.
- **Any whole-key literal counts**, whatever receives it: wrappers (`translateOr($_, 'k', …)`, `label('k', …)`,
  `tr('k', …)`), props (`afterCopyKey: 'k'`), backend dictionaries and `..._i18n_key=` fields.
- **Templates are expanded**: string constants (`` `${NS}.leaf` ``), literal conditionals (`cond ? 'a.b' : 'a.c'`),
  typed unions and single-literal parameter types (`prefix: 'errors'`), nested templates, camelCase continuations
  (`` `…scheduler.historyDays${day}` ``) and `'ns.' + code` concatenations.
- **A family** is a key whose final segment is built at runtime, backend f-strings included
  (`f"aiExport.additionalData.reason.{reason}"`).

### 👪 Family Members

- **A member is proven** by the backend's string literals, or by what the file building the family names
  (`titleKey:` values, the values of an indexed map).
- **A code matches in capitals or lower case**: `IN_TRANSIT` proves `brokers.lots.modal.state.in_transit`. A code may
  begin with a digit (`"3m"` proves `aiExport.additionalData.period.3m`), but a number or a sentence is no code.
- **A narrow family** (at least two segments deep, `risk.assetSet.band.`, or a camelCase continuation) also accepts
  the words its file quotes and those of the modules that file imports directly.
- **Every import form counts** (static, type-only, re-export, dynamic `import()`, relative or `$lib`):
  `CorrelationHeatmap.svelte` builds `` `risk.assetSet.band.${band}` ``, and the band names live in the
  `correlationHelpers.ts` it imports.
- **One hop only**: a word two imports away, or in a module the file does not import, proves nothing; a wide family
  (`` `ns.${x}` ``) reads no import.

### 🧩 Shapes

A template with several runtime segments, or with one before a literal tail
(`` `assets.providerParams.${code}.${kind}.${field.key}` ``, `` `assets.panels.${panel.id}Hint` ``), keeps its shape.

- Each runtime segment becomes a slot of exactly one segment; a segment that resolves (a constant, a union such as
  `kind: 'label' | 'description'`) takes only its values.
- A key with that shape is used when every slot is a word of the building file, of a module it imports directly, or a
  backend code. One slot named nowhere leaves the key not verified; a key with an extra segment does not match.
- A template without a dotted literal head (`` `${a}.${b}` ``) has no shape: any two quoted words would make a key.

### ℹ️ Informational Sections

- **👻 Backend Families Without Catalogue Keys** lists the prefixes the backend builds inside an existing namespace
  with no catalogue key under them. It never counts as unused.
- **📦 Kept Alive Only by Unreferenced Sources** lists the keys whose verdict would weaken without the sources no
  SvelteKit entry reaches, each with the verdict it would then get (`→ dead` or `→ not verified`), then every
  unreferenced source. A file nothing reaches renders nothing, yet still proves the keys it reads.
- **The entries** are the route files under `frontend/src/routes/` (`+page`, `+layout`, `+error.svelte`, `+server`,
  `.server` variants, layout resets such as `+page@.svelte`), the root hooks (`hooks.ts`, `hooks.server.ts`,
  `hooks.client.ts`) and the service worker.
- **Reachability** follows every import form above, dynamic `import()` included. A `.d.ts` file is never reported, and
  a test is no source, so a component imported only by tests is unreferenced.
- **The 📦 section** appears only when some key depends on such a source and changes no verdict: decide whether the
  source is dead, then remove it with its keys.

## 🛡️ Gates {: #gates }

| Unit | What it holds |
|------|---------------|
| `./dev.py test utils gate-i18n-catalog` | The library's rules, each proven both ways on synthetic trees, and the repository's sources: a strict merge, the four languages, the generator's format, the ignore rules, and no generated file tracked beside `base/` (`backend/test_scripts/test_utilities/test_i18n_catalog_gate.py`). |
| `./dev.py test utils gate-plugin-i18n-ownership` | Each plugin's keys in its own fragment, judged by the metadata its registry publishes: see [The Ownership Gate](../../architecture/patterns/registry_pattern.md#plugin-i18n-gate). |
| `./dev.py test utils gate-i18n-usage` | The audit's three-verdict classifier, `scripts/i18n_usage.py` ([What the Audit Reports](#what-the-audit-reports)). |
