"""FX rates: which pairs a plan needs, which rate reads each, and whether the stored rates agree with one another."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from backend.app.schemas.pac_allocator.issues import CurrencyIssueParam, IdIssueParam
from backend.app.services.financial_math.fx_rates import oriented_rate
from backend.app.services.financial_math.significant_digits import REAL_SIGNIFICANT_DIGITS
from backend.app.services.pac_allocator.evaluation.keys import fx_pair_key
from backend.app.services.pac_allocator.issues import field_path
from backend.app.services.pac_allocator.normalize.base import _NormalizerBase
from backend.app.services.pac_allocator.numeric import ExactRatio, calculate_effective_fx_rate

# One unit of the tenth decimal: the most an FX rate stored before DF-8 lost, cut to 10 decimal places, never rounded
# (``FxRate.rate``); such rows stay in the database. A cut rate read the other way round is too high by as much.
_FX_STORED_RATE_UNIT = ExactRatio(1, 10**10)
# The relative error of an FX rate stored since DF-8 (15/12/2026): cut at its 15th significant digit
# (``db/precision.truncate_fx_rate``), so it is off by less than one unit of the 15th digit, 10**-14 of the rate.
_FX_STORED_RATE_SIGNIFICANT_UNIT = ExactRatio(1, 10 ** (REAL_SIGNIFICANT_DIGITS - 1))


class _FxRules(_NormalizerBase):
    """The FX rates of the request."""

    def validate_fx_rates(self) -> None:
        for pair, rate in sorted(self.request.fx_rates.items()):
            first, _, second = pair.partition("/")
            path = field_path("fx", "fx_rate", pair, "rate")
            self.currency(first, path)
            self.currency(second, path)
            value = self.ratio(rate, path)
            if first >= second:
                self.issue("allocation.identity_fx_rate_not_allowed", path)
            elif value <= ExactRatio(0):
                self.issue("allocation.nonpositive_fx_rate", path)
        spread_path = field_path("input", "scenario", self.request.snapshot.snapshot_id, "fx_spread_rate")
        spread = self.ratio(self.request.fx_spread_rate, spread_path)
        if not self._rate_in_half_open_unit_interval(spread):
            self.issue("allocation.fx_spread_rate_out_of_range", spread_path)

    @staticmethod
    def _stored_fx_rate(rate: ExactRatio, source: str, destination: str) -> ExactRatio:
        """Return the stored value behind ``rate`` (source → destination): the key "A/B" with A < B stores B per A."""
        return oriented_rate(rate, source, destination)

    def fx_rate(self, source: str, destination: str) -> ExactRatio | None:
        if source == destination:
            return ExactRatio(1)
        raw = self.request.fx_rates.get(fx_pair_key(source, destination))
        if raw is None:
            return None
        rate = ExactRatio.from_decimal(Decimal(raw))
        if rate <= ExactRatio(0):
            # A nonpositive stored rate is already reported by validate_fx_rates();
            # treat it as unusable here too instead of dividing by zero/negative on
            # the reciprocal branch. Callers already handle a ``None`` return.
            return None
        return oriented_rate(rate, source, destination)

    def require_fx_pair(self, first: str, second: str) -> None:
        if first == second:
            return
        pair = fx_pair_key(first, second)
        if pair in self.request.fx_rates or pair in self.reported_fx_rate_missing:
            return
        self.reported_fx_rate_missing.add(pair)
        self.issue("allocation.fx_rate_missing", field_path("fx", "fx_rate", pair, "rate"))

    def _cash_pool_currencies_by_broker(self) -> dict[str, set[str]]:
        pool_currencies_by_broker: dict[str, set[str]] = defaultdict(set)
        for item in self.request.existing_cash:
            pool_currencies_by_broker[item.broker_id].add(item.available.currency)
        for item in self.funding_routes:
            pool_currencies_by_broker[item.broker_id].add(item.currency)
        for route in self.request.order_routes:
            if route.side != "sell":
                continue
            asset = self.asset_by_id.get(route.asset_id)
            if asset is not None and asset.quote is not None:
                pool_currencies_by_broker[route.broker_id].add(asset.quote.currency)
        return pool_currencies_by_broker

    def validate_fx_pair_closure(self) -> None:
        for currency in sorted(self.currency_references):
            self.require_fx_pair(currency, self.request.valuation_currency)
        pool_currencies_by_broker = self._cash_pool_currencies_by_broker()
        for route in self.request.order_routes:
            if route.side != "buy":
                continue
            asset = self.asset_by_id.get(route.asset_id)
            if asset is None or asset.quote is None:
                continue
            for pool_currency in sorted(pool_currencies_by_broker.get(route.broker_id, set())):
                self.require_fx_pair(pool_currency, asset.quote.currency)

    def validate_fx_coherence(self) -> None:
        """Refuse a cross rate that, net of the spread, beats the triangle through V.

        A BUY conversion from pool currency c into quote currency q is worth
        ``rate(c→q)·(1−spread)·rate(q→V)`` in the valuation currency V; above
        ``rate(c→V)`` it would create value. A stored rate keeps 15
        significant digits (ten decimals in a row stored before DF-8), so
        three coherent rates can miss the triangle by their storage error: the
        check tolerates the first-order relative error of the product,
        ``β = h·(1/R₁ + 1/R₂ + 1/R₃) + 3·u`` over the three stored values,
        with h one unit of the tenth decimal and u one unit of the 15th
        significant digit, ``10⁻¹⁴`` of a rate: whole units, as a rate is cut,
        never rounded. Inside that band the evaluator plans the conversion at
        the triangle (``calculate_planning_fx_rate``), so it creates no value
        either. The checked conversions are exactly those
        ``validate_fx_pair_closure`` requires; a conversion from or into V
        never forms a triangle. A missing or nonpositive rate and an
        out-of-range spread are reported elsewhere and skip the check.
        """
        valuation = self.request.valuation_currency
        spread = ExactRatio.from_decimal(Decimal(self.request.fx_spread_rate))
        if not self._rate_in_half_open_unit_interval(spread):
            return
        pool_currencies_by_broker = self._cash_pool_currencies_by_broker()
        for route in self.request.order_routes:
            if route.side != "buy":
                continue
            asset = self.asset_by_id.get(route.asset_id)
            if asset is None or asset.quote is None or asset.quote.currency == valuation:
                continue
            quote_currency = asset.quote.currency
            for pool_currency in sorted(pool_currencies_by_broker.get(route.broker_id, set())):
                pair = fx_pair_key(pool_currency, quote_currency)
                if pool_currency in (quote_currency, valuation) or pair in self.reported_fx_rate_inconsistent:
                    continue
                cross = self.fx_rate(pool_currency, quote_currency)
                to_valuation = self.fx_rate(quote_currency, valuation)
                direct = self.fx_rate(pool_currency, valuation)
                if cross is None or to_valuation is None or direct is None:
                    continue
                band = _FX_STORED_RATE_UNIT * sum(
                    (
                        ExactRatio(1) / self._stored_fx_rate(rate, source, destination)
                        for rate, source, destination in (
                            (cross, pool_currency, quote_currency),
                            (to_valuation, quote_currency, valuation),
                            (direct, pool_currency, valuation),
                        )
                    ),
                    ExactRatio(0),
                ) + _FX_STORED_RATE_SIGNIFICANT_UNIT * ExactRatio(3)
                if calculate_effective_fx_rate(approved_rate=cross, spread=spread) * to_valuation > direct * (ExactRatio(1) + band):
                    self.reported_fx_rate_inconsistent.add(pair)
                    self.issue(
                        "allocation.fx_rate_inconsistent",
                        field_path("fx", "fx_rate", pair, "rate"),
                        params=(
                            IdIssueParam(kind="id", name="pair", value=pair),
                            CurrencyIssueParam(kind="currency", name="source_currency", value=pool_currency),
                            CurrencyIssueParam(kind="currency", name="destination_currency", value=quote_currency),
                            CurrencyIssueParam(kind="currency", name="valuation_currency", value=valuation),
                        ),
                    )
