---
title: "FED stored 16 currencies upside down; BOE downloaded nothing and read the wrong euro series"
category: problem
status: resolved
date: 2026-11-16
tags: [backend, fx, providers, fed, boe, data-quality, silent-failure, release-1.4]
related:
  - features/F-015
  - features/F-017
  - concepts/central-bank-fx-plugin-rules
  - problems/fx-route-stored-another-providers-rate
  - problems/fx-multi-route-no-fallback
  - sources/project75-76-fx-and-price-sources-1-4
---

# Problem: FED and BOE rates were wrong for months, without an error

## Symptom

Found by the central-bank research of project 75 (16/11/2026), which ran the real ECB, FED and BOE plugins before
any new bank was written and read FRED's series titles beside their output.

- **FED**: 16 of its 20 currencies came back upside down. One yen showed as about 158 US dollars instead of 0.0063.
  The affected codes: JPY, CAD, CHF, SEK, DKK, NOK, CNY, INR, BRL, MXN, ZAR, SGD, HKD, KRW, TWD, THB.
- **BOE**: the provider downloaded nothing. Its pairs fell back to the next route, or failed.
- **BOE, older defect**: every GBP/EUR rate BOE ever stored was in fact a EUR/USD rate.

Nothing failed loudly. The FED rows passed every check, because a rate of 158 is a valid positive number.

## Root cause

**FED.** FRED publishes the H.10 series in two directions, and the series title says which: `DEXUS..` series
(EUR, GBP, AUD, NZD) are «U.S. dollars to one unit», while `DEX..US` series are «units to one U.S. dollar». The plugin
read every series as the first kind. `normalize_storable_rate()` then stored the value as it came, so the wrong
direction reached `fx_rates` unchanged. A route that used FED for these currencies was off by a factor equal to the
square of the exchange rate.

**BOE, the address.** The Bank's database page `fromshowcolumns.asp` started to answer HTTP 200 with an HTML page
(«Data Series | Bank of England | Database»), not a CSV. It was not a CAPTCHA and not a 403: the page simply no longer
serves the file. The same CSV comes from `_iadb-fromshowcolumns.asp` with `csv.x=yes`. A start before 01/01/1963
redirects to an error page, and `"min"` used to ask from 1900.

**BOE, the euro.** EUR read series `XUDLERD`, which the Bank labels «Euro into US $», instead of `XUDLERS`, «Euro into
Sterling». Cross-check on one day: GBP/USD 1.3416 ÷ EUR/USD 1.1204 = 1.197, the `XUDLERS` value.

## Solution

Wave 0 of project 75, merged into `dev_release2` on 16/11/2026 (`0a35190cd`).

- `8cb9bfc69` — each FRED series declares its direction (`FredQuote.USD_PER_UNIT` or `UNITS_PER_USD`, in
  `FredSeries`); the plugin returns «1 base = rate quote» and the service normalises the pair. Three series were added
  (MYR, LKR, VES). VES starts on 04/10/2021 (`first_day`), because `DEXVZUS` joins three units of the bolívar and only
  the last one is VES. `test_fx_fed_quotes.py` pins the direction of every series.
- `2132d68f7` — BOE reads `_iadb-fromshowcolumns.asp?csv.x=yes`, starts no earlier than 1963, reads EUR from
  `XUDLERS`, and `_check_csv()` refuses any answer whose first line is not `DATE,<series>`: an HTML page becomes an
  `FXServiceError`, never stored data. `test_fx_boe_quotes.py` pins it.
- `943d14333`, `7271aaa3e` — a provider note now has a level, `warning_level` (`"warning"` ⚠️ or `"info"` ℹ️). FED uses
  `info`: its rates are daily, one per US business day, but the Federal Reserve publishes them once a week, on
  Mondays, so the latest FED rate can be up to about 10 days old. This is a fact to know, not a defect.

**The BOE address and `robots.txt`.** The Bank's `robots.txt` lists `/boeapps/database/_iadb-FromShowColumns.asp` under
`Disallow` (the line was already there in 2024). The data licence is the UK Open Government Licence, so reuse is not
the issue; the channel is. The worker offered two options, repair or remove BOE; the developer chose to repair it.
The plugin's docstring records the licence, the path and that decision.

## Stored rates are not rewritten

The fix changes the plugins, not the data. Rows already stored by FED or BOE stay as they are: no repair scripts in
the app, by the developer's decision for wave 0. The upsert on `(date, base, quote)` rewrites both the rate and its `source`, so the repair is a normal
sync: on the FX page, period «All», then «Sync All». Every pair whose route uses FED or BOE, also as one step of a
chain (for example INR → USD → EUR), is fetched again and overwritten. The CHANGELOG (Fixed, Exchange rates) tells
users exactly this.

## Prevention

- **A direction is a fact of the source, not of the code.** Every FX plugin written after this has a test that pins
  the direction of at least two series ([[concepts/central-bank-fx-plugin-rules]]).
- **An answer in the wrong format must fail.** A 200 with HTML is the common way a source changes; a format check that
  raises `FXServiceError` turns a silent empty sync into a clear error.
- **A rate that is plausible is not a rate that is right.** The FED inversion passed every check for months; it
  showed only when someone read the source's own description of each series beside the plugin's output.

## Impact

Every pair whose route used FED for one of the 16 currencies, directly or as one step of a chain, held rates wrong
by the square of the exchange rate; every GBP/EUR rate from BOE was a EUR/USD rate; and BOE pairs fetched nothing
from the moment the Bank changed its page. The live check after the fix: FED 23 of 23 currencies, BOE 15 of 15.

## Source files

| Role | Path |
|------|------|
| FED plugin, `FredQuote` and `FredSeries` | `backend/app/services/fx_providers/fed/plugin.py` |
| BOE plugin, `_check_csv` | `backend/app/services/fx_providers/boe/plugin.py` |
| `warning_level` on the provider base | `backend/app/services/fx/base.py` |
| FED direction tests | `backend/test_scripts/test_services/test_fx_fed_quotes.py` |
| BOE address and format tests | `backend/test_scripts/test_services/test_fx_boe_quotes.py` |
| Route picker note icons | `frontend/src/lib/components/ui/select/FxProviderSelect.svelte` |
| Developer pages | `mkdocs_src/docs/developer/backend/fx/providers/fed.md`, `mkdocs_src/docs/developer/backend/fx/providers/boe.md` |
| Research and BOE evidence (journal) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/75_fxCentralBanks/ricerca-FX-banche-centrali.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/75_fxCentralBanks/notes/75-wave0-BOE-evidenza.md` |
