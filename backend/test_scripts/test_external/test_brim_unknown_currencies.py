"""
Test Suite: a currency code that is no currency stops one row, never the whole file — seventeen BRIM importers

A row whose currency cell says «ZZZ» or «NaN» used to make the whole file fail. «XXX» (ISO 4217's «no currency»), a currency written by its
name («EURO») and by its number («978») are no currency of a file either. What must happen depends on what the currency is for:

- money the row books (``LISTED``): the row is left out whole and listed under ``rows_unreadable`` with the code, and leaves nothing
  behind (no security of its own in the extracted assets); so does a charge that is money beside the amount («invalid fee», «invalid tax»);
- no figure of the row (``UNUSED``: an amount of zero, no charge): the row is imported as with a good code;
- only the split of a charge the amount already holds (Freetrade's dividend tax): the row keeps its cash, with a ``charge_unreadable`` notice.

eToro writes the currency after the instrument (``TestTheCodeAfterTheSlash``): what follows the slash is a currency or the row is listed.

An EMPTY currency cell is not here: each plugin keeps its own rule for it (some take the account's currency, some list the row). Crédit
Agricole, which pairs two files, is in ``test_brim_credit_agricole.py``; Rabobank, Saxo and the coin importers are in ``test_brim_broken_rows.py``.

A coin importer takes any other code for a coin: there only what is written like a currency and is none is listed (the Crypto.com reward
here, the others in ``test_brim_broken_rows.py``).

RED before the change: every ``LISTED`` case refused the file. The second change, the strict rule: a row in «XXX» was imported in it, one in
«EURO» or «978» was a refused row that left its security behind, or lost its fee; RED for those codes, but where a plugin already read
nothing in a code that is not three letters (``reasons``: BUX's trade, Revolut's coins, Trade Republic), which are guards.

Every row is INVENTED, on the columns of the plugin's sample, and written in ``tmp_path``. No server, no database.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Dict, Tuple

import pytest

from backend.app.services.brim_providers._brim_io import ROWS_UNREADABLE
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.test_external.test_brim_unreadable_charges import (
    AVANZA,
    BUX_DIVIDEND,
    CHARGE_UNREADABLE,
    COINBASE,
    ETORO_FEE,
    FINECO,
    FREETRADE_DIVIDEND,
    FREETRADE_ORDER,
    IBKR,
    OTHER_FREETRADE,
    PARQET,
    RELAI,
    REVOLUT_CRYPTO,
    SWISSQUOTE,
    TRADING212,
    Case,
    _cash,
    _notices,
    _parse,
    _types,
)

#: What names no currency: a code nobody has, a cell that is no text, ISO 4217's «no currency», a currency's name and its number.
NO_CURRENCY = ("ZZZ", "NaN", "XXX", "EURO", "978")
#: Written like a currency, and none: a coin importer, which reads «ZZZ» as a coin, reads neither a coin nor money in these.
NEITHER_COIN_NOR_MONEY = ("XXX", "EURO", "978")


@dataclass(frozen=True)
class CurrencyCase(Case):
    """``column`` is the cell that says the currency."""

    reason: str = "invalid currency: '{code}'"
    #: How the column writes the code (Revolut's crypto export writes it after the figure).
    cell: str = "{code}"
    #: The codes this plugin refuses before it asks whether they are a currency, with the reason it gives.
    reasons: Dict[str, str] = field(default_factory=dict)

    def broken(self, code: str) -> Dict[str, str]:
        return {**self.row, self.column: self.cell.format(code=code)}

    def reason_of(self, code: str) -> str:
        return self.reasons.get(code, self.reason).format(code=code.upper())


BUX_TRADE = {
    "Transaction Time (CET)": "2025-04-10 10:00:00.000000",
    "Transaction Category": "trades",
    "Transaction Type": "Buy Trade",
    "Transaction Amount": "-200",
    "Transaction Currency": "EUR",
    "Asset Id": "NL0000000001",
    "Asset Name": "Synthetic security",
    "Asset Quantity": "2",
}
COINBASE_REWARD = {**COINBASE, "Transaction Type": "Staking Income", "Fees and/or Spread": ""}
CRYPTOCOM = {
    "Timestamp (UTC)": "2025-04-10 10:00:00",
    "Transaction Description": "Synthetic",
    "Currency": "ETH",
    "Amount": "0.5",
    "Native Currency": "EUR",
    "Native Amount": "1000",
    "Transaction Kind": "crypto_purchase",
}
DIRECTA = {
    "Data operazione": "10-04-2025",
    "Data valuta": "14-04-2025",
    "Tipo operazione": "Acquisto",
    "Ticker": "SYN",
    "Isin": "IE0000000001",
    "Descrizione": "SYNTHETIC ETF",
    "Quantità": "2",
    "Importo euro": "-200",
    "Importo Divisa": "0",
    "Divisa": "EUR",
}
DISNAT = {
    "Date de transaction": "2025-04-10",
    "Date de règlement": "2025-04-11",
    "Type de transaction": "ACHAT",
    "Classe d'actif": "Actions",
    "Symbole": "SYN-C",
    "Description": "SYNTHETIC ETF",
    "Quantité": "2",
    "Prix": "100",
    "Devise du prix": "CAN",
    "Montant de l'opération": "-200",
    "Devise du compte": "CAN",
}
FREETRADE_REWARD = {**FREETRADE_ORDER, "Type": "FREESHARE_ORDER", "Total Amount": "0", "Stamp Duty": "", "FX Fee Amount": ""}
INTESA = {"Data": "10/04/2025", "Operazione": "Cedole", "Dettagli": "Cedole Su EUR 2.00000 BTPSYN 28GN30", "Contabilizzazione": "CONTABILIZZATO", "Valuta": "EUR", "Importo": "10"}
REVOLUT = {"Date": "2025-04-10T07:29:03.333Z", "Ticker": "SYN", "Type": "BUY - MARKET", "Quantity": "2", "Price per share": "€100", "Total Amount": "€200", "Currency": "EUR", "FX Rate": "1"}
REVOLUT_COINS = {**REVOLUT_CRYPTO, "Price": "90,000.00 EUR", "Value": "180.00 EUR", "Fees": "1.50 EUR"}
TRADE_REPUBLIC = {
    "datetime": "2025-04-10T07:30:12.481920Z",
    "date": "2025-04-10",
    "account_type": "DEFAULT",
    "category": "TRADING",
    "type": "BUY",
    "asset_class": "FUND",
    "name": "Synthetic ETF",
    "symbol": "IE0000000001",
    "shares": "2",
    "price": "100",
    "amount": "-200",
    "fee": "-1",
    "currency": "EUR",
    "description": "Synthetic trade",
}

#: The code is that of money the row books.
LISTED = (
    CurrencyCase("avanza", "broker_avanza", "avanza-export.csv", ";", AVANZA, "Transaktionsvaluta", ("BUY", "FEE"), {"ISIN": "SE0000000002"}),
    CurrencyCase(
        "bux, a trade",
        "broker_bux",
        "bux-export.csv",
        ",",
        BUX_TRADE,
        "Transaction Currency",
        ("BUY",),
        {"Asset Id": "NL0000000002"},
        # Only a cell of three letters is a code for BUX
        reasons={"EURO": "unreadable currency", "978": "unreadable currency"},
    ),
    CurrencyCase("bux, a dividend", "broker_bux", "bux-export.csv", ",", BUX_DIVIDEND, "Dividend Currency", ("DIVIDEND", "TAX"), {"Asset Id": "NL0000000002"}),
    CurrencyCase("coinbase", "broker_coinbase", "coinbase-export.csv", ",", COINBASE, "Price Currency", ("BUY", "FEE"), {"Asset": "BTC"}),
    CurrencyCase("coinbase, a reward's value", "broker_coinbase", "coinbase-export.csv", ",", COINBASE_REWARD, "Price Currency", ("REWARD",), {"Asset": "BTC"}),
    CurrencyCase("cryptocom, a purchase", "broker_cryptocom", "cryptocom-export.csv", ",", CRYPTOCOM, "Native Currency", ("BUY",), {"Currency": "BTC"}),
    CurrencyCase("cryptocom, a sale", "broker_cryptocom", "cryptocom-export.csv", ",", {**CRYPTOCOM, "Transaction Kind": "crypto_sell"}, "Native Currency", ("SELL",), {"Currency": "BTC"}),
    CurrencyCase("cryptocom, a reward's value", "broker_cryptocom", "cryptocom-export.csv", ",", {**CRYPTOCOM, "Transaction Kind": "crypto_earn_interest_paid"}, "Native Currency", ("REWARD",), {"Currency": "BTC"}),
    CurrencyCase("directa", "broker_directa", "directa-export.csv", ",", DIRECTA, "Divisa", ("BUY",), {"Isin": "IE0000000002"}, reason="valuta non valida: '{code}'", header_line=10),
    CurrencyCase("disnat", "broker_disnat", "disnat-export.csv", ",", DISNAT, "Devise du compte", ("BUY",), {"Symbole": "OTHR-C"}),
    CurrencyCase("fineco, a trade", "broker_fineco", "fineco-export.csv", ",", FINECO, "Divisa", ("BUY", "FEE"), {"Isin": "IE0000000002"}, header_line=6),
    CurrencyCase("fineco, a dividend", "broker_fineco", "fineco-export.csv", ",", {**FINECO, "Descrizione": "Dividendo", "Segno": "", "Quantita": ""}, "Divisa", ("DIVIDEND", "FEE"), {"Isin": "IE0000000002"}, header_line=6),
    CurrencyCase("freetrade, an order", "broker_freetrade", "freetrade-export.csv", ",", FREETRADE_ORDER, "Account Currency", ("BUY", "TAX", "FEE"), OTHER_FREETRADE),
    CurrencyCase("freetrade, a free share's value", "broker_freetrade", "freetrade-export.csv", ",", FREETRADE_REWARD, "Account Currency", ("REWARD",), OTHER_FREETRADE),
    CurrencyCase("ibkr", "broker_ibkr", "ibkr-trades-export.csv", ",", IBKR, "CurrencyPrimary", ("BUY", "FEE"), {"ISIN": "US0000000002"}),
    CurrencyCase("ibkr, the commission", "broker_ibkr", "ibkr-trades-export.csv", ",", IBKR, "IBCommissionCurrency", ("BUY", "FEE"), {"ISIN": "US0000000002"}, reason="invalid fee"),
    CurrencyCase("intesa", "broker_intesa", "intesa-lista.csv", ";", INTESA, "Valuta", ("INTEREST",), {"Dettagli": "Cedole Su EUR 2.00000 BTPOTHER 28GN30"}, header_line=9),
    CurrencyCase("parqet", "broker_parqet", "parqet-export.csv", ";", PARQET, "currency", ("BUY", "TAX", "FEE"), {"identifier": "LU0000000002"}),
    CurrencyCase("relai", "broker_relai", "relai-export.csv", ",", RELAI, "Fiat Currency", ("BUY", "FEE")),
    CurrencyCase("relai, the fee", "broker_relai", "relai-export.csv", ",", RELAI, "Fee Currency", ("BUY", "FEE"), reason="invalid fee"),
    CurrencyCase("revolut", "broker_revolut", "revolut-invest-export.csv", ",", REVOLUT, "Currency", ("BUY",), {"Ticker": "OTHR"}),
    CurrencyCase("revolut, a split", "broker_revolut", "revolut-invest-export.csv", ",", {**REVOLUT, "Type": "STOCK SPLIT", "Total Amount": "€0"}, "Currency", ("ADJUSTMENT",), {"Ticker": "OTHR"}),
    CurrencyCase(
        "revolut, crypto",
        "broker_revolut",
        "revolut-x-account-statement.csv",
        ",",
        REVOLUT_COINS,
        "Value",
        ("BUY", "FEE"),
        {"Symbol": "ETH"},
        cell="180.00 {code}",
        # Only three letters after the figure are a code for Revolut: with anything else there the cell is no figure
        reasons={"EURO": "invalid cash value", "978": "invalid cash value"},
    ),
    CurrencyCase("revolut, the fee of a coin", "broker_revolut", "revolut-x-account-statement.csv", ",", REVOLUT_COINS, "Fees", ("BUY", "FEE"), {"Symbol": "ETH"}, reason="invalid fee", cell="1.50 {code}"),
    CurrencyCase("swissquote", "broker_swissquote", "swissquote-export.csv", ";", SWISSQUOTE, "Currency", ("BUY", "FEE"), {"ISIN": "CH0000000002"}),
    CurrencyCase(
        "traderepublic",
        "broker_traderepublic",
        "traderepublic-transactions.csv",
        ",",
        TRADE_REPUBLIC,
        "currency",
        ("BUY", "FEE"),
        {"symbol": "IE0000000002"},
        # A cell that is not three letters has a reason of its own, without the code
        reasons={"EURO": "invalid currency", "978": "invalid currency"},
    ),
    CurrencyCase("trading212", "broker_trading212", "trading212-export.csv", ",", TRADING212, "Currency (Total)", ("DIVIDEND", "TAX"), {"ISIN": "US0000000002"}),
    CurrencyCase("trading212, the tax", "broker_trading212", "trading212-export.csv", ",", TRADING212, "Currency (Withholding tax)", ("DIVIDEND", "TAX"), {"ISIN": "US0000000002"}, reason="invalid tax"),
)

#: No figure of the row is in the currency the cell names.
UNUSED = (
    CurrencyCase("coinbase, a reward of unknown value", "broker_coinbase", "coinbase-export.csv", ",", {**COINBASE_REWARD, "Subtotal": ""}, "Price Currency", ("REWARD",)),
    CurrencyCase("cryptocom, a reward of unknown value", "broker_cryptocom", "cryptocom-export.csv", ",", {**CRYPTOCOM, "Transaction Kind": "crypto_earn_interest_paid", "Native Amount": ""}, "Native Currency", ("REWARD",)),
    CurrencyCase("directa, no amount", "broker_directa", "directa-export.csv", ",", {**DIRECTA, "Importo euro": "0"}, "Divisa", (), header_line=10),
    CurrencyCase("fineco, a capital increase", "broker_fineco", "fineco-export.csv", ",", {**FINECO, "Descrizione": "Aumento capitale", "Segno": "", "Commissioni amministrato": ""}, "Divisa", ("ADJUSTMENT",), header_line=6),
    CurrencyCase("freetrade, a free share of unknown value", "broker_freetrade", "freetrade-export.csv", ",", {**FREETRADE_REWARD, "Total Amount": "", "Price per Share in Account Currency": ""}, "Account Currency", ("REWARD",)),
    CurrencyCase("ibkr, no commission", "broker_ibkr", "ibkr-trades-export.csv", ",", {**IBKR, "IBCommission": "0"}, "IBCommissionCurrency", ("BUY",)),
    CurrencyCase("intesa, no amount", "broker_intesa", "intesa-lista.csv", ";", {**INTESA, "Importo": "0"}, "Valuta", (), header_line=9),
    CurrencyCase("relai, no fee", "broker_relai", "relai-export.csv", ",", {**RELAI, "Fee": "0"}, "Fee Currency", ("BUY",)),
    CurrencyCase("revolut, the price of a coin", "broker_revolut", "revolut-x-account-statement.csv", ",", REVOLUT_COINS, "Price", ("BUY", "FEE"), cell="90,000.00 {code}"),
    CurrencyCase("trading212, no tax", "broker_trading212", "trading212-export.csv", ",", {**TRADING212, "Withholding tax": ""}, "Currency (Withholding tax)", ("DIVIDEND",)),
)

no_currency = pytest.mark.parametrize("code", NO_CURRENCY)


def _cases(cases: Tuple[CurrencyCase, ...]):
    return pytest.mark.parametrize("case", cases, ids=[case.name for case in cases])


@_cases(LISTED)
def test_the_untouched_row_is_imported(tmp_path: Path, case: CurrencyCase):
    """The presence barrier of every case below."""
    out = _parse(tmp_path, case, case.row)

    assert _types(out) == [*case.types]
    assert _notices(out) == []


@no_currency
@_cases(LISTED)
def test_a_row_in_a_code_that_is_no_currency_is_listed_whole(tmp_path: Path, case: CurrencyCase, code: str):
    good = _parse(tmp_path, case, case.row, case.row)

    out = _parse(tmp_path, case, case.row, {**case.broken(code), **case.other}, case.row)

    assert _types(out) == [*case.types] * 2, "the row is left out whole, the rows beside it are imported"
    assert_left_out(out, {case.header_line + 2: case.reason_of(code)}, ROWS_UNREADABLE)
    assert _notices(out) == [(ROWS_UNREADABLE, {"count": 1, "report_issue": True})]
    assert out.extracted_assets == good.extracted_assets, "the security of a row left out is not offered"


@no_currency
@_cases(UNUSED)
def test_a_code_no_figure_uses_changes_nothing(tmp_path: Path, case: CurrencyCase, code: str):
    good = _parse(tmp_path, case, case.row, case.row)

    out = _parse(tmp_path, case, case.row, case.broken(code))

    assert [tx.type.value for tx in good.transactions] == [*case.types] * 2
    assert out == good


class TestOnlyTheChargeIsInAnotherColumn:
    """Freetrade splits a dividend's tax only when the instrument's currency is the account's: a code that is no currency hides the tax."""

    CASE = Case("freetrade", "broker_freetrade", "freetrade-export.csv", ",", FREETRADE_DIVIDEND, "Instrument Currency", ("DIVIDEND", "TAX"))

    @no_currency
    def test_the_dividend_keeps_its_cash_with_a_notice(self, tmp_path: Path, code: str):
        good = _parse(tmp_path, self.CASE, self.CASE.row)

        out = _parse(tmp_path, self.CASE, {**self.CASE.row, "Instrument Currency": code})

        assert _types(out) == ["DIVIDEND"]
        assert _cash(out) == _cash(good)
        assert _notices(out) == [(CHARGE_UNREADABLE, {"row": 2})]

    @pytest.mark.parametrize(("code", "tax"), [("USD", "1.50"), ("", "1.50"), ("ZZZ", ""), ("ZZZ", "0")])
    def test_another_currency_an_empty_cell_or_no_tax_say_nothing(self, tmp_path: Path, code: str, tax: str):
        out = _parse(tmp_path, self.CASE, {**self.CASE.row, "Instrument Currency": code, "Dividend Withheld Tax Amount": tax})

        assert _types(out) == ["DIVIDEND"]
        assert _notices(out) == []


