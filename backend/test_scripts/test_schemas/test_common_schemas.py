"""
Tests for common Pydantic schemas: Currency, DateRangeModel, OldNew.

Migrated from: test_utilities/test_currency.py
Schema source: backend/app/schemas/common.py

Tests cover:
- Currency creation with valid ISO 4217 codes
- Crypto currency code rejection
- Invalid currency code rejection
- Arithmetic operations (add, sub, neg, abs)
- Comparison operations
- Error handling for different currencies
- Serialization (str, repr)
- Utility methods (zero, is_zero, is_positive, is_negative)
- OldNew generic class
- DateRangeModel validation
"""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ConfigDict, ValidationError

from backend.app.schemas.common import (
    Currency,
    DateRangeModel,
    OldNew,
    OpenDateRangeModel,
    StrictModel,
    _decimal_fixed_point,
    is_fiat_currency,
    iso_currency_code,
)

# ============================================================================
# CURRENCY CREATION TESTS
# ============================================================================


class TestCurrencyCreation:
    """Test Currency object creation."""

    def test_create_usd(self):
        """Create USD currency."""
        usd = Currency(code="USD", amount=Decimal("100.50"))
        assert usd.code == "USD"
        assert usd.amount == Decimal("100.50")

    def test_create_eur(self):
        """Create EUR currency."""
        eur = Currency(code="EUR", amount=Decimal("50"))
        assert eur.code == "EUR"
        assert eur.amount == Decimal("50")

    def test_create_lowercase_code(self):
        """Currency code is normalized to uppercase."""
        usd = Currency(code="usd", amount=Decimal("100"))
        assert usd.code == "USD"

    def test_create_mixed_case_code(self):
        """Currency code handles mixed case."""
        usd = Currency(code="UsD", amount=Decimal("100"))
        assert usd.code == "USD"

    def test_create_with_whitespace(self):
        """Currency code is trimmed."""
        usd = Currency(code="  USD  ", amount=Decimal("100"))
        assert usd.code == "USD"

    def test_create_negative_amount(self):
        """Negative amounts are allowed."""
        usd = Currency(code="USD", amount=Decimal("-50"))
        assert usd.amount == Decimal("-50")

    def test_create_from_int(self):
        """Amount can be int."""
        usd = Currency(code="USD", amount=100)
        assert usd.amount == Decimal("100")

    def test_create_from_float(self):
        """Amount can be float."""
        usd = Currency(code="USD", amount=100.50)
        assert usd.amount == Decimal("100.5")

    def test_create_from_string(self):
        """Amount can be string."""
        usd = Currency(code="USD", amount="100.50")
        assert usd.amount == Decimal("100.50")


# ============================================================================
# CRYPTO CURRENCY REJECTION TESTS
# ============================================================================


class TestCryptoCurrencies:
    """Test cryptocurrency codes are not valid currencies."""

    def test_btc_invalid(self):
        """BTC raises ValueError because crypto is tracked as an asset, not a currency."""
        with pytest.raises(ValueError, match="Invalid currency code"):
            Currency(code="BTC", amount=Decimal("0.5"))

    def test_eth_invalid(self):
        """ETH raises ValueError because crypto is tracked as an asset, not a currency."""
        with pytest.raises(ValueError, match="Invalid currency code"):
            Currency(code="ETH", amount=Decimal("2.0"))


# ============================================================================
# INVALID CURRENCY TESTS
# ============================================================================


class TestInvalidCurrency:
    """Test invalid currency rejection."""

    def test_invalid_code(self):
        """Invalid currency code raises ValueError."""
        with pytest.raises(ValueError, match="Invalid currency code"):
            Currency(code="NOTACURRENCY", amount=Decimal("100"))

    def test_empty_code(self):
        """Empty currency code raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            Currency(code="", amount=Decimal("100"))

    def test_whitespace_only_code(self):
        """Whitespace-only code raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            Currency(code="   ", amount=Decimal("100"))

    def test_invalid_amount(self):
        """Invalid amount raises ValueError."""
        with pytest.raises(ValueError):
            Currency(code="USD", amount="not-a-number")

    def test_non_string_code(self):
        """Non-string code raises ValueError."""
        with pytest.raises(ValueError, match="must be a string"):
            Currency(code=123, amount=Decimal("100"))


