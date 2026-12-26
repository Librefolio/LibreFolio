"""
Test Suite: a fee or a tax the file writes and the importer cannot read is never lost in silence — sixteen BRIM importers

A cell that says «abc» where a plugin reads a fee or a tax used to count as «no fee»; one that says «NaN» or «Infinity», which ``Decimal`` takes
for numbers, made the whole file fail in most plugins. What must happen depends on one question: is the
cash of the row right without the charge?

- NO, the charge is money of its own beside the amount (``LISTED``): the row is left out whole and listed under ``rows_unreadable``
  («invalid fee», «invalid tax»), with nothing of it left behind (no security of its own in the extracted assets);
- YES, the amount already holds the charge (``KEPT``): the row is imported with the cash the file gives, and one ``charge_unreadable``
  notice names its line. The cash of the file does not change, only the split is missing.

A dash, a zero and an empty cell say «no charge»: they give neither. The Intesa holdings snapshot is here too: a holding whose number of
shares cannot be read is listed, where it used to disappear.

RED before the change: every «abc» case imported the row without its charge and said nothing; most «NaN» and «Infinity» cases refused the file.

Every row is INVENTED, on the columns of the plugin's sample, and written in ``tmp_path``. No server, no database.
"""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers._brim_io import ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir

BROKER_ID = 7
CHARGE_UNREADABLE = "charge_unreadable"
#: What a broken export writes where a number should be.
NOT_A_NUMBER = ("abc", "NaN", "Infinity", "-inf")
NO_CHARGE = ("", "-", "0")


@dataclass(frozen=True)
class Case:
    """A row a plugin imports in full, and the column of the charge the test breaks."""

    name: str
    plugin: str
    sample: str
    delimiter: str
    row: Dict[str, str]
    column: str
    #: The transactions of the untouched row.
    types: Tuple[str, ...]
    #: The cells that make the broken row another security's, so that what it leaves behind shows.
    other: Dict[str, str] = field(default_factory=dict)
    reason: str = "invalid fee"
    #: Which line of the sample is the header (from 1).
    header_line: int = 1

    @property
    def top(self) -> List[str]:
        """The sample's lines down to its header."""
        return (SampleDir() / self.sample).read_text(encoding="utf-8-sig").splitlines()[: self.header_line]

    @property
    def header(self) -> List[str]:
        return next(csv.reader([self.top[-1]], delimiter=self.delimiter))


