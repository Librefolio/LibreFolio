# 💱 FX Architecture

The Foreign Exchange (FX) system fetches exchange rates from providers, stores one rate per pair and day, and converts
amounts between currencies for every part of the backend.

## 🗺️ The flow

```mermaid
flowchart LR
    P["FX providers<br/>fetch_rates()"] --> S["sync_pairs_bulk()<br/>routes, fallback"]
    M["Manual rates<br/>POST /fx/currencies/rate"] --> DB[("fx_rates<br/>one rate per pair and day")]
    S --> DB
    DB --> C["convert_bulk()"]
    DB --> U["unit_rate_steps()"]
    C --> X["convert endpoint, period changes,<br/>Yield on Cost, AI Export, risk…"]
    U --> E["portfolio engine, native cash,<br/>lots analysis, price query"]
```

## 🔌 Multi-provider support

Several providers publish rates (the central banks in `backend/app/services/fx_providers/`, plus the `MANUAL`
sentinel for rates typed by hand). Several sources give redundancy and a choice: a US user may prefer FED rates, a
European user ECB. Each pair chooses its providers through **routes**, ranked by priority, with fallback: see
[FX Configuration & Routing](../configuration/index.md).

Every provider extends the abstract base class `FXRateProvider` (`backend/app/services/fx/base.py`). Its core:

```python
class FXRateProvider(PluginSettingsMixin, ABC):
    @property
    @abstractmethod
    def base_currency(self) -> str:
        """The provider's default base currency (e.g. 'EUR' for ECB): 1 base = rate × quote."""

    @property
    def base_currencies(self) -> list[str]:
        """Bases the provider accepts; by default [self.base_currency]."""

    @abstractmethod
    async def get_supported_currencies(self) -> list[str]: ...

    @abstractmethod
    async def fetch_rates(
        self,
        date_range: tuple[FXProviderStartDate, date],
        currencies: list[str],
        base_currency: str | None = None,
    ) -> dict[str, list[tuple[date, str, str, Decimal]]]:
        """Raw rates as the API gives them: quote -> [(date, base, quote, rate), …]. No inversion, no ordering."""
```

`FXProviderStartDate` is `date | Literal["min"]`: `"min"` asks for everything the provider publishes. The provider
returns rates as its API states them; the service layer normalizes them before storage
([Storing rates](storage.md)).

## 📚 Sub-pages

- 🗃️ **[Storing rates](storage.md)** — the alphabetical normalization, the dates a rate may have, write limits, and
  the portfolio caches a write clears.
- 🔄 **[Syncing rates](sync.md)** — one rate per pair and day, one sync per pair at a time, the full history of a new
  pair.
- 🔁 **[Conversion](conversion.md)** — `convert_bulk()`, backward fill, and the limits of the convert endpoint.
- 🗜️ **[Sampled conversions](sampling.md)** — one result a week or a month instead of every day.
- 🪜 **[Reading rates in bulk](rate-reads.md)** — the usable rate window, and one unit's rate as steps.
- 🧩 **[Converting once per stretch](stretch-conversion.md)** — one conversion for each run of days under the same rate.
- 📅 **[Fixed-period changes](period-changes.md)** — the 1D … 5Y changes and the whole-range Δ of the FX pages.

## 🔗 Related

- 🔀 **[FX Configuration & Routing](../configuration/index.md)** — routes, chains, auto-sync, paused providers
- 🗄️ **[Decimal Columns](../../../architecture/database/column_types.md#decimal-columns)** — how `fx_rates.rate` is stored