# ============================================================================
# R13-SEC7-3 — THE AMOUNT'S EXPONENT IS BOUNDED AT THE BOUNDARY
# ============================================================================
#
# E's R13-SEC7, finding 3 (MEDIUM 8/10). ``validate_amount`` only does ``Decimal(str(v))``, and pydantic accepts
# ``1E+999999999`` because it is finite; the services then call ``format(v, "f")`` on it (the broker's initial
# balances, the promotion's quantity and cost basis) and write a billion digits on the event loop.
#
# The contract: an amount whose ``Decimal.adjusted()`` — the exponent of its leading digit — lies outside [-100, 100]
# is refused when the ``Currency`` is built, a pydantic ``ValidationError`` on ``amount`` (a 422 at the routes, before
# any work). The bound holds whatever form the amount arrives in: the string of the wire, or a ``Decimal`` built in
# process. Inside it, nothing changes.
#
# Reds today (accepted): the first list. Guards, green today and after: the second.

#: Past the bound: just past either end, a negative amount (the sign does not count), and the attack of the finding.
AMOUNTS_PAST_THE_EXPONENT_BOUND = ["1E+101", "1E-101", "-1E+101", "1E+999999999"]
#: Within it: both ends, and ordinary amounts.
AMOUNTS_WITHIN_THE_EXPONENT_BOUND = ["1E+100", "1E-100", "123.45", "-0.000001", "0"]
AMOUNT_FORMS = ("str", "Decimal")


def _as_form(amount: str, form: str) -> str | Decimal:
    """``amount`` as the wire sends it (a string) or as code in process builds it (a ``Decimal``)."""
    return amount if form == "str" else Decimal(amount)


class TestCurrencyAmountExponentBound:
    """R13-SEC7-3: ``Currency.validate_amount`` refuses an amount whose ``adjusted()`` lies outside [-100, 100]."""

    @pytest.mark.parametrize("form", AMOUNT_FORMS)
    @pytest.mark.parametrize("amount", AMOUNTS_PAST_THE_EXPONENT_BOUND)
    def test_an_amount_past_the_exponent_bound_is_refused_on_its_amount(self, amount, form):
        """Red today: accepted. Contract: a ``ValidationError`` whose errors include one on ``amount``.

        The built ``Currency`` is never bound nor printed: its amount, expanded, is what the bound protects against.
        """
        sent = _as_form(amount, form)
        try:
            Currency(code="EUR", amount=sent)
        except ValidationError as exc:
            locs = [tuple(error["loc"]) for error in exc.errors()]
            assert ("amount",) in locs, f"R13-SEC7-3: Currency(code='EUR', amount={sent!r}) was refused, but not on its amount: {locs}"
            return
        pytest.fail(f"R13-SEC7-3: Currency(code='EUR', amount={sent!r}) was accepted (adjusted() = {Decimal(amount).adjusted()}); an amount whose exponent lies outside [-100, 100] must be refused when it is built: a 422 at the routes, before format(v, 'f') can expand it")

    @pytest.mark.parametrize("form", AMOUNT_FORMS)
    @pytest.mark.parametrize("amount", AMOUNTS_WITHIN_THE_EXPONENT_BOUND)
    def test_guard_an_amount_within_the_exponent_bound_is_kept_as_sent(self, amount, form):
        """Guard: green today and after. Both ends of the bound and ordinary amounts build, their value unchanged."""
        built = Currency(code="EUR", amount=_as_form(amount, form))

        assert built.amount == Decimal(amount), f"R13-SEC7-3: Currency(code='EUR', amount={amount!r}) must keep its value; it holds {built.amount!r}"


# ============================================================================
# ARITHMETIC TESTS
# ============================================================================


class TestArithmetic:
    """Test arithmetic operations."""

    def test_addition(self):
        """Add two currencies."""
        a = Currency(code="USD", amount=Decimal("100"))
        b = Currency(code="USD", amount=Decimal("50"))
        c = a + b
        assert c.code == "USD"
        assert c.amount == Decimal("150")

    def test_subtraction(self):
        """Subtract two currencies."""
        a = Currency(code="USD", amount=Decimal("100"))
        b = Currency(code="USD", amount=Decimal("30"))
        c = a - b
        assert c.code == "USD"
        assert c.amount == Decimal("70")

    def test_subtraction_negative_result(self):
        """Subtraction can result in negative."""
        a = Currency(code="USD", amount=Decimal("30"))
        b = Currency(code="USD", amount=Decimal("100"))
        c = a - b
        assert c.amount == Decimal("-70")

    def test_negation(self):
        """Negate currency."""
        usd = Currency(code="USD", amount=Decimal("100"))
        neg = -usd
        assert neg.code == "USD"
        assert neg.amount == Decimal("-100")

    def test_negation_of_negative(self):
        """Negate negative currency."""
        usd = Currency(code="USD", amount=Decimal("-50"))
        pos = -usd
        assert pos.amount == Decimal("50")

    def test_abs_positive(self):
        """Abs of positive amount."""
        usd = Currency(code="USD", amount=Decimal("100"))
        result = abs(usd)
        assert result.amount == Decimal("100")

    def test_abs_negative(self):
        """Abs of negative amount."""
        usd = Currency(code="USD", amount=Decimal("-100"))
        result = abs(usd)
        assert result.amount == Decimal("100")


