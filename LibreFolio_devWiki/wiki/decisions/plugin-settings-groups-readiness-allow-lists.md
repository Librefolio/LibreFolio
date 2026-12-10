---
title: "Plugin settings: shared groups owned by the core, one readiness check, instance allow-lists of providers"
category: decision
status: resolved
date: 2026-11-17
tags: [backend, frontend, providers, plugins, settings, secrets, managed, coingecko, release-1.4]
related:
  - decisions/provider-registry-decision
  - decisions/manual-fx-sentinel
  - decisions/plugin-call-counters-calendar-windows
  - decisions/coingecko-price-source-choices
  - problems/fx-route-stored-another-providers-rate
  - concepts/central-bank-fx-plugin-rules
  - entities/asset-profile-enrichers
  - sources/project75-76-fx-and-price-sources-1-4
---

# Decision: three rules for plugins that need settings

Project 76 brought the first price provider that cannot work without a key (CoinGecko), and project 75 the first FX
providers with one (BANXICO, BOK). Three rules came with them, for every plugin family.

## 1. A shared settings group is declared by the core

**Context.** One CoinGecko key is read by two plugins: the price provider (76) and the profile enricher (68, later
82). The settings layer allowed one owner per environment variable (`claim_env_variables`), so each plugin would have
had its own `api_key`: the key typed twice, two variables, one account's credits counted as two.

**Options.** (a) Keep one key per plugin. (b) Let the enricher read the price plugin's settings
(`settings_from="asset:coingecko"`): small, but a dependency between plugins, which project 68 forbids, and the
enricher would lose its key when the price plugin is switched off. **(c) A named group declared by the core**, which
plugins list in `settings_groups`. (d) An instance keyring any plugin can ask: it still needs a list of who may read
what, so it turns back into (c).

**Decision: (c).**

- One module per group in `plugin_settings/groups/` (`coingecko.py`), with its texts under `pluginSettings.group.*`.
  No plugin owns a group, so no plugin depends on another.
- Stored in the same table as plugin settings, `plugin_system_settings`, with `family="group"` and
  `plugin_code=<name>`: no migration, the same encryption (the secret is bound to its row).
- The variable is the group's: `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`. The rule «one owner per variable» still
  holds.
- System fields only in this first version.
- At call time the core binds the group's values beside the plugin's own, masks its secrets, puts the group in the
  settings fingerprint of the cache keys, and leaves **every** plugin that reads it «not configured» while a required
  group field is empty.
- A group with `shares_credits` owns the call counter and the call limits
  ([[decisions/plugin-call-counters-calendar-windows]]).
- A gate test flags a group no plugin uses and a plugin that names an unknown group.
- In Settings › Plugins the group is a card of its own, under **Shared**, reached from the plugins that read it.

A key read by one plugin only (BANXICO, BOK) stays a field of that plugin: a group is born when a second plugin reads
the same account.

## 2. A plugin that is not configured is not used (D7)

**Context.** The call boundaries already answered `NOT_CONFIGURED` for a plugin with a required setting left empty,
and the search skipped it. But the provider lists did not say so, and **assigning** such a provider to an asset or to
an FX route was not checked: the user found out only later.

**Decision** (developer, 16/11/2026, «no clean-up of what exists»):

- **One check for every plugin**, `plugin_settings/readiness.py`, with **the same rule as the boundary** (the values a
  call would receive leave nothing missing), so the check and the call can never disagree. It reads the database and
  the environment only: no call to the source, no secret decrypted.
- The provider lists carry `configured` and `missing_settings`, computed for the caller.
- **The backend refuses new use**: assigning an unconfigured provider to an asset, or adding a new FX route on one,
  answers the shared 422 `NOT_CONFIGURED`, before any write.
- **What exists is left alone.** Assignments and routes already saved keep their provider, marked with a warning
  triangle.
- The reason travels (N2b): `missing_fields`, or `invalid_locked_setting` when an environment variable holds an
  invalid value; a 503 when the settings cannot be read at all. In the managed profile a field locked by the host is
  never named to the customer.
- In the interface the provider is shown switched off, with a settings icon, in the asset search, the provider choice
  and the FX route window. Touching it opens one shared window: an administrator can configure it there, other users
  are told whom to ask.

## 3. Instance allow-lists of providers

**Context.** The paid managed cloud must be able to switch off providers whose terms forbid commercial use or
redistribution: CoinGecko (self-hosted only, D4), and FX banks such as BDI, SARB, RBI and BCRA (see
[[concepts/central-bank-fx-plugin-rules]]). Before 1.4 a provider could not be switched off.

**Decision** (A2, «the generic variable the other way round»): `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` and
`LIBREFOLIO_FX_PROVIDERS_ENABLED` list the providers that are active. Unset or blank: all. Set: **only** the listed
codes exist for the instance — lists, search, settings, assignments, calls. A code no provider has is ignored and
logged once. **MANUAL is always active** for FX: it is the sentinel of hand-entered rates, not a source
([[decisions/manual-fx-sentinel]]). Enrichers got the same rule in project 68 (`LIBREFOLIO_ENRICHERS_ENABLED`).

- The registries implement it (`_enabled_codes`, `_always_enabled` on `AbstractProviderRegistry`); `config/plugins.py`
  parses the variables. The variable is read at every call, but it reaches the server process when it starts: in
  practice a change needs a restart (the admin guide says so).
- Existing assignments keep their saved prices. An FX route whose provider is switched off fails with «provider not
  available» and the pair moves to its next route. Adding this exposed a 1.3 defect where a route stored another
  provider's rate: [[problems/fx-route-stored-another-providers-rate]].

## Source files

| Role | Path |
|------|------|
| Groups | `backend/app/services/plugin_settings/groups/__init__.py`, `backend/app/services/plugin_settings/groups/coingecko.py` |
| Readiness check | `backend/app/services/plugin_settings/readiness.py` |
| Allow-list variables | `backend/app/config/plugins.py` |
| Registries | `backend/app/services/platform/provider_registry.py`, `backend/app/services/assets/registry.py`, `backend/app/services/fx/registry.py` |
| Shared 422 | `backend/app/api/plugin_errors.py` |
| FX routes refusing an unconfigured provider | `backend/app/api/v1/fx/providers.py` |
| «To configure» window | `frontend/src/lib/features/plugin-settings/PluginNotConfiguredModal.svelte` |
| Tests | `backend/test_scripts/test_services/test_plugin_settings_groups.py`, `backend/test_scripts/test_services/test_plugin_readiness.py`, `backend/test_scripts/test_services/test_providers_enabled.py` |
| Plugin settings runtime page | `mkdocs_src/docs/developer/architecture/patterns/plugin_settings/runtime.md` |
