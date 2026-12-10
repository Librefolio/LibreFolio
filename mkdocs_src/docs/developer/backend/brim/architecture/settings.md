# 🎛️ BRIM Settings {: #brim-settings }

The import plugins are the `brim` family of the [plugin settings](../../../architecture/patterns/plugin_settings/index.md),
with the same rules as the price sources: personal (`user`) and instance-wide (`system`) fields, and secrets of both
scopes, encrypted with the instance key. A plugin that declares a field gets its card by itself in
**Settings › Plugins**, under **Broker imports**, and a secret never comes back in clear.

The one real field is `date_order` of the generic CSV plugin ([the contract](#brim-field-contract)); every other
plugin declares none.

## 🧱 What is in place

- **The backend.** `BRIMProvider` inherits `PluginSettingsMixin` (`settings_fields = ()` by default), and
  `BRIMProviderRegistry.settings_family()` answers `"brim"`.
- **The family's rows.** `brim` has its row in `FAMILY_RULES` and in `FAMILY_REGISTRIES`
  (`backend/app/services/plugin_settings/`), with `icon_url` as the attribute that carries the plugin's icon. A
  declaration is checked, and its environment variables claimed, when the plugin registers.
- **The Plugins tab** knows the group: `SettingsFamily` includes `brim`, with the icon `ArrowRightLeft` and the title
  key `pluginSettings.families.brim` (`frontend/src/lib/features/plugin-settings/pluginSettingsForm.ts`).

## 🔀 How a parse gets its values {: #how-a-parse-gets-its-values }

The parse runs in a [worker process](concurrency.md#concurrency-off-loading) that re-creates the plugin from its code,
so the plugin cannot be configured where it is created. The parent does it:

1. The route `POST /api/v1/brokers/import/files/{file_id}/parse` (`backend/app/api/v1/brokers/parse.py`) resolves
   `bound = bound_settings_for(BRIMProviderRegistry, plugin_code, user_id=…)` (`plugin_settings/runtime.py`) once,
   for the signed-in user: the instance's values and the personal ones of whoever imports.
2. It passes them to `parse_file_offloaded(file_id, plugin_code, broker_id, *, user_id=None, bound=…)`
   (`backend/app/services/brim/brim_parse_pool.py`), so the database is not read again; `None` means «no settings». A
   caller that passes no `bound` lets the function resolve it.
3. A plugin that declares **no** field gets `None` and no database read: `parsing.parse_file` is called with three
   arguments.
4. Otherwise the picklable `BoundSettings` travels as the fourth argument of
   `parsing.parse_file(file_id, plugin_code, broker_id, settings)`. The worker binds it on the plugin instance before
   the parse.
5. The worker holds the secrets *in flight* for the parse: masked in every log line and in the exception it raises.
   The parent masks the exception too, and hides its texts whole when a personal secret is bound
   ([Secrets](../../../architecture/patterns/plugin_settings/secrets.md#secrets)).

A plugin reads its values as `self.settings.get("key")` and `self.settings.secret("key")` **inside `parse()`**, never
in `__init__`: the values are bound after the instance exists. How to declare a field (`PluginSettingField`, scopes,
defaults, translations, environment variables):
[Plugin Settings → Declaring Fields](../../../architecture/patterns/plugin_settings/declaring.md#declaring-fields).

!!! warning "Only the parse delivers settings"

    These places create a plugin without the values: `BRIMProviderRegistry.auto_detect_plugin()`,
    `get_compatible_plugins()` and `list_plugin_info()` (plugin detection), the report sets (`brim_report_sets.py`)
    and the gap fix (`brim_gap_fix.py`), each through `get_provider_instance()`. A plugin that needs a value in
    `can_parse()`, `combine()` or the gap fix would find it unset. `date_order` does not need it.

---

## 📜 A field in a BRIM plugin: the contract {: #brim-field-contract }

The example is `date_order`, the date format of the generic CSV plugin. Any field of a BRIM plugin follows these four
rules; `test_brim_field_contract.py` (`./dev.py test services brim-field-contract`) runs this very example.

### 1️⃣ Declare it

Use the same `PluginSettingField` as every family
([Declaring Fields](../../../architecture/patterns/plugin_settings/declaring.md#declaring-fields)), as a class attribute of the
plugin:

```python
# backend/app/services/brim_providers/broker_generic_csv/plugin.py
from backend.app.services.plugin_settings.fields import PluginSettingField, SettingOption, SettingScope, SettingType

class GenericCSVBrokerProvider(BRIMProvider):
    settings_fields = (
        PluginSettingField(
            key="date_order",
            type=SettingType.SELECT,
            scope=SettingScope.USER,  # each user imports files of their own country's format
            label="Date format",
            description="How the dates of the file are written: the order of day, month and year, with a four-digit or a two-digit year.",
            default=DAY_FIRST,        # what the plugin reads when nothing is configured
            options=(
                SettingOption(DAY_FIRST, "dd/mm/yyyy: 03/04/2025 = 3 April 2025", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.day_first"),
                SettingOption(MONTH_FIRST, "mm/dd/yyyy: 03/04/2025 = 4 March 2025", label_key="pluginSettings.brim.broker_generic_csv.option.date_order.month_first"),
                # … day_first_short, month_first_short, year_first_short, year_first
            ),
            label_key="pluginSettings.brim.broker_generic_csv.label.date_order",
            description_key="pluginSettings.brim.broker_generic_csv.description.date_order",
        ),
    )
```

- **Checked at registration**; the card appears by itself in **Settings › Plugins › Broker imports**.
- **Translations** go in the plugin's own fragment, `brim_providers/<plugin>/i18n/<lang>.json` (absolute keys, four
  languages), under `pluginSettings.brim.<code>.label.<key>`, `.description.<key>` and `.option.<key>.<value>`
  ([Labels and Translations](../../../architecture/patterns/plugin_settings/declaring.md#translations)). Add them with
  `./dev.py i18n add … --into brim_providers/<plugin>` (skill `devpy-i18n`).
- **The [i18n ownership gate](../../../architecture/patterns/registry_pattern.md#plugin-i18n-gate)** reads the
  `label_key`, `description_key` and option `label_key`s of a BRIM field, under `pluginSettings.brim.<code>`, as it
  does for asset and FX plugins.

### 2️⃣ The default keeps what the plugin did

A field added to a plugin that already imports files must not change what they give. Its default reproduces the
plugin's output without the field, so these see exactly what the plugin always gave: an instance nobody configured, a
user who chose nothing, and every place that creates the plugin without values (detection, report sets, gap fix:
[only the parse delivers settings](#brim-settings)).

### 3️⃣ Read it inside `parse()`

Read it as `self.settings.get("date_order")`, never in `__init__`. A field must not change what `can_parse()` answers,
nor `combine()`: those run without the values.

### 4️⃣ A setting change makes the parse stale

The result of a parse is kept with the file (`last_parse_result`), and `parse_is_stale` says «parsed by an older
version of the plugin». A setting that changes the output must say the same, or the user re-reads yesterday's dates.
The rule is one function, `settings_changed_since(saved_fingerprint, current, fields, groups=())`
(`plugin_settings/resolver.py`):

| Input | Meaning |
|-------|---------|
| `saved_fingerprint` | `BoundSettings.fingerprint` of the values the parse received, saved with its result |
| `current` | the `BoundSettings` a parse would receive **now, for the user who looks at the file** (`bound_settings_for(BRIMProviderRegistry, plugin_code, user_id=…)`), or `None` when the plugin declares no field |
| `groups` | the plugin's shared settings groups (`plugin_groups()`), when it reads any |
| nothing saved | a parse drawn before the field existed: compared with `default_settings_fingerprint(fields)`, so it is stale only once a value moves away from the default |

```mermaid
flowchart TD
    A["Parse: the route has the bound values"] -->|"saves bound.fingerprint in the file's metadata"| B[("file metadata:<br/>parsed_settings_fingerprint")]
    C["Listing / file info, for the signed-in user"] --> D{"plugin declares fields?"}
    D -->|"no: current is None"| E["not stale for settings"]
    D -->|"yes: bound_settings_for(…, user_id)"| F{"settings_changed_since(saved, current, fields)"}
    B -->|"saved"| F
    F -->|"fingerprints differ"| G["parse_is_stale = true"]
    F -->|"same, or nothing saved and still the defaults"| E
```

The fingerprint is a hash of the plain values, and for a secret an HMAC under the instance key: it never shows a
value, and a token set after the parse makes the file stale too.

!!! example "A user switches the date format"

    A user parses a file with **dd/mm/yyyy**, then picks **mm/dd/yyyy** in **Settings › Plugins › Broker imports**.
    The file list shows the stale banner on that file: its saved fingerprint differs. A file parsed
    before the field existed stays fresh until the value moves away from the default.

## 🔌 How it is wired

The rule is applied in these places, one file each:

- **`backend/app/services/brim_providers/broker_generic_csv/plugin.py`** — the field `date_order`, read in `parse()` as
  `self.settings.get("date_order", DAY_FIRST)` and passed to `parse_date(value, order)` ([the formats](#the-date-order-values)).
- **`backend/app/api/v1/brokers/parse.py`** and **`backend/app/services/brim/brim_parse_pool.py`** — the parse route
  and `parse_file_offloaded`, [as above](#how-a-parse-gets-its-values); the route also saves `bound.fingerprint` with
  the result.
- **`backend/app/services/brim/storage.py`** — `save_parse_result(..., settings_fingerprint=...)` stores it in the
  file's metadata as `parsed_settings_fingerprint`; `None` (a plugin without fields) removes the one a previous parse
  left.
- **`backend/app/schemas/brim.py`** — `BRIMFileInfo.parsed_settings_fingerprint`, filled from the metadata with
  `exclude=True`: compared in memory, never serialised in the API.
- **`backend/app/services/brim/brim_file_settings.py`** — `apply_settings_staleness(files, user_id)`, awaited by
  `GET /brokers/import/files` in `brokers/files.py` for the signed-in user. It resolves `current` once per plugin and
  sets `parse_is_stale = True` through `settings_changed_since(...)`.
- **Left alone** by that function: a file that is not `PARSED`, a plugin without fields and a file already stale. The
  existing stale banner tells the user to parse again.

### 📅 The `date_order` values {: #the-date-order-values }

| Value | Shape | Formats tried |
|---|---|---|
| `day_first` (default) | dd/mm/yyyy | `DATE_FORMATS` in their order: `%d/%m/%Y` before `%m/%d/%Y`; dash and dot are day-first only |
| `month_first` | mm/dd/yyyy | `MONTH_FIRST_DATE_FORMATS`: month first for slash, dash and dot, the day order as the fallback |
| `day_first_short`, `month_first_short` | dd/mm/yy, mm/dd/yy | the two-digit-year formats of that order, then the four-digit list of the same order |
| `year_first_short`, `year_first` | yy/mm/dd, yyyy-mm-dd | the year-first formats, then `DATE_FORMATS` |

- **ISO, compact and text dates** never move: every value reads them. A two-digit year is Python's `%y` (00-68 →
  2000-2068, 69-99 → 1969-1999). There is no «auto» value.
- **A value the chosen formats cannot read** (31/02/2026, another shape) leaves the row out with a `date_unreadable`
  `warning` notice naming the expected shape; past 20 such rows (`MAX_UNREADABLE_DATE_NOTICES`) one
  `date_unreadable_more` notice counts the rest.

!!! example "One date, two settings"

    `25/12/2025` reads 25 December with any of the four-digit values: under `month_first` the month order fails and
    the day order is the fallback. `03/04/2025` reads 3 April under `day_first` and 4 March under `month_first`.

## 🧪 The test plugin

The family is exercised by a plugin that lives in a test module, `backend/test_scripts/test_services/_brim_settings_lab.py`,
never under `brim_providers/`: the suites that loop over every real plugin must not meet it. It declares one field of
each kind (personal select, personal secret, instance select, instance secret), is `test_only`, and is put in the
registry only for the length of one test.
