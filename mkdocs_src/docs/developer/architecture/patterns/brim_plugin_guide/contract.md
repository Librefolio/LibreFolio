# 📋 The plugin contract

What a BRIM plugin class must and may implement, the base-class helpers it calls, a complete example, and how the
registry finds it.

---

## 📋 ABC Methods

### ✅ Required (Abstract)

| Method | Signature | Description |
|--------|-----------|-------------|
| `provider_code` | `@property → str` | Unique identifier, and the name of the plugin's folder (e.g., `"broker_directa"`). Must `return` a **string literal** (see below) |
| `provider_name` | `@property → str` | Display name, in English (e.g., `"Directa CSV"`); the UI shows the value of `brimPlugins.<code>.name`, in the user's language ([Register the name and description](registration.md#plugin-name-i18n)) |
| `description` | `@property → str` | Brief description for the UI, in English; the UI shows the value of `brimPlugins.<code>.description` |
| `can_parse(file_path)` | `→ bool` | Quick check whether this plugin can parse the file (extension, header row) |
| `parse(file_path, broker_id)` | `→ BRIMParseOutput` | Full parsing: a `BRIMParseOutput` holding transactions, warnings and extracted asset info |

!!! warning "`provider_code` must `return` a string literal"

    Write `return "broker_my_bank"`, never a module constant (`return PROVIDER_CODE`) or an expression.
    `provider_name` and `description` follow the same rule. Two tools read them **from the source, without
    importing the module**:

    - the plugin-text test in `frontend/src/lib/components/ui/select/optionFilter.test.ts` (run by
      `./dev.py test front-utility core-unit`) scrapes every `broker_*/plugin.py` for what `provider_code`,
      `provider_name` and `description` return. It fails, as a whole suite, on anything but string literals
      (adjacent literals and a parenthesised run of literals are accepted; an f-string, a name, a call or a `+` are
      not);
    - the test runner's `_PROVIDER_CODE_RE` in `scripts/test_runner/_backend_external.py` builds the list of BRIM
      codes shown in the `--providers` / `--exclude-providers` help: a plugin it cannot read is missing from that
      list (the filter itself still works, because the option has no fixed choices).

### 🔧 Optional (Override)