class TestTheCodeAfterTheSlash:
    """eToro writes the instrument and its currency in one cell, ``SYN/EUR``; pence (``GBX``) are no ISO 4217 currency."""

    BUY = {**ETORO_FEE, "Type": "Open Position", "Details": "SYN/EUR", "Amount": "200", "Units": "2", "Position ID": "1001"}
    CASE = Case("etoro", "broker_etoro", "etoro-export.csv", ",", BUY, "Details", ("BUY",))

    #: The rows whose Details name an instrument: what each changes in ``BUY``, and the type it is imported as.
    KINDS = {
        "buy": ({}, "BUY"),
        "sale": ({"Type": "Position closed"}, "SELL"),
        "dividend": ({"Type": "Dividend", "Amount": "5.00", "Units": "-"}, "DIVIDEND"),
        "SDRT": ({"Type": "SDRT", "Amount": "(0.75)", "Units": "-"}, "TAX"),
        "fee": ({"Type": "Overnight fee", "Amount": "(0.11)", "Units": "-"}, "FEE"),
    }

    @pytest.mark.parametrize("code", ["ZZZ", "GBX", "XXX", "EURO", "978"])
    @pytest.mark.parametrize("kind", KINDS)
    def test_the_row_is_listed_whole(self, tmp_path: Path, kind: str, code: str):
        """RED before the change for «EURO» and «978»: the row was in dollars, on an asset called «OTHR/EURO». A guard for the other codes."""
        cells, tx_type = self.KINDS[kind]
        row = {**self.BUY, **cells, "Position ID": "1002"}
        good = _parse(tmp_path, self.CASE, self.BUY, self.BUY)
        assert _types(good) == ["BUY", "BUY"]
        assert _types(_parse(tmp_path, self.CASE, self.BUY, {**row, "Details": "OTHR/EUR"})) == ["BUY", tx_type], "presence barrier: in EUR it is imported"

        out = _parse(tmp_path, self.CASE, self.BUY, {**row, "Details": f"OTHR/{code}"}, self.BUY)

        assert out.transactions == good.transactions
        assert_left_out(out, {3: f"invalid currency: '{code}'"}, ROWS_UNREADABLE)
        assert out.extracted_assets == good.extracted_assets

    @pytest.mark.parametrize(
        ("details", "ticker", "currency"),
        [("SYN/EUR", "SYN", "EUR"), ("SYN", "SYN", "USD")],
    )
    def test_the_ticker_is_what_comes_before_the_slash(self, tmp_path: Path, details: str, ticker: str, currency: str):
        """Guard, green before and after."""
        out = _parse(tmp_path, self.CASE, {**self.BUY, "Details": details})

        assert _types(out) == ["BUY"]
        assert out.transactions[0].cash.code == currency
        assert [asset.extracted_symbol for asset in out.extracted_assets.values()] == [ticker]
        assert _notices(out) == []

    @pytest.mark.parametrize(
        ("kind", "amount", "tx_type"),
        [("Deposit", "50.00", "DEPOSIT"), ("Withdraw Request", "-50.00", "WITHDRAWAL"), ("Interest Payment", "0.50", "INTEREST")],
    )
    def test_a_slash_in_free_text_says_no_currency(self, tmp_path: Path, kind: str, amount: str, tx_type: str):
        """Guard, green before and after: the Details of a row about money alone name no instrument."""
        out = _parse(tmp_path, self.CASE, {**self.BUY, "Type": kind, "Details": "Bank/Wire", "Amount": amount, "Units": "-", "Position ID": "-"})

        assert _types(out) == [tx_type]
        assert _cash(out) == {"USD": Decimal(amount)}
        assert out.extracted_assets == {}
        assert _notices(out) == []

    def test_a_row_with_no_amount_has_no_figure_in_that_currency(self, tmp_path: Path):
        out = _parse(tmp_path, self.CASE, self.BUY, {**self.BUY, "Type": "Dividend", "Details": "SYN/ZZZ", "Amount": "0", "Units": "-"})

        assert _notices(out) == []


