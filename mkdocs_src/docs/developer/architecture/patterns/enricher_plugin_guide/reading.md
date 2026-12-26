# 📖 Reading {: #reading }

`read(bindings, keys)` is the heart of an enricher. This page covers what it yields, the shapes its values must take,
and the API routes that reach the plugin.

---

## 📤 What `read` Yields

`read` receives a list of bindings and yields one `EnricherReadItem` per binding, **as it goes**: the core hands each
item on as soon as it arrives.

| Field | Meaning |
|---|---|
| `index` | The binding's place in the list received. Items may come in any order, but each index once: an index out of the list, or a second answer for the same one, is ignored and logged |
| `status` | `EnricherReadStatus`: `OK`, `NOT_FOUND` or `ERROR` |
| `values` | Catalogue key → raw value. A voice the source does not give is **absent**, never `None` |
| `source_date` | The day the source says its data are of, when it says one |
| `source_dates` | The day of a voice that has one of its own (a fund's countries and sectors are «as of» their holdings date); a voice not in it takes `source_date` |
| `error_code`, `error_message` | Why an `ERROR`: `RATE_LIMITED` for a refusal, else the plugin's own code (`SOURCE_ERROR` in the shipped plugins). The message is short: the exception's type name, never a secret |
| `retry_after` | For a refusal, the wait in seconds when the source said it |

## 🚥 Rules for the Outcomes

- **«Not found» is an outcome, not an exception.** A source that does not know the identifier (an empty page, a
  «no such instrument» error of the library) yields `NOT_FOUND`. So does a binding of an identifier type the plugin
  cannot read.
- **One binding's failure is that binding's outcome.** Catch the error around each call and yield an `ERROR` item, then
  go on with the next binding.
- **`read` should never raise**: the external suite fails a plugin whose `read` raises. If it does, the core logs it
  and answers every binding the plugin had not answered yet with `ERROR` `NO_ANSWER`, as it does for a binding the
  plugin never yields.
- **A refusal for too many requests** (an HTTP 429) is an `ERROR` item with `error_code=RATE_LIMITED` (the constant
  `RATE_LIMITED` of `enrichers/base.py`) and `retry_after` when known. After it, **every remaining binding** comes back
  the same way, with no further call to the source. The core reads them later
  ([Too Many Requests](core.md#too-many-requests)).
- **`keys` is a hint.** A plugin that reads everything from one page may ignore it; one for which a voice costs another
  call uses it to skip that call (Yahoo Finance reads a fund's sectors only when `sector` is asked).
- **A voice given but not asked** still passes the catalogue and the read cache; «Ask» (`POST /assets/profile/ask`)
  keeps only the voices asked in its answer.
- **Give only the voices you declare** for the asset type: the external suite fails on an undeclared voice, and the
  enrichers window and the weekly retry read the declaration.

!!! example "Three bindings, the second refused"

    The core hands `read` three bindings. The first gives `OK` with `ter`; the source answers the second with a 429
    and `Retry-After: 60`. The plugin yields the second as `ERROR` `RATE_LIMITED` with `retry_after=60`, then the
    third the same way, without calling the source.

---

## 🧮 Values: the Profile Catalogue {: #voices }

Every value passes `normalize_value(key, value)` (`backend/app/services/assets/profile/catalogue.py`) before anything
else. A value it refuses, an unknown voice, or a `None` is dropped and logged, and the plugin's other voices go on.
The catalogue lists every voice with its **shape** (`ProfileShape` in `backend/app/schemas/assets/profile.py`):

| Shape | Give | Example |
|---|---|---|
| `number` | A decimal as a `str`, `int` or `Decimal` — **never a `float`** | `"1.78"` |
| `percentage` | A **fraction**, as a decimal string | `"0.0022"` for 0.22 % |
| `amount` | `{"amount": <decimal>, "currency": <ISO 4217>}`, exactly those keys | `{"amount": "55173000000", "currency": "EUR"}` |
| `date` | ISO `YYYY-MM-DD` or a `date` (not a `datetime`) | `"2028-10-10"` |
| `text` | A non-empty string, as the source gives it, in its language | |
| `choice` | One of the voice's codes, translated by the plugin from the source's text | `"physical_sampling"` |
| `country` | ISO 3166 alpha-3 (translate names with `normalize_country_to_iso3`) | `"IRL"` |
| `currency` | ISO 4217 | `"USD"` |
| `map` | Key → weight as a fraction; countries (alpha-3) or standard sectors; the weights must sum to 1 | `{"JPN": "0.0604", "USA": "0.9396"}` |
| `table` | Rows `{"from", "to", "rate"}`, not overlapping | |

A float is refused on purpose: it carries a binary approximation, and two readings of the same fact must give the same
stored form. A source text the plugin cannot translate into a choice code leaves the voice out, with one log line; it
is never guessed.

!!! warning "A fund's management fee is not its TER"

    `ter` is the total expense ratio, a key figure. A source that gives only the management fee (a part of the TER)
    writes it as `management_fee`, never as `ter` — Borsa Italiana's fund page does exactly this.

### 🏷️ Topic, Groups and Period of a Voice

Besides its shape, each catalogue voice declares:

| Declaration | Values | What reads it |
|---|---|---|
| **topic** (`ProfileTopic`) | costs, structure, manager, countries, sectors, coupons, maturity, yield, duration, size, financials, legal form, issuer, categories, description | The enrichers window shows what an enricher fills by the topics of the voices it declares for the asset's type, not by the voices' names |
| **groups** (`groups`, a `ProfileGroup`) | classification, key figures, fund, company, bond, crypto, identity | The «Profile» tab groups that show the voice |
| **period** (`period`) | `fiscal_year` for a company's `revenue` and `net_income` | The «Profile» tab writes the year beside the value («… (fiscal year 2025)») |

The detail groups follow the asset's type (`detailGroupsOf()` in
`frontend/src/lib/features/assets/profile/profileTabState.ts`):

- on a crypto asset, the group `crypto` («The coin») and the identity;
- on any other, the fund, the company, the identity and the bond;
- a group that is not the type's still shows the voices that hold a saved value there (`detailGroups()`).

`website` and `inception_date` belong to two groups, the coin's being the second, and are shown once;
`crypto_categories` is the coin's alone.

A `fiscal_year` voice holds the figures of the fiscal year that ends on the value's **source date**: the enricher gives
that end date in `source_dates`.

### 🎟️ The Voices the Coupon Calendar Reads

A bond's calendar is counted at every read from its profile (`rule_of()` in
`backend/app/services/assets/coupons.py`, the calculation in
`backend/app/services/financial_math/coupon_calendar.py`). Nothing else is stored, so what an enricher writes is what
the calendar uses.

| Voice | Shape | What the calendar does with it |
|---|---|---|
| `maturity_date` | `date` | Required: the payment dates are counted backwards from it |
| `coupon_frequency` | `choice` | Required, except for `zero_coupon`; `at_maturity` pays no coupon |
| `coupon_type` | `choice` | How the amount is read. Without it the dates are there, and an amount only comes from `coupon_period_rate` |
| `coupon_rate` | `percentage` | The annual rate of a fixed coupon |
| `coupon_period_rate` | `percentage` | The rate of one period: a fixed coupon takes it first; a floating, inflation-linked or structured one takes the value recorded inside the period |
| `interest_start_date` | `date` | Where the past coupons start, and the first short coupon |
| `day_count` | `choice` | Only for an irregular first coupon (ACT/ACT ICMA when none is named) |
| `coupon_schedule` | `table` | The rates of a `step_up` coupon |
| `loyalty_bonus` | `percentage` | A second amount on the maturity day |

`coupon_schedule` holds **annual** rates as fractions. Each row is a stretch of accrual, `from` and `to` both
included, and the rows never overlap: a row ends the day before the next one starts. A coupon takes the row holding
the day before its payment.

!!! example "A step-up schedule"

    2 % a year up to the coupon of 1 March 2028 included, then 3 %:

    ```json
    [
      {"from": "2026-03-01", "to": "2028-02-29", "rate": "0.02"},
      {"from": "2028-03-01", "to": "2030-03-01", "rate": "0.03"}
    ]
    ```

    The coupon paid on 1 March 2028 accrued on 29 February: it takes 2 %.

---

## 🌐 API Routes {: #api }

`backend/app/api/v1/assets/enrichers.py`, under `/api/v1/assets`:

| Route | What it does | Reaches the plugin through |
|---|---|---|
| `GET /enrichers` | The catalogue: every served enricher with what it declares, `configured` and `missing_settings`, and the default order per asset type | Class attributes only, no call |
| `POST /enrichers/recognize` | The cascade as Server-Sent Events: `enricher_result`, `identifier_learned`, then `done` (`found_order`, `default_order`, `identifiers`). Skips an enricher that is not configured, with no error | `recognize` |
| `GET /enrichers/search?q=…&codes=…&asset_type=…` | «Search online»: one text on several enrichers at once, as Server-Sent Events, one `enricher_results` per enricher then `done`; one probe for the whole search. Statuses below | `search`; for an enricher without one, `recognize` when the text has the form of an identifier it accepts (an ISIN or a LEI, check digits included), else `identifier_only` |
| `GET /enrichers/{code}/search?q=…` | One enricher's search; 400 for an enricher that does not search; 429 `RATE_LIMITED` with `Retry-After` when the source refused (`EnricherRateLimited`) or a limit of the [shared account](core.md#shared-calls) is full | `search` |
| `POST /enrichers/{code}/test` | `recognize` one binding; writes nothing; 429 `RATE_LIMITED` with `Retry-After` when a limit of the shared account is full (a refusal of the source itself is an `error` answer) | `recognize` |

The `status` of an `enricher_results` event in `GET /enrichers/search`:

| Status | When |
|---|---|
| `ok` | Its results: those of `search`, or of `recognize` for an enricher without one |
| `identifier_only` | It does not search, and the text is not an identifier it accepts: the types it accepts, no call |
| `rate_limited` | A source's refusal, or a full limit of a shared account, with the same wait as the 429 of `{code}/search` (`refusal_wait()` in `backend/app/services/enrichers/search.py`) |
| `not_configured`, `off`, `not_covering` | A required setting empty, not served by the instance, or not covering the asset type: no call |
| `error` | Any other failure, with the code `SOURCE_ERROR`; its cause is in the server log |

A client that closes the stream stops the waiting.

Common to the routes:

- `{code}/search` and `{code}/test` answer **404** when the enricher is not served (not installed, test-only outside
  test mode, turned off by `LIBREFOLIO_ENRICHERS_ENABLED`), and **422** with `error_code: "NOT_CONFIGURED"` when a
  required setting is empty (`not_configured_error()` in `backend/app/api/plugin_errors.py`).
- `recognize`, `search` (one enricher or several: one count per search), `test` and `POST /assets/profile/ask` count on
  the per-user probe limit (`enforce_probe_limit()`): past it, 429 `PROBE_RATE_LIMITED` before any call. «Refresh» is
  not counted.
- That probe count is per user, and apart from the [shared account's](core.md#shared-calls).
- The bindings are written and read with the asset (`POST`/`PATCH /assets`, field `enrichers`; `GET /assets`).
  `GET /assets` also answers `enrichers.page_urls`, computed at each read and never stored
  ([The Page of a Binding](contract.md#page-url)).
