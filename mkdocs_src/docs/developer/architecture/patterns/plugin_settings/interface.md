# 🖥️ API and settings interface

The two endpoints that read and write the plugin settings, and the frontend that uses them: the **Plugins** tab of
Settings, **Configure**, and the window of a provider that is not configured. Part of [Plugin Settings](index.md).

---

## 🌐 API {: #api }

| Endpoint | Caller | What it does |
|----------|--------|--------------|
| `GET /api/v1/settings/plugins` | Any signed-in user | Every plugin that declares settings, then the shared groups, each entry as the caller sees it ([An entry of the catalogue](#catalogue-entry)). Filters: `family`, `plugin_code` |
| `PATCH /api/v1/settings/plugins/bulk` | Any signed-in user; `system` fields need an administrator | Writes 1 to 100 items, all or nothing. Each item names `family`, `plugin_code`, `field_key` and `scope` (a shared group: `family: "group"`, `plugin_code` its name, `scope: "system"`), and gives exactly one of `value` (a plain field), `secret_value` (a secret field) and `clear: true` (deletes the saved value, so the default applies again) |

### 📋 An entry of the catalogue {: #catalogue-entry }

| Part | Content |
|------|---------|
| `configured`, `reason` | Whether the plugin is configured, and why not ([NOT_CONFIGURED](runtime.md#not-configured)) |
| `icon_url` | The icon its family's provider list publishes: the `get_icon` property of a price provider, `icon` of an exchange-rate provider, `icon_url` of an import plugin; null without one. A group has no icon of its own: it takes the icon of the first plugin of `used_by` that has one |
| Each field's declaration | Type, scope, labels and i18n keys, bounds, options, default |
| Each field's state | `value` for a plain field, `is_set`, `source` (`env`, `db`, `default` or `none`), `locked`, `editable`, `problem`, `updated_at`; `env_variable` for administrators |
| Descriptions | The plugin's own `description` (English), `description_key` (a group's) and `description_i18n` (the translations an exchange-rate source has), read for the search of the Plugins tab. None for a price source or an enricher, whose lists compose a generic text |
| Groups | A group: `family: "group"`, `used_by`, `name_key`. A plugin lists the groups it reads in `groups` ([Shared Groups](runtime.md#groups)) |
| `call_usage` | On the entry that owns the call count ([Call Limits](runtime.md#call-limits)) |

### ✍️ The answers of a write

A write checks every item before writing anything, then writes them all in one transaction:

- `200`: every item written; `results` and `success_count`.
- `422`: at least one item refused and nothing written; `detail.results` lists every item with its outcome and, when
  refused, an `error_code` and a `message` without the value:
    - `UNKNOWN_FIELD`: no such plugin or field in that scope, a field hidden by the managed profile included;
    - `FORBIDDEN_SCOPE`: a `system` field written by a user who is not an administrator;
    - `LOCKED_BY_ENV`: a field a variable sets;
    - `INVALID_VALUE`: a value the field refuses, a secret in `value` or a plain value in `secret_value`, not
      exactly one of the three, or the same field twice.
- `409`: another write changed the same fields at the same time; nothing written.
- `503`: a secret cannot be encrypted, because the instance key cannot be used.

The rules live in `backend/app/services/plugin_settings/service.py`.

---

## 🖥️ The Interface {: #interface }

The interface reads and writes through the [API](#api) only. What the user sees is in the user manual,
[Plugin Settings](../../../../user/settings/plugins/index.md); the code is in
`frontend/src/lib/features/plugin-settings/`:

| Source | Role |
|--------|------|
| `pluginSettingsApi.ts` | Thin wrappers over the generated client: `fetchPluginSettings(filter)`, `fetchPluginEntry(family, code)`, and `savePluginSettings(items)`, which never throws and answers `saved`, `refused` (422, each item with its `error_code`), `conflict` (409), `keyUnavailable` (503) or `failed`. `fieldOf()` and `entryOf()` narrow the answer to what the components trust: a secret never carries a `value` or a `default` |
| `pluginSettingsForm.ts` | The rules, without the DOM: the groups by family, with their titles and icons (`FAMILY_TITLE_KEYS`, `FAMILY_ICONS`), the texts with their English fallback, the read-only reasons, the state of a secret, the unsaved edits (`draftOf()`), the checks before the server's (`draftProblems()`, lengths counted in code points as `len()` counts them), the write items (`writeItems()`) and the refusals by field |
| `PluginSettingsForm.svelte` | One plugin's form: its icon (`icon_url`, or a neutral `Puzzle` when it has none or the image does not load) and name, a control per field type, saved all or nothing |
| `PluginSettingsTab.svelte` | The **Plugins** tab of Settings |
| `PluginSettingsModal.svelte` | **Configure**: the same form for one plugin, in a dialog |
| `PluginCallUsage.svelte`, `callUsage.ts` | The block of the call counts and limits, and its rules |
| `PluginNotConfiguredModal.svelte`, `notConfigured.ts` | The common window of a provider that is not configured, and its case |

## 🧩 The Plugins tab

- It is the `plugins` entry of `SETTINGS_TABS`: label `pluginSettings.tab.label`, icon `Puzzle`, order 25, visible to
  everyone; `?tab=plugins` opens it ([Tab registry](../../../frontend/components/features/settings/tab-registry.md#tab-registry)).
- It reads the whole catalogue once, unfiltered, so a test-only plugin is never listed.
- It groups the entries by `FAMILY_ORDER`, leaving out a family without entries (`tool`, until a Tool declares a
  field). Each title follows its family's icon from `FAMILY_ICONS`, so a new family adds one row there:

| Family | Section | Icon |
|--------|---------|------|
| `asset` | **Prices** | `ChartColumn` |
| `fx` | **Exchange rates** | `Coins` |
| `brim` | **Broker imports** | `ArrowRightLeft`, the Transactions icon of the sidebar |
| `tool` | **Tools** | `Wrench` |
| `enricher` | **Asset profile** | `IdCard` |
| `group` | **Shared settings** | `Share2` |

- Each plugin is a `PluginSettingsForm`, saved on its own. An empty catalogue and a failed read have their own
  message. The tab's book icon (`DocsLink`) opens the user page.

## 🧭 The menu

- The tab uses the shared [`SettingsCategoryNav`](../../../frontend/components/features/settings/layout-and-fields.md#settingscategorynav)
  of Global settings, with the prefix `plugin-settings`.
- Its entries: «All», «To configure» (`unconfigured`, listed when an entry is not configured or when it is the
  choice) and the families present.
- Each family has a short title (`MENU_TITLE_KEYS`; the sections keep `FAMILY_TITLE_KEYS`), an icon (`MENU_ICONS`),
  a count (`data-count`) and an amber dot where an entry is to configure.
- `pluginMenu()` builds the entries and `filterByMenu()` the shown list (`pluginSettingsForm.ts`).
- With «To configure» chosen and nothing left, the tab says so (`plugin-settings-nothing-unconfigured`).
- **Open** on a group the choice hides selects `group` first.

## 🔎 The search

- `plugin-settings-search` keeps the cards in which every word is found (`searchWords()`, `entryMatches()`: lower
  case, accents removed, substrings, no typo tolerance).
- It reads `entrySearchText()`: the title, `plugin_name`, `plugin_code`, the description (`description_i18n[language]`,
  else the group's `description_key`, else `description`) and each field's `fieldLabel()` and `fieldDescription()`.
  Never a value, a count or a limit.
- The menu's counts are `pluginMenu(entries, selected, matching)`: the entries and dots by the totals, the counts by
  the matches.
- Nothing found: `plugin-settings-no-matches` (`common.noMatchesTitle`, `pluginSettings.search.noMatchAll` /
  `noMatchFamily`) and, within a choice with matches elsewhere, `plugin-settings-search-all`.

## 🔗 The address

- `?family=` (`unconfigured` or a family) and `?q=`: `readPluginsAddress()` reads them whenever `$page.url` changes;
  an unknown family is «All».
- `pluginsHref()` writes them (`settingsTabHref('plugins', …)`; «All» and an empty search write nothing): a choice
  with `goto` as a new history step, typing with `replaceState`.
- The tab keeps the addresses it wrote until they land, so a late echo never takes back what was typed since.
- The read-only link of the not-configured window is `pluginsHref(family, pluginCode)`. **Open** on a hidden group
  clears the search and chooses `group`.

## 📝 The form

- A control per type: a text or number input, a `SimpleSelect`, a checkbox, and a `PasswordInput` for a secret.
- A field the caller cannot change (`editable: false`) is read-only, with its reason: `locked`, *Set by the server*,
  the variable named for administrators (`env_variable`); or `adminOnly`, a `system` field for a user who is not an
  administrator.
- The problems the catalogue reports get a note each (`invalid_env`, `invalid_stored`, `unreadable`). A field whose
  saved value is in force (`source: db`) offers **Use the default**, a `clear` item.
- **Save** sends the plugin's edits in one `PATCH`, then reads the plugin again with `fetchPluginEntry()` and hands
  the fresh entry to its parent; a refusal marks each refused field with its `error_code`.
- A save that succeeds raises no toast, only the app event `pluginSettings.saved`; a refusal or a failure raises one.
  The events name fields, never a value.
- **Secrets are never kept in the page.** The input is `autocomplete="new-password"`; what was typed is sent once,
  as `secret_value`, and dropped after the save whatever its outcome. A saved secret shows *Set on* with its
  `updated_at`, then **Replace** or **Clear**.

## 🤝 Shared groups in the tab

- The groups ([Shared Groups](runtime.md#groups)) are a section of their own, **Shared settings**, after every
  family.
- Each group's form carries its translated name (`name_key`, `entryTitle()`), the icon of the plugin that reads it
  (`icon_url`; `Share2` when no reader has one) and a line *Shared by* naming the plugins that read it (`used_by`).
  It sits at the element id `groupFormId(name)`.
- A plugin that reads a group shows a row *Also uses the shared settings of …* per group, with **Open**: it brings
  the group's form into view and moves the focus to its heading. Only for a group the page shows: the test-only
  `mock` is never in the tab.
- A plugin that reads a group owning a call count says that its calls count there (`pluginSettings.group.countsOn`),
  with **Open** to that group's form.
- A group's save reads again each plugin of the tab that reads it, so its «configured» follows without a reload.

## ⚙️ Configure

- **Configure** is `PluginSettingsModal`, on `ModalBase`, at layer 80 by default: above the asset dialog (50) and its
  prompts (70).
- Every opening reads the plugin afresh with `fetchPluginEntry(family, code)`, which names the plugin, so a test-only
  plugin is listed there too, in test mode ([Test-Only Plugins](tests.md#test-only)).
- **A plugin with groups** shows, below its form, one form per group it reads (`plugin-settings-modal-group`, each
  read with `fetchPluginEntry('group', name)`). A plugin unconfigured while one of its groups is not opens with that
  group in view (the first unconfigured one).
- A group's save reads the plugin again and hands it to the parent, so its «configured» follows.

Two components open it, for asset providers:

- `ProviderAssignmentSection.svelte` reads `fetchPluginEntry('asset', code)` whenever the chosen provider changes,
  with no module-level cache: a cache would outlive a logout and show the next user the personal values of the
  previous one.
    - With an entry, row 1 shows **Configure** next to the help link, unless the panel is read-only.
    - While the provider is not configured (its list entry or its settings say so), the button's icon is a yellow
      warning triangle with the reason as its tooltip, in place of a text badge. A read-only panel shows the
      triangle alone.
    - A save replaces the entry and reads the provider list again, so the triangle follows.
- `AssetSearchAutocomplete.svelte` collects the providers that could not search: from the stream's `provider_error`
  events with `error_code: "NOT_CONFIGURED"`, or from `providers_not_configured` when it falls back to the standard
  endpoint.
    - Each gets a row at the top of the results, *{provider} must be configured before it can search*
      (`assets.search.notConfigured`), with **Configure**; a save starts the search again.
    - That row is the safety net for a key removed while the page was open: before any search, a provider the list
      says is not configured is switched off ([below](#not-configured-window)).
    - When a result's `display_name` contains 👑, a legend closes the list (`assets.search.crownLegend`).

## 📊 The call usage block {: #call-usage }

- `PluginCallUsage.svelte` draws the five windows of `call_usage` ([Call Limits](runtime.md#call-limits)), with the
  limit fields as inputs an administrator saves with the card; `callUsage.ts` holds the rules.
- The boxes follow the width of the block, not of the window (container queries; the block is the `@container`):

| Block width | Layout |
|-------------|--------|
| Under 24rem | One per line: the window, the count and the limit on it |
| From 24rem | Three and two, each with the count on the window's line and the limit below |
| From 40rem | Five in a row, as above |

- So the «Configure» dialog and the page beside the menu get three and two.
- In the managed profile, an entry whose `reason` is `invalid_locked_setting` shows the managed text on top, the
  same for every user, with no button.

## 🚧 A provider that is not configured {: #not-configured-window }

The provider lists say, for the caller, `configured`, `missing_settings`, `missing_reason` and `invalid_variables`
([The readiness check](runtime.md#readiness-check)). Such a provider is switched off wherever it can be chosen; a
touch opens the common window, `PluginNotConfiguredModal.svelte`. `notConfigured.ts` reads its case from those fields
and the viewer's role:

| Case | Administrator | Another user |
|------|---------------|--------------|
| A value to set | Reads the missing fields (one catalogue read) and gets **Configure**, which swaps the window for `PluginSettingsModal` | A link to the read-only Settings › Plugins, in a new tab so the open form is kept |
| An invalid environment variable | Reads its name (a limit text for a call-limit variable); no **Configure**, the field is locked | Reads that the provider is stopped |
| The managed profile | «not available on this instance», no button; a variable is never named | The same |

The missing fields read by the phrase each declares (`missing_key`), joined as a list of the language, when every one
declares it: «CoinGecko va configurato: manca la chiave API». Otherwise by their labels, «manca: Chiave API»; a key
when it cannot be read. Texts: `pluginSettings.notConfigured.*`.

Where a provider is switched off:

- **The search.** The chip keeps its place but is dashed and muted, with an amber «settings» icon (`aria-disabled`,
  `data-configured="false"`), and never searches. A save in **Configure** reads the list again: the chip lights up,
  selected, and a typed search runs again.
- **The asset dialog's provider choice.** The option is switched off with `SelectOption.needsSetup`, a state of
  `SimpleSelect` distinct from `disabled`. It stays reachable by the pointer and the keyboard (`aria-disabled`, an
  amber icon, a tooltip); choosing it calls `onneedssetup` and opens the common window, and it never becomes the
  value.
- **The provider saved on the asset is never switched off** (`savedProviderCode`, from `AssetModal` in edit mode):
  saving it again is accepted by the [write check](runtime.md#not-configured), so an asset whose provider lost its
  key can still be edited.
- **The FX pair dialog's route picker** (`FxProviderSelect.svelte`). Every route through such a provider is switched
  off the same way: dashed, the amber icon in place of +, `data-needs-setup`. A touch asks the dialog
  (`onneedssetup`), which opens the common window with the family `fx`.
- **A provider the pair's saved routes already use is never switched off** (`savedProviderCodes`, from the routes the
  editor loaded). The criterion is the pair, as for the write check, so a route removed and put back stays on. A
  selected route through a provider that is not configured shows a yellow triangle that opens the same window.
- The FX readiness comes with the FX provider list that `currencyGraphStore` caches for the session;
  `refreshFxProviderReadiness()` reads it again when the picker mounts and after a save in **Configure**, without
  rebuilding the graph.

## 🌐 Texts and colours

- The interface's own texts are in the `pluginSettings` subsystem of the catalogue
  (`frontend/src/lib/features/plugin-settings/i18n/`), the two search texts in `assets.search`, and the probe's
  `providerErrors.NOT_CONFIGURED` and `providerErrors.PROVIDER_ERROR` in the `assets` subsystem.
- A field's texts come from its declaration: `fieldLabel()`, `fieldDescription()` and `optionLabel()` translate the
  declared key, and fall back to the English text ([Labels and Translations](declaring.md#translations)).
- Colours are roles only (`bg-lf-*`, `text-lf-*`, `border-lf-*`), each class a whole literal.