AVANZA = {
    "Datum": "2025-04-10",
    "Konto": "Synthetic",
    "Typ av transaktion": "Köp",
    "Värdepapper/beskrivning": "Synthetic fund",
    "Antal": "2",
    "Kurs": "100",
    "Belopp": "-209",
    "Transaktionsvaluta": "SEK",
    "Courtage (SEK)": "9",
    "ISIN": "SE0000000001",
}
BUX_DIVIDEND = {
    "Transaction Time (CET)": "2025-04-10 10:00:00.000000",
    "Transaction Category": "dividends",
    "Transaction Type": "Cash Dividend",
    "Asset Id": "NL0000000001",
    "Asset Name": "Synthetic security",
    "Dividend Currency": "EUR",
    "Dividend Gross Amount": "10",
    "Dividend Net Amount": "8.5",
    "Dividend Tax Amount": "1.5",
}
COINBASE = {
    "ID": "synthetic",
    "Timestamp": "2025-04-10 10:00:00 UTC",
    "Transaction Type": "Buy",
    "Asset": "ETH",
    "Quantity Transacted": "0.5",
    "Price Currency": "EUR",
    "Price at Transaction": "€2000",
    "Subtotal": "€1000",
    "Total (inclusive of fees and/or spread)": "€1005",
    "Fees and/or Spread": "€5",
}
ETORO_FEE = {"Date": "10/04/2025 10:00:00", "Type": "Withdraw Fee", "Details": "-", "Amount": "5.00", "Units": "-", "Position ID": "-"}
FINECO = {
    "Operazione": "10/04/2025",
    "Data valuta": "14/04/2025",
    "Descrizione": "Compravendita titoli",
    "Titolo": "SYNTHETIC ETF",
    "Isin": "IE0000000001",
    "Segno": "A",
    "Quantita": "2",
    "Divisa": "EUR",
    "Prezzo": "100",
    "Controvalore": "202.95",
    "Commissioni amministrato": "2.95",
}
FREETRADE_ORDER = {
    "Title": "Synthetic plc",
    "Type": "ORDER",
    "Timestamp": "2025-04-10T10:00:00.000Z",
    "Account Currency": "GBP",
    "Total Amount": "101.50",
    "Buy / Sell": "BUY",
    "Ticker": "SYNP",
    "ISIN": "GB0000000001",
    "Price per Share in Account Currency": "50",
    "Stamp Duty": "0.50",
    "Quantity": "2",
    "Instrument Currency": "GBP",
    "FX Fee Amount": "1.00",
}
FREETRADE_DIVIDEND = {
    "Title": "Synthetic plc",
    "Type": "DIVIDEND",
    "Timestamp": "2025-04-10T10:00:00.000Z",
    "Account Currency": "GBP",
    "Total Amount": "8.50",
    "Ticker": "SYNP",
    "ISIN": "GB0000000001",
    "Instrument Currency": "GBP",
    "Dividend Gross Distribution Amount": "10",
    "Dividend Net Distribution Amount": "8.50",
    "Dividend Withheld Tax Percentage": "15",
    "Dividend Withheld Tax Amount": "1.50",
}
IBKR = {
    "Buy/Sell": "BUY",
    "TradeDate": "20250410",
    "ISIN": "US0000000001",
    "Quantity": "2",
    "TradePrice": "100",
    "TradeMoney": "200",
    "CurrencyPrimary": "USD",
    "IBCommission": "-1",
    "IBCommissionCurrency": "USD",
}
PARQET = {
    "datetime": "2025-04-10T07:00:00.000Z",
    "date": "10.04.2025",
    "time": "09:00:00",
    "price": "100",
    "shares": "2",
    "amount": "200",
    "tax": "3",
    "fee": "1",
    "type": "Buy",
    "broker": "synthetic",
    "assettype": "Security",
    "identifier": "LU0000000001",
    "currency": "EUR",
    "holdingname": "Synthetic ETF",
}
RELAI = {
    "Date": "2025-04-10T10:00:00Z",
    "Transaction Type": "Buy",
    "BTC Amount": "0.002",
    "BTC Price": "90000",
    "Currency Pair": "BTC/CHF",
    "Fiat Amount (excl. fees)": "180",
    "Fiat Currency": "CHF",
    "Fee": "2.45",
    "Fee Currency": "CHF",
    "Operation ID": "synthetic",
}
REVOLUT_CRYPTO = {"Symbol": "BTC", "Type": "Buy", "Quantity": "0.002", "Price": "€90,000.00", "Value": "€180.00", "Fees": "€1.50", "Date": "10 Apr 2025, 09:14:05"}
SCALABLE_TRADE = {
    "date": "2025-04-10",
    "time": "09:30:12",
    "status": "Executed",
    "reference": "SYNTH1",
    "description": "Synthetic Inc.",
    "assetType": "Security",
    "type": "Sell",
    "isin": "US0000000001",
    "shares": "2",
    "price": "100",
    "amount": "200",
    "fee": "0,99",
    "tax": "3,50",
    "currency": "EUR",
}
SCALABLE_DIVIDEND = {**SCALABLE_TRADE, "assetType": "Cash", "type": "Distribution", "shares": "", "price": "", "amount": "8,50", "fee": "0", "tax": "1,50"}
SCALABLE_INTEREST = {
    "date": "2025-04-10",
    "time": "02:00:00",
    "status": "Executed",
    "description": "Zinsen",
    "assetType": "Cash",
    "type": "Interest",
    "amount": "8,50",
    "tax": "1,50",
    "currency": "EUR",
    "lf_account": "deposit",
    "lf_account_index": "1",
    "lf_id": "synthetic",
    "lf_subtype": "INTEREST",
}
SCHWAB = {"Date": "04/10/2025", "Action": "Buy", "Symbol": "SYN", "Description": "SYNTHETIC CORP", "Quantity": "2", "Price": "$100.00", "Fees & Comm": "$1.50", "Amount": "-$201.50"}
SWISSQUOTE = {
    "Date": "10-04-2025 07:00:15",
    "Order #": "111",
    "Transaction": "Buy",
    "Symbol": "SYN",
    "Name": "Synthetic AG",
    "ISIN": "CH0000000001",
    "Quantity": "2.0",
    "Unit price": "100.00",
    "Costs": "2.00",
    "Accrued Interest": "0.00",
    "Net Amount": "-202.00",
    "Balance": "0.00",
    "Currency": "CHF",
}
TRADING212 = {
    "Action": "Dividend (Dividend)",
    "Time": "2025-04-10 12:05:25",
    "ISIN": "US0000000001",
    "Ticker": "SYN",
    "Name": "Synthetic Corp",
    "No. of shares": "2",
    "Price / share": "5",
    "Currency (Price / share)": "USD",
    "Total": "8.50",
    "Currency (Total)": "EUR",
    "Withholding tax": "1.50",
    "Currency (Withholding tax)": "USD",
}
OTHER_FREETRADE = {"ISIN": "GB0000000002", "Ticker": "OTHR"}

