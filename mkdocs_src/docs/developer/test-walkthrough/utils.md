# 🔧 Utility Module Tests (`utils`)

These tests check the helper modules used across the application, and the project's own tooling: the gates, the
test runner, `dev.py`, the documentation hooks and the backup command line.

## 🔑 Application helpers

| Action | What it covers |
|--------|----------------|
| `decimal-precision`, `real-decimal` | Precision and truncation of financial amounts, the `RealDecimal` column type |
| `datetime` | Timezone-aware datetime helpers |
| `day-count` | Day count conventions: ACT/365, ACT/360, ACT/ACT, 30/360 |
| `roi-utils` | `annualized_to_cumulative`, `calculate_mwrr` and its series |
| `translation-utils` | `get_babel_locale` and its English fallback |
| `currency-utils`, `geo-utils`, `sector-normalization` | Currency listing and flags, ISO-3166 alpha-3 normalization, the `FinancialSector` enum and its aliases |
| `cache-utils`, `provider-core-cache` | `NamedCache` with TTL and stats; provider thread isolation, timeouts and caches |
| `rate-window`, `cooldown`, `pacing` | The sliding-window limiter, the cooldowns after refusals, the pause between two calls of one key |

The financial calculations themselves (interest, compounding, cost basis) are tested in the
[`services`](services.md) category (`financial-math` and the scheduled investment actions).

## 🧩 Gates

The gates test the project's own rules rather than application helpers. The five below are pure: no database, no
server, no network.

### 🈯 `gate-i18n-usage`

The three-verdict classifier of `scripts/i18n_usage.py`, which `./dev.py i18n audit` uses to report unused keys
(`backend/test_scripts/test_utilities/test_i18n_usage_gate.py`).

- The verdicts: *used* (proven), *dead* (proven absent), or *not verified* (the key's family exists but its last
  segment is produced at runtime).
- It checks typed-union expansion, constant namespaces, both branches of a ternary or of a conditional prefix,
  and backend literals as the vocabulary of dynamic segments.
- Test sources never count as evidence. Each case asserts what must be condemned **and** what must survive.

### 📚 `gate-i18n-catalog`

The translation catalogue that `scripts/i18n_catalog.py` builds from its sources: `frontend/src/lib/i18n/base/`, one
folder per subsystem with its `prefixes.txt`, and each plugin's `i18n/` fragment. Every rule is proven both ways on
synthetic trees ([Internationalization](../frontend/i18n/index.md);
`backend/test_scripts/test_utilities/test_i18n_catalog_gate.py`).

- **Where a key belongs**: to the plugin that holds it, else to the subsystem with the longest declared prefix,
  else to `base`.
- **Errors**: a key in two sources, a string in one source against a branch in another, a key outside the folder
  its prefix names.
- **A missing translation** is filled from English with a warning when building, and is an error under the strict
  `check`.
- **The build** writes only what changed, read-only, with a sha256 stamp, and refuses a hand-edited file.
- **The commands**: `add` routing, `move`, `split`, `check --against` and the three-way `absorb`.
- **On the repository**: the sources merge strictly in the four languages; git ignores the generated files and none
  of the sources.

### 🗂️ `gate-plugin-layout`

