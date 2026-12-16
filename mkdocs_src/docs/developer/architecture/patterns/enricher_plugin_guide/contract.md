# 📋 The Contract

What an enricher declares and implements, what the registry checks when it loads it, a complete example, the plugin
folder, its settings and its tests. How `read` answers is in [Reading](reading.md).

---

## 🏷️ Class Attributes

| Attribute | Required | Description |
|---|---|---|
| `code` | ✅ | The enricher's code, a lowercase identifier (`justetf`, `borsa_italiana`). The key of its bindings in `asset_enrichers.config` |
| `name` | ✅ | Display name (`"justETF"`) |
| `terms` | ✅ | An `EnricherTerms`, the class of the source's terms of use (never a legal opinion), for whoever manages an instance: not part of the API. A declaration only: nothing in the core acts on it ([an example](core.md#coingecko)). Values below |
| `accepted_identifier_types` | ✅ | A non-empty tuple of upper-case identifier types the source reads by: `("ISIN",)`, `("TICKER",)`, `("ISIN", "BI_FUND_CODE")` |
| `voices` | ✅ | Per `AssetType`, the `frozenset` of profile voices it can fill: [catalogue](reading.md#voices) keys only. A type it does not cover is absent |
| `default_priority` | ✅ | A degree for **every** `AssetType`, a whole number ≥ 0, lower first; `None` written out for a type it does not cover. The default order of an asset's enrichers follows it |
| `icon` | — | Icon URL (the shipped enrichers use the site's favicon) |
| `help_url` | — | A page that explains the source |
| `calls_external_service` | — | `True` by default: each binding read is counted against the instance's call limits ([Call Limits](../plugin_settings/runtime.md#call-limits)), and so is each recognize, search and test of an enricher that [shares an account](core.md#shared-calls). `False` only for an enricher that computes its answers with no network, such as the test double |
| `settings_fields` | — | The values the enricher needs from the instance (an API key): see [Settings](#settings). None of the shipped enrichers declares any |
| `settings_groups` | — | The names of the shared settings groups the enricher reads, such as `("coingecko",)`: the key of an account it shares with another plugin ([Settings](#settings), [Shared Groups](../plugin_settings/runtime.md#groups)) |
| `test_only` | — | `True` for a plugin that exists for the tests (`mockenrich`). Outside test mode the registry does not serve it: no catalogue, route, cascade or read reaches it (`_withheld()` in `backend/app/services/platform/provider_registry.py`). In test mode it is served like any other, which is how the API tests drive the core |

[Test-Only Plugins](../plugin_settings/tests.md#test-only) describes the `test_only` rule for the other families.

| `EnricherTerms` | Meaning |
|---|---|
| `OPEN` | Open or official data |
| `PRICE_SOURCE` | A source already read for prices |
| `SELF_HOSTED` | Personal use only, meant for self-hosted instances, not for a hosted service |
| `PERSONAL_FILE` | A public file for personal use, off until the user turns it on |

`covers(asset_type)` (inherited) is `True` when `default_priority` gives the type a degree: the cascade and the
default order ask only the enrichers that cover the asset's type.

---

## ✅ Abstract Methods

| Method | Signature | Description |
|---|---|---|
| `recognize(binding)` | `→ EnricherRecognition` | Whether the source knows the binding: `found`, the `name` it gives, the `page_url`, and the other `identifiers` it knows (type → value). Light, writes nothing |
| `read(bindings, keys=None)` | `→ Iterator[EnricherReadItem]` | Read each binding, yielding one item per binding as it goes ([Reading](reading.md#reading)). `keys` are the voices asked, `None` for all |
| `page_url(binding)` | `→ str \| None` | The address of the page the user opens to check the source by eye, `None` when the source has no page for the binding. Called at every asset read too ([The Page of a Binding](#page-url)): pure string building, no network, never a secret |
| `test_cases` | `@property → list[dict]` | The cases of the external suite: `{"binding": {"identifier_type", "identifier", …params}, "asset_type": "<AssetType value>"}` ([Tests](#tests)) |

---

## 🔧 Optional Overrides

| Method | Default | Description |
|---|---|---|
| `search(query)` | raises `NotImplementedError` | The assets the source finds for a word, as `EnricherSearchResult`. Details below |
| `params_schema` | `[]` | A property: the extra parameters of a binding, which the enrichers window draws as a form ([Binding Parameters](#params)) |
| `shutdown()` | no-op | Release what the plugin holds, at the server's shutdown |

About `search`:

- An `EnricherSearchResult` has `name`, `binding`, `asset_type`, `page_url`, and `market` when the source names the
  listing's market.
- `supports_search` turns `True` by itself when you override `search`.
- It feeds «Search online» at the top of the enrichers' window, where each result is a binding the user adds with «+»:
  return bindings `recognize` and `read` take as they are.
- A refusal for too many requests raises `EnricherRateLimited` (with the source's `retry_after`), never an empty list.

---

## 🌍 The Page of a Binding {: #page-url }

`page_url` is not only for «Recognize» and «Search online»: the asset read shows it to the user too. `GET /assets`
answers, in each asset's `enrichers`, `page_urls`: enricher code → the page of that enricher for this asset. The
«Profile» tab lists the asset's enrichers in their order, each with an «Open» link to that page.

The map is computed at every read by `page_urls()` (`backend/app/services/enrichers/pages.py`) from the stored
bindings, never stored:

- it takes each code's plugin once per read, with its settings bound (`configured_enricher()`), and calls `page_url`
  with the stored binding (`identifier_type`, `identifier`, the other keys as `params`), even when the plugin still
  lacks a required setting;
- every `page_url` call of one read runs in a single worker thread: a slow one delays the whole `GET /assets`;
- an enricher the registry does not serve (removed, or left out of `LIBREFOLIO_ENRICHERS_ENABLED`) gets no key, nor
  does one whose `page_url` returns `None` or an empty string;
- a URL that shows one of the plugin's settings secrets is withheld whole, with the warning
  `Enricher page URL withheld: it shows a secret`, as `public_asset_url()` does for a price provider's asset URL;
- a `page_url` that raises is logged (`Enricher page URL failed: no link for it`) and gives no key: the asset read
  never fails for it.

So `page_url` must be **cheap** (pure string building from the binding, no network, no file), must **never contain a
secret**, and returns **`None`** when the source has no page for the binding. ESMA, a register with no page per
instrument, always does; CoinGecko does when the binding names no coin.

---

## 🔗 The Binding

An `EnricherBinding` is how one enricher names one asset: the object stored under its code in `asset_enrichers.config`.

| Field | Meaning |
|---|---|
| `identifier_type` | One of the plugin's `accepted_identifier_types` |
| `identifier` | The value |
| `params` | The rest of the object, free keys that only this plugin reads (Borsa Italiana's `language`, `mic`, `platform`, `codice_fondo`) |

The core reads every key of the stored object except `identifier_type` and `identifier` into `params`, and the API
accepts extra keys on a binding (`FAEnricherBinding` in `backend/app/schemas/assets/enrichers.py` allows them).
Declare those keys in `params_schema` so the user can set them.

---

## 🛂 What Registration Checks {: #registration }

`EnricherRegistry` refuses a class whose declarations break the contract with `EnricherDeclarationError`
(`_declaration_problems()` in `backend/app/services/enrichers/registry.py`). Discovery records the refusal as a failure
of that plugin (`GET /system/plugin-diagnostics`), and the other enrichers load.

| Declaration | Refused when |
|---|---|
| `code` | Not a lowercase identifier (`[a-z][a-z0-9_]*`) |
| `name` | Empty |
| `terms` | Not an `EnricherTerms` |
| `accepted_identifier_types` | Not a non-empty tuple of upper-case types (`[A-Z][A-Z0-9_]*`) |
| `default_priority` | Not a mapping; an `AssetType` missing; a key that is not an `AssetType`; a degree that is not a whole number ≥ 0 (a `bool` included) or `None` |
| `voices` | Not a mapping; a key that is not an `AssetType`; voices for a type whose degree is `None`; a value that is not a set; a key the [catalogue](reading.md#voices) does not list |

`default_priority` must name every type, so a new `AssetType` makes every enricher that forgets it fail to load. Build
it with a comprehension over `AssetType`, as the shipped plugins do.

---

## 💻 Implementation Example {: #example }

A minimal enricher for a fictional fund site, read by ISIN, with one pace shared by every read of the process:

```python
# backend/app/services/enricher_providers/my_source/plugin.py

from __future__ import annotations

from collections.abc import Iterable, Iterator
from decimal import Decimal, InvalidOperation

import httpx

from backend.app.db.models import AssetType
from backend.app.logging_config import get_logger
from backend.app.services.assets.base import rate_limited_from_exception, rate_limited_from_response
from backend.app.services.enrichers.base import (
    RATE_LIMITED,
    EnricherBinding,
    EnricherPlugin,
    EnricherReadItem,
    EnricherReadStatus,
    EnricherRecognition,
    EnricherTerms,
)
from backend.app.services.enrichers.registry import EnricherRegistry
from backend.app.services.platform.provider_registry import register_provider
from backend.app.utils.runtime.pacing import Pacer

logger = get_logger(__name__)

SOURCE_NAME = "My Source"
SOURCE_ERROR = "SOURCE_ERROR"
_URL = "https://example.invalid/api/funds/{isin}"
_COVERED = frozenset({AssetType.ETF, AssetType.FUND})
_VOICES = frozenset({"ter", "fund_provider", "distribution_policy"})
_DISTRIBUTION = {"acc": "accumulating", "dist": "distributing"}

#: Rule 4: one pace for every call of this process, whatever read it comes from. Module level: the registry builds a
#: new instance for every call, so a pacer on self would never be shared.
_PACER = Pacer(1.0)


def _get(isin: str) -> httpx.Response:
    """One call to the source, at least a second after the previous one (from any read)."""
    _PACER.wait()
    return httpx.get(_URL.format(isin=isin), timeout=30.0)


def _fraction(percent: object) -> str | None:
    """«0.22» (a percentage, as text) → «0.0022»; None for anything that is not a number."""
    try:
        return format(Decimal(str(percent)) / 100, "f") if percent is not None else None
    except InvalidOperation:  # parsing probe: a text that is no number gives no voice
        return None


def _voices(data: dict) -> dict:
    """The source's fields as catalogue voices; a field it lacks or that does not translate is left out."""
    voices = {
        "ter": _fraction(data.get("ter")),  # a fraction as a decimal string, never a float
        "fund_provider": (data.get("issuer") or "").strip() or None,
        "distribution_policy": _DISTRIBUTION.get(str(data.get("use_of_income", "")).lower()),  # a choice code
    }
    return {key: value for key, value in voices.items() if value is not None}  # absent, never None


@register_provider(EnricherRegistry)
class MySourceEnricher(EnricherPlugin):
    """The profile of a fund from My Source."""

    code = "my_source"
    name = "My Source"
    terms = EnricherTerms.OPEN
    accepted_identifier_types = ("ISIN",)
    voices = {asset_type: _VOICES for asset_type in _COVERED}
    default_priority = {asset_type: 30 if asset_type in _COVERED else None for asset_type in AssetType}

    def page_url(self, binding: EnricherBinding) -> str | None:
        return f"https://example.invalid/funds/{binding.identifier}"

    @property
    def test_cases(self) -> list[dict]:
        return [{"binding": {"identifier_type": "ISIN", "identifier": "IE00B4L5Y983"}, "asset_type": AssetType.ETF.value}]

    def recognize(self, binding: EnricherBinding) -> EnricherRecognition:
        if binding.identifier_type != "ISIN":
            return EnricherRecognition(found=False)
        response = _get(binding.identifier)
        refused = rate_limited_from_response(response, SOURCE_NAME)  # an HTTP 429, with its Retry-After
        if refused is not None:
            raise refused  # any exception: an «error» answer, and the cascade stops asking this enricher
        if response.status_code == 404:
            return EnricherRecognition(found=False)
        response.raise_for_status()
        data = response.json()
        return EnricherRecognition(found=True, name=data.get("name"), page_url=self.page_url(binding))

    def read(self, bindings: list[EnricherBinding], keys: Iterable[str] | None = None) -> Iterator[EnricherReadItem]:
        refused: float | None | bool = False  # after a refusal, every remaining binding is refused with no call
        for index, binding in enumerate(bindings):
            if binding.identifier_type != "ISIN":
                yield EnricherReadItem(index=index, status=EnricherReadStatus.NOT_FOUND)
                continue
            if refused is not False:
                yield EnricherReadItem(index=index, status=EnricherReadStatus.ERROR, error_code=RATE_LIMITED, retry_after=refused)
                continue
            try:
                response = _get(binding.identifier)
                if response.status_code == 404:
                    yield EnricherReadItem(index=index, status=EnricherReadStatus.NOT_FOUND)  # an outcome, not an exception
                    continue
                response.raise_for_status()
                values = _voices(response.json())
            except Exception as error:  # noqa: BLE001 — isolation boundary: one fund's failure is that fund's outcome
                limited = rate_limited_from_exception(error, SOURCE_NAME)
                if limited is not None:
                    refused = limited.retry_after
                    yield EnricherReadItem(index=index, status=EnricherReadStatus.ERROR, error_code=RATE_LIMITED, retry_after=refused)
                else:
                    logger.warning("My Source read failed", isin=binding.identifier, exc_info=error)
                    yield EnricherReadItem(index=index, status=EnricherReadStatus.ERROR, error_code=SOURCE_ERROR, error_message=type(error).__name__)
                continue
            yield EnricherReadItem(index=index, status=EnricherReadStatus.OK, values=values)
```

### 📚 The real plugins

The real plugins are the best reference:

| Plugin | Covers | Shows |
|---|---|---|
| `backend/app/services/enricher_providers/justetf/plugin.py` | ETFs and ETCs, by ISIN | A library call per page; `source_dates` for countries and sectors (the holdings date); a search over the site's full list; a sector table of the source's own words |
| `backend/app/services/enricher_providers/yahoo_finance/plugin.py` (code `yfinance`) | Shares first, funds second, by ticker | `keys` read to skip a call; no ISIN returned by `recognize`; a search with `yf.Search`, each result bound by the symbol with the market's suffix (`SWDA.MI`) |
| `backend/app/services/enricher_providers/borsa_italiana/plugin.py` | Bonds, funds, Milan shares, by ISIN or internal fund code | `params_schema` with `x-i18n-key` labels; the binding's `language`; one library session per read; `management_fee`, not `ter`; `annual_coupon_rate` from `financial_math`; a share's second page (below) |
| `backend/app/services/enricher_providers/esma/plugin.py` | Every instrument a European market trades, by ISIN, after the sources of each type | Our library `esma-registers` (ESMA's FIRDS register, one call per ISIN); the CFI code read as `legal_form`, a bond's `coupon_type` and `issuer_type`, a fund's `distribution_policy`; the LEI handed to the cascade; a register's «fixed rate» written as `coupon_rate` only when the CFI says fixed |
| `backend/app/services/enricher_providers/coingecko/plugin.py` | Cryptocurrencies, by CoinGecko id | One account shared with the price provider, one asset type, an amount in the currency of a binding parameter, words copied whole: the [case study](core.md#coingecko) |
| `backend/app/services/enricher_providers/mockenrich/plugin.py` | Test only | Fixed answers for every outcome (`MOCK_NOT_FOUND`, `MOCK_ERROR`, `MOCK_RATE_LIMITED`), no network |

Borsa Italiana reads a share's second page, the company profile, only when `keys` asks for its voices:
`description`, `issuer_country`, `website`, and `revenue` / `net_income` of the last fiscal year. The figures are
scaled by the table's unit and dated by the fiscal year's end (voices with `period: fiscal_year`). Those voices are
declared only when the installed library has the reader.

---

## 🗂️ Plugin Folder and Translations {: #plugin-folder }

An enricher is a folder of `enricher_providers/`. Restart the app: `EnricherRegistry` loads its `plugin.py` as
`backend.app.services.enricher_providers.<name>.plugin`. Import and patch the plugin's names from that module: the
package re-exports nothing. Discovery, the layout and its gate are in
[Plugin Folder Layout](../registry_pattern.md#plugin-layout).

```text
enricher_providers/
└── my_source/
    ├── __init__.py     ← its docstring and nothing else
    ├── plugin.py       ← the code above
    └── i18n/           ← only when it has texts to translate
        ├── en.json
        ├── it.json
        ├── fr.json
        └── es.json
```

### 🧾 Binding Parameters {: #params }

`params_schema` lists the extra keys of a binding, as a price provider's `params_schema` does. The enrichers window
(`frontend/src/lib/features/assets/enrichers/EnricherParamsForm.svelte`) draws one field per entry:

| Entry key | What the form does with it |
|---|---|
| `key` | The binding key the field writes |
| `type` | `select` with `options` draws a choice; a field typed `currency`, or a `select` whose options are currencies (`currencyChoice`), draws the app's searchable currency picker; any other type a text field |
| `default` | The selected option, or the text field's placeholder |
| `label`, `x-i18n-key` | The caption: the translation of `x-i18n-key`, else `label`, else the raw `key` |
| `required` | Accepted, but not marked on the form |

A field left empty is not sent.

The translations live in the plugin's own `i18n/` folder, one file per language. Borsa Italiana's `language`, `mic`,
`platform` and `codice_fondo` are under `enrichers.borsa_italiana.params.<key>` in
`backend/app/services/enricher_providers/borsa_italiana/i18n/`, CoinGecko's `vs_currency` under
`enrichers.coingecko.params`. Add keys with `./dev.py i18n add … --into enricher_providers/<folder>`
([Labels and Translations](../plugin_settings/declaring.md#translations)).

---

## 🎛️ Settings {: #settings }

An enricher that needs an API key or another value declares it in `settings_fields`, as the other families do
([Plugin Settings](../plugin_settings/index.md)). The enricher family takes the **instance's** values only, no personal
ones: the weekly read serves every user ([Scopes and Families](../plugin_settings/declaring.md#scopes)). Read them with
`self.settings` inside the methods, never in `__init__`.

A value that belongs to an account other plugins read too, such as CoinGecko's key, is not declared in
`settings_fields`. It lives in a shared group ([Shared Groups](../plugin_settings/runtime.md#groups)), which the
enricher names in `settings_groups` and reads with `self.settings.group(name)`. A required field of the group left
empty makes the enricher «to configure», as one of its own would.

Before any call the core binds the values and checks the required ones (`configured_enricher()` and `usable_codes()` in
`backend/app/services/enrichers/usable.py`, through `plugins_readiness()`). An enricher with a required setting left
empty is:

| Where | What happens |
|---|---|
| `GET /assets/enrichers` | `configured: false` |
| `{code}/search`, `{code}/test` | Refused with `NOT_CONFIGURED` |
| The recognize route | Left out of the cascade, with no error |
| The weekly read, «Refresh» | Skipped |
| «Ask» | An `ERROR` outcome whose `error_code` is `NOT_CONFIGURED` |

---

## 🧪 Tests {: #tests }

| Command | What it covers |
|---|---|
| `./dev.py test services enricher-contracts` | What the registry refuses at registration, every discovered enricher's declarations, the test enricher |
| `./dev.py test services enricher-recognize` | The «Recognize» cascade |
| `./dev.py test services enricher-bindings` | The bindings: `config` kept in the order given, `state` written apart |
| `./dev.py test services enricher-refresh` | Read, cache, merge and save; unanswered bindings, `RATE_LIMITED`; the `confirmed` map |
| `./dev.py test services asset-profile-freshness` | «Now» not up to date: the confirmation, the 30 days, the voices that never age |
| `./dev.py test services scheduler-profile-read` | The weekly job: its round, the held voices, the one retry |
| `./dev.py test services enricher-justetf`, `enricher-borsa-italiana`, `enricher-yahoo`, `enricher-esma`, `enricher-coingecko` | Each shipped plugin against recorded pages (fixtures under `backend/test_scripts/test_services/fixtures/`; CoinGecko's in `backend/test_scripts/fixtures/coingecko/`), no network |
| `./dev.py test services enricher-enabled` | `LIBREFOLIO_ENRICHERS_ENABLED` |
| `./dev.py test services enricher-pages` | `page_urls()`: a code only when served and its `page_url` gives an address; a failing `page_url` logged with no key; a URL showing a secret withheld |
| `./dev.py test services enricher-call-limits` | The call limits at the read boundary |
| `./dev.py test services enricher-shared-calls` | The [calls on a shared account](core.md#shared-calls): recognize, search and test counted on the group, a full limit refused at each door |
| `./dev.py test services enricher-rate-limit` | The per-user probe limit on recognize, test, search and «Ask»; «Refresh» not limited |
| `./dev.py test services enricher-search-across` | «Search online» across enrichers: each outcome status, the order asked, one failing source never stopping the others |
| `./dev.py test services enricher-search-refusal` | `{code}/search`: a source's refusal as 429 `RATE_LIMITED` with `Retry-After` |
| `./dev.py test api assets-enrichers` | The routes, driven by `mockenrich` |
| `./dev.py test external enrichers` | Every real enricher against its real source (network) |

The external suite (`backend/test_scripts/test_external/test_enrichers.py`) runs every served, non-test-only enricher.
For each of its `test_cases` it checks that:

- `recognize` finds the binding with a name;
- `read([binding])` yields exactly one `OK` item whose values are a non-empty subset of `voices[asset_type]`, every one
  passing the catalogue (an ETF must give `ter`, `fund_provider` and `distribution_policy` among the voices it declares).

It also reads the «not found» cases listed for the plugin in `NOT_FOUND_CASES`, and runs one search for «MSCI World»
when the plugin searches. A refusal for too many requests fails the test with a message saying so.

For a new plugin:

- declare at least one `test_case` per covered asset type you can name, on a stable instrument;
- add a well-formed identifier the source does not know to `NOT_FOUND_CASES`;
- test the translation of the source's fields without network, from a recorded page, in a `test_enricher_<name>.py`
  under `backend/test_scripts/test_services/`, registered in `scripts/test_runner/_backend_services.py`.