# ============================================================================
# ARITHMETIC ERRORS TESTS
# ============================================================================


class TestArithmeticErrors:
    """Test arithmetic error handling."""

    def test_add_different_currencies(self):
        """Cannot add different currencies."""
        usd = Currency(code="USD", amount=Decimal("100"))
        eur = Currency(code="EUR", amount=Decimal("50"))
        with pytest.raises(ValueError, match="Cannot add USD and EUR"):
            usd + eur

    def test_sub_different_currencies(self):
        """Cannot subtract different currencies."""
        usd = Currency(code="USD", amount=Decimal("100"))
        eur = Currency(code="EUR", amount=Decimal("50"))
        with pytest.raises(ValueError, match="Cannot subtract EUR from USD"):
            usd - eur

    def test_add_non_currency(self):
        """Cannot add non-Currency."""
        usd = Currency(code="USD", amount=Decimal("100"))
        with pytest.raises(TypeError, match="Cannot add Currency and int"):
            usd + 50

    def test_sub_non_currency(self):
        """Cannot subtract non-Currency."""
        usd = Currency(code="USD", amount=Decimal("100"))
        with pytest.raises(TypeError, match="Cannot subtract int from Currency"):
            usd - 50


# ============================================================================
# COMPARISON TESTS
# ============================================================================


class TestComparison:
    """Test comparison operations."""

    def test_equality(self):
        """Equal currencies."""
        a = Currency(code="USD", amount=Decimal("100"))
        b = Currency(code="USD", amount=Decimal("100"))
        assert a == b

    def test_inequality_amount(self):
        """Different amounts."""
        a = Currency(code="USD", amount=Decimal("100"))
        b = Currency(code="USD", amount=Decimal("50"))
        assert a != b

    def test_inequality_code(self):
        """Different codes."""
        usd = Currency(code="USD", amount=Decimal("100"))
        eur = Currency(code="EUR", amount=Decimal("100"))
        assert usd != eur

    def test_not_equal_to_non_currency(self):
        """Currency is not equal to non-Currency."""
        usd = Currency(code="USD", amount=Decimal("100"))
        assert usd != 100
        assert usd != "100 USD"

    def test_less_than(self):
        """Less than comparison."""
        a = Currency(code="USD", amount=Decimal("50"))
        b = Currency(code="USD", amount=Decimal("100"))
        assert a < b
        assert not b < a

    def test_less_than_non_currency_error(self):
        """Less than rejects non-Currency values."""
        usd = Currency(code="USD", amount=Decimal("50"))
        with pytest.raises(TypeError, match="Cannot compare Currency and int"):
            usd < 1  # noqa: B015 — intentional: comparison should raise

    def test_less_than_or_equal(self):
        """Less than or equal comparison."""
        a = Currency(code="USD", amount=Decimal("50"))
        b = Currency(code="USD", amount=Decimal("100"))
        c = Currency(code="USD", amount=Decimal("50"))
        assert a <= b
        assert a <= c
        assert not b <= a

    def test_greater_than(self):
        """Greater than comparison."""
        a = Currency(code="USD", amount=Decimal("100"))
        b = Currency(code="USD", amount=Decimal("50"))
        assert a > b
        assert not b > a

    def test_greater_than_different_currencies_error(self):
        """Greater than rejects different currencies."""
        usd = Currency(code="USD", amount=Decimal("100"))
        eur = Currency(code="EUR", amount=Decimal("50"))
        with pytest.raises(ValueError, match="Cannot compare USD and EUR"):
            usd > eur  # noqa: B015 — intentional: comparison should raise

    def test_greater_than_non_currency_error(self):
        """Greater than rejects non-Currency values."""
        usd = Currency(code="USD", amount=Decimal("100"))
        with pytest.raises(TypeError, match="Cannot compare Currency and int"):
            usd > 1  # noqa: B015 — intentional: comparison should raise

    def test_greater_than_or_equal(self):
        """Greater than or equal comparison."""
        a = Currency(code="USD", amount=Decimal("100"))
        b = Currency(code="USD", amount=Decimal("50"))
        c = Currency(code="USD", amount=Decimal("100"))
        assert a >= b
        assert a >= c
        assert not b >= a

    def test_compare_different_currencies_error(self):
        """Cannot compare different currencies."""
        usd = Currency(code="USD", amount=Decimal("100"))
        eur = Currency(code="EUR", amount=Decimal("50"))
        with pytest.raises(ValueError, match="Cannot compare"):
            usd < eur  # noqa: B015 — intentional: testing that comparison raises ValueError


