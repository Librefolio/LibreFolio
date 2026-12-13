---
title: "Rules for a central-bank FX plugin (20 banks added in 1.4)"
category: concept
date: 2026-11-20
tags: [backend, fx, providers, plugins, central-banks, licensing, rate-limit, release-1.4]
related:
  - features/F-015
  - features/F-089
  - decisions/provider-registry-decision
  - problems/fed-boe-fx-rates-wrong-direction-and-series
  - problems/fx-route-stored-another-providers-rate
  - decisions/fx-route-search-shortest-plus-next-level
  - decisions/plugin-settings-groups-readiness-allow-lists
  - decisions/plugin-call-counters-calendar-windows
  - sources/project75-76-fx-and-price-sources-1-4
---

# Concept: how a central-bank FX plugin is built

## Definition

Release 1.4 grew the FX family from four central banks (ECB, FED, BOE, SNB) to twenty-four, plus MANUAL and the
test-only MOCKFX. Project 75 added them in two waves (16–20/11/2026):

- **Wave 1**, five banks with wide catalogues: BDI (Banca d'Italia, ~149 currencies against EUR), BCB (Banco Central
  do Brasil, ~152 against USD), NORGES, NBU, BOC.
- **Wave 2**, fifteen banks for the official local rate and for redundancy: BANXICO, CNB, SARB, BCRP, TRM, CBC, CBN,
  CBK, RBI, BOG, BNR, BOI, NBP, BCRA, BOK.

After wave 1, BDI and BCB already covered about 155 of 156 currencies in one step to EUR or USD. Wave 2 brought no new
currency. It brought the number a user finds on the bank's own site (the one tax and accounting use in that country),
second and third sources if BDI or BCB stop, and two new mechanisms: providers with a key and HTML forms.

## No shared parser: the plugins are self-contained

There is **no shared SDMX, CSV or JSON helper**. Each plugin is one folder, `fx_providers/<code>/`, with `__init__.py`
(a docstring), `plugin.py` and sometimes an `i18n/` fragment (BANXICO, BOK, for their key field) or a private parser
(`bcb/_parse.py`). The only code they share is the base, `fx/base.py`:

- `FXRateProvider` and its properties (`description_i18n`, `warning_i18n`, `warning_level`, `docs_url`, `icon`,
  `fallback_currencies`, `multi_unit_currencies`);
- the errors: `FXServiceError`, `FXNotConfiguredError`, `FXRateLimitedError`, `FXCallLimitError`;
- `raise_if_fx_rate_limited(error, code)` — the first line of every `except httpx.HTTPError`, for HTTP 429 only;
- `raise_longest_refusal(outcomes)` — for plugins that fetch currencies in parallel: one refused currency refuses the
  whole call, with the longest `Retry-After`;
- `FXProviderStartDate` and `FX_HISTORY_MIN_FALLBACK` (the start of a `"min"` history).

Why: the feeds have little in common beyond the word. ECB is SDMX JSON, NORGES and BOI SDMX CSV, FED and BOE one CSV
per series, CNB a text file per year, BNR XML with a namespace that changes, CBK and BOG wpDataTables `admin-ajax`
JSON, RBI an ASP.NET form read as HTML (the only plugin with BeautifulSoup). A shared parser would hold one branch per
bank. The table of every provider, its base and its feed is `.claude/rules/backend-providers-fx.md`.

## The common rules

1. **No change to the FX core.** A bank is a new folder; the registry discovers it.
2. **The bank's own direction and unit.** The plugin returns the quote as the bank publishes it and divides by the
   bank's unit (per 100 for JPY at BOK, `UNIT_MULT` at NORGES and BOI). Every plugin has a test that **pins the
   direction of at least two series**: the lesson of [[problems/fed-boe-fx-rates-wrong-direction-and-series]].
3. **Dates (D2).** Every value goes under the date the bank says it is valid, never a future date. The plugin filters
   nothing: weekend and holiday values a bank publishes are kept (NBU publishes every day), and a row dated tomorrow
   (NBU, in the afternoon) is dropped by the core and read again at the next sync. A core test pins this
   (`test_fx_sync_service.py`, lot L2c). TRM publishes a value with a validity interval: the plugin returns one row per
   day of it.
4. **A wrong format fails.** An HTML page with HTTP 200 (BOE), a plain-text warning instead of data (BDI when its two
   currency parameters are swapped), an error code inside a 200 (BOK), a changed table: `FXServiceError`, never
   stored data. One unreadable value loses only its day.
5. **Ask slowly (D9).** Requests in series with an explicit pause where the source has no range endpoint; a 429 is
   respected. Three banks with one request per series ask **three at once** with a pause between starts
   (`MAX_PARALLEL = 3` in SARB, BOK and BCRA): SARB answered in 20–35 s per request on bad evenings.
6. **A request budget (wave 2).** A slow fetch blocks the whole sync (the core waits for every fetch before
   processing any route; see [[problems/fx-route-stored-another-providers-rate]]). Each wave-2 lot measured a 14-day
   sync and a `"min"` sync. When `"min"` passes about 100 s, the plugin declares a later first day: SARB starts in
   2010, because from 1970 its 24 currencies took about 7 s each. Banks whose history is one file per day or per month
   did not fit and stayed out (TCMB, BNM). A first day can also come from the data itself, not the budget: NBU from
   02/09/1996 (before it the values are in karbovanets), BOC from 03/01/2017 (the older noon rates are another
   series), FED's VES from 04/10/2021.
