---
name: asset-plugin
description: "Use this skill when creating, extending, or reviewing a LibreFolio asset source provider (backend/app/services/asset_source_providers/) — a plugin that prices one data source (current value, history) and optionally searches, fetches its metadata (type, currency, name, identifiers), or resolves URLs. Explains the high-level spirit of an asset provider plugin and points to the developer guide for up-to-date technical details."
---

# 🧩 Asset Provider Plugin Skill

> High-level, durable guide to what an **asset source provider** plugin must do and the
> spirit it must follow. For exact, up-to-date signatures and behaviour, read the developer
> guide (see [Where to find the technical details](#-where-to-find-the-technical-details)).

## 🎯 What an asset provider plugin is

An asset provider plugin teaches LibreFolio to **price one data source**: fetch an asset's
**current value** and its **historical values**, and — optionally — **search** for it,
**fetch its metadata** (type, currency, name, identifiers), and **resolve it from a URL**. It lives in
`backend/app/services/asset_source_providers/<name>/` (one folder per source: `plugin.py` holds
the code, `i18n/` its own UI texts), extends `AssetSourceProvider`, and is auto-discovered via
`@register_provider(AssetProviderRegistry)`.

Think of it as a **faithful adapter** to an external quote source (Yahoo, justETF, Borsa
Italiana, a scraped page, …): it maps that source's data into LibreFolio's standard value and
search shapes. It is **not** the cache, **not** the FX layer, and **not** the FIFO/analytics
engine — those live in the core.

## 🧭 The spirit — mandatory rules

1. **Pricing is the core contract.** Implement `get_current_value` and `get_history_value`,
   returning the standard value shape (price + currency + date, plus optional volume).
   Everything else is optional capability layered on top.
2. **Sync I/O is allowed — do NOT wrap it in `asyncio.to_thread`.** Every provider call runs
   through `_run_provider_in_thread()`, in its own dedicated thread with its own event loop.
   This is **one of the two places the app-wide "wrap sync I/O" rule is inverted** (the other: enrichers): call `requests`,
   `yf.Ticker().info`, an HTML scraper, etc. **directly**. The methods are `async def`, but
   their bodies may block — they are isolated.
3. **Never manage your own price cache.** The manager owns the caches (history, current,
   metadata, search-queries, search-results) plus a `probe_provider_config` dry-run that
   bypasses them. A provider must be **pure per call** — fetch and return, no memoisation.
4. **Expected-empty is data, not an error.** Return structured outcomes
   (`NO_DATA` / `NOT_SUPPORTED` / `NOT_IMPLEMENTED`) instead of raising for "no quote dated
   today" or "history unsupported". Reserve exceptions for **real** failures. Best-effort,
   never fatal.
5. **Declare capabilities truthfully.** `supports_history`, `supports_search` (derived from
   `test_search_query`), and `supports_meaningful_volume` + `volume_kind` drive the UI and the
   engine. Set them to match reality so downstream adapts (hides the history UI, picks the
   right volume semantics, etc.).
6. **`provider_params` carries pricing identity across the boundary.** Everything needed to
   price an asset **later** must live in its stored identifier + `provider_params` (e.g. a
   Borsa Italiana fund's internal `codice_fondo`). `params_schema` describes those params so
   the frontend renders a **dynamic form**. Pricing must never depend on re-searching.
7. **Search is optional and on-site only; pricing never re-searches.** If you implement
   `search(query)`, return the standard search-item dicts from the source's **own** engine.
   The external link-finder and `resolve_url` are an interactive **last resort** for discovery
   only (see the search guide). Load-bearing invariant: once an asset exists it is priced by
   its identifier/params, **never** by searching.
8. **`resolve_url` is the inverse of `get_asset_url`.** Opt in via `resolvable_url_domains`;
   open the URL, extract it, and return the **same shape `search` returns** (a single item, or
   the full canonical set) — or `None`. Never raise; off-domain / unrecognised → `None`.
9. **Metadata is the asset's identity, never its profile.** `fetch_asset_metadata` gives the
   type, currency, name and identifiers. The description, the countries, the sectors and every
   other descriptive figure (TER, coupons, maturity…) are the asset's **profile**, read by an
   **enricher** (skill `enricher-plugin`); the patch item has no field for them. A source that
   has both writes two plugins, one in each family, with no import between them.
10. **Settings are the instance's or the user's, declared.** A key, an account or a preference goes in
    `settings_fields` and is read through `self.settings`; a required one left empty makes the provider «not
    configured». An account whose credits two plugins share (CoinGecko's, with its enricher) is a settings group
    (`settings_groups`): the core counts its calls, the plugin counts nothing. Guide:
    `mkdocs_src/docs/developer/architecture/patterns/plugin_settings/`.
11. **Common financial math comes from its one home.** Interest, day counts, FX conversion and valuation come from
    `backend/app/services/financial_math/` (the scheduled-investment provider takes its interest from there), never
    from a local copy.

Rules every plugin family shares (folder, imports, registry, labels, settings, financial math, versions): `.github/instructions/backend-plugins.instructions.md`.

## 🛠️ Rough shape of the work

1. Create the folder `backend/app/services/asset_source_providers/my_provider/`: `__init__.py`
   (docstring only, no re-export) and `plugin.py`, which extends `AssetSourceProvider` and is
   decorated with `@register_provider(AssetProviderRegistry)`. Import and patch from `….my_provider.plugin`.
2. Implement the **required** members: `provider_code`, `display_name`, `get_current_value`,
   `get_history_value`, and `test_search_query` (return `None` if the source has no search).
3. Add **optional** capability as needed: `search`, `fetch_asset_metadata`, `params_schema`
   (+ the dynamic form it drives, whose labels — `assets.providerParams.my_provider.*` — go in
   the provider's own `i18n/` with `./dev.py i18n add … --into asset_source_providers/my_provider`),
   `resolvable_url_domains` + `resolve_url`, and the `supports_history` / volume properties.
4. Drop a provider **icon** in `backend/app/services/asset_source_providers/static/`.
5. Verify with the **probe** dry-run (it bypasses the caches), add a provider test under
   `backend/test_scripts/`, and add a docs page. After any change to `params_schema` or other
   API-visible provider info, run `./dev.py api sync`.

## 📚 Where to find the technical details

This skill is intentionally **high-level and durable**. For the precise, current contract —
abstract methods, exact signatures, return types, the cache TTL table, thread isolation, and
worked examples — **always read the developer guide**, which is the source of truth:

- **Asset Plugin Guide** —
  `mkdocs_src/docs/developer/architecture/patterns/asset_plugin_guide/` (the central how-to: `index.md`, then `contract.md`,
  `search.md`, `calls.md`)
- **Asset Search & Link-Finder** —
  `mkdocs_src/docs/developer/backend/assets/search_link_finder.md`
  (for `search` / `resolve_url` / `hints`, the three-layer discovery stack)
- **Borsa Italiana Provider** —
  `mkdocs_src/docs/developer/backend/assets/provider_borsa_italiana.md`
  (reference implementer of `provider_params` + `resolve_url` — funds by internal code)
- **Instructions** — `.github/instructions/backend-providers-asset.instructions.md`
  (base class, thread isolation, the 5-cache table, provider inventory)
- **Reference code** — `backend/app/services/assets/`
  (base class `AssetSourceProvider` in `base.py` + the manager/orchestration), and the providers
  `yahoo_finance/plugin.py`, `justetf/plugin.py`, `borsa_italiana/plugin.py` (with its `i18n/`),
  `css_scraper/plugin.py`, `coingecko/plugin.py` (settings and an account shared with its enricher) and
  `scheduled_investment/plugin.py` (a price computed from the asset's own schedule, with no outside source).

Do not rely on this page for method signatures or exact conventions — they can change; the
developer guide is kept up to date.
