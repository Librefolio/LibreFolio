# 🗃️ Route Schema

The routes of every pair are rows of `fx_conversion_routes`, the `FxConversionRoute` model in
`backend/app/db/models/market_data.py`.

## 📋 The model

```python
class FxConversionRoute(SQLModel, table=True):
    __tablename__ = "fx_conversion_routes"
    # UniqueConstraint("base", "quote", "priority"), CheckConstraint("base < quote")

    id: int                     # Primary key
    base: str                   # e.g. "EUR" (alphabetically first: base < quote)
    quote: str                  # e.g. "USD"
    priority: int               # 1 = primary, 2+ = fallback (>= 1)
    chain_steps: str            # JSON array of conversion steps
    created_at: datetime
    updated_at: datetime
```

A pair is stored once, in alphabetical order, like its rates. One route per pair and priority.

## 🔗 The `chain_steps` format

```json
// Direct (1 step):
[{"from": "EUR", "to": "USD", "provider": "ECB"}]

// Multi-step chain (2 steps):
[
  {"from": "RON", "to": "EUR", "provider": "ECB"},
  {"from": "EUR", "to": "USD", "provider": "ECB"}
]

// Manual-only pair:
[{"from": "NOK", "to": "SEK", "provider": "MANUAL"}]
```

A manual-only pair is the `MANUAL` sentinel: its rates are typed by hand, and the sync skips it. Its route has
priority 999 (`MANUAL_PRIORITY`, `backend/app/services/fx_providers/manual/plugin.py`).

## ✅ Validation rules

The same function checks the request schema (`FXConversionRouteItem`) and the model (`backend/app/schemas/fx.py`):

- **At least one step.**
- **Continuity**: `step[i].to == step[i+1].from` for consecutive steps.
- **No repeated edges**: the same currency pair cannot appear twice in a chain, in any direction, with any provider.
- **Matching endpoints**: the first step's `from` and the last step's `to` are the route's pair, in either order.
- **No `MANUAL` in a chain**: a multi-step route cannot use the `MANUAL` provider.
- **Alphabetical ordering**: `base < quote`, a database constraint. The route endpoints sort the pair before writing
  ([Route endpoints](routes-api.md)).

!!! example "A refused chain"

    `[{"from": "RON", "to": "EUR", "provider": "ECB"}, {"from": "USD", "to": "GBP", "provider": "BOE"}]` is refused:
    the first step ends in EUR, the second starts from USD (*Chain discontinuity at step 0: EUR != USD*).
