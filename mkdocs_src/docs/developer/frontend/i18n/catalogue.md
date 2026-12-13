# 📚 The Catalogue and Its Sources

The app loads one generated catalogue per language. You edit its **sources**, never the catalogue.

## 🏭 The Generated Catalogue {: #generated-catalogue }

`scripts/i18n_catalog.py` merges the sources into `frontend/src/lib/i18n/{en,it,fr,es}.json`. It uses the standard
library only and runs on Python 3.9 or later, because the npm hooks call it with the system `python3` (the `PYTHON`
environment variable picks another interpreter).

- **Not tracked.** `frontend/.gitignore` ignores the four files and the `.generated` stamp. The files are read-only
  (0444). The stamp records the sha256 of each language; it is not a `.json`, so nothing takes it for a language.
- **Written only when its content changes**, so a run that changes nothing leaves the files, and the bundle built from
  them, untouched.
- **Never edited by hand.** A generated file whose content matches neither this build nor the last stamp stops the
  next build, which names the file and asks to move the change to its source (`./dev.py i18n where <key>`).
  `./dev.py i18n build --force` overwrites it.
- **Staleness.** `check_frontend_needs_build()` (`scripts/cli_base.py`) asks for a build when a generated file is
  missing, even with a fresh bundle; besides `src/` and `static/` it watches the plugin fragments and
  `scripts/i18n_catalog.py`.
- **Prettier** skips the generated files (`frontend/.prettierignore`) and formats the sources as the generator does,
  `json.dumps(indent=2, ensure_ascii=False)` plus a trailing newline (the `*.json` override of `.prettierrc`).

Who writes it:

| Writer | When |
|---|---|
| npm pre-hooks of `dev`, `build`, `build:debug`, `check`, `check:watch`, through `frontend/scripts/i18n-catalog-build.mjs` (by hand: `npm run i18n:build`) | so also `./dev.py front dev` and `./dev.py front check` |
| Vitest's `globalSetup` (`frontend/vitest.config.ts`) | before every run |
| `./dev.py front build` | before svelte-check |
| `./dev.py lint --dead-code` | before knip |
| The AI Export real-prompt probe (`backend/test_scripts/diagnostics/ai_export_real_prompt_probe.py`) | before it starts its frontend bridge |
| Every `./dev.py i18n` command that writes | after the write |

## 📚 The Sources {: #sources }

Every source is nested JSON with absolute keys, one file per language. There are three kinds.

**`base/<lang>.json`**, the generic vocabulary, owns every key nobody else claims: `common`, `datePicker`,
`csvImport`, `dataEditor`, `sectors`, `table`, `import`, `prices`, `assetPicker`, `error`, `header`, `filter`,
`sharedResource`, `nav`, `date`.

**`<subsystem>/<lang>.json`**: one folder per product area, whose `prefixes.txt` declares the key prefixes it owns,
one per line (`#` starts a comment). A global subsystem lives in `frontend/src/lib/i18n/<subsystem>/`; a feature's in
`frontend/src/lib/features/<feature>/i18n/`, at any depth. Its name is the folder that holds `i18n/` (`--into` takes
that name), so `features/ai-export/` is `ai-export`. The 26 subsystems (the `prefixes.txt` files are the truth):

| Subsystem | Prefixes |
|---|---|
| `ai-export` | `aiExport` |
| `allocation` | `allocation` |
| `app` | `changelog`, `support`, `updateCheck`, `donationPopup`, `help`, `connectionSecurity`, `legal` |
| `assets` | `assets`, `assetDetail`, `providerErrors`, `events` |
| `auth` | `auth` |
| `backup` | `backup` |
| `brokers` | `brokers` |
| `charts` | `chartSettings`, `chart`, `measure`, `signals` |
| `dashboard` | `dashboard` |
| `dataQuality` | `dataQuality` |
| `email` | `email` |
| `enrichers` | `assets.enrichers` |
| `files` | `uploads`, `fileStatus`, `files`, `storage` |
| `fx` | `fx`, `fxDetail` |
| `import` | `importWizard` |
| `instance` | `instance` |
| `live-updates` | `liveUpdates` |
| `onboarding` | `onboarding` |
| `pac-allocator` | `tools.pacAllocator` |
| `plugin-settings` | `pluginSettings` |
| `portfolio-rebalancer` | `tools.portfolioRebalancer` |
| `profile` | `assets.profile` |
| `risk` | `risk` |
| `settings` | `settings` |
| `tools` | `tools` |
| `transactions` | `transactions` |

**`backend/app/services/<family>/<plugin>/i18n/<lang>.json`**: a plugin's own keys, beside its code (83 fragments).
Which keys a plugin may hold, how to add them and the gate that keeps them there:
[A Plugin's Translations](../../architecture/patterns/registry_pattern.md#plugin-translations),
[Adding a Plugin's Keys](../../architecture/patterns/registry_pattern.md#adding-plugin-keys) and
[The Ownership Gate](../../architecture/patterns/registry_pattern.md#plugin-i18n-gate).

A subsystem and the plugins can share a namespace. `pluginSettings` holds the texts of the **Plugins** tab of
Settings and of **Configure** (`pluginSettings.tab.*`, `pluginSettings.secret.*`, `pluginSettings.refusals.*`…).
The labels, descriptions and options of each plugin's own `settings_fields` live in that plugin's fragment
([Labels and Translations](../../architecture/patterns/plugin_settings/declaring.md#translations)):

| Branch | Plugins with settings |
|---|---|
| `pluginSettings.asset.<provider_code>` | justETF, Borsa Italiana, CoinGecko |
| `pluginSettings.fx.<code>` | BOK, Banxico |
| `pluginSettings.brim.<code>` | the generic CSV importer |

## 🔑 Who Owns a Key {: #key-ownership }

A key belongs to the plugin whose fragment holds it; otherwise to the subsystem with the longest declared prefix
(`tools.pacAllocator.*` to `pac-allocator`, the rest of `tools.*` to `tools`); otherwise to `base`.

- A fragment wins over the prefixes: `risk.analytics.stress.name` lives in the `stress` plugin, the rest of `risk.*`
  in the `risk` subsystem.
- Keys several plugins share stay in their subsystem: `signals.reference.*` and `signals.tooltips.riskWindow` in
  `charts`, the `risk.warnings.*` vocabulary in `risk`.

The sources must agree. The build, `./dev.py i18n check` and the gate report every one of these errors at once:

- a key in two sources, or a string in one source and a branch in another;
- a key outside the folder its prefix names;
- a prefix declared twice, or a subsystem without prefixes;
- a source without English, or a key English lacks;
- a value that is not a string, or unreadable JSON;
- a language `base` does not have.

The generated file lists `base` first, then the subsystems by name, then the plugins by path; each source keeps its
own key order in each language.

## 🌐 Languages and Fallback {: #languages }

English is mandatory: `base/en.json` must exist, the languages are those of `base/`, and a source with any file must
have its `en.json`.

- **The build** fills a missing translation from English and prints a warning, so the app always ships every key.
- **The strict check** fails on it instead: `./dev.py i18n check`, the audit and `utils gate-i18n-catalog`.
- **Backend tests** read the catalogue with `load_catalog(lang, fallback=False)` from `scripts/i18n_catalog.py`: the
  sources merged in memory, without the English fallback and without a frontend build, so a test asserting
  "translated in every language" can still fail.
