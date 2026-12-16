---
name: fx-plugin
description: "Use this skill when creating, extending, or reviewing a LibreFolio FX rate provider (backend/app/services/fx_providers/) — a plugin that reads one central bank's or data source's exchange rates for the currency graph and the daily sync. Explains the high-level spirit of an FX provider and its mandatory rules, and points to the developer guide for up-to-date technical details."
---

# 💱 FX Provider Plugin Skill

> High-level, durable guide to what an **FX rate provider** must do and the spirit it must follow. For exact,
> up-to-date signatures and behaviour, read the developer guide (see
> [Where to find the technical details](#-where-to-find-the-technical-details)).

## 🎯 What an FX provider is

An FX provider teaches LibreFolio to read **one source of exchange rates** — usually a central bank (ECB, FED, BOE…):
which currencies it quotes, and the rate of each one for a range of dates. It lives in
`backend/app/services/fx_providers/<name>/`, extends `FXRateProvider` (`backend/app/services/fx/base.py`) and is
auto-discovered via `@register_provider(FXProviderRegistry)`.

Think of it as a **faithful reader** of the source: it returns the rates as the source publishes them. It is **not**
the storage, **not** the routing between providers, and **not** the conversion of an amount — those live in the core
(`services/fx/`: `storage.py` normalizes, `conversion.py` converts; `financial_math/fx_rates.py` orients a stored
rate).

## 🧭 The spirit — mandatory rules

1. **Two calls make the contract.** `get_supported_currencies()` tells which currencies the source quotes (the
   catalogue builds the currency graph from it); `fetch_rates(date_range, currencies, base_currency)` returns the
   rates. Everything else — icon, notes, test currencies, settings — is declared on the class.
2. **Return the source's own rates.** Each rate is `(date, base, quote, rate)` with `rate` a `Decimal`, in the
   direction the source publishes. Apply only the source's unit (a currency quoted per 100 units is divided by 100);
   never invert a rate, never put a pair in alphabetical order: the core normalizes for storage.
3. **The catalogue may fail; the provider must not count on it.** `get_supported_currencies()` is reached through a
   cache with a short timeout. A provider that fetches its list over the network also declares
   `fallback_currencies`, the list shown when no fetched list exists yet.
4. **Async I/O, never blocking.** The methods are `async def` and run on the event loop: use `httpx.AsyncClient`, as
   every provider that fetches does, and never call a sync HTTP library directly. This is the opposite of asset providers
   and enrichers, whose calls the core moves to a worker thread.
5. **Skip only what you cannot read.** A value that is no number skips its date alone (catch `ArithmeticError`, not
   `ValueError`: `decimal.InvalidOperation` is no `ValueError`). Any other error loses that currency only, never the
   whole answer.
6. **Too many requests: report it, never wait.** A refusal raises `FXRateLimitedError` with the source's
   `Retry-After`; never retry or sleep. One refused currency refuses the whole call: the core pauses the provider and
   the sync takes the pair's next route.
7. **Settings are the instance's.** A key or an account goes in `settings_fields`, as **system** fields only (a sync
   serves every user), and is read with `self.settings` inside `fetch_rates()` and `get_supported_currencies()`,
   never in `__init__`. A secret never appears in a log, a URL you log or an exception message.
8. **Notes tell the truth about the data.** A limit that can mislead (monthly averages, one currency only, a weekly
   release) goes in `warning_i18n`, with `warning_level` `"warning"` for a limit and `"info"` for a fact worth
   knowing.
9. **Tests never download.** Unit and direction tests use synthetic answers, one `test_fx_<code>*.py` per provider;
   the real source is reached only by the external suite.

Rules every plugin family shares (folder, imports, registry, labels, settings, financial math, versions):
`.github/instructions/backend-plugins.instructions.md`.

## 🛠️ Rough shape of the work

1. Create the folder `backend/app/services/fx_providers/my_bank/`: `__init__.py` (docstring only, no re-export) and
   `plugin.py`, which extends `FXRateProvider` and is decorated with `@register_provider(FXProviderRegistry)`. Import
   and patch from `….fx_providers.my_bank.plugin`.
2. Implement the required members: `code` (and `provider_code` returning it), `name`, `base_currency`,
   `get_supported_currencies()` and `fetch_rates()`.
3. Declare what applies: `multi_unit_currencies`, `fallback_currencies`, `description_i18n`, `warning_i18n` and
   `warning_level`, `docs_url`, `test_currencies`, `settings_fields` (with their labels in the provider's own `i18n/`).
4. Give it an icon: `icon` returns a URL — the source's own favicon, as the shipped providers do, or a file in
   `backend/app/services/fx_providers/static/<folder>/` served through `generate_static_url()`, never in the
   provider's folder.
5. Add the provider's row to `.github/instructions/backend-providers-fx.instructions.md` and to its twin, its unit test registered in the
   runner (agent `test-author`), and its page under `mkdocs_src/docs/developer/backend/fx/providers/`.

## 📚 Where to find the technical details

This skill is intentionally **high-level and durable**. For the precise, current contract — the two phases, the
method tables, the catalogue's cache and timeout, the settings boundary, the refusal helpers and a worked example —
**always read the developer guide**, which is the source of truth:

- **FX Plugin Guide** — `mkdocs_src/docs/developer/architecture/patterns/fx_plugin_guide.md`
- **FX Providers rule** — `.github/instructions/backend-providers-fx.instructions.md` (the provider table, the `MANUAL` sentinel, the
  fallback between providers)
- **FX backend** — `mkdocs_src/docs/developer/backend/fx/` (`architecture/`, `configuration/` with paused
  providers, `providers/` one page per source)
- **Plugin Settings** — `mkdocs_src/docs/developer/architecture/patterns/plugin_settings/`
- **Reference code** — `backend/app/services/fx/` (`base.py` the contract and the refusal helpers, `registry.py`,
  `runtime.py` the call boundary), and the providers `ecb/` (a list fetched over the network, currencies in a
  serial loop), `boe/` and `fed/` (concurrent currencies and refusals), `banxico/` and `bok/` (a secret setting, with `i18n/`) and the sentinel
  `manual/`.

Do not rely on this page for method signatures or exact conventions — they can change; the developer guide is kept up
to date.