class TestTwoRowsThatAreOneOperation:
    FOREX = Case("swissquote, forex", "broker_swissquote", "swissquote-export.csv", ";", {}, "", ())
    CREDIT = {**SWISSQUOTE, "Order #": "222", "Transaction": "Forex credit", "Symbol": "", "Name": "", "ISIN": "", "Costs": "0.00", "Net Amount": "100.00", "Currency": "EUR"}
    DEBIT = {**CREDIT, "Transaction": "Forex debit", "Net Amount": "-110.00", "Currency": "CHF"}

    SPLIT = Case("trading212, split", "broker_trading212", "trading212-export.csv", ",", {}, "", ())
    CLOSE = {"Action": "Stock split close", "Time": "2025-06-02 10:00:00.000", "ISIN": "XS0000000001", "Ticker": "SPLT", "Name": "Split Corp", "No. of shares": "2", "Currency (Price / share)": "USD"}
    OPEN = {**CLOSE, "Action": "Stock split open", "No. of shares": "20"}

    @no_currency
    def test_both_legs_of_a_conversion_are_listed(self, tmp_path: Path, code: str):
        out = _parse(tmp_path, self.FOREX, self.CREDIT, {**self.DEBIT, "Currency": code})

        assert out.transactions == []
        assert_left_out(out, {2: "forex leg not imported: 'Forex credit'", 3: "forex leg not imported: 'Forex debit'"})

    def test_a_split_is_imported(self, tmp_path: Path):
        out = _parse(tmp_path, self.SPLIT, TRADING212, self.CLOSE, self.OPEN)

        assert _types(out) == ["DIVIDEND", "TAX", "ADJUSTMENT"]
        assert out.transactions[-1].cost_basis_override.code == "USD"

    @pytest.mark.parametrize(("column", "currency"), [("Currency (Total)", "USD"), ("Currency (Price / share)", "EUR")])
    @pytest.mark.parametrize("code", ["EURO", "978"])
    def test_a_cell_that_is_not_three_letters_says_nothing_about_a_split(self, tmp_path: Path, column: str, currency: str, code: str):
        """Guard, green before and after: the zero cost of a split has no figure to lose, so the next column names its currency, else EUR."""
        out = _parse(tmp_path, self.SPLIT, TRADING212, self.CLOSE, {**self.OPEN, column: code})

        assert _types(out) == ["DIVIDEND", "TAX", "ADJUSTMENT"]
        assert out.transactions[-1].cost_basis_override.code == currency
        assert _notices(out) == []

    @pytest.mark.parametrize("code", ["ZZZ", "NaN", "XXX"])
    @pytest.mark.parametrize("column", ["Currency (Total)", "Currency (Price / share)"])
    def test_both_rows_of_a_split_are_listed(self, tmp_path: Path, column: str, code: str):
        good = _parse(tmp_path, self.SPLIT, TRADING212)

        out = _parse(tmp_path, self.SPLIT, TRADING212, self.CLOSE, {**self.OPEN, column: code})

        assert _types(out) == ["DIVIDEND", "TAX"]
        reason = f"invalid currency: '{code.upper()}'"
        assert_left_out(out, {3: reason, 4: reason}, ROWS_UNREADABLE)
        assert out.extracted_assets == good.extracted_assets