#: The charge is money beside the amount: without it the cash of the file would be wrong.
LISTED = (
    Case("coinbase, a row with no Total", "broker_coinbase", "coinbase-export.csv", ",", {**COINBASE, "Transaction Type": "Staking Income"}, "Fees and/or Spread", ("REWARD", "FEE"), {"Asset": "BTC"}),
    Case("etoro, a fee row", "broker_etoro", "etoro-export.csv", ",", ETORO_FEE, "Amount", ("FEE",)),
    Case("fineco, a redemption", "broker_fineco", "fineco-export.csv", ",", {**FINECO, "Descrizione": "Rimborso titoli", "Segno": ""}, "Commissioni amministrato", ("SELL", "FEE"), {"Isin": "IE0000000002"}, header_line=6),
    Case("fineco, a dividend", "broker_fineco", "fineco-export.csv", ",", {**FINECO, "Descrizione": "Dividendo", "Segno": "", "Quantita": ""}, "Spese Fondi Sgr", ("DIVIDEND", "FEE"), {"Isin": "IE0000000002"}, header_line=6),
    Case("ibkr", "broker_ibkr", "ibkr-trades-export.csv", ",", IBKR, "IBCommission", ("BUY", "FEE"), {"ISIN": "US0000000002"}),
    Case("parqet, the fee", "broker_parqet", "parqet-export.csv", ";", PARQET, "fee", ("BUY", "TAX", "FEE"), {"identifier": "LU0000000002"}),
    Case("parqet, the tax", "broker_parqet", "parqet-export.csv", ";", PARQET, "tax", ("BUY", "TAX", "FEE"), {"identifier": "LU0000000002"}, reason="invalid tax"),
    Case("relai", "broker_relai", "relai-export.csv", ",", RELAI, "Fee", ("BUY", "FEE")),
    Case("revolut, crypto", "broker_revolut", "revolut-x-account-statement.csv", ",", REVOLUT_CRYPTO, "Fees", ("BUY", "FEE"), {"Symbol": "ETH"}),
    Case("scalable, the fee of a trade", "broker_scalable", "scalable-prime-export.csv", ";", SCALABLE_TRADE, "fee", ("SELL", "FEE", "TAX"), {"isin": "US0000000002"}),
    Case("scalable, the tax of a trade", "broker_scalable", "scalable-prime-export.csv", ";", SCALABLE_TRADE, "tax", ("SELL", "FEE", "TAX"), {"isin": "US0000000002"}, reason="invalid tax"),
    Case("schwab, a corporate action", "broker_schwab", "schwab-export.csv", ",", {**SCHWAB, "Action": "Stock Split", "Amount": ""}, "Fees & Comm", ("ADJUSTMENT", "FEE"), {"Symbol": "OTHR"}),
    Case("trading212", "broker_trading212", "trading212-export.csv", ",", TRADING212, "Withholding tax", ("DIVIDEND", "TAX"), {"ISIN": "US0000000002"}, reason="invalid tax"),
)