The folder form of every first-party plugin ([Plugin Folder Layout](../architecture/patterns/registry_pattern.md#plugin-layout);
`backend/test_scripts/test_utilities/test_plugin_layout_gate.py`).

- **The families**: `brim_providers`, `asset_source_providers`, `fx_providers`, `risk_plugins`, `signal_plugins`,
  `tool_plugins`, `enricher_providers`.
- **The form**: each plugin is a folder `<family>/<name>/` holding `plugin.py` and an `__init__.py` that is its
  docstring and nothing else. No family keeps a plugin as a single module.
- **References**: over `backend/app`, `backend/test_scripts`, `scripts` and `dev.py`, no import or string (a
  `patch()` target, a logger name, a `__module__`) reaches a plugin's package instead of its `plugin` module or a
  `_*` helper beside it.
- **Isolation**: no plugin imports another plugin of any family; only its own folder, its family's root `_*`
  helpers, the core and libraries.
- The sources are parsed with `ast`, never imported.

### 🌐 `gate-plugin-i18n-ownership`

Each plugin's translations live in its own `i18n/` fragment, judged by the metadata its registry publishes
([The Ownership Gate](../architecture/patterns/registry_pattern.md#plugin-i18n-gate);
`backend/test_scripts/test_utilities/test_plugin_i18n_ownership_gate.py`).

A plugin's space, by family:

| Family | Space |
|--------|-------|
| BRIM | `brimPlugins.<code>` (the folder's name), and `pluginSettings.brim.<code>` for its settings |
| Asset | `assets.providerParams.<provider_code>` and `pluginSettings.asset.<provider_code>` |
| FX | `pluginSettings.fx.<code>`, the code as the registry has it (`pluginSettings.fx.ECB`) |
| Signal, risk | The parent of the signal's `display_name_key` or of the analytic's `name_i18n_key` |
| Tool | Exactly its `name_i18n_key` and `description_i18n_key` |

The four rules, each proven both ways on synthetic trees:

- **R1**: every fragment key lies in its plugin's space.
- **R2**: every key a plugin declares in its exclusive space lives in its fragment: `display_name_key`,
  `description_key`, `name_i18n_key`, `description_i18n_key`, `label_key`, `x-i18n-key`, `x-tooltip-key`, the BRIM
  name and description.
- **R2, settings**: the keys of an asset, FX or BRIM plugin's `settings_fields` count too (each field's `label_key`
  and `description_key`, each option's `label_key`).
- **R3**: no fragment key lies in another plugin's space or is declared by another plugin.
- **R4**: every catalogue key under an exclusive space lives in that plugin's fragment, Tools aside.

A sentinel fails on a published key field the gate does not read, in the plugins' settings and in the attributes of
`PluginSettingField` and `SettingOption` too.

### ⏳ `gate-event-loop-io`

No `async def` under `backend/app/api/v1/` calls a synchronous function of the BRIM file store directly: that I/O
would run on the event loop, so it goes through `await asyncio.to_thread(fn, ...)`
([Event Loop Blocking Rule](../architecture/patterns/async.md);
`backend/test_scripts/test_utilities/test_event_loop_brim_io_gate.py`).

- **The store**: `storage.py`, `combined_files.py`, `parsing.py`, `candidates.py` and `duplicates.py` of
  `backend/app/services/brim/`, with their top-level `def`s and module-level aliases (such as
  `broker_metadata_lock = _broker_metadata_lock`).
- **Followed**: every way an API file binds the module or imports a function by name (`from`-import,
  `import … as`, plain, relative, lazy).
- **Not flagged**: a reference handed to `to_thread`, the body of a nested `def` or `lambda`, an awaited coroutine
  of the module, a synchronous handler.
- **Controls**: in-memory sources prove the detector sees a direct call and leaves the allowed shapes alone. The
  scan must reach an API file that imports the store, since an empty scan would pass without checking anything.
- The sources are parsed with `ast`, never imported.

## 🧰 Runner and tooling units

### 🛣️ `runtime-isolation`

The [runtime lane](lanes.md#isolated-runtime-lanes) contract, pure like the gates
(`backend/test_scripts/test_utilities/test_runtime_isolation.py`):

- test-port and data-directory resolution, with its production guards;
- the lane passed on to child processes and nested Pipenv runs;
- the lane-identity readiness probe;
- ownership of the shared test server, which never reuses or signals a process it did not start.

### 🗃️ The other tooling units

The rest of the category, by subject. `./dev.py test utils --help` gives each action's full description.

| Subject | Actions |
|---------|---------|
| Other gates | `gate-docs-links`, `gate-aiosqlite-leak` |
| Test runner and coverage | `test-runner-cli`, `test-server-preparation`, `coverage-js-adapter`, `coverage-combine`, `coverage-quotable` |
| `dev.py` | `dev-cli-image`, `dev-cli-node-heap`, `dev-cli-build-typecheck`, `dev-cli-docker`, `dev-cli-db-path`, `dev-port-check`, `dev-server-interrupt`, `dev-designer-lab-banner`, `js-cache-fail-loud` |
| Documentation hooks | `docs-minify-html`, `docs-developer-english-only`, `docs-shared-nav`, `docs-absolute-hreflang`, `docs-mermaid-colours`, `docs-theme-tokens`, `docs-flags-font`, `docs-fr-typography`, `docs-build-whole`, `docs-search-split`, `docs-admin-references` |
| Translation pipeline | `translation-equivalence`, `translation-code-blocks`, `translation-cache`, `translation-validator` |
| Build and release | `check-frontend-build`, `gallery-webp`, `png-to-webp`, `pwa-assets`, `release-image-contract`, `container-registry`, `version`, `normalize-dashboard-fixture` |
| Serving and security | `origins`, `served-content-types`, `nosniff-content-types`, `confined-path`, `static-route-confinement`, `jwt-secret-blank`, `pydantic-errors`, `tools-wire` |
| Backup command line | `backup-cli`, `backup-cli-secure`, `backup-cli-sealed`, `backup-cli-recover`, `backup-cli-restore`, `backup-cli-owner-kept`, `backup-cli-users-limit` |
| User command line | `user-cli-owner-link` |
| AI Export probes | `ai-export-probe-helpers` |

## 🚀 Running

An action is required: `all` runs the whole category. `./dev.py test utils <unit> --list` lists the tests of one
unit without running them, and `./dev.py test utils all --list` those of the whole category (see
[Running Tests](index.md#running-tests)).

```bash
./dev.py test utils all
./dev.py test utils gate-plugin-layout
```