class TestTheCoinOfAReward:
    """Crypto.com writes the coin of a reward in ``Currency``: a code nobody has is a coin there, a currency's name or number is not."""

    REWARD = {**CRYPTOCOM, "Transaction Kind": "crypto_earn_interest_paid"}
    CASE = Case("cryptocom, a reward", "broker_cryptocom", "cryptocom-export.csv", ",", REWARD, "Currency", ("REWARD",))

    @pytest.mark.parametrize(("amount", "tx_type"), [("0.5", "REWARD"), ("-0.5", "ADJUSTMENT")])
    def test_a_coin_nobody_lists_is_imported(self, tmp_path: Path, amount: str, tx_type: str):
        """Guard, green before and after, and the presence barrier of the case below."""
        out = _parse(tmp_path, self.CASE, self.REWARD, {**self.REWARD, "Currency": "ZZZ", "Amount": amount})

        assert _types(out) == ["REWARD", tx_type]
        assert [asset.extracted_symbol for asset in out.extracted_assets.values()] == ["ETH", "ZZZ"]

    @pytest.mark.parametrize("code", NEITHER_COIN_NOR_MONEY)
    @pytest.mark.parametrize("amount", ["0.5", "-0.5"], ids=["received", "taken back"])
    def test_a_reward_in_what_is_neither_is_listed(self, tmp_path: Path, amount: str, code: str):
        """RED before the change: units received were cash interest, units taken back a notice of their own."""
        good = _parse(tmp_path, self.CASE, self.REWARD, self.REWARD)

        out = _parse(tmp_path, self.CASE, self.REWARD, {**self.REWARD, "Currency": code, "Amount": amount}, self.REWARD)

        assert _types(out) == ["REWARD", "REWARD"]
        assert_left_out(out, {3: f"invalid currency: '{code}'"}, ROWS_UNREADABLE)
        assert _notices(out) == [(ROWS_UNREADABLE, {"count": 1, "report_issue": True})]
        assert out.extracted_assets == good.extracted_assets