| Method | Default | Description |
|--------|---------|-------------|
| `supported_extensions` | `['.csv']` | Accepted file extensions |
| `detection_priority` | `100` | Auto-detection priority (higher = checked first). Use 0-49 for generic plugins |
| `cannot_parse_reason(file_path)` | `None` | Why `can_parse` refuses a file, in one short sentence the user can act on, appended to the parse guard's 400 ([Saying why a file is refused](refusals.md#cannot-parse-reason)) |
| `cannot_parse_detail(file_path)` | wraps `cannot_parse_reason`, no code | The same refusal as a `BRIMRefusal`, with a stable `code` the frontend translates and its `context`, asked by the import wizard right after an upload ([Saying why with a code](refusals.md#cannot-parse-detail)) |
| `icon_url` | `None` | Broker favicon URL for the UI ([Favicons](registration.md#favicons)) |
| `docs_url` | `None` | Link to a user-facing MkDocs page. Leave `None` if no page exists (avoids dead links) ([user-facing docs](registration.md#user-docs)) |
| `plugin_version` | `"1.0.0"` | Semver of the parsing logic: **bump it** whenever the output for the same input changes |
| `test_file_pattern` | `None` | Single filename substring the test suite uses to map a sample → this plugin |
| `test_file_patterns` | derived from `test_file_pattern` | **List** of filename substrings when one plugin owns several export formats (e.g. `["revolut-invest", "revolut-crypto"]`) |
| `report_roles` (and the rest of the report-set contract) | `[]` | Non-empty turns the plugin into a **report-set plugin** ([Multi-report plugins](report_sets.md#report-sets)) |
| `generate_static_url(path)` | — | Helper to build `/api/v1/uploads/plugin/brim/{path}`, with `path` = `<plugin folder>/<file>` (the file is in the plugin's own `static/` folder) |

---

## 🧰 Base-class helpers you should use

Defined on `BRIMProvider`: call these instead of re-implementing them.

| Helper | Use it in | What it does |
|--------|-----------|--------------|
| `self._read_file_head(file_path, num_lines=15)` | `can_parse` | Reads the first N lines trying `TEXT_ENCODINGS` (module constant in `brim_provider.py`) in order: UTF-8 (with or without BOM), then Windows-1252, then Latin-1, which always decodes |
| `self.detect_csv_delimiter(file_path)` | `parse` | Sniffs the delimiter (`,` `;` `\t`) via `csv.Sniffer` with a char-count fallback; reads the head with the same `TEXT_ENCODINGS` fallback |
| `self._open_head(file_path, newline=None)` | `can_parse`, when you must read the header with `csv` | `_open_text` on the beginning of the file: at most `HEAD_SIZE` (256 KB), cut at a whole line |
| `self._open_text(file_path, newline=None)` | `parse` | Drop-in replacement for `open(...)`: an in-memory text stream decoded with `TEXT_ENCODINGS`; `newline=""` keeps line endings for `csv` |
| `self._create_transaction(row_num, transactions, validation_issues, context, **tx_fields)` | `parse` | Builds a `TXCreateItem` and appends it, or records structured `BRIMValidationIssue`s on `ValidationError` (below). **Never** call `TXCreateItem(...)` directly |

!!! warning "`can_parse` reads only the beginning of the file"

    Every plugin is asked about every report uploaded, inside the server process. An Excel file read whole takes about
    a hundred times its size in memory, so use the helpers for `can_parse` above, never `_open_text` or `io.read_rows`.
    The one exception is a file already known to be yours by its header: Scalable then reads the account of every row,
    because a file that mixes two accounts is refused.

**What `_create_transaction` records** for each validation error:

- the error's `code` and message;
- the `field` of a field's error (a packed business rule's sub-errors name none);
- `params` by the batch's rule, shared in `backend/app/utils/pydantic_errors.py` (`error_params()`, `loc_to_field()`;
  [Per-type rules](../../../backend/transactions/service/type_rules.md#per-type-rules)): every error's plain context, a business
  rule's `{type}` as a field's `{max_length: 500}`, and `null` when the context is not plain data (a `value_error`)
  or there is none.

What several plugins do the same way is a function of `_brim_io.py` (imported as `io`):

| Function | What it does |
|----------|--------------|
| `io.first_line_has(path, labels)` | For `can_parse`: a `.csv` whose first line holds every label (lower case, anywhere in the line) |
| `io.read_head_rows(path, limit)` | For `can_parse`: the first rows of a CSV or Excel file, the same `io.read_rows` gives in `parse` |
| `io.header_has(path, columns)` | For `can_parse`: a `.csv` whose first line, read as CSV, holds every column exactly as written |
| `io.normalize_cash_sign(tx_type, amount)` | Signs an amount by the type of its row |
| `io.requires_asset(tx_type)`, `io.may_link_asset(tx_type)` | Which types are always about an asset, and which may be |
| `io.row_get(row, columns, label)` | A cell by column label; `None` when the column or the cell is missing |
| `io.crypto_asset_id(symbol, …)` | The fake asset ID of a coin, created on first sight |
| `io.is_coin(code)`, `io.is_money(code)` | Whether a crypto report's code is a coin or a currency: SOL is Solana, though ISO 4217 lists it. `EURO`, `978` and `XXX` are neither: `skips.invalid_symbol(line, row, code)` lists their row and answers `True` |
| `io.finite(number)`, `io.read_code(text)` | The number, or `None` for «NaN» and infinite; the code of a coin or a currency, empty for «NaN». The shared number readers (`io.read_decimal`, `io.to_decimal_*`) already refuse both: call `finite` only on a number your plugin reads by itself |
| `io.lacks_a_cell(row, columns)` | Whether a `csv.DictReader` row ends before a cell the plugin reads: list it, never let it refuse the file |
| `io.fee_is_unreadable(…)` | Whether the row writes a fee or a tax that cannot be read. When the charge is money beside the amount, leave the row out; when the amount already holds it, import the row and add the shared notice `io.charge_unreadable(row_num)`. Never lose it in silence. A currency code that does not exist makes the charge unreadable too; pass `coins=True` when the code may be a coin |
| `io.money(code, amount)` | The amount as `Currency`; `ValueError` when the code names no currency. For a plugin that lists such a row with a notice of its own (DEGIRO, Scalable, Generic CSV) |
| `io.unknown_currency(code)`, `skips.invalid_currency(line, row, code)` | A cell that names no currency: a code that does not exist, a name (`EURO`), a number (`978`), or `XXX`. Call `invalid_currency` before the row creates its asset and only when the row has money in that currency; it lists the row and answers `True`. An empty code is not «unknown»: what it means depends on the broker |

The two plugins with a combined file read it with `read_combined_lines`, and order its lines with `data_key` and
`truth_key` (`services/brim/brim_report_set_core.py`).

A figure a plugin has to compute that `services/financial_math/` already knows (a unit price from a total, an amount
from a price, a value quoted per 100 of nominal) comes from there (`trade_amount.py`, `valuation.py`), not from a
formula of the plugin's own.

A fee or a tax that belongs to a trade or a withdrawal of the same output goes through three more helpers
(`_create_charge_of`, `_create_linked_charge`, `_link_existing_charge`): when to link, and when to leave the charge
free, is in [Charges and their parent](../../../backend/brim/architecture/parse_contract.md#linked-charges).

---

## 💻 Implementation Example {: #implementation-example }

```python
# backend/app/services/brim_providers/broker_mybroker/plugin.py

from pathlib import Path
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.platform.provider_registry import register_provider
from backend.app.schemas.brim import BRIMExtractedAssetInfo, BRIMParseOutput
from backend.app.schemas.transactions.transactions import TXCreateItem

@register_provider(BRIMProviderRegistry)
class MyBrokerProvider(BRIMProvider):

    @property
    def provider_code(self) -> str:
        return "broker_mybroker"

    @property
    def provider_name(self) -> str:
        return "My Broker (CSV)"

    @property
    def description(self) -> str:
        return "Import transactions from My Broker CSV exports"

    def can_parse(self, file_path: Path) -> bool:
        """Quick check: read first lines and look for known header."""
        content = self._read_file_head(file_path, num_lines=5)
        return "Date;Operation;ISIN;Amount" in content

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        """Parse the CSV and return transactions in a BRIMParseOutput envelope."""
        transactions = []
        warnings = []
        extracted_assets = {}

        # ... your parsing logic ...

        return BRIMParseOutput(
            transactions=transactions,
            warnings=warnings,
            extracted_assets={
                fake_id: BRIMExtractedAssetInfo(
                    extracted_symbol=info["extracted_symbol"],
                    extracted_isin=info["extracted_isin"],
                    extracted_name=info["extracted_name"],
                )
                for fake_id, info in extracted_assets.items()
            }
        )
```

### 🔍 Auto-Discovery {: #auto-discovery }

A plugin is a folder named after its `provider_code`, here `brim_providers/broker_mybroker/`:

```text
backend/app/services/brim_providers/
├── _brim_io.py, _brim_output.py, _scalable.py   ← helpers shared by the plugins
├── sample_reports/                              ← what belongs to no plugin: README and malformed/ fixtures
└── broker_mybroker/
    ├── __init__.py   ← its docstring and nothing else: """BRIM import plugin ``broker_mybroker``: …"""
    ├── plugin.py     ← the code above
    ├── sample_reports/ ← its sample exports (see Registration)
    ├── static/       ← optional: its icons, served as /api/v1/uploads/plugin/brim/broker_mybroker/<file>
    └── i18n/         ← en.json, it.json, fr.json, es.json: its name and description (see Registration)
```

Restart the app: the `BRIMProviderRegistry` finds the folder, loads `plugin.py` as
`backend.app.services.brim_providers.broker_mybroker.plugin`, and registers the class. The plugin appears in the
[ImportPluginSelect](../../../frontend/components/core-ui/select/domain-selects.md#importpluginselect) dropdown, under its English
`provider_name` until it has its [catalogue keys](registration.md#plugin-name-i18n). How discovery reads a folder,
and the gate that keeps every plugin in one, are in [Plugin Folder Layout](../registry_pattern.md#plugin-layout).

- **The folder is the code.** Name the folder exactly as `provider_code` returns: the UI reads the plugin's texts
  under `brimPlugins.<code>`, the fragment that holds them is the folder's, and
  `./dev.py test utils gate-plugin-i18n-ownership` fails on a BRIM plugin whose code is not its folder's name.
- **Keep the `broker_` prefix**: the [encoding test](import_rules.md#encoding-fallback) and the plugin-text test
  read only `broker_*/` folders.
- **A name that starts with an underscore is not a plugin**: `auto_discover` skips it (`provider_registry.py`). Code
  shared by several plugins lives there, at the family root: `_brim_io.py` and `_brim_output.py` for any plugin,
  `_scalable.py` for the two Scalable Capital plugins, whose `plugin.py` files hold only their properties (the
  string literals) and calls to it.
- **A helper only your plugin uses** goes in its folder, as `_*.py` beside `plugin.py`.
- **Importing the plugin starts nothing**: no thread, no process and no connection at module level, in `plugin.py`
  or in a helper it imports. Discovery also runs inside the BRIM parse pool's forkserver, and every parse worker is
  a fork of it ([Preload and warm-up](../../../backend/brim/architecture/concurrency.md#parse-pool-warm-up)).
- **Why**: a thread there is how deadlocks start, and the single-thread guard of
  `./dev.py test services brim-parse-pool` fails when it finds one; a process or a connection would be inherited by
  every worker.
- **Import and patch** the plugin's names from its `plugin` module,
  `backend.app.services.brim_providers.broker_mybroker.plugin`: the package re-exports nothing, so a test that
  patches the package fails ([Importing and Patching a Plugin](../registry_pattern.md#plugin-imports)).

---

## 📥 Canonical imports

```python
from __future__ import annotations

import csv
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMAssetNotice, BRIMExtractedAssetInfo, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)
```

---

## 🎛️ A plugin with a setting {: #plugin-with-setting }

A plugin may declare a setting the user (or the admin) can change in **Settings › Plugins › Broker imports**. The
example is `date_order` of the generic CSV plugin, the order of day and month of a date such as `03/04/2025`.

The contract, the wiring and the staleness rule are written once, in
[BRIM Architecture → A field in a BRIM plugin](../../../backend/brim/architecture/settings.md#brim-field-contract); how to
declare a field is in [Plugin Settings → Declaring Fields](../plugin_settings/declaring.md#declaring-fields). Four rules
for the plugin's author:

1. **The default is the old behaviour.** A plugin that already imports files gives, when nobody configured the
   field, the same result it gave before the field existed.
2. **Read it inside `parse()` only**, as `self.settings.get("key", <default>)`, never in `__init__`, `can_parse()` or
   `combine()`: those run without the values.
3. **The parse stores the fingerprint**: nothing to write in the plugin. `parse_file_offloaded()` takes the values the
   parse route resolved, and the route saves their fingerprint with the result, so a file parsed under another value
   shows the «parsed again» banner. Do not keep a copy of the value in the result.
4. **Translations under `pluginSettings.brim.<code>…`** (`label`, `description` and `option` keys, four languages, in
   the plugin's own `i18n/` fragment). `./dev.py test utils gate-plugin-i18n-ownership` keeps them there, beside
   `brimPlugins.<code>`.