7. **Anti-bot protection is never bypassed.** No headless browser, no rotation of IP or User-Agent. A WAF, a
   challenge page or a systematic 403 becomes a clear error; if it happens during a lot, the bank leaves the plan.
   Form tokens a page gives every visitor (`__VIEWSTATE` for RBI, the wpDataTables nonce for CBK and BOG) are sent
   back as a browser would (developer, Q4 (a)).
8. **Texts.** `description_i18n` and `warning_i18n` in four languages, in the code, with the source cited and the
   kind of rate. No new UI element for the kind of rate (D11). `warning_level` says how serious the note is: ℹ️ for a
   fact (FED's weekly release, BNR), ⚠️ for a data limit (SNB's monthly averages, undocumented endpoints).
9. **Tests offline.** `httpx.MockTransport` with **synthetic samples written by hand** in the feed's shape, never a
   copy of a real answer. The external test (`dev.py test external fx-providers`) runs once, on the new provider only.

## Providers with a key (BANXICO, BOK)

- The key is a **system secret field** of the plugin (`settings_fields`), required, with `label_key`,
  `description_key` and `missing_key` in the plugin's i18n fragment. One plugin reads it, so no shared group (a group
  is born only when a second plugin reads the same account; see
  [[decisions/plugin-settings-groups-readiness-allow-lists]]).
- Without it the provider is «to configure»: `call_fx_provider` refuses with `FXNotConfiguredError`, and the route
  picker shows its routes switched off.
- **Where the key travels depends on the API.** BANXICO: in the `Bmx-Token` header, never in the URL. BOK: in the URL
  path, because that is the ECOS API's format; the plugin never logs a URL or puts one in its own errors, and the
  core masks the key in errors and log lines (`utils/runtime/secret_masking.py`). The plan had said «only in a
  header»: the delivered BOK is the exception.
- **A refusal that is not a 429.** BANXICO signals its limit with HTTP 400 and the header `Bmx-secondsToReset`, and a
  bad token with HTTP 400 «Token inválido». BOK answers HTTP 200 with a result code (`INFO-100` refused key,
  `ERROR-602` too many calls). Each plugin maps these itself: the limit to `FXRateLimitedError(retry_after=…)`, the bad
  key to a clear error, never «rate limited».
- At 10/12/2026 the external tests with real keys are still pending (developer decision Q1: keys later).

## Licences: self-hosted use

A licence that forbids reproduction or redistribution without consent (BDI, SARB) does not block a plugin that
downloads rates for the instance's own owner (D1, decided for BDI). A bank with no terms found follows the same
principle, and the docstring says the terms are unknown rather than promoting them to clear. Clauses that forbid
**commercial** use (RBI/FBIL, BCRA) were accepted with a note in `warning_i18n` (Q2 (b)); the paid managed cloud
switches those providers off with `LIBREFOLIO_FX_PROVIDERS_ENABLED`, and the list lives in the journal's cloud
reminder.

## One rule for the SDR (XDR)

The IMF's special drawing right is a currency for LibreFolio (pycountry lists it). **A provider serves XDR when its
bank publishes it**, in the bank's convention and unit, like any other currency (developer, Q7 (a), 20/11/2026). Lot
L39 removed the filters in eight plugins (BDI, NBU, NORGES, SNB with `XDR1`, BNR, NBP, BCRA, CBN with `"SDR": "XDR"`;
`2ff52808b`…`1dc2f6b71`), joining BCB, BANXICO and CNB: eleven sources. A 14-day probe checked each at about 1.34 USD
per XDR. Metals (XAU, XAG, XPT, XPD), indices (NORGES `I44`, `TWI`), CBN's WAUA and non-ISO codes stay out.

## What stayed out, and why

| Bank | Why |
|------|-----|
| CBR (Russia) | suspended by the developer (D4); RUB comes from SARB, BNR and RBI instead (Q3 (b)), with a neutral note |
| RIKSBANK | since 27/11/2023 its rate is the ECB's converted to SEK: no added value; five calls a minute per IP (Q8 (b)) |
| TCMB, BNM | one file per day or per (currency, month): thousands of requests for a history |
| BOT, BCCH | a key and a registration for little value; can follow the BANXICO model later |
| CFETS, BI | undocumented POST and no reproduction without written consent; a WAF blocks the POST |
| peg plugins | none (D5) |

## Source files

| Role | Path |
|------|------|
| Base, errors, refusal helpers | `backend/app/services/fx/base.py` |
| Call boundary (readiness, counter, pause) | `backend/app/services/fx/runtime.py` |
| FX plugins (one folder each) | `backend/app/services/fx_providers/` |
| BCB's private parser | `backend/app/services/fx_providers/bcb/_parse.py` |
| BANXICO (key in a header, HTTP 400 limit) | `backend/app/services/fx_providers/banxico/plugin.py` |
| BOK (key in the URL path) | `backend/app/services/fx_providers/bok/plugin.py` |
| SARB (three at once) | `backend/app/services/fx_providers/sarb/plugin.py` |
| Secret masking | `backend/app/utils/runtime/secret_masking.py` |
| The D2 date rule in the core | `backend/test_scripts/test_services/test_fx_sync_service.py` |
| Provider table (feeds, bases, note levels) | `.claude/rules/backend-providers-fx.md` |
| FX plugin guide | `mkdocs_src/docs/developer/architecture/patterns/fx_plugin_guide.md` |
| Developer pages, one per provider | `mkdocs_src/docs/developer/backend/fx/providers/index.md` |