# ============================================================================
# SERIALIZATION TESTS
# ============================================================================


class TestSerialization:
    """Test serialization methods."""

    def test_str(self):
        """String representation."""
        usd = Currency(code="USD", amount=Decimal("100.50"))
        assert str(usd) == "100.50 USD"

    def test_repr(self):
        """Developer representation."""
        usd = Currency(code="USD", amount=Decimal("100.50"))
        assert repr(usd) == "Currency(code='USD', amount=Decimal('100.50'))"

    def test_hash(self):
        """Currency is hashable."""
        usd1 = Currency(code="USD", amount=Decimal("100"))
        usd2 = Currency(code="USD", amount=Decimal("100"))

        # Same currencies should have same hash
        assert hash(usd1) == hash(usd2)

        # Can be used in sets
        s = {usd1, usd2}
        assert len(s) == 1


# ============================================================================
# UTILITY METHODS TESTS
# ============================================================================


class TestUtilityMethods:
    """Test utility methods."""

    def test_zero(self):
        """Create zero currency."""
        usd = Currency.zero("USD")
        assert usd.code == "USD"
        assert usd.amount == Decimal("0")

    def test_is_zero(self):
        """Check if zero."""
        zero = Currency(code="USD", amount=Decimal("0"))
        nonzero = Currency(code="USD", amount=Decimal("100"))
        assert zero.is_zero()
        assert not nonzero.is_zero()

    def test_is_positive(self):
        """Check if positive."""
        pos = Currency(code="USD", amount=Decimal("100"))
        neg = Currency(code="USD", amount=Decimal("-100"))
        zero = Currency(code="USD", amount=Decimal("0"))
        assert pos.is_positive()
        assert not neg.is_positive()
        assert not zero.is_positive()

    def test_is_negative(self):
        """Check if negative."""
        pos = Currency(code="USD", amount=Decimal("100"))
        neg = Currency(code="USD", amount=Decimal("-100"))
        zero = Currency(code="USD", amount=Decimal("0"))
        assert neg.is_negative()
        assert not pos.is_negative()
        assert not zero.is_negative()


# ============================================================================
# SAFEDECIMAL SERIALIZATION HELPERS
# ============================================================================


class TestSafeDecimalHelpers:
    """Test helper functions used by SafeDecimal serialization."""

    def test_decimal_fixed_point_formats_scientific_notation(self):
        """Decimals should serialize without scientific notation."""
        assert _decimal_fixed_point(Decimal("1.29E+5")) == "129000"

    def test_decimal_fixed_point_handles_non_decimal(self):
        """Non-Decimal values should be stringified as-is."""
        assert _decimal_fixed_point(42) == "42"


# ============================================================================
# OLDNEW TESTS
# ============================================================================


class TestOldNew:
    """Test OldNew generic class."""

    def test_basic_usage(self):
        """Basic OldNew usage."""
        change = OldNew(old="Technology", new="Industrials")
        assert change.old == "Technology"
        assert change.new == "Industrials"

    def test_none_old(self):
        """OldNew with None old value (first time set)."""
        change = OldNew(old=None, new="Technology")
        assert change.old is None
        assert change.new == "Technology"

    def test_with_currency(self):
        """OldNew with Currency values."""
        old_balance = Currency(code="EUR", amount=Decimal("1000"))
        new_balance = Currency(code="EUR", amount=Decimal("1500"))
        change = OldNew(old=old_balance, new=new_balance)
        assert change.old.amount == Decimal("1000")
        assert change.new.amount == Decimal("1500")


# ============================================================================
# DATERANGEMODEL TESTS
# ============================================================================


