# 🗣️ Refusals and parse failures

How a plugin says why it refuses a file — as one English sentence, and as a code the wizard translates — and how a
failed parse reaches the user in their own language.

```mermaid
flowchart LR
    R["cannot_parse_reason<br/>(sentence)"] --> G["Parse guard: 400<br/>+ failed file"]
    DT["cannot_parse_detail<br/>(code + context)"] --> PC["plugin-check<br/>endpoint"]
    DT --> G
    E["BRIMParseError<br/>(code + context)"] --> PF["400 parse_failed"]
    G --> PF
    PC --> W["Wizard: translated<br/>parseRefusal.&lt;code&gt;"]
    PF --> W
```

---

## 🗣️ Saying why a file is refused {: #cannot-parse-reason }

`cannot_parse_reason(file_path) -> Optional[str]` is a concrete method of `BRIMProvider`, not an abstract one: it
returns `None` by default, so a plugin written without it stays valid. Override it when your `can_parse` refuses a
file for a cause the user can fix in the file, a missing column say.

- **When the core asks.** In the guard of `parse_file` (`parsing.py`), after `can_parse` answered `False` for the
  file the parse runs your plugin on. The guard asks about the path it checked last: the relocated one, when a
  concurrent parse moved the file in the meantime.
- **Also from the wizard.** The default [`cannot_parse_detail`](#cannot-parse-detail) asks it too, when the import
  wizard checks an upload against the broker's default plugin.
- **What it returns.** One short English sentence saying why `can_parse` refuses the file, with a lowercase start and
  no final period, because it completes the guard's message; `None` when there is nothing to add.
- **Cost and failure.** Keep it as cheap as `can_parse` and never raise.

**What the user reads.** The guard's `Plugin '<name>' cannot parse file '<file name>'` gains `: <reason>`. It names
the plugin by its `provider_name` and the file by the name the user uploaded it with, never by the plugin code or
the `<file_id><ext>` LibreFolio stores it under; a duck-typed plugin without `provider_name` is named by its code.

The API answers 400 with that text, the file goes to `failed` with it as its `error_message`, and the wizard's
parse-error box shows it after the user's file name:

```text
export.csv — Plugin 'Generic CSV' cannot parse file 'export.csv': required column 'date' not found in the CSV header
```

Without a reason (the default `None`, or no such method at all, since the guard reads it with `getattr`) the message
stays plain. If the method raises anyway, the guard logs the exception and keeps the plain message: still a 400,
never a 500.

### 📄 The reference: the Generic CSV

It checks, in this order, and gives each refusal a [code](#cannot-parse-detail) too:

| The file | `cannot_parse_reason` answers | `code` and `context` |
|----------|-------------------------------|----------------------|
| has an extension other than `.csv` | `the Generic CSV reads only .csv files` | `csv_only`, with its own `plugin_code` |
| cannot be read | `the file could not be read` | `file_unreadable` |
| is empty, or starts with an empty row | `the file has no header row` | `no_header_row` |
| has a header row without `date`, `type` or both (no alias of `HEADER_MAPPINGS` matches) | `required column 'date' not found in the CSV header`, the same with `'type'`, or `required columns 'date' and 'type' not found in the CSV header` | `missing_columns`, with `columns` (`date`, `type` or `date, type`) and `count` (1 or 2) |
| has a header row naming both | `None` | — |

Its `can_parse` is `return self.cannot_parse_reason(file_path) is None`, and the sentence is the `message` of its
`cannot_parse_detail`, so the three can never disagree: build yours the same way when your refusals have causes
worth naming.

**The test.** `test_every_plugin_answers_nothing_or_one_sentence`, in
`backend/test_scripts/test_external/test_brim_providers.py` (`./dev.py test external brim-providers`), holds every
registered plugin to the contract. It asks the method about every file of `sample_reports/` and about paths with
nothing to read, and fails on an exception or on an answer that is neither `None` nor one sentence (a non-empty
single line, lowercase start, no final period).

---

## 🏷️ Saying why with a code {: #cannot-parse-detail }

`cannot_parse_detail(file_path) -> Optional[BRIMRefusal]` gives the same refusal as
[`cannot_parse_reason`](#cannot-parse-reason), with a stable code the frontend translates. It is a concrete method
too: the default wraps `cannot_parse_reason` without a code (`BRIMRefusal(message=reason)`, or `None` when there is
no reason), so every plugin answers it unchanged. Override it when the user should read your reason in their own
language.

`BRIMRefusal` (`backend/app/schemas/brim.py`):

| Field | Type | Content |
|-------|------|---------|
| `code` | `Optional[str]` | Stable snake_case code (`^[a-z][a-z0-9_]*$`), translated by the frontend as `importWizard.parseRefusal.<code>`; `None` when the plugin gives only a sentence |
| `message` | `str`, not empty | The `cannot_parse_reason` sentence (one short English sentence, lowercase start, no final period): the fallback text |
| `context` | `Dict[str, Any]` | The parameters of the translation, e.g. the plugin that reads the file |

- **Same rules as `cannot_parse_reason`**: as cheap as `can_parse`, `None` when there is nothing to add, and never
  raise.
- **One sentence, two methods**: `message` must be what `cannot_parse_reason` returns. Write the detail and derive the
  sentence from it, as the Scalable plugins do. The parse guard keeps reading `cannot_parse_reason`, the plugin check
  below reads `cannot_parse_detail`:

    ```python
    def cannot_parse_detail(self, file_path: Path) -> Optional[BRIMRefusal]:
        return _scalable.refusal(self, file_path, _scalable.BROKER)

    def cannot_parse_reason(self, file_path: Path) -> Optional[str]:
        detail = self.cannot_parse_detail(file_path)
        return detail.message if detail else None
    ```

### 🔌 The plugin-check endpoint

`GET /api/v1/brokers/import/files/{file_id}/plugin-check?plugin_code=<code>` (`check_file_plugin` in
`api/v1/brokers/files.py`) asks one plugin about one uploaded file and answers a `BRIMPluginCheck`: `plugin_code`,
`can_parse` and `refusal`.

```json
{
  "plugin_code": "broker_scalable",
  "can_parse": false,
  "refusal": {
    "code": "scalable_deposit_file",
    "message": "this is the export of the Scalable overnight account: read it with the Scalable Capital overnight account plugin",
    "context": {"plugin_code": "broker_scalable_deposit", "plugin_name": "Scalable Capital overnight account"}
  }
}
```

- **Nothing is parsed**, and the file keeps its status. The work is `check_file_with_plugin` (`parsing.py`), run off
  the event loop (`asyncio.to_thread`) because the plugin reads the file.
- **`refusal`** comes only with `can_parse: false`, and stays `null` when the plugin has nothing to add.
- **Failures are logged, never a 500.** A `can_parse` that raises counts as `false`; a `cannot_parse_detail` that
  raises leaves `refusal` empty. As in the parse guard, a refusal on a path a concurrent parse has just moved is
  asked again on the new path.
- **Access**: any user with a role on the file's broker (VIEWER+), the uploader of a file with no broker, and the
  administrator; 403 otherwise ([Who reaches a report file](../../../backend/brim/architecture/files.md#file-access)). 404
  for an id that is not a UUID, an unknown file, an unknown plugin, or a file whose content is gone.

**In the import wizard.** Right after an upload, the wizard asks the endpoint about the broker's default import
plugin. When that plugin refuses the file, the wizard shows the reason under *Notes from the plugin* in its
[wrong-broker prompt](../../../frontend/components/features/import-wizard/broker-mismatch.md#broker-mismatch).

- The reason is translated as `importWizard.parseRefusal.<code>`, with `context` as its parameters; the English
  `message` is the fallback when the refusal has no code or the code no translation.
- A plugin that `context` names by `plugin_code` gets its name in the UI language as `plugin_name`, from its
  [catalogue key](registration.md#plugin-name-i18n). The `plugin_name` the refusal carries (the named plugin's
  English `provider_name`) is only the fallback.

### 🧾 Codes plugins give today {: #codes-plugins-give-today }

**Scalable Capital.** One plugin per account, each account in its own LibreFolio broker: `broker_scalable` reads the
broker account, `broker_scalable_deposit` the overnight account, and both import the shared reader `_scalable.py`.
Each refuses the other account's file and names the plugin that reads it (`_scalable.refusal`), as `plugin_code` and
`plugin_name` in `context`:

| `code` | Given by | For | `context` |
|--------|----------|-----|-----------|
| `scalable_deposit_file` | `broker_scalable` | the exporter's overnight account file | `broker_scalable_deposit`, `Scalable Capital overnight account` |
| `scalable_broker_file` | `broker_scalable_deposit` | the exporter's broker account file | `broker_scalable`, `Scalable Capital broker` |
| `scalable_prime_file` | `broker_scalable_deposit` | Scalable's own CSV (PRIME) | `broker_scalable`, `Scalable Capital broker` |
| `scalable_mixed_file` | both | an exporter file mixing the two accounts | empty: the message asks to export the two accounts separately |

Any other file gets `None`: the two plugins give a reason only for Scalable's own exports.

**Shared codes.** Some causes belong to no broker: the extension, a file that cannot be read, no header row, missing
required columns, no movement rows. A plugin that refuses a file for one of these reuses the code, and its
translation, instead of adding its own.

| `code` | Given today by | `context` | English text |
|--------|----------------|-----------|--------------|
| `csv_only` | Generic CSV | `plugin_code` of the refusing plugin | The {plugin_name} plugin reads only .csv files. |
| `file_unreadable` | Generic CSV, DEGIRO | empty | The file could not be read. |
| `no_header_row` | Generic CSV | empty | The file has no header row. |
| `missing_columns` | Generic CSV | `columns`, the names joined by `, `; `count`, an integer that picks the plural | Required column(s) {columns} not found in the CSV header. |
| `no_movement_rows` | DEGIRO | empty | The file has no movement rows. |

**DEGIRO.** `broker_degiro` reads only the Account Statement exported as CSV. Besides `file_unreadable` and
`no_movement_rows`, it has two codes of its own, with an empty `context`:

- `degiro_csv_only`, for a file that is not a `.csv` (the message asks to download the Account Statement as CSV);
- `degiro_not_account_statement`, for a CSV of another layout (12 columns with the ISIN fifth, unnamed amount columns
  ninth and eleventh, dates as `DD-MM-YYYY`).

Unlike its notices, which keep the language of the file
([Warning language](import_rules.md#warning-language)), a refusal is shown in the UI language: a file the plugin
refuses has no language it recognised.

### 🌐 Where the translations live

Every code is a key of `importWizard.parseRefusal`, in the import wizard's sources
(`frontend/src/lib/features/transactions/import/i18n/{en,it,fr,es}.json`), whether shared or a plugin's own: a
plugin's fragment holds only its `brimPlugins.<code>` keys ([The Ownership Gate](../registry_pattern.md#plugin-i18n-gate)).
Add one with the i18n tool, which finds the source from the prefix:

```bash
./dev.py i18n add "importWizard.parseRefusal.mybroker_xlsx_only" --en "…" --it "…" --fr "…" --es "…"
```

- A message with a count is an ICU plural, and its text must differ between languages (*Locale-Sensitive ICU
  Messages*, in the [frontend i18n guide](../../../frontend/i18n/index.md)).
- `TestGenericCSVRefusesWithACode` (`test_brim_providers.py`) and `TestRefusalCodes` (`test_brim_degiro.py`) pin the
  codes and contexts of the two plugins file by file.
- `defaultPluginCheck.test.ts` (`./dev.py test front-transaction tx-unit`) checks that every code has its key in the
  four languages.

---

## 📮 How a failed parse reaches the wizard {: #parse-failed }

`POST /api/v1/brokers/import/files/{file_id}/parse` answers a failed parse with **400** and a `detail` **object**,
never an English sentence the wizard would show as it is:

```json
{"code": "parse_failed", "message": "Parse error: …", "plugin_code": "broker_x", "plugin_name": "Broker X",
 "reason": {"code": "missing_columns", "message": "…", "context": {"columns": "date", "count": 1}}}
```

| The failure | `reason` | `message` |
|---|---|---|
| `BRIMParseError(message, details={"code": …, "context": …})` | From its `details` (`code` and `context` are `null` and `{}` when the plugin gave none) | `Parse error: <message>` |
| The parse guard (`can_parse` false, `BRIMCannotParseError`, a `ValueError`) | From the plugin's [`cannot_parse_detail`](#cannot-parse-detail) | The guard's own sentence |
| Any other `ValueError` (an unknown plugin) | — (a plain string `detail`) | — |

A missing file is 404. The file goes to `failed` with the English text as its stored `error_message`: it is the
diagnostic, not what the user reads.

```mermaid
flowchart LR
    A["Plugin raises<br/>BRIMParseError(message, details={code, context})"] --> B["API: 400 detail<br/>parse_failed {reason: code, context}"]
    A -. "English message" .-> L["logs and error_message<br/>of the failed file"]
    B --> C["Wizard: resolveParseFailureMessage<br/>(parseFailure.ts)"]
    C --> D["frame importWizard.parseFailed"]
    C --> E["reason importWizard.parseRefusal.&lt;code&gt;<br/>with context as values"]
```

**In the wizard.** `resolveParseFailureMessage` (`parseFailure.ts`) shows `importWizard.parseFailed` with the
plugin's name and the reason, translated as `importWizard.parseRefusal.<code>` with the `context` (the keys of the
[refusals](#cannot-parse-detail) and of every `BRIMParseError` code), else the plugin's own sentence
(`resolveParseRefusalMessage`, `defaultPluginCheck.ts`).

- A failure with no reason at all shows `importWizard.parseFailedNoReason`.
- The same helper reads the 400 of the two file previews (`GET …/files/{file_id}/preview` and
  `GET /api/v1/uploads/file/{file_id}/preview`): `{"code": "preview_unsupported" | "preview_unreadable", "message": "…"}`,
  translated as `importWizard.previewFailed.<code>`.

### 📏 The rule: every `BRIMParseError` carries a code {: #parse-error-code-rule }

This is **mandatory** for every `raise BRIMParseError(...)` in a plugin (`backend/app/services/brim_providers/`,
shared readers such as `_scalable.py` included):

- **A `code`.** `details={"code": "<code>", ...}`: a string constant, or a refusal's code (`refused.code`, as
  `_scalable.py` does for `scalable_not_export`). A raise without one would show the user an English sentence.
- **A `context` when the text has placeholders.** A dict **literal** whose keys are exactly the placeholders of the
  user text (`{"file": file_path.name}`, `{"columns": "date", "count": 1}`). `plugin_name` is the one placeholder you
  never supply: the wizard adds it.
- **The English `message` stays the diagnostic.** It goes to the logs and to the `error_message` of the failed file;
  the user never needs to read it. Write it for the developer who reads the log.
- **The user text lives in `importWizard.parseRefusal.<code>`, in the four languages.** Add it with the i18n tool
  (the placeholders must have the same names in all four):

    ```bash
    ./dev.py i18n add "importWizard.parseRefusal.<code>" --en "…" --it "…" --fr "…" --es "…"
    ```

- **Other `details` keys stay.** Keys such as `"file"` or `"headers"` sit beside `code` and `context`; they are for
  diagnostics and are not sent to the wizard.
- **Do not lose the code on the way out.** A coded raise inside a `try` needs `except BRIMParseError: raise`
  **before** any broad `except Exception`. Otherwise the broad handler re-wraps it in a new `BRIMParseError` with the
  wrapper's code, not yours (or none).

```python
try:
    rows = self._read_rows(file_path)  # may raise BRIMParseError(…, details={"code": "header_row_not_found", …})
    ...
except BRIMParseError:
    raise
except Exception as e:
    raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e
```

**Shared codes plugins reuse.** Reuse these, with their translations, before adding a code of your own:

| `code` | `context` | Cause |
|--------|-----------|-------|
| `file_not_found` | `file` | the path to parse does not exist (the plugin raises it in its `except FileNotFoundError`) |
| `file_unreadable` | `error` | the file could not be read or decoded |
| `header_mismatch` | none | the header row is not the one of this export |
| `header_row_not_found` | `layout`, `expected` (both optional) | the table's header row was not found in the file |
| `missing_columns` | `columns`, `count` | required columns are not in the header (`count` picks the plural) |
| `no_valid_transactions` | none | the file holds no valid transactions |
| `file_empty` | none | the file is empty |
| `no_movement_rows` | none | the file has no movement rows |
| `no_header_row` | none | the file has no header row |

**Plugin-specific codes** are prefixed with the plugin's name, so they never collide: `credit_agricole_*` and
`danske_*` (the cash, custody and combined layouts), `degiro_*` (`degiro_csv_only`, `degiro_not_account_statement`),
`intesa_layout_unknown`, `scalable_*` (the [Scalable refusals](#codes-plugins-give-today), plus `scalable_not_export`)
and `xtb_*`. The catalogue `frontend/src/lib/features/transactions/import/i18n/en.json`, under `parseRefusal`, is the
list that is always current.

**The tests that guard it.** `./dev.py test services brim-parse-error-codes`
(`backend/test_scripts/test_services/test_brim_parse_error_codes.py`) reads every plugin file statically (`ast`), so a
new plugin or a new raise is caught without anybody remembering it, and names each offender by `file:line`:

- every `BRIMParseError` has a `code` (and a `context` literal has string-constant keys);
- a coded raise is not swallowed: a broad `except Exception` after it in the same `try` must be preceded by an
  `except BRIMParseError` that re-raises;
- every code has a text in the four languages, with the same placeholders, and the placeholders are all supplied by
  the `context` of the raise sites of that code.

### 🧮 The gap-fix 409 is translated the same way {: #gap-fix-failure }

`POST /brokers/import/gap-fix` ([Report-set zones](report_set_zones.md)) refuses with **409**
`{code: "ledger_unreadable", message, reason: "values" | "currency_codes", params}` when LibreFolio's side of the
comparison cannot be computed (`BRIMLedgerUnreadable`, `_set_error_detail` in `api/v1/brokers/sets.py`).

- The wizard shows it through `resolveGapFixFailureMessage` (`parseFailure.ts`) as
  `importWizard.reportSet.gapFix.ledgerUnreadable.<reason>` with `params` (`values`: `count`; `currency_codes`:
  `codes` and `more`).
- `message` stays English, the fallback when the key or the `reason` is missing; every other set error still shows
  its `message`.
