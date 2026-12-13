# 🌐 Route Endpoints

Routes are managed through `/api/v1/fx/providers/routes` (`backend/app/api/v1/fx/providers.py`): list, create or
replace, delete.

**The pair is normalized, not validated.** A route posted as `EUR-DKK` is stored, listed and addressed as `DKK-EUR`:
the endpoints sort the two codes alphabetically, as the rates do, and the caller is not told.

## 📋 List routes

`GET /api/v1/fx/providers/routes` returns every route, ordered by base, quote and priority. Each route carries its
`chain_steps` plus two response-only fields, derived from the stored steps:

| Field            | Type        | Meaning                                                                        |
|:-----------------|:------------|:-------------------------------------------------------------------------------|
| `is_chain`       | `bool`      | `true` if the route has more than one step (`len(chain_steps) > 1`)            |
| `providers_used` | `list[str]` | Sorted unique list of the provider codes in `chain_steps` (including `MANUAL`) |

`providers_used` is **membership**, not an ordered traversal and not proof that a fetch succeeded. A route with two
`ECB` steps reports `["ECB"]`; a MANUAL-only route reports `["MANUAL"]` with `is_chain: false`.

```json
{
  "items": [
    {
      "base": "EUR",
      "quote": "USD",
      "priority": 1,
      "chain_steps": [
        {"from": "EUR", "to": "USD", "provider": "ECB"}
      ],
      "is_chain": false,
      "providers_used": ["ECB"]
    },
    {
      "base": "RON",
      "quote": "USD",
      "priority": 1,
      "chain_steps": [
        {"from": "RON", "to": "EUR", "provider": "ECB"},
        {"from": "EUR", "to": "USD", "provider": "ECB"}
      ],
      "is_chain": true,
      "providers_used": ["ECB"]
    }
  ]
}
```

`RON/USD` is `is_chain: true` (2 steps) with a single-member `providers_used`: the flag answers "how many steps", the
list "which providers are configured".

## ➕ Create or update routes

`POST /api/v1/fx/providers/routes` creates or updates routes in one transaction. The request lists
`{base, quote, priority, chain_steps}` items:

```json
[
  {"base": "EUR", "quote": "USD", "priority": 1,
   "chain_steps": [{"from": "EUR", "to": "USD", "provider": "ECB"}]},
  {"base": "EUR", "quote": "USD", "priority": 2,
   "chain_steps": [{"from": "EUR", "to": "USD", "provider": "FED"}]},
  {"base": "RON", "quote": "USD", "priority": 1,
   "chain_steps": [{"from": "RON", "to": "EUR", "provider": "ECB"},
                   {"from": "EUR", "to": "USD", "provider": "ECB"}]}
]
```

`is_chain` and `providers_used` are never writable: a value a client sends is ignored, and the response recomputes
them from `chain_steps`.

**Result.** Each item gets one result with the same `is_chain`/`providers_used` pair, computed from its own
`chain_steps`, plus `success`, `action` (`"created"` or `"updated"`) and an optional `message`.

**MANUAL.** A real provider posted for a pair removes its MANUAL route.

### ⚠️ Refusals

| Status | When |
|:-------|:-----|
| `400` | An item names a provider code the registry does not know. Its result says `success: false`, `action: "error"`, and a `message` naming the code(s). The whole batch is rolled back; the `detail` carries every item's result, successful ones included, none of them saved |
| `409` | Another request wrote the same `(base, quote, priority)` at the same time. Nothing is saved; the client retries |
| `422` | A provider new for its pair (no stored route of the pair names it) is not configured: the shared `not_configured_error`, before any write |

For an unknown code, `providers_used` still lists the *submitted* codes: it is membership of what was posted, not a
check that a code is valid.

### 🔁 Replacing a pair's routes: `?replace=true`

By default the endpoint creates or updates only the priorities it is given: a route at another priority stays.

With `?replace=true`, each pair the request names keeps exactly the routes posted for it; its other priorities are
deleted in the same transaction, after the validation. An edit is then one request: a refusal (`400`, `409`, `500`)
or a request that never arrives leaves the pair as it was.

- The MANUAL rules are the same: a real provider posted removes the MANUAL route, and the MANUAL item alone
  (`{"from": base, "to": quote, "provider": "MANUAL"}`, priority `999`) leaves the pair manual.
- A pair not configured yet is created. One that another request configured in the meantime keeps only what this
  request posts for it.

The web app's provider editor (`FxPairAddModal`, also opened from the pair's detail page) saves an edit this way. The
intermediate pairs of a chain go first, in a plain request, so that `replace` names only the pair being edited. A
creation is one plain request.

## 🗑️ Delete routes

`DELETE /api/v1/fx/providers/routes` removes one priority, or every route of a pair:

```json
[
  {"base": "EUR", "quote": "USD", "priority": 2}
]
```

- **With `priority`.** Only that route goes. When the pair is left without a real provider, a MANUAL sentinel route
  is reinstated, so the pair stays in the system.
- **Without `priority`.** Every route of the pair goes, MANUAL included: the pair is removed, and no MANUAL route is
  reinstated.
