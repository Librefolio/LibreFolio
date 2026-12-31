# ⚙️ What the Core Does {: #core }

Everything around an enricher's methods is the core's: the «Recognize» cascade, the three kinds of read, the call
limits, the retry after a refusal, the freshness of «now», and the changes panel of the «Profile» tab. The page ends
with CoinGecko, the reference for an account shared with a price provider.

---

## 🔎 The «Recognize» Cascade

`recognize_cascade()` (`backend/app/services/enrichers/recognize.py`) asks every enricher that covers the asset's type at
once, with one identifier it accepts at a time, the strongest first:

```mermaid
graph LR
    K["Known identifiers"] --> A["Ask each enricher<br/><small>strongest accepted<br/>identifier first</small>"]
    A -->|"not found"| N["Next identifier<br/>for that enricher"]
    N --> A
    A -->|"error"| S["That enricher stops"]
    A -->|"found"| F["Found"]
    F -->|"new ISIN or LEI"| L["Learned:<br/>a new round"]
    L --> K
    F -->|"different ISIN or LEI"| C["Conflict:<br/>shown, adds nothing"]

    class F,L lf-ok
    class S lf-no
    class C lf-warn
```

- The strong identifier types are `STRONG_IDENTIFIER_TYPES` (`ISIN`, `LEI`). A strong identifier your `recognize`
  returns in `identifiers`, not known yet, starts a new round on the enrichers not found yet. One that differs from
  the known one of the same type makes your answer a **conflict**. A weak one (a ticker) is only shown.
- So return in `identifiers` only what the source states reliably. Yahoo Finance returns no ISIN at all, because the
  one it gives for a ticker is wrong for several shares. Borsa Italiana returns the ISIN of a fund it reads by its
  internal code, which lets the cascade go on to justETF.
- **Any exception** from `recognize` (a site down, a refusal) gives an `error` answer, logged, and stops that enricher:
  it gets no further call for the next identifiers. The shipped plugins raise `AssetRateLimitedError` there for a
  refusal. A clean «not found» is `EnricherRecognition(found=False)`.
