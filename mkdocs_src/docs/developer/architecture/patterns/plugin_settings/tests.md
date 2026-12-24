# ✅ Tests

The plugins that exist only for the tests, and the test units that cover the plugin settings, with the selector
that runs each one. Part of [Plugin Settings](index.md).

---

## 🧪 Test-Only Plugins {: #test-only }

`test_only = True`, a class attribute (`False` by default), marks a plugin that exists for the tests.

| Plugin | Family | What it is for |
|--------|--------|----------------|
| `mockprov` | Asset | The reference plugin, one field of every kind; reads the test group `mock` ([Shared Groups](runtime.md#groups)) |
| `mockcount` | Asset | A counted double ([Call Limits](runtime.md#call-limits)): a class of its own, since no plugin imports another; 100 USD every day, as `mockprov`, with the five call-limit fields. Only a suite that owns its limits uses it |
| `mockenrich` | Enricher | The enricher double; `calls_external_service = False`, so it is never counted |
| `MOCKFX`, `MOCKFX_FAIL` | FX | The exchange-rate doubles |

`MANUAL`, the sentinel of the hand-entered FX rates, is not test-only: it stays hidden from the FX list by its code.

### 👁️ What the flag does

- **Never listed.** In every mode, the plugin is left out of the provider lists (`GET /api/v1/assets/provider`,
  `GET /api/v1/fx/providers`), of the providers a search asks when the request names none, and of the settings
  catalogue read without a `plugin_code` filter.
- **In test mode, reachable by name.** The test server (`./dev.py server --test`) and every test run set
  `LIBREFOLIO_TEST_MODE=1`. Code that names the plugin reaches it, the catalogue lists it when the `plugin_code`
  filter names it, and a write, which always names its plugin, can set its fields.
- **Outside test mode, not served at all.** With `LIBREFOLIO_TEST_MODE` off, as on every production or self-hosted
  instance, its registry does not know it: `get_plugin()` returns `None`, and so do `get_plugin_instance()` and
  `get_provider_instance()`; `list_plugin_codes()` and `list_providers()` leave it out.

Outside test mode, naming a test-only plugin reaches nothing:

| Request | Answer |
|---------|--------|
| An assignment (`POST /api/v1/assets/provider`) or a probe (`POST /api/v1/assets/provider/probe`) | Refused as an unknown code is, a 422 «Unknown provider code» |
| A search that names it | Skips it, as it skips a code no registry knows |
| The refresh of an asset already assigned to it | Finds no provider («Provider not found») and deletes nothing: the assignment and the stored prices stay |
| The settings catalogue, even filtered on its code | No entry; a write naming it is refused with `UNKNOWN_FIELD` |
| A conversion route naming `MOCKFX` or `MOCKFX_FAIL` | Refused («Unknown provider(s)»); a route that already uses one gets no rate from it, as from an unknown provider |

### 🏛️ Where the rule lives

- The registry base, `AbstractPluginRegistry._withheld()` in `backend/app/services/platform/provider_registry.py`,
  reads `is_test_mode()` at each lookup. A class that does not set the flag (every real provider, every plugin of the
  other families) is never affected.
- `./dev.py test services test-only-providers` covers the registries, the family runtimes and the validation of an
  assignment and of a probe, in both modes.

### 👪 Which families may use it

The flag is for four families: Asset, FX, Tool and Enricher. Their registries are in `TEST_ONLY_FAMILIES`
(`backend/test_scripts/test_services/test_test_only_providers.py`).

- `BRIMProvider` inherits `PluginSettingsMixin`, and with it the attribute. But a flagged BRIM plugin would still be
  served in production by methods of its registry that never ask `_withheld()`: BRIM's `auto_detect_plugin()`,
  `get_compatible_plugins()` and `list_plugin_info()`, like signal and risk `list_definitions()`.
- A guard in the same suite reads every `services/*/registry.py` in test mode, a new family too, and fails on such a
  plugin, naming registry, code, class and methods. The fix: make those methods ask `_withheld()`, then add the
  registry to `TEST_ONLY_FAMILIES`.
- The Tool registry serves only its snapshot, or in a worker the one definition it needs (`load_definition()`).
  `ToolPluginRegistry` builds both without the withheld classes (`_withheld()`, in the mode then set), so
  `get_snapshot()`, `get_definition()`, `load_definition()` and `get_plugin_instance()` never serve a `test_only` Tool
  outside test mode.
- The test plugin of the BRIM family therefore lives in a test module, never under `brim_providers/`
  ([BRIM settings](../../../backend/brim/architecture/settings.md#brim-settings)).

---

## ✅ Tests {: #tests }

## ⚡ Units of the settings core

All twelve run without a server or the shared test database (`isolation="pure"`):

| Selector | Covers |
|----------|--------|
| `./dev.py test services plugin-settings-contract` | Declarations per family, refusal at registration, values per type, derived variable names, `BoundSettings` |
| `./dev.py test services plugin-settings-crypto` | The encrypted blob, the associated data, `key_id`, re-encryption on a copy, the key status |
| `./dev.py test services plugin-settings-runtime` | Resolution and locking, fingerprints, `configure_instance()`, `NOT_CONFIGURED` and masking at both boundaries; `missing_field_keys()`, the same for a call and for the catalogue; `PROVIDER_ERROR` and its `details["detail"]`; a secret the caller chose, the errors hidden whole so that a wrong guess and the right one raise the same error; `public_asset_url()`, in the probe too; the search's `providers_not_configured` and the stream's `provider_error` event |
| `./dev.py test services plugin-settings-service` | The catalogue, `configured` and each plugin's icon included (an icon that cannot be read, or an empty one, is null; a name that cannot be read falls back to the code), and the all-or-nothing writes |
| `./dev.py test services secret-masking` | Masking in exceptions and log lines, across threads and tasks; overlapping or touching occurrences masked as one, against the overlap attack of the security review; `whole` |
| `./dev.py test services plugin-settings-groups` | The [shared groups](runtime.md#groups): registering and refusing a group, its variables, the checks of `settings_groups` at registration, the binding with no field of the plugin's own (variable, row, default), `missing` as `<group>.<field>` and `NOT_CONFIGURED` at the boundary; the masking of a group secret, the fingerprint (unchanged without groups), the pickle, and the gate: every named group exists, every shipped group is used |
| `./dev.py test services plugin-readiness` | `plugins_readiness()`: the same answer as `configure_instance(...).settings.missing` for prices and exchange rates (own fields, groups, user fields, variables, a secret under another key); one database session per batch and none for a plugin without settings; never a decryption; the managed profile's locked fields counted but not named; the two provider lists, with one check per request |
| `./dev.py test services not-configured-writes` | The two writes that refuse a not-configured provider ([the write check](runtime.md#not-configured)): the asset assignment and the FX routes, the whole request refused before any write, the first item named, `replace=true` leaving the pair as it was, a re-saved assignment and a provider already on the pair passing, the managed profile naming no locked field, one readiness check per request |
| `./dev.py test services call-limit-settings` | The core's [call-limit fields](runtime.md#call-limits): who gets them at registration, their variables and lock, the fingerprint, the readiness skip, the catalogue's `call_usage` (one read, managed hiding, a database error), `mockcount`, one binding per operation |
| `./dev.py test services field-missing-phrase` | A field's own phrase for the «to configure» window: `missing_key` optional, declared and validated, carried by the catalogue's field read |
| `./dev.py test services enricher-call-limits` | The enrichers' read boundary: one call counted per binding read, before the read; a full window refuses that binding and the rest as `RATE_LIMITED`, never cached; the credit-sharing group's row shared with an asset provider; a failing counter lets the reads go; cached bindings and plugins that call nothing out never counted |
| `./dev.py test services plugin-settings-guards` | Shipped variables documented in `.env.example`, one owner per variable, no alias on a variable LibreFolio reads, AI Export kept away from the settings; the block «Call limits» lists exactly the families and codes that own the limits, the five windows and real worked examples |

## 🧩 Other units that touch the settings

| Selector | Covers |
|----------|--------|
| `./dev.py test api plugin-settings` | The two endpoints on the shared test server: roles, write-only secrets, the 422 with every item and no input echo, user isolation, delivery to `mockprov`, CASCADE and SET NULL; justETF and Borsa Italiana in the full catalogue, each entry with its plugin's icon. It runs alone: it writes `mockprov`'s instance-wide fields |
| `./dev.py test db migration-005` | Migration `005_release_1_3_0_schema`, on temporary databases: among its steps, the two tables with their CHECKs, one value per field, `CASCADE` and `SET NULL`, created empty on a 1.2 install, and the downgrade that drops them |
| `./dev.py test utils gate-plugin-i18n-ownership` | The settings' keys in each plugin's fragment ([Labels and Translations](declaring.md#translations)) |
| `./dev.py test services provider-errors` | Among the provider error paths, justETF's `preferred_currency` declaration and the rows its search keeps |
| `./dev.py test services borsa-italiana-search` | Borsa Italiana's `preferred_language` on a fund and on a share, the site searched in Italian whatever the preference |
| `./dev.py test services brim-parse-settings` | The [BRIM parse hook](index.md#brim-parse): a plugin with no field is called unchanged; with fields, `BoundSettings` resolved in the parent and bound in the worker; errors and logs masked; the route passes the user; the pickle round trip. It uses the test plugin `_brim_settings_lab.py` |
| `./dev.py test services plugin-secrets-check` | The startup check of the stored secrets ([Plugin Secrets Check](../../security/configuration-checks.md#plugin-secrets-check)): `ok` without an unreadable `system` secret, otherwise an `error` that counts them alone; nothing logged and no key file generated without a stored secret; a check that cannot run is a warning, never an exception |

## 🧰 Units of the Tool family

| Selector | Covers |
|----------|--------|
| `./dev.py test services tool-settings-contract` (declaration side) | The [Tool family](index.md#tool-field): `FAMILY_RULES["tool"]` (personal yes, secret refused), `ToolPlugin` inherits the mixin, the declaration checked when the definition is built (`invalid_settings`, siblings untouched, variables per tool code, `test_only` withheld outside test mode) |
| `./dev.py test services tool-settings-contract` (worker side) | An instance nobody configured reads the defaults and keeps the output the Tool gives without the field, `ToolWorkerJob.settings` pickles and the worker binds it before `compute`, an unconfigured Tool is `service_unavailable` with no worker, `compute_tools` resolves the batch for the caller. Pure; it runs the worked example of the Tool section with the fixtures `_tool_settings_fixtures.py` |
| `./dev.py test services tool-settings-runtime` | The Tool values on a private database: `configure_instance(plugin_code=…)`, `bound_settings_for_batch()` (instance and user values, per tool code, one read per code, none for a Tool without fields), the catalogue by tool code, and the writes of a Tool (scopes, bounds, variable lock, all or nothing). Pure |
| `./dev.py test services tool-settings-lifecycle` | Real spawn workers: the plugin sees the value the parent delivered, the defaults when none, the values of its own tool code, never another caller's; an unconfigured Tool starts no worker while its sibling runs. It starts processes, so it is exclusive like `tools-lifecycle` |

## 🖥️ Frontend units

| Selector | Covers |
|----------|--------|
| `./dev.py test front-utility core-unit` | `pluginSettingsForm.test.ts` (the rules without the DOM, `FAMILY_ICONS` included), `pluginSettingsApi.test.ts` (the narrowing of the answers, `icon_url` included, and every outcome of a save through the real client, only the transport faked), `notConfigured.test.ts` (the case of the «to configure» window) |
| `./dev.py test front-utility component-unit` | The components, file by file in the table below |
| `./dev.py test front-utility plugin-settings` | End to end, on desktop (`frontend/e2e/settings/plugin-settings.spec.ts`): the tab as a member and as an administrator, **Configure** on `mockprov` from an asset's edit dialog, the search's row and the 👑 legend on a simulated stream ([Front-Utility Tests](../../../test-walkthrough/front-utility.md#plugin-settings)) |

The component tests that `component-unit` runs:

| File | Covers |
|------|--------|
| `PluginSettingsForm.component.test.ts` | PSF-01…40: the form; the plugin's icon and its fallback in PSF-26…30, the shared groups in PSF-33…40 |
| `PluginSettingsTab.test.ts` | PST-01…42: the tab; the families' icons in PST-07…09, the shared groups in PST-19…27, the menu in PST-28…33, the search and the address in PST-34…42 |
| `SettingsCategoryNav.test.ts` | The shared menu |
| `PluginSettingsModal.test.ts` | PSM-01…19: **Configure**; the shared groups in PSM-11…18, a group that owns the call count in PSM-19 |
| `PluginNotConfiguredModal.test.ts` | The cases of the not-configured window |
| `ProviderAssignmentSection.test.ts`, `AssetSearchAutocomplete.test.ts` | **Configure**, the badge, the search's row, the switched-off chip (tests N3-1…6) and the 👑 legend |
