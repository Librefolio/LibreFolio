# 🌐 API and Localization {: #api }

The routes of the [risk engine](index.md), what a query carries, and how its codes become words.

## 📡 Routes

The four routes live in `backend/app/api/v1/risk.py`, under `/api/v1/risk`, and all require an
authenticated user.

| Route | Request → response | Notes |
|---|---|---|
| `GET /catalog` | → `RiskCatalogResponse` | One `RiskCatalogDefinition` per analytic, sorted by code: its code, scopes and modes. The rest of the declaration (i18n keys, output kind, `parameters_schema`, `min_observations`, `algorithm_version`) stays on the server. |
| `GET /scenario-catalog` | → `RiskScenarioCatalogResponse` | Typed scenarios (name, description, defaults) and geography groups (id, name). Their file names, limits, editable flags, tags and the load status stay on the server, which applies the limits itself. |
| `POST /query` | `RiskQueryRequest` → `RiskQueryResponse` | One result per requested analytic, in request order. |
| `POST /eligibility` | `RiskEligibilityRequest` → `RiskEligibilityResponse` | 1 to 500 asset ids, a period and a target currency. |

HTTP statuses: [Request Flow](request_flow.md#statuses).

## 📨 The Query Request

`RiskQueryRequest`:

- `scope`, discriminated on `kind`: `asset` (`asset_id`), `asset_set` (1 to 100 unique
  `asset_ids`), `portfolio` (optional `broker_ids` and `asset_ids`, each unique and at most 100;
  without `broker_ids`, every broker the user can access);
- `date_range` and `target_currency`;
- `mode`: `historical`, or `current_composition`, which requires
  `composition_policy: "current_buy_and_hold"` (the historical mode forbids a policy);
- `analytics`: 1 to 32 items `{instance_id, analytic_code, parameters}` with unique `instance_id`s.
  The same analytic may appear twice with different parameters, as the 1-day and 30-day VaR do.

```json
{
  "scope": {"kind": "portfolio", "broker_ids": [3]},
  "date_range": {"start": "2025-10-01", "end": "2026-09-30"},
  "target_currency": "EUR",
  "mode": "historical",
  "analytics": [
    {"instance_id": "kpi", "analytic_code": "historical_kpi", "parameters": {"risk_free_annual_rate": 0.02}},
    {"instance_id": "var-1d", "analytic_code": "historical_var", "parameters": {"confidence_level": 0.95, "horizon_days": 1}}
  ]
}
```

Each result's `metadata` is its provenance: the analyzed range, `n_observations`,
`calendar_days`, the [observed annualization factor](../../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
(the schema enforces n × 365 / calendar days), `coverage`, `return_basis`, `excluded_assets`, the
validated `params`, `method`, `algorithm_version`, `computed_at`, and the seeds and path count of a
simulation.

---

## 🌍 Warnings, Errors and Localization {: #localization }

The backend sends machine-readable codes plus an English fallback; the frontend owns the wording
in its translation catalogue, generated from its sources (see
[Internationalization](../../../frontend/i18n/index.md)).

- The `risk` subsystem (`frontend/src/lib/features/risk/i18n/<lang>.json`, declared prefix
  `risk`) holds the panels' wording, the `risk.errors.*` sentences and the `risk.warnings.*`
  vocabulary every analytic shares.
- Each analytic's fragment (`backend/app/services/risk_plugins/<analytic_code>/i18n/<lang>.json`)
  holds its own `risk.analytics.<name>.*` keys.

### ⚠️ Warnings

A `RiskWarning` has a stable `code`, an English `message`, `details` and a translatable
`message_i18n_key` (pattern `risk.warnings.*`) with `message_params`. Its `degrades_result` (default
`true`) stays on the server: it decides the result's status, `ok` or `partial`.

- For every warning whose `details` carry `asset_ids` (or a single `asset_id`), the service adds
  the display names as `names` and their `count` to the parameters.
- On the client, `warningSentence()` (`frontend/src/lib/features/risk/levels/warningSentence.ts`)
  translates the key with those parameters. It falls back to the English `message` when the
  catalogue lacks the key or the ICU format fails: never a raw key, never a placeholder.

### ❌ Errors

The UI words a refusal or a failure from `error.code` alone, except for a size limit.

- `errorDisplayCode()` (`frontend/src/lib/features/risk/levels/errorDisplayCode.ts`, re-exported
  from `levelHelpers.ts`) also reads `details.remedy`, and turns a `resource_limit` whose remedy it
  knows into the display code `resource_limit_<remedy>`. Any other code stays as it is, and an
  unknown remedy keeps the generic `risk.errors.resource_limit`.
- Its caller is `resultErrorCodes()` in `levelHelpers.ts` (the four levels, on the Asset Detail
  too, and the lab sections).
- `translateErrorCode()` (`frontend/src/lib/features/risk/levels/levelHelpers.ts`) reads
  `risk.errors.<code>` and falls back to a generic sentence (`risk.errors.unknown` in the levels).
  The client-side `answer_discarded` code is worded the same way.

### 🚧 The Gate

`test_risk_warnings_i18n.py` scans `backend/app/services/risk/` and
`backend/app/services/risk_plugins/`. It fails:

- when a `RiskWarning` is built without a **literal** `message_i18n_key` (a key assembled at
  runtime would also escape the i18n audit);
- when a key has no sentence in one of the four languages: it reads the merged sources with
  `load_catalog(language, fallback=False)` (`scripts/i18n_catalog.py`), so a missing translation
  is not filled from English.
