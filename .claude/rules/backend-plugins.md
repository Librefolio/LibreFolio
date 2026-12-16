---
paths:
  - "backend/app/services/asset_source_providers/**"
  - "backend/app/services/fx_providers/**"
  - "backend/app/services/brim_providers/**"
  - "backend/app/services/enricher_providers/**"
  - "backend/app/services/risk_plugins/**"
  - "backend/app/services/signal_plugins/**"
  - "backend/app/services/tool_plugins/**"
---

# Backend Plugins — the rules every family shares

Seven families of plugins live under `backend/app/services/`: asset sources (`asset_source_providers/`), FX rates
(`fx_providers/`), broker imports (`brim_providers/`), enrichers (`enricher_providers/`), risk analytics
(`risk_plugins/`), signals (`signal_plugins/`) and tools (`tool_plugins/`). The rules below hold for all of them; the
family's own rule and skill add the rest (`asset-plugin`, `fx-plugin`, `brim-plugin`, `enricher-plugin`, `risk-plugin`,
`signal-plugin`, `tool-plugin`).

1. **One folder per plugin.** `__init__.py` holds the plugin's docstring only, never a re-export; `plugin.py` holds the
   code; a helper only this plugin uses sits beside it as `_*.py`.
2. **Import and patch from `.plugin`.** Import a plugin's names from `….<family>.<plugin>.plugin`, and patch them there:
   a test patches a name on the module that reads it, and a re-export would hide it.
3. **No imports between plugins.** A plugin never imports another plugin, not even the one of the same source in
   another family. A helper two plugins need goes to a generic module of the family or of the core (for BRIM,
   `brim_providers/_brim_io.py`), never into one of them.
4. **Found by the registry.** The class carries the family's decorator — `@register_provider(<Family>Registry)` for
   the providers, `@register_plugin(<Family>Registry)` for risk, signal and tool plugins — and the registry discovers
   the folder by itself: never add a plugin to a hand-written list.
5. **The plugin's labels are the plugin's.** A key that only this plugin uses goes in its own `i18n/` folder, with
   `./dev.py i18n add "<key>" --en … --it … --fr … --es … --into <family folder>/<plugin>`, in four languages (skill
   `devpy-i18n`).
6. **Settings through the foundation.** A value the user or the instance gives (a key, a format, a preference) is
   declared in `settings_fields` and read through `self.settings`, never from the environment or the database by
   the plugin itself; a secret never reaches a log or a notice. Guide:
   `mkdocs_src/docs/developer/architecture/patterns/plugin_settings/`.
7. **Financial math has one home.** Returns, annualization, FX conversion, average cost, interest and valuation come
   from `backend/app/services/financial_math/` (`.claude/rules/financial-math.md`), never from a local copy. Only
   the plugin's own formula — an indicator, an analytic, the parsing of a broker's figures — stays in the plugin.
8. **Version the numbers.** A family whose results are cached or compared carries a version on the class (risk:
   `algorithm_version`; signal and tool: `implementation_version`): bump it whenever the values change.
9. **The API follows.** After a change to what the API shows — a declaration, `params_schema`, `settings_fields`, an
   output — run `./dev.py api sync`.
10. **Blocking I/O.** Inside an asset source or an enricher, call sync I/O directly: the core already runs those calls
    in a worker thread (`CLAUDE.md`, «Async I/O Rule»). Every other family follows the rule of its own guide.