#: The amount holds the charge: the cash of the file is right without the split.
KEPT = (
    Case("avanza", "broker_avanza", "avanza-export.csv", ";", AVANZA, "Courtage (SEK)", ("BUY", "FEE")),
    Case("bux, a dividend's tax", "broker_bux", "bux-export.csv", ",", BUX_DIVIDEND, "Dividend Tax Amount", ("DIVIDEND", "TAX")),
    Case("bux, a dividend's gross", "broker_bux", "bux-export.csv", ",", BUX_DIVIDEND, "Dividend Gross Amount", ("DIVIDEND", "TAX")),
    Case("coinbase", "broker_coinbase", "coinbase-export.csv", ",", COINBASE, "Fees and/or Spread", ("BUY", "FEE")),
    Case("fineco, a trade", "broker_fineco", "fineco-export.csv", ",", FINECO, "Commissioni amministrato", ("BUY", "FEE"), header_line=6),
    Case("freetrade, the stamp duty", "broker_freetrade", "freetrade-export.csv", ",", {**FREETRADE_ORDER, "FX Fee Amount": ""}, "Stamp Duty", ("BUY", "TAX")),
    Case("freetrade, the FX fee beside a stamp duty", "broker_freetrade", "freetrade-export.csv", ",", FREETRADE_ORDER, "FX Fee Amount", ("BUY", "TAX", "FEE")),
    Case("freetrade, a dividend's tax", "broker_freetrade", "freetrade-export.csv", ",", FREETRADE_DIVIDEND, "Dividend Withheld Tax Amount", ("DIVIDEND", "TAX")),
    Case("freetrade, a dividend's gross", "broker_freetrade", "freetrade-export.csv", ",", FREETRADE_DIVIDEND, "Dividend Gross Distribution Amount", ("DIVIDEND", "TAX")),
    Case("scalable, a dividend's tax", "broker_scalable", "scalable-prime-export.csv", ";", SCALABLE_DIVIDEND, "tax", ("DIVIDEND", "TAX")),
    Case("scalable_deposit, the tax of interest", "broker_scalable_deposit", "scalable-deposit-export.csv", ";", SCALABLE_INTEREST, "tax", ("INTEREST", "TAX")),
    Case("schwab", "broker_schwab", "schwab-export.csv", ",", SCHWAB, "Fees & Comm", ("BUY", "FEE")),
    Case("swissquote, a trade", "broker_swissquote", "swissquote-export.csv", ";", SWISSQUOTE, "Costs", ("BUY", "FEE")),
    Case("swissquote, a dividend", "broker_swissquote", "swissquote-export.csv", ";", {**SWISSQUOTE, "Transaction": "Dividend", "Quantity": "0", "Net Amount": "8.50"}, "Costs", ("DIVIDEND",)),
)


def _parse(folder: Path, case: Case, *rows: Dict[str, str]) -> BRIMParseOutput:
    header = case.header
    for row in rows:
        assert set(row) <= set(header), f"{case.name}: {sorted(set(row) - set(header))} not in the sample's header"
    path = folder / case.sample
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("\n".join(case.top) + "\n")
        csv.writer(handle, delimiter=case.delimiter, lineterminator="\n").writerows([row.get(column, "") for column in header] for row in rows)
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(case.plugin)
    assert plugin is not None, f"no BRIM plugin is registered as {case.plugin}"
    return plugin.parse(path, BROKER_ID)


def _types(out: BRIMParseOutput) -> List[str]:
    assert out.validation_issues == []
    return [tx.type.value for tx in out.transactions]


