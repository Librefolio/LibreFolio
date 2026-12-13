# 🧩 Registry Pattern and Plugin System

LibreFolio uses a **Registry Pattern** for its plugins. New brokers, asset pricing sources, FX providers, enrichers, technical signals, risk analytics or Tools are added as plugins, without changing the core application code.

## ⚙️ How it Works

The system is based on three key components:

1. **Abstract Base Class (ABC)**: the interface a plugin implements (e.g., `AssetSourceProvider`, `SignalPlugin`).
2. **Plugin Registry**: a class that discovers and stores the plugins of one family, in the family's runtime package ([Registry Specializations](#registry-specializations)).
3. **Registration Decorator**: `@register_provider` for provider systems or `@register_plugin` for non-provider plugin systems.

`backend/app/services/platform/provider_registry.py` keeps what the registries share: the base classes `AbstractPluginRegistry` and `AbstractProviderRegistry`, the folder-per-plugin discovery (`PLUGIN_MODULE_NAME`), the registry errors, and both decorators.

### 🗺️ High-Level Flow

```mermaid
graph TD
    subgraph "1. Plugin Definition"
        DEV["Developer creates<br/>my_provider/plugin.py"] --> ABC["Inherits from<br/>ABC base class"]
        DEV --> DEC["Decorates with<br/>@register_provider(Registry)"]
    end

    subgraph "2. Discovery"
        BOOT["App starts or<br/>first lookup"] --> SCAN["Registry.auto_discover()<br/>scans plugin folder"]
        SCAN --> IMPORT["Imports each plugin folder's<br/>plugin.py"]
        IMPORT --> REG["@register_provider fires<br/>stores class in dict"]
    end

    subgraph "3. Runtime Usage"
        SVC["Service needs provider"] --> GET["Registry.get_provider_instance(code)"]
        GET --> INST["Returns provider instance"]
        SVC --> CALL["Calls abstract methods<br/>(fetch, parse, etc.)"]
    end

    DEV -.-> IMPORT
    REG -.-> GET
```

### 🔍 Discovery Process

