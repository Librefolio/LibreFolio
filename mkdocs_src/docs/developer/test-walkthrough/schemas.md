# 📋 Schema Validation Tests (`schemas`)

These tests check the Pydantic models of `backend/app/schemas/`: invalid data is refused before it reaches the
business logic or the database (a negative price, a date out of range), and valid data serializes to JSON as the API
publishes it.

## 🔑 What is tested

| Action | What it covers |
|--------|----------------|
| `computed-fields` | Computed properties across all schemas |
| `common` | `Currency`, `DateRangeModel`, `OldNew` |
| `assets` | `FAGeographicArea`, `FAInterestRatePeriod` |
| `transactions`, `brokers` | The create and read models: `TXCreateItem`, `TXReadItem`, `BRCreateItem`, `BRReadItem` |
| `fx-routes` | Route requests, and the chain and provider metadata only responses carry |
| `signals`, `risk` | Plugin, catalogue, output, status and data-quality contracts |
| `pac-planner`, `tools`, `ai-export` | The strict request and result codecs of the planner, the Tools and AI Export |
| `refusals` | What the risk, planner and AI Export validators refuse: each case edits an accepted payload and names the rule that refuses it (`refusal_tables.py`) |
| `openapi-client-text` | Text the API client generator writes unescaped: `describe()`, endpoint descriptions, JSDoc |
| `scheduled-investment-bounds` | Period dates 1900–2200, span, number of periods and grace days bounded |
| `period-changes-bounds` | The dates of an asset or FX period-changes item: any calendar day |
| `price-write-point` | A manual price's open, high, low and volume: a number ≥ 0, `'clear'` or `null` |
| `currency-write-strict`, `currency-suggestion`, `currency-candidates` | ISO 4217 codes only on write paths; the code a stored value stands for |
| `secret-validator-messages` | No validator of a secret field puts the value in its 422 message |
| `portfolio-history` | `IncomeHistoryPoint.reward` optional on the wire |

`./dev.py test schemas --help` lists every action with its full description.

## 🚀 Running

An action is required: `all` runs the whole category.

```bash
./dev.py test schemas all
./dev.py test schemas currency-write-strict
```