class TestDateRangeModel:
    """Test DateRangeModel validation."""

    def test_valid_range(self):
        """Valid date range."""
        dr = DateRangeModel(start=date(2025, 1, 1), end=date(2025, 12, 31))
        assert dr.start == date(2025, 1, 1)
        assert dr.end == date(2025, 12, 31)

    def test_same_start_end(self):
        """Same start and end date is valid (single day range)."""
        dr = DateRangeModel(start=date(2025, 6, 15), end=date(2025, 6, 15))
        assert dr.start == dr.end

    def test_end_before_start_fails(self):
        """End before start should fail, and the message must name both dates."""
        with pytest.raises(ValueError, match="must be >= start"):
            DateRangeModel(start=date(2025, 12, 31), end=date(2025, 1, 1))

    def test_the_error_names_the_start_date_it_is_talking_about(self):
        """The message announced "start date" and then printed the *end* date.

        `validate_end_after_start` interpolated ``self.end`` twice, so a user who
        submitted 31/12 → 01/01 was told "end date (2025-01-01) must be >= start date
        (2025-01-01)" — a sentence that contradicts itself and hides the value they
        need to fix. Its two sibling validators (``OpenDateRangeModel`` and
        ``SyncDateRangeModel``) always got it right, which is what identifies it as a
        typo rather than a decision. Asserting only the prefix, as the test above
        does, let it through.
        """
        with pytest.raises(ValueError) as excinfo:
            DateRangeModel(start=date(2025, 12, 31), end=date(2025, 1, 1))
        message = str(excinfo.value)
        assert "2025-12-31" in message, f"the start date must appear in: {message}"
        assert "2025-01-01" in message, f"the end date must appear in: {message}"

    def test_end_is_optional(self):
        """A range with no end is a single open-ended range, and is accepted.

        This used to try the call inside a try/except that accepted *both* outcomes —
        "if it works end is optional, if it fails end is required, that's also valid" —
        which is a test that cannot fail. The field is declared
        ``Optional[date_type] = Field(None, ...)``, so there is a right answer.
        """
        dr = DateRangeModel(start=date(2025, 1, 1), end=None)
        assert dr.end is None
        assert dr.start == date(2025, 1, 1)


# ============================================================================
# OPEN DATERANGEMODEL TESTS
# ============================================================================


class TestOpenDateRangeModel:
    """Test OpenDateRangeModel validation and resolution helpers."""

    def test_concrete_bounds_resolve_to_dates(self):
        dr = OpenDateRangeModel(start=date(2025, 1, 1), end=date(2025, 12, 31))
        assert dr.resolved_start() == date(2025, 1, 1)
        assert dr.resolved_end() == date(2025, 12, 31)
        assert dr.has_sentinels() is False

    def test_sentinel_bounds_are_allowed(self):
        dr = OpenDateRangeModel(start="min", end="max")
        assert dr.resolved_start() is None
        assert dr.resolved_end() is None
        assert dr.has_sentinels() is True

    def test_invalid_concrete_bounds_fail(self):
        with pytest.raises(ValueError, match="must be >= start date"):
            OpenDateRangeModel(start=date(2025, 12, 31), end=date(2025, 1, 1))