- A full limit of a [shared account](#shared-calls) is such an `error` too, before your `recognize` is called.
- The recognize route (`_recognize_events()` in `backend/app/api/v1/assets/enrichers.py`) hands the cascade only
  served and configured enrichers: one with a required setting left empty is left out, with no error.

---

## 📥 Reads: Weekly, Refresh, Ask {: #reads }

`read_bindings()` (`backend/app/services/enrichers/refresh.py`) groups the bindings by enricher and runs the enrichers
at once, one worker thread each. Three callers use it:

| Caller | What it does |
|---|---|
| `run_profile_read` (`backend/app/services/platform/scheduler/jobs.py`) | The weekly read of every active asset with bindings (by default Saturday at 03:00), saved |
| «Refresh» (`POST /assets/profile/refresh`, «Aggiorna» in the code) and the read after a save that set the enrichers (`refresh_in_background`) | The same read for the assets named, saved |
| «Ask» (`POST /assets/profile/ask`, «Chiedi» in the code) | Read and merged, nothing written; works before the asset exists |

Around your `read`, the core:

- **Skips an enricher that is not served or not configured**: not installed, test-only outside test mode, turned off
  by `LIBREFOLIO_ENRICHERS_ENABLED`, or a required setting empty. The weekly read and «Refresh» leave its binding and
  state as they are and do not read it, so its voices go to the next enricher of the asset's order.
- **Counts the enrichers it did read** in each result (`enrichers_read`): the weekly job skips in silence, «Refresh»
  tells the user when that count is zero («no active enricher: nothing was read»).
- **Caches each read for one hour** (named cache `enricher_read`, `READ_CACHE_TTL`), keyed by enricher and the whole
  binding, parameters included. Only `OK` and `NOT_FOUND` are kept, never an error or a refusal. A read of some voices
  never answers a later request for more.
- **Counts each binding** it is about to read against the instance's call limits, when `calls_external_service` is
  true; a full window refuses that binding and the rest as `RATE_LIMITED` before your `read` is called.
- **Merges voice by voice**: for each voice, the first enricher of the asset's order whose read gave it wins. An
  enricher that failed leaves the voice to the next one; the others' values are kept beside it.
- **Records what each read confirmed.** The saved reads write each enricher's `state` in `asset_enrichers`: `read_at`,
  `status`, `error_code`, `retry_after`, `voices` (how many it gave) and `confirmed`, voice → the moment of the last
  read that gave it.
- **Merges `confirmed`, never replaces it**: a failed read, or a read of fewer voices, keeps the confirmations it did
  not renew. A voice held for the [second round](#too-many-requests) is confirmed too: the source gave it, and the
  retry does not read that source again.

The default order of an asset's enrichers (`default_order()` in `bindings.py`) is by `default_priority` (lower first),
then the enricher with the same code as the asset's price provider, then the order in which «Recognize» answered
«found», then by code. The user may reorder it; the saved order wins.

---

## 🧮 Calls on a Shared Account {: #shared-calls }

A read is counted binding by binding ([above](#reads)). **Recognize**, **search** and **test** reach the source too.
For an enricher whose settings group has `shares_credits` (one account, spent by several plugins) and that calls
outside (`calls_external_service`), the core counts each of them on the group, **before** the call leaves:
`count_shared_call()` (`backend/app/services/enrichers/admission.py`).

A full limit refuses the call, uncounted, with `EnricherRateLimited` and the wait until its window starts again; a
limit of 0 always does.

| Door | Where it counts | When a limit is full |
|---|---|---|
| The cascade (`recognize`) | `_Cascade._call()` in `recognize.py`, one per identifier asked | That enricher's answer is `error`, and it is asked no more; the others go on |
| Search online, across enrichers | `_ready()` in `search.py`, one per enricher that will call out: one that searches, or one asked by an identifier the text has the shape of | That enricher's outcome is `rate_limited`, with `retry_after` |
| `GET /enrichers/{code}/search` | The route, before `search` | 429 `RATE_LIMITED`, with `Retry-After` |
| `POST /enrichers/{code}/test` | The route, before `recognize` | 429 `RATE_LIMITED`, with `Retry-After` |

- Nothing is counted there for an enricher that reads no such group, or that calls nothing out: the limits an
  administrator set for it are about its reads.
- A counter that fails lets the call go.
- The price provider of the same account counts on the same row, so a limit it fills refuses the enricher, and the
  other way round.

---

## 🚦 Too Many Requests {: #too-many-requests }

The weekly job handles a refusal in two rounds:

1. **First round.** A binding refused with `RATE_LIMITED` is deferred. The voices that enricher declares for the
   asset's type are **held** where it comes before the enricher that answered them, so a lower source never overwrites
   them in the meantime. The job sets its `retry_at` to now plus the shortest `retry_after` the refusals gave, or 15
   minutes (`PROFILE_READ_DEFAULT_RETRY_SECONDS`) when none gave one.
2. **The retry.** It continues the round: bindings read since the round started are not read again (their values come
   from the read cache), nothing is held any more, and no further retry is set — one retry at most.

«Refresh» and «Ask» do not retry: the refused binding's outcome says `RATE_LIMITED`, with `retry_after`.

!!! example "A refused first source"

    An ETF's order is justETF, then Yahoo Finance. In the first round justETF is refused with a 120-second wait, and
    Yahoo Finance gives `ter`. `ter` is held: Yahoo's value does not overwrite justETF's. The retry runs two minutes
    later and reads only justETF (Yahoo's answer comes from the read cache); if justETF gives `ter` this time, its value
    wins the merge.

---

## 🕰️ «Now» Not Up to Date {: #stale }

A read that gives the same value writes no row, so a row says when a value changed, not when a source last confirmed
it. For the voices the catalogue marks `volatile` (fund size, market cap, gross and net yield, modified duration,
accrued interest), «now» is **stale** when its last confirmation is more than 30 days old (`STALE_AFTER_DAYS`,
`backend/app/services/assets/profile/freshness.py`).

The last confirmation is the `confirmed` moment of the source that wrote «now», as a day in the scheduler's time zone
and never before the row's `read_on`. A value written by hand, or a source that never gave the voice, counts from the
row's `read_on`. Nothing is written for it; three readers compute it:

- `POST /assets/profile/query` puts `confirmed_on` and `stale` on a volatile voice's last step when that step holds
  «now» (it reaches the day of the «now» row, whatever day the range ends on); the «Profile» tab writes «Confirmed on
  …, not up to date» under a stale value.
- The rates scenario of the Risk tab gets `duration_confirmed_on` and `duration_stale` beside the duration it used, when
  the analysis day is held by «now».
- AI Export's `asset.profile` adds a `freshness` row for each volatile voice whose last step in the window holds «now»,
  fresh or stale.

So a source that goes silent shows up within a month, while one that gives the same figure every week keeps it fresh.

---

## 🧾 Latest Changes and «Dimentica» {: #changes }

`POST /assets/profile/query` with `changes` adds one page of changes (twenty, newest first):

| Request | What it lists | Order |
|---|---|---|
| `changes: {}` | The «Latest changes» panel of the «Profile» tab. For a volatile voice, only the rows written by hand and the source row that replaces one | When each row was written (`created_at`, `id`): a correction of the past, made today, is on top |
| `changes: {"key": k}` | Every row of one voice («History of the data») | The day each value is true from (`read_on`, `id`), as its lane draws it |

Each change (`FAProfileChange`) carries:

- the row: `value`, `source`, `read_on`, `source_date`, and for a value written by hand its author,
  `user_name` (the username, never the email) and `user_avatar_url`;
- the voice's row before it, from the whole history: `previous` (the value), `previous_source`,
  `previous_user_name`, `previous_read_on`, `previous_source_date` — all null for the voice's first row.

The frontend writes «What changed» from them (`frontend/src/lib/features/assets/profile/profileChanges.ts`): first
value, written by hand, corrected by hand, back to a source after a hand correction, new data date of a breakdown, up,
down, changed, left empty.

**«Dimentica»** (`DELETE /assets/profile`) sends back the `as_of` of the read that showed the rows. A row written after
it is refused whole (409 `PROFILE_UPDATES_NEWER`), so a page never forgets what it has not shown. The panel
(`ProfileChangesPanel.svelte`) and the table it shares with the history window (`ProfileChangesTable.svelte`) ask
before forgetting, then read the tab again.

### 🕓 History of the Data

«History of the data» (`ProfileHistoryModal.svelte`) opens from a key figure card's clock, a detail row, or the same
clock (`ProfileHistoryClock.svelte`) beside the titles of the countries, the sectors and the description.

- For a voice whose value is a number it draws the voice from its first day (`start: "min"`), a point where each step
  starts in its source's colour (`profileHistory.ts`, `ProfileHistoryChart.svelte`).
- Under it, the same table with every row of that voice (`changes: {"key": k}`), without the voice column.

### 🔁 Realign

«Realign» («Riallinea») sits in the page's toolbar on the Profile tab and shows when the asset has bindings. It opens
`ProfileRealignModal.svelte`:

- the asset's enrichers, a Timeout field (only the browser's wait, `syncRequestTimeoutMs`), Cancel and Start;
- on Start its «Enrichers» section calls `POST /assets/profile/refresh` for that asset, never the prices;
- its hint says the latest `read_at` of the enrichers still bound (`assetLastRead`).

Every outcome is a toast and an event: `asset.profiles.refreshed` from the section, `asset.profile.refreshed` from
`refreshProfile` (the read after a save, a card's Sync). What a refresh writes is often invisible, so with nothing read
the notice says so, never «nothing changed».

Which syncs read the enrichers with the prices:
[Sync modals](../../../frontend/components/core-ui/modals.md#sync-modals). Without bindings the tab shows «No enricher
configured», whose «Configure» opens the asset window with `enrichersOnOpen`: the enrichers' window on top, for that
opening only.

---

## ✍️ Writing by Hand {: #by-hand }

Two requests write a value in the user's name.

**`POST /assets` and `PATCH /assets`** take `profile` (voice → value) and, beside it, `profile_since` (voice → the day
that value is true from). A voice without a day takes today.

On `PATCH /assets` a day is refused (`profileSinceInvalid`) when it is in the future, when `profile` has no value for
that voice, or when the value was taken from a source.

**`PATCH /assets/profile`** («Correct») changes a row that is already there: `value`, `since`, or both. A `value` of
`null` empties it on purpose.

| The row | What happens |
|---|---|
| Written by hand, or from before the profile | Changed in place; a new day writes it again, with a new id |
| Written by a source | Left as it is: a row by hand is written beside it |

The answer's `row_id` is the row the value is in now. As «Dimentica» does, the request sends back `as_of`, and a row
written after it is refused (409 `PROFILE_UPDATES_NEWER`). The whole request is applied, or none of it.

---

## 🦎 Case Study: CoinGecko, a Shared Account {: #coingecko }

`backend/app/services/enricher_providers/coingecko/plugin.py` reads the profile of a cryptocurrency beside the
[CoinGecko price provider](../../../backend/assets/provider_coingecko.md), on the same account. It is the reference for
an enricher whose source is **one account, one asset type and one API key**.

```mermaid
flowchart LR
    P["Price provider<br/><small>asset_source_providers/coingecko</small>"] --> S["services/coingecko<br/><small>sdk, currencies</small>"]
    E["Enricher<br/><small>enricher_providers/coingecko</small>"] --> S
    P --> G["Group coingecko<br/><small>key, plan, call limits</small>"]
    E --> G
    S --> C["CoinGecko"]

    class S lf-main
```

- **The account is a settings group.** Both plugins declare `settings_groups = ("coingecko",)`
  (`backend/app/services/plugin_settings/groups/coingecko.py`): one key, one plan, and `shares_credits`, so every call of
  either is counted and limited on the group's row, the reads and the recognizes alike
  ([Calls on a Shared Account](#shared-calls)).
- **The shared code is in the core**, `backend/app/services/coingecko/`: `sdk.py`, the one door to CoinGecko's SDK (no
  retry, the plan's root, the errors translated, the key in no message), and `currencies.py`. A plugin never imports
  another, so neither could hold it for the other.
    - It cannot sit in `plugin_settings/groups/`: that package imports only the fields, because the contract of the
      plugin families imports the groups. The SDK's errors are the asset family's (`AssetSourceError`,
      `AssetRateLimitedError`), and `backend/app/services/assets/base.py` imports that contract: the import would be a
      circle.
- **One asset type.** `voices` has `AssetType.CRYPTO` alone, and `default_priority` gives it 10 and `None` to every other
  type: the registry wants each type named. No other enricher covers it.
- **A value in a currency is a binding parameter.** `/coins/{id}` gives the capitalisation in every currency at once, so
  `vs_currency` (a `select` of `VS_CURRENCIES`, EUR by default) picks one from the answer. A value that is none of
  CoinGecko's leaves the voice out.
    - The parameter has the name of the price provider's, so the cascade's seed, the asset's price assignment, hands it
      along: the cascade keeps of a seed's parameters only the ones the enricher declares in `params_schema`
      (`_seed_binding()` in `recognize.py`).
- **`source_dates`**: the capitalisation carries the UTC day of `market_data.last_updated`; the other voices have no day.
- **What it gives.** `description` (CoinGecko's English text, markup removed), `website` (the first `http(s)` home
  page), `inception_date` (the genesis day), `market_cap` (a 0 means «not known»: the voice is absent) and
  `crypto_categories`.
- **What it does not give.** Never the legal form (CoinGecko lists every kind of token, so «crypto» would be a
  deduction), the supply or a price.
    - The categories are **copied whole**: all of them, in the source's words and order, joined by `; `. They mix
      kinds with ecosystems, holdings and indices: choosing or translating some would be our reading of them.
- **The outcomes.** A 404 is `NOT_FOUND` (`EnricherRecognition(found=False)`, `NOT_FOUND` item): CoinGecko does not know
  the coin. A 429 is an `ERROR` item `RATE_LIMITED` in `read`, with the rest of the list refused and no call made; in
  `search` it is `EnricherRateLimited`, in `recognize` `AssetRateLimitedError`. Another failure is that coin's
  `SOURCE_ERROR`.
- **The pace.** A module-level `Pacer(1.0)` waits before each call of the plugin: one per coin read (`/coins/{id}`, with
  the market data), one per recognize (the same, without it), one per search (`/search`, up to 20 coins, the most
  capitalised first, each bound by its id, since many coins share a symbol).
- **`terms = EnricherTerms.SELF_HOSTED` is a declaration only.** Nothing in the code enforces it: an operator who does
  not want the source leaves it out of the instance's list (`LIBREFOLIO_ENRICHERS_ENABLED`,
  [Turning Enrichers Off](index.md#turning-off)), and the price provider out of `LIBREFOLIO_ASSET_PROVIDERS_ENABLED`.
  Whoever enables it in a paid or hosted service takes the responsibility for CoinGecko's terms.
- **The attribution** («Powered by CoinGecko») is the price provider's, on its card in Settings › Plugins and on the user
  manual page; the enricher declares none, and the «Profile» tab shows none.

📖 **User guide**: [CoinGecko — User Manual](../../../../user/assets/providers/coingecko.md#profile)