1. **Scan**: `auto_discover()` scans the registry's family folder (e.g., `backend/app/services/fx_providers/`) in name order: a folder's name, a module's stem.
2. **Import**: a plugin is a folder `<name>/` holding `__init__.py` and `plugin.py` ([Plugin Folder Layout](#plugin-layout)). `_load_plugin_folder()` loads the package first, as `backend.app.services.<family>.<name>` with the folder as its search path, so the plugin's imports of its own helpers resolve, relative ones included; then `plugin.py`, as `backend.app.services.<family>.<name>.plugin` (`PLUGIN_MODULE_NAME`).
3. **Register**: the decorator fires on import and calls `Registry.register(class)`, which stores the class under its code. The `@register_provider` registries read `provider_code` into `_providers[code]` (the enricher registry reads `code`); the `@register_plugin` registries read `signal_code` or `analytic_code` into `_plugins[code]`. The Tool registry stages a claim and publishes later.
4. **Lazy**: discovery happens once, on the first lookup (`get_plugin()`, `get_provider_instance()`, `list_providers()`, …); later calls use the cached dictionary. The signal and Tool registries discover at startup.
5. **Failures**: a module that fails to import is logged, recorded, and left out; `get_discovery_errors()` returns the recorded failures. The consequence depends on the registry ([Registry Specializations](#registry-specializations)).
6. **Thread-safe**: each registry has its own lock (see «Discovery across threads» below).

A single module `<name>.py` loads too, as `backend.app.services.<family>.<name>`; only test fixtures and test registries use that form. In either form the scan skips names starting with `_` (the family's shared helpers), the stems a registry ignores (`base` for the signal and risk registries), modules already in `sys.modules`, and a folder holding neither `__init__.py` nor `plugin.py`: that is data (`static/`, `sample_reports/`).

A folder holding only one of `__init__.py` and `plugin.py` is a failure. So is a name present both as `x.py` and as `x/`: the module sorts first and loads, the folder fails, whatever order the file system lists them in.

??? info "Discovery across threads"

    Registry methods also run on worker threads (`asyncio.to_thread`, e.g. two broker reports uploaded in parallel), so two threads may ask for the first discovery at once. Each registry gets its own re-entrant lock (`threading.RLock`, created in `__init_subclass__`), and `auto_discover()` is double-checked.

    If `_discovery_done` is true it returns at once; otherwise it takes the lock, checks again and imports every module while holding it. `_discovery_done` turns true only after the last module has run, so a caller arriving mid-discovery waits, then sees the whole catalogue.

    Without the lock, that caller would skip modules another thread has put in `sys.modules` but not yet executed. An upload right after a restart could then fail with `RuntimeError: dictionary changed size during iteration` (an HTTP 500), or store an incomplete list of compatible plugins.

    The lock is re-entrant: a plugin module that calls back into its own registry during its import does not deadlock. The methods that walk the catalogue (`list_providers`, `shutdown_all_providers`, and the BRIM registry's `auto_detect_plugin`, `get_compatible_plugins`, `list_plugin_info`) iterate a copy, so a `register()` on another thread cannot break them. Covered by `./dev.py test services provider-registry-misc`.

    `ToolPluginRegistry` wraps discovery in a lock of its own and refuses re-entry: a Tool module that looks the registry up during its import gets a `RuntimeError` instead of a partial snapshot.

## 🗂️ Plugin Folder Layout {: #plugin-layout }

Every first-party plugin of the seven families (the plugin folders of [Registry Specializations](#registry-specializations)) is a folder of its family:

```text
backend/app/services/<family>/
├── __init__.py        ← the family's docstring
├── _<helper>.py       ← a helper shared by the family's plugins (e.g. brim_providers/_brim_io.py)
├── static/            ← optional: the family's icons (FX and asset families only)
└── <name>/            ← one plugin
    ├── __init__.py    ← the plugin's docstring, and nothing else
    ├── plugin.py      ← the code: discovery loads it as backend.app.services.<family>.<name>.plugin
    ├── _<private>.py  ← optional: a helper only this plugin uses
    └── i18n/          ← optional: the plugin's translations (en.json, it.json, fr.json, es.json)
```

- **`plugin.py`** holds the plugin class, its registration decorator and whatever else the plugin needs.
- **`__init__.py`** holds the plugin's docstring and re-exports nothing, e.g. `"""FX provider ``ecb``: the code is in ``plugin.py``, which the registry loads; this package re-exports nothing."""`.
- **Helpers.** A helper private to one plugin sits beside its `plugin.py` as `_*.py`. A helper shared by several plugins stays at the family root, as `_*.py` too: `brim_providers/_brim_io.py`, `_brim_output.py` and `_scalable.py`.
- **Contracts** live in the family's runtime package, not beside the plugins: the signal contract is `services/signals/base.py`.
- **FX and asset data stay with the family**: the icons go in the family's `static/`, served under `/api/v1/uploads/plugin/<fx|asset>/…` by `serve_plugin_static` (`backend/app/api/v1/uploads.py`).
- **A BRIM plugin keeps its own data**: icons in `brim_providers/<plugin>/static/` (served as `/api/v1/uploads/plugin/brim/<plugin>/<file>`) and sample exports in `brim_providers/<plugin>/sample_reports/`. The family's own `sample_reports/` keeps only the README and the `malformed/` fixtures.
- **Translations** live in the plugin's `i18n/` fragment: see [A Plugin's Translations](#plugin-translations).

### 📥 Importing and Patching a Plugin {: #plugin-imports }

Import a plugin's names from its `plugin` module, and patch them there:

```python
from backend.app.services.brim_providers.broker_directa.plugin import DirectaBrokerProvider
from backend.app.services.fx_providers.snb import plugin as snb_mod  # the module, e.g. for monkeypatch.setattr(snb_mod, "httpx", fake)

with patch("backend.app.services.fx_providers.ecb.plugin.httpx") as fake_httpx:
    ...
```

The package re-exports nothing, so `from backend.app.services.fx_providers.ecb import ECBProvider` fails at import time. A patch aimed at the package (`"backend.app.services.fx_providers.ecb.httpx"`) fails as well, instead of patching a copy the code never reads: a forgotten patch target turns the test red.

`./dev.py test utils gate-plugin-layout` keeps the seven families in this form:

- no plugin left as a single module;
- every plugin folder with both `__init__.py` and `plugin.py`;
- every plugin `__init__.py` a docstring and nothing else;
- over `backend/app`, `backend/test_scripts`, `scripts` and `dev.py`, no import or string (a `patch()` target, a logger name, a `__module__`) that reaches a plugin's package instead of its `plugin` module or one of its `_*` helpers.

## 🌐 A Plugin's Translations {: #plugin-translations }

The frontend catalogue, `frontend/src/lib/i18n/<lang>.json`, is generated from its sources ([Internationalization](../../frontend/i18n/index.md)). One kind of source is a plugin's fragment, `backend/app/services/<family>/<plugin>/i18n/<lang>.json`, in the four languages.

A fragment is nested JSON with absolute keys, English mandatory, for example `{"brimPlugins": {"broker_directa": {"name": "Directa SIM", "description": "…"}}}`. A plugin owns exactly the keys its fragment holds; any other key belongs to the subsystem with the longest declared prefix, otherwise to `base`.

Each plugin has a **space**, read from its registry's metadata:

| Family | The plugin's space | What its fragment holds |
|---|---|---|
| BRIM | `brimPlugins.<code>`, the code being the folder's name, and `pluginSettings.brim.<code>` | `name` and `description`; the texts of its settings, as for an asset plugin |
| Asset | `assets.providerParams.<provider_code>` and `pluginSettings.asset.<provider_code>` | `label.<param>` and `description.<param>` of its `params_schema`; the texts of its [settings](plugin_settings/declaring.md#translations): `label.<field>`, `description.<field>` and `option.<field>.<value>` |
| Signal | the parent of its `display_name_key` (`signals.rsi` for `signals.rsi.name`) | its name, description, output labels, reference levels and regions |
| Risk | the parent of its `name_i18n_key` (`risk.analytics.historicalKpi`) | `name` and `description` (`correlation` also has `help`) |
| Tool | exactly its `name_i18n_key` and `description_i18n_key` | those two keys (`tools.pacAllocator.name`, `.description`) |
| FX | `pluginSettings.fx.<code>`, the code as the registry has it (`pluginSettings.fx.ECB`) | the texts of its settings, as for an asset plugin; no shipped FX provider has any |
| Enricher | `enrichers.<code>` and `pluginSettings.enricher.<code>` | the texts of its binding params (`params_schema`) and of its settings |

A key several plugins share belongs to none of them. These stay in their subsystem:

- `signals.reference.zero` (seven signal plugins), in the `charts` subsystem;
- `signals.tooltips.riskWindow` (the window tooltip of the `rolling_volatility`, `rolling_sharpe`, `rolling_downside_deviation`, `rolling_omega` and `rolling_beta` signals), in the `charts` subsystem;
- the `risk.warnings.*` vocabulary, in the `risk` subsystem.

### ➕ Adding a Plugin's Keys {: #adding-plugin-keys }

Write the keys with `dev.py i18n`, which edits the four languages' sources and regenerates the catalogue:

```bash
./dev.py i18n add risk.analytics.myAnalytic.name --en "My analytic" --it "…" --fr "…" --es "…" --into risk_plugins/my_analytic
./dev.py i18n where risk.analytics.myAnalytic.name   # backend/app/services/risk_plugins/my_analytic/i18n/en.json (exists)
```

`--into` names the plugin's folder, `<family>/<plugin>`, which must already hold its `plugin.py`, and creates the fragment with the first key. `where` names the file that holds a key, or the one `add` would write it to.

Without `--into`, `add` routes a new key by its deepest existing branch:

| The key lies under… | `add` writes it to |
|---|---|
| the branch a plugin's keys share (`brimPlugins.broker_directa`, `signals.rsi`) | that plugin: a new field of an existing plugin |
| a branch only plugins share: `brimPlugins.<new>`, `risk.analytics.<new>`, `assets.providerParams.<new>`, `pluginSettings.asset.<new>` | nowhere: it refuses and asks for `--into <family>/<plugin>` |
| anything else | the subsystem with the longest declared prefix, else `base` |

`add` also refuses every new key of a plugin whose keys share no branch: Borsa Italiana's lie under `assets.providerParams.borsa_italiana` and `pluginSettings.asset.borsa_italiana`.

The last row is why the first key of a **new signal or Tool** needs `--into`: without it, `signals.<new>.name` lands in the `charts` subsystem and `tools.<new>.name` in `tools`, and the ownership gate below fails. The same holds for the first settings key of an FX provider, which would land in the `pluginSettings` subsystem.

Passing `--into` for every key of a plugin is never wrong. `where` shows the target before anything is written, and `./dev.py i18n move <prefix> --into <family>/<plugin>` moves keys that landed in the wrong source.

### 🛡️ The Ownership Gate {: #plugin-i18n-gate }

`./dev.py test utils gate-plugin-i18n-ownership` reads the real registries and the catalogue's sources. A space is **exclusive** when exactly one plugin has it.

- **R1**: every key in a fragment lies in its plugin's space.
- **R2**: every key a plugin declares in its exclusive space lives in its fragment (the declared keys are listed below).
- **R3**: no fragment key lies in another plugin's space, or is declared by another plugin.
- **R4**: every catalogue key under an exclusive space lives in that plugin's fragment (Tools aside: R2 already holds their two keys).

The keys R2 counts as declared:

- `display_name_key`, `description_key`, `name_i18n_key`, `description_i18n_key`;
- the `label_key` and `description_key` of the outputs, reference levels and value regions;
- the parameters' `x-i18n-key` and `x-tooltip-key` (an enricher's `params_schema`, read off an instance, included);
- the BRIM `name` and `description`;
- for an asset, FX, BRIM or enricher plugin, its `settings_fields`: each field's `label_key`, `description_key` and `missing_key` and each option's `label_key`, read from the declaration dumped to plain data (a `default` is a value, never a key).

The gate also requires every BRIM plugin's code to be its folder's name. The catalogue's own rules — one owner per key, every key in the folder its prefix names, the four languages complete — are checked by `./dev.py test utils gate-i18n-catalog`.

!!! warning "A plugin mounted at runtime has no translations"

    The fragments are merged when the frontend is built. A plugin mounted into a running container with a docker-compose volume has its code loaded but not its translations. The UI shows its untranslated fallback: for a BRIM plugin, the English `provider_name` and `description` the backend sends.

## 🧱 Core Components

### 🧬 `AbstractPluginRegistry`

The base class of every registry. Each subclass gets its own storage, discovery state, and lock (`__init_subclass__`).

| Method | Description |
|--------|-------------|
| `register(cls, plugin_class)` | Validate a class and store it under its code |
| `get_plugin(cls, code)` | Get the registered class by code (triggers auto-discovery if needed) |
| `get_plugin_instance(cls, code, **kwargs)` | Returns an **instantiated** plugin; retries without arguments when the keyword construction raises `TypeError` |
| `list_plugin_codes(cls)` | All registered codes, in registration order |
| `auto_discover(cls)` | Scan plugin folder and import all modules, once |
| `get_discovery_errors(cls)` | Import failures recorded by the discovery |

Subclasses specialize it through class-method hooks: `_get_plugin_folder()` (a folder under `backend/app/services/`), `_get_plugin_code_attr()` (default `plugin_code`), `_normalize_lookup_code()`, `_validate_plugin_class()`, `_ignored_module_stems()`, `_reject_duplicate_codes()`, `_fail_on_discovery_errors()`, `settings_family()`, and the allow-list hooks below.

#### 🧪 Test-only plugins

Outside test mode (`is_test_mode()` false, read at each call), a class whose `test_only` is `True` is withheld (`_withheld()`). `get_plugin()` returns `None`, so `get_plugin_instance()` and `get_provider_instance()` return `None` too, and `list_plugin_codes()` and `AbstractProviderRegistry.list_providers()` leave it out.

These base methods are the only ones that withhold it, so the flag takes effect through them for the asset, FX and enricher registries. The BRIM, signal and risk registries also serve their plugins through methods of their own that never ask `_withheld()`.

The Tool registry asks it once, when it publishes its snapshot (`_publish_snapshot`), and drops a test-only Tool outside test mode; its own `get_plugin_instance()` does not ask it again. See [Test-Only Plugins](plugin_settings/tests.md#test-only).

#### 🚦 Plugins switched off by the instance

The same base lookups also hide a plugin that the instance's allow-list switches off (`_served()`: registered, not withheld, not switched off). `get_plugin()` returns `None` for it, and `list_plugin_codes()` / `list_providers()` leave it out.

| Hook | What it gives |
|---|---|
| `_enabled_codes()` | the allow-list, `None` meaning every plugin |
| `_enabled_variable()` | the name of its environment variable |
| `_always_enabled()` | codes it never switches off |
| `_switched_off()` | whether the allow-list switches a code off |

The asset registry reads `LIBREFOLIO_ASSET_PROVIDERS_ENABLED`, the FX registry `LIBREFOLIO_FX_PROVIDERS_ENABLED` (it keeps the `MANUAL` sentinel always on) and the enricher registry `LIBREFOLIO_ENRICHERS_ENABLED`. `registered_plugin(cls, code)` returns the class even when it is switched off, for facts about rows already stored.

### 📋 `AbstractProviderRegistry`

The specialization shared by the four provider registries (asset, FX, BRIM, enricher). It stores classes in `_providers` and reads `provider_code` from an instance when the class can be built without arguments, from the class attribute otherwise. Besides the base methods, it provides:

| Method | Description |
|--------|-------------|
| `register(cls, provider_class)` | Store a provider class, keyed by its `provider_code` |
| `get_provider_instance(cls, code)` | Returns an **instantiated** provider object |
| `list_providers(cls)` | List all registered providers with `code` and `name` |
| `shutdown_all_providers(cls)` | Call `shutdown()` on every registered provider instance (graceful teardown) |

### 🛑 Provider Lifecycle — Shutdown

Each ABC base class (`AssetSourceProvider`, `FXRateProvider`, `BRIMProvider` and `EnricherPlugin`) declares a no-op `shutdown()` method. Providers holding persistent resources (background threads, WebSocket connections) override it to release them.

At application shutdown, the `providers` step of the lifespan (`SHUTDOWN_STEPS` in `backend/app/services/platform/app_lifespan.py`) calls:

```python
AssetProviderRegistry.shutdown_all_providers()
FXProviderRegistry.shutdown_all_providers()
BRIMProviderRegistry.shutdown_all_providers()
EnricherRegistry.shutdown_all_providers()
```

`shutdown_all_providers()` instantiates every registered provider class without arguments and calls `shutdown()`; an error is logged as a warning and does not stop the others. The ABC defines the method, so no `hasattr` check is needed.

**Example**: the JustETF provider overrides `shutdown()` to stop its live-quote WebSocket daemon threads via `shutdown_live_feeds()`.

### 🏷️ Registry Specializations

Each registry scans one plugin folder under `backend/app/services/`:

| Registry | Module | Plugin Folder | Base Class | Purpose |
|----------|--------|---------------|------------|---------|
| `BRIMProviderRegistry` | `backend/app/services/brim/registry.py` | `brim_providers/` | `BRIMProvider` | Parse broker CSV/Excel files into transactions |
| `AssetProviderRegistry` | `backend/app/services/assets/registry.py` | `asset_source_providers/` | `AssetSourceProvider` | Fetch current and historical asset prices |
| `FXProviderRegistry` | `backend/app/services/fx/registry.py` | `fx_providers/` | `FXRateProvider` | Fetch exchange rates from central banks |
| `SignalPluginRegistry` | `backend/app/services/signals/registry.py` | `signal_plugins/` | `SignalPlugin` | Compute schema-driven technical signals |
| `RiskAnalyticRegistry` | `backend/app/services/risk/registry.py` | `risk_plugins/` | `RiskAnalytic` (`backend/app/services/risk/base.py`) | Compute multi-asset risk analytics |
| `ToolPluginRegistry` | `backend/app/services/tools/registry.py` | `tool_plugins/` | `ToolPlugin` (`backend/app/services/tools/base.py`) | Publish atomic, versioned Tool calculations |
| `EnricherRegistry` | `backend/app/services/enrichers/registry.py` | `enricher_providers/` | `EnricherPlugin` (`backend/app/services/enrichers/base.py`) | Read an asset's descriptive profile from one outside source |

The registries share the folder scan but differ in when they discover, how they key a class, and how they react to a broken module:

| Registry | Code attribute (lookup) | Discovery runs | Import failure | Duplicate code |
|----------|-------------------------|----------------|----------------|----------------|
| Asset, FX, BRIM | `provider_code` (exact) | First lookup. At startup, the background cache pre-warm walks the asset registry | Logged and recorded; the other modules stay registered | The class imported last replaces the earlier one |
| `EnricherRegistry` | `code` (exact, a class attribute) | First lookup | Logged and recorded; the other modules stay registered. A class whose declarations break the contract fails as `EnricherDeclarationError` | The class imported last replaces the earlier one |
| `SignalPluginRegistry` | `signal_code` (trimmed, upper-cased) | Startup, in the `signal-plugins` step of the lifespan (`app_lifespan.py`) | Every later lookup raises `PluginDiscoveryError`, so the application does not start | `DuplicatePluginCodeError`, which fails that module's import |
| `RiskAnalyticRegistry` | `analytic_code` (trimmed, lower-cased) | First risk catalogue request or analytic run | Every later lookup raises `PluginDiscoveryError` | `DuplicatePluginCodeError`, which fails that module's import |
| `ToolPluginRegistry` | `services`: one definition per `ToolService.tool_code` | Startup, off the event loop (`asyncio.to_thread(ToolPluginRegistry.get_snapshot)`) | The module's claims are quarantined as `import_failed`; healthy services stay available | Every claimant is quarantined as `duplicate_code` |

**Strict registries.** The signal and risk registries' `register()` accepts only subclasses of their base class and calls its `validate_definition()`, so an invalid declaration fails at import.

**The Tool registry** does not store classes as they register. It stages claims, expands each packaged class into its services, validates every service definition, and publishes one read-only, code-sorted snapshot; registration is closed afterwards. See [Tool plugins](tool_plugins/contract.md#discovery-and-version-lifecycle).

**Settings declarations.** The shared `register()` also checks a plugin's `settings_fields` (see [Plugin Settings](plugin_settings/index.md)) against its family's rules, and reserves the environment variables of its fields for that plugin alone. The families with rules are named by `settings_family()`: `asset`, `fx`, `brim`, `enricher`, `tool`; the signal and risk registries have none (`None`).

These raise `SettingsDeclarationError`, so the module's import fails and the plugin is not registered:

- an invalid declaration;
- a variable another plugin already reads;
- any declaration in the signal or risk registries.

**Diagnostics.** `GET /api/v1/system/plugin-diagnostics` lists the import failures of the asset, FX, BRIM, enricher, signal and risk registries (`system` values `asset`, `fx`, `brim`, `enricher`, `signals`, `risk`), and the quarantined Tool services too (`system` `tools`, from the Tool registry snapshot). `GET /api/v1/tools/diagnostics` lists the Tool failures as well.

### 🎯 `@register_provider` Decorator

```python
@register_provider(AssetProviderRegistry)
class MyProvider(AssetSourceProvider):
    ...
```

The decorator is a factory that calls `registry_class.register(provider_class)` at import time.

Technical signals, risk analytics, and Tools use the equivalent non-provider decorator:

```python
@register_plugin(SignalPluginRegistry)
class MySignal(SignalPlugin):
    ...


@register_plugin(RiskAnalyticRegistry)
class MyAnalytic(RiskAnalytic):
    ...


@register_plugin(ToolPluginRegistry)  # ToolPluginRegistry: backend.app.services.tools.registry
class MyTool(ToolPlugin):
    ...
```

---

## 📖 Guides per Subsystem

Each subsystem has a plugin guide (ABC methods, flow diagrams, examples) and architecture pages:

| Subsystem | Plugin guide | Architecture and reference |
|-----------|--------------|----------------------------|
| **📥 BRIM** (Broker Report Import Manager) | [BRIM Plugin Guide](brim_plugin_guide/index.md) | [Architecture](../../backend/brim/architecture/index.md) (parsing pipeline); [Generic CSV Provider](../../backend/brim/generic_csv.md) (user-configurable mapper); [Providers List](../../backend/brim/providers_list.md) (every broker) |
| **📈 Assets** (pricing and metadata) | [Asset Plugin Guide](asset_plugin_guide/index.md) | [Architecture](../../backend/assets/architecture/index.md) (provider interface, caching, refresh); [Asset Providers](../../backend/assets/system_providers.md) (every provider and its features) |
| **💱 FX** | [FX Plugin Guide](fx_plugin_guide.md) | [Architecture](../../backend/fx/architecture/index.md) (multi-provider design, sync); [Configuration & Routing](../../backend/fx/configuration/index.md) (chain routing, fallback); [Providers](../../backend/fx/providers/index.md) (each central bank) |
| **🔎 Enrichers** | [Enricher Plugin Guide](enricher_plugin_guide/index.md) | — |
| **📊 Technical Signals** | [Signal Plugin Guide](signal_plugin_guide/index.md) (runtime, contracts, example, gates) | [Technical Analysis](../../../financial-theory/technical-analysis/index.md) (the built-in indicators' maths) |
| **🛡️ Risk Analytics** | [Adding a Risk Analytic](../../backend/risk/architecture/adding_an_analytic.md#adding-an-analytic) | [Risk Engine](../../backend/risk/architecture/index.md) (scope, eligibility, simulation workers, API); [Risk Metrics](../../../financial-theory/technical-analysis/risk-metrics/index.md) (the measures' maths) |
| **🧰 Tools** | [Tool Plugin Guide](tool_plugins/index.md) (contracts, discovery, isolated execution, renderers) | [Tools user guide](../../../user/tools/index.md) (the Tools hub) |