def _cash(out: BRIMParseOutput) -> Dict[str, Decimal]:
    total: Counter = Counter()
    for tx in out.transactions:
        if tx.cash is not None:
            total[tx.cash.code] += tx.cash.amount
    return dict(total)


def _notices(out: BRIMParseOutput) -> List[Tuple[str, Optional[dict]]]:
    return [(notice.code, notice.context) for notice in out.warnings if notice.code != "row_discarded_quantity"]


def _cases(cases: Tuple[Case, ...]):
    return pytest.mark.parametrize("case", cases, ids=[case.name for case in cases])


not_a_number = pytest.mark.parametrize("text", NOT_A_NUMBER)


@_cases(LISTED + KEPT)
def test_the_untouched_row_is_imported_with_its_charge(tmp_path: Path, case: Case):
    """The presence barrier of every case below: the charge is read, and nothing is said."""
    out = _parse(tmp_path, case, case.row)

    assert _types(out) == [*case.types]
    assert _notices(out) == []


@not_a_number
@_cases(LISTED)
def test_a_row_whose_charge_is_money_of_its_own_is_listed_whole(tmp_path: Path, case: Case, text: str):
    good = _parse(tmp_path, case, case.row, case.row)

    out = _parse(tmp_path, case, case.row, {**case.row, **case.other, case.column: text}, case.row)

    assert _types(out) == [*case.types] * 2, "the row is left out whole, the rows beside it are imported"
    assert_left_out(out, {case.header_line + 2: case.reason}, ROWS_UNREADABLE)
    assert _notices(out) == [(ROWS_UNREADABLE, {"count": 1, "report_issue": True})]
    assert out.extracted_assets == good.extracted_assets, "the security of a row left out is not offered"


@not_a_number
@_cases(KEPT)
def test_a_row_whose_amount_holds_the_charge_is_imported_with_a_notice(tmp_path: Path, case: Case, text: str):
    good = _parse(tmp_path, case, case.row, case.row, case.row)

    out = _parse(tmp_path, case, case.row, {**case.row, case.column: text}, case.row)

    assert _types(out)[: len(case.types) + 1] == [*case.types, case.types[0]], "the row is imported"
    assert _cash(out) == _cash(good), "the cash of the file does not change"
    assert _notices(out) == [(CHARGE_UNREADABLE, {"row": case.header_line + 2})]
    notice = next(notice for notice in out.warnings if notice.code == CHARGE_UNREADABLE)
    assert (notice.severity, notice.evidence) == ("warning", [])


@pytest.mark.parametrize("text", NO_CHARGE)
@_cases(LISTED + KEPT)
def test_a_cell_that_says_no_charge_gives_no_notice(tmp_path: Path, case: Case, text: str):
    out = _parse(tmp_path, case, case.row, {**case.row, case.column: text}, case.row)

    # Not «no notice at all»: Scalable says on its own that an empty tax is one the file does not give.
    assert not {CHARGE_UNREADABLE, ROWS_UNREADABLE, ROWS_NOT_RECOGNIZED} & {code for code, _ in _notices(out)}
    assert out.validation_issues == []


class TestSwissquoteForex:
    """A currency exchange is a pair only without costs, which the file does not say how to read: an unreadable cost is not «no cost»."""

    CASE = Case("swissquote, forex", "broker_swissquote", "swissquote-export.csv", ";", {}, "Costs", ())
    CREDIT = {**SWISSQUOTE, "Order #": "222", "Transaction": "Forex credit", "Symbol": "", "Name": "", "ISIN": "", "Costs": "0.00", "Net Amount": "100.00", "Currency": "EUR"}
    DEBIT = {**CREDIT, "Transaction": "Forex debit", "Net Amount": "-110.00", "Currency": "CHF"}

    def test_the_two_legs_are_a_pair(self, tmp_path: Path):
        out = _parse(tmp_path, self.CASE, self.CREDIT, self.DEBIT)

        assert _types(out) == ["FX_CONVERSION"] * 2
        assert out.warnings == []

    @not_a_number
    def test_an_unreadable_cost_lists_both_legs(self, tmp_path: Path, text: str):
        out = _parse(tmp_path, self.CASE, self.CREDIT, {**self.DEBIT, "Costs": text})

        assert out.transactions == []
        assert_left_out(out, {2: "forex leg not imported: 'Forex credit'", 3: "forex leg not imported: 'Forex debit'"})