class TestIsFiatCurrency:
    """The single ``is_fiat_currency`` shared by the four BRIM crypto plugins.

    Until now each of ``broker_delta``, ``broker_cointracking``, ``broker_bitvavo``
    and ``broker_cryptocom`` carried its own copy in two different shapes. These
    tests pin the unified contract so a fifth copy cannot quietly reappear with
    different answers: a symbol read from a CSV cell is *classified*, never
    validated, so every malformed input has to produce ``False`` rather than an
    exception.
    """

    def test_a_lowercase_code_is_fiat(self):
        # Exports are not consistent about case: "eur" and "EUR" are the same currency.
        assert is_fiat_currency("eur") is True

    def test_surrounding_whitespace_is_ignored(self):
        # CSV cells routinely carry padding; it must not change the classification.
        assert is_fiat_currency("  EUR  ") is True
        assert is_fiat_currency(" eur ") is True

    def test_the_empty_string_is_not_fiat(self):
        # An empty cell means "no currency reported", not "an invalid one".
        assert is_fiat_currency("") is False

    def test_a_whitespace_only_string_is_not_fiat(self):
        assert is_fiat_currency("   ") is False

    def test_a_code_that_does_not_exist_is_not_fiat(self):
        assert is_fiat_currency("ZZZ") is False

    @pytest.mark.parametrize("ticker", ["BTC", "ETH", "USDT", "btc", " ada "])
    def test_a_crypto_ticker_is_never_fiat(self, ticker):
        # The whole point of the helper: separating the fiat leg of a trade from
        # the crypto leg. A stablecoin ticker is still not an ISO 4217 currency.
        assert is_fiat_currency(ticker) is False

    def test_a_ticker_that_is_also_a_currency_code_is_fiat(self):
        # ALL is both a token and the Albanian lek. The code alone cannot tell them apart, and the lek is real money.
        assert is_fiat_currency("ALL") is True

    def test_the_name_of_a_currency_is_not_its_code(self):
        # «Sol» is the name of PEN: Solana's ticker is no currency code.
        assert is_fiat_currency("SOL") is False
        assert is_fiat_currency("PEN") is True

    @pytest.mark.parametrize("code", ["XXX", "xxx", " XXX ", "XTS"])
    def test_a_code_that_names_no_money_is_not_fiat(self, code):
        # ISO 4217 lists XXX («no currency») and XTS («for testing»): valid codes, and no money. RED before the change.
        assert is_fiat_currency(code) is False

    @pytest.mark.parametrize("text", ["EURO", "Euro", "won", "US Dollar", "978", "999", " 978 "])
    def test_a_name_or_a_numeric_code_is_not_fiat(self, text):
        # pycountry looks a currency up by its name and its number too; a file's cell must hold the three letters. RED before the change.
        assert is_fiat_currency(text) is False

    @pytest.mark.parametrize("code", ["EUR", " eur ", "ALL", "PEN", "XAU"])
    def test_an_alphabetic_code_that_names_money_is_fiat(self, code):
        # Guard, green before and after: the strict rule loses no real code.
        assert is_fiat_currency(code) is True

    def test_the_validators_of_the_models_still_take_xxx(self):
        # Guard, green before and after: only the question of the importers became strict.
        assert iso_currency_code("XXX") == "XXX"
        assert Currency.validate_code("XXX") == "XXX"

    @pytest.mark.parametrize("value", [None, 123, 12.5, Decimal("1"), b"EUR", ["EUR"]])
    def test_a_non_string_is_not_fiat_instead_of_raising(self, value):
        # Regression: the bitvavo/cryptocom copies normalised *before* their try
        # block, so ``None`` from an unparsed cell raised AttributeError and took
        # the whole import down instead of classifying the symbol as non-fiat.
        assert is_fiat_currency(value) is False


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])


class TestStrictModel:
    """`extra="forbid"` used to be written out 316 times; now it is inherited.

    That line is not decoration: forbidding unknown fields is what turns a renamed
    or misspelled key into a loud 422 instead of a value that silently goes
    nowhere. These tests are what make the inheritance trustworthy — and what would
    notice if a future refactor turned `StrictModel` back into a plain `BaseModel`,
    which would loosen three hundred contracts at once without a single test
    failing anywhere else.
    """

    def test_a_subclass_rejects_an_unknown_field(self):
        class Sub(StrictModel):
            known: int

        with pytest.raises(ValidationError):
            Sub(known=1, unknown="surprise")

    def test_a_subclass_still_accepts_what_it_declares(self):
        class Sub(StrictModel):
            known: int

        assert Sub(known=1).known == 1

    def test_strictness_survives_two_levels_of_inheritance(self):
        # Several schema families define an intermediate base of their own
        # (AiExportModel, SignalModel), so the config has to travel further than one
        # step.
        class Middle(StrictModel):
            pass

        class Leaf(Middle):
            known: int

        with pytest.raises(ValidationError):
            Leaf(known=1, unknown="surprise")

    def test_a_subclass_can_still_add_its_own_config(self):
        # The handful of models that need `from_attributes` or `frozen` declare their
        # own model_config; pydantic merges it with the inherited one rather than
        # replacing it, so they must keep forbidding extras.
        class Frozen(StrictModel):
            model_config = ConfigDict(frozen=True)
            known: int

        instance = Frozen(known=1)
        with pytest.raises(ValidationError):
            Frozen(known=1, unknown="surprise")
        with pytest.raises(ValidationError):
            instance.known = 2

    def test_the_real_schemas_inherit_it(self):
        # A spot check on shipped models rather than on locally defined ones: this is
        # what proves the 305 conversions actually took effect.
        with pytest.raises(ValidationError):
            DateRangeModel(start=date(2025, 1, 1), end=date(2025, 1, 2), unknown="surprise")