class TestTradeRepublicDutchExport:
    """This export's fee and tax are never imported, the row is listed for them: an unreadable one is listed the same way."""

    CASE = Case("traderepublic", "broker_traderepublic", "traderepublic-export.csv", ";", {}, "", ())
    ROW = {"Datum": "2025-04-10", "Transactietype": "Aankoop", "Waarde (netto)": "-200", "Opmerking": "Synthetic ETF", "ISIN": "IE0000000001", "Aantal": "2"}

    @not_a_number
    @pytest.mark.parametrize("column", ["Kosten", "Belasting"])
    def test_an_unreadable_charge_is_listed_as_a_readable_one(self, tmp_path: Path, column: str, text: str):
        readable = _parse(tmp_path, self.CASE, self.ROW, {**self.ROW, column: "1"})
        assert_left_out(readable, {3: "fee/tax columns (Kosten/Belasting) not imported"}, ROWS_NOT_RECOGNIZED)

        out = _parse(tmp_path, self.CASE, self.ROW, {**self.ROW, column: text})

        assert _types(out) == _types(readable) == ["BUY", "BUY"], "the row is imported, as before"
        assert_left_out(out, {3: "fee/tax columns (Kosten/Belasting) not imported"}, ROWS_NOT_RECOGNIZED)


class TestIntesaSnapshot:
    """A holding whose number of shares cannot be read used to disappear from the opening positions without a word."""

    SAMPLE = "intesa-patrimonio.csv"

    def _broken(self, folder: Path, text: str) -> Tuple[BRIMParseOutput, BRIMParseOutput, int, str]:
        """The sample as it is, the sample with ``text`` for the shares of its first holding, that holding's line and ISIN."""
        lines = (SampleDir() / self.SAMPLE).read_text(encoding="utf-8-sig").splitlines()
        header = next(index for index, line in enumerate(lines) if "Numero Quote" in line)
        columns = [cell.strip() for cell in lines[header].split(";")]
        holding = next(index for index in range(header + 1, len(lines)) if lines[index].split(";")[columns.index("Numero Quote")].strip())
        cells = lines[holding].split(";")
        isin = cells[columns.index("ISIN")].strip()
        cells[columns.index("Numero Quote")] = text
        plugin = BRIMProviderRegistry.get_provider_instance("broker_intesa")
        path = folder / self.SAMPLE
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        whole = plugin.parse(path, BROKER_ID)
        path.write_text("\n".join([*lines[:holding], ";".join(cells), *lines[holding + 1 :]]) + "\n", encoding="utf-8")
        return whole, plugin.parse(path, BROKER_ID), holding + 1, isin

    @pytest.mark.parametrize("text", NOT_A_NUMBER)
    def test_a_holding_whose_quantity_is_no_number_is_listed(self, tmp_path: Path, text: str):
        BRIMProviderRegistry.auto_discover()
        whole, out, line, isin = self._broken(tmp_path, text)

        assert len(out.transactions) == len(whole.transactions) - 1, "the other holdings and the cash are seeded"
        assert isin not in {asset.extracted_isin for asset in out.extracted_assets.values()}
        assert_left_out(out, {line: "quantity"}, ROWS_UNREADABLE)

    @pytest.mark.parametrize("text", NO_CHARGE)
    def test_a_holding_of_no_shares_is_no_position(self, tmp_path: Path, text: str):
        """Empty is also the «Var.%» line below the header, which is no holding."""
        BRIMProviderRegistry.auto_discover()
        whole, out, _, _ = self._broken(tmp_path, text)

        assert len(out.transactions) == len(whole.transactions) - 1
        assert out.warnings == []
