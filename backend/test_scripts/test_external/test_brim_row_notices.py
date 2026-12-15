"""
Test Suite: the warnings of a BRIM plugin that are NOT a skipped row carry a stable code and their values (``io.coded``)

A free-text warning (``warnings.append("...")``) reaches the wizard as the code ``legacy`` and cannot be translated. A plugin that wraps its
text in ``io.coded(code, message, **context)`` gives the wizard a code (``importWizard.brimNotice.<code>``) and the values to put in the
wording, and keeps the same English text as the fallback.

Lot L10 (developer decision 15/12/2026): a beta plugin leaves a row it cannot import safely out through ``RowSkips`` (one notice per
reason, ``rows_not_recognized`` / ``rows_unreadable``, with a link to open an issue), exactly as the stable plugins do. So ``io.coded`` stays
for the two warnings of Avanza, Bux and Disnat that are not a row left out (lot L11 adds Freetrade and Coinbase, which raise the first only):

- ``no_valid_transactions``: a file level notice, no row, no link;
- ``row_discarded_quantity``: the row IS imported, only a quantity it had is dropped, no link.

Lane K3c G1 (developer decision 15/12/2026): the file level «No valid transactions found in file» of IBKR, Deblock, Fineco, Directa and Trade
Republic (both of its formats) is ``io.coded("no_valid_transactions", ...)`` too (Directa's used to be Italian text, Trade Republic's Transaction
export built a ``legacy`` notice by hand); Trading 212 has no ``io.coded`` call, its three rows left out go through ``RowSkips`` (``ROW_SKIPS_ONLY``).

Two parts:

- A. BEHAVIOUR. Each converted plugin parses a tiny invented file with one row for each of these two situations; the warning has the
  expected ``code``, the exact ``context`` (no ``report_issue``, no ``beta``) and the exact English ``message``. The skipped rows of these
  plugins are tested in ``test_brim_beta_importers.py`` and ``test_brim_row_skips.py``.
- B. GATE over the source of every ``broker_*`` plugin (AST, nothing is run): the code of a call is a string literal, one code has one
  set of context keys and one message template everywhere, the catalogue ``EXPECTED`` below is what the code says, no context key is a
  name the wizard formats as money, a converted plugin has no bare-string warning left (but the ones its ``BARE_ALLOWED`` entry names: Coinbase's
  «had quantity» note describes a row that IS imported, so it stays a plain string), no ``io.coded`` call uses a ``row_`` code other
  than ``row_discarded_quantity`` (a row left out goes through ``RowSkips``), and no ``io.coded`` call passes ``report_issue`` or ``beta``
  (those two keys belong to ``RowSkips`` and to ``parse_file``). The gate is data driven: converting another plugin is a line in
  ``CONVERTED`` (and, for a new code, in ``EXPECTED``).

Every input is written in ``tmp_path`` with invented values. PURE: no server, no database.
"""

from __future__ import annotations

import ast
import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

from backend.app.config import PROJECT_ROOT
from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.registry import BRIMProviderRegistry

PROVIDERS_DIR = PROJECT_ROOT / "backend" / "app" / "services" / "brim_providers"
BROKER_ID = 7
DAY = "2025-04-01"
ISIN = "SE0000000001"

#: The plugins whose warnings all carry a code. A later lot adds its plugin here: the gate then holds for it, and nothing else changes.
#: Lot L11 adds Freetrade and Coinbase (their skipped rows are RowSkips notices, their file-level notice is coded).
#: Lane K3c G1 adds IBKR, Deblock, Fineco, Directa and Trade Republic (their file-level notice is coded).
#: Lane K3c G2 adds Finpension, InvestEngine and Rabobank (their file-level notice is coded, their rows left out are RowSkips notices).
#: Lane K3c G3 adds Relai, Parqet and Schwab (the same; Schwab also codes the dividend it reads as interest).
#: Lane K3c G4 adds Saxo (beta) and Revolut (stable, decision D4: no plain string left, the Invest and the Crypto layout both): their file-level notice is coded, their rows left out are RowSkips notices.
#: Lane K3c G5 adds Crypto.com, CoinTracking and Delta (beta): their file-level notice is coded, their rows left out are RowSkips notices; Crypto.com codes
#: the reward it cannot credit (D5), CoinTracking and Delta the crypto fee they import as an ADJUSTMENT.
CONVERTED = (
    "avanza",
    "bux",
    "disnat",
    "freetrade",
    "coinbase",
    "ibkr",
    "deblock",
    "fineco",
    "directa",
    "traderepublic",
    "finpension",
    "investengine",
    "rabobank",
    "relai",
    "parqet",
    "schwab",
    "saxo",
    "revolut",
    "cryptocom",
    "cointracking",
    "delta",
)

#: Plugins with no ``io.coded`` call (so not in ``CONVERTED``, whose scan test needs coded sites) that must still have no bare-string warning: every
#: row they leave out is a ``RowSkips`` notice (lane K3c G1: Trading 212).
ROW_SKIPS_ONLY = ("trading212",)

#: The bare-string warnings a converted plugin may still raise: a text of its message. Coinbase's «Row N: <type> had quantity=… recorded as cash-only
#: INTEREST …» describes a row that IS imported (like Swissquote's dividend quantity note), so there is nothing to translate into a code or to report.
BARE_ALLOWED: Dict[str, Tuple[str, ...]] = {"coinbase": ("had quantity=",)}

#: The catalogue: code -> (context keys, the English text with ``{key}`` for each context value, plugins that use it today).
#: The text is the fallback the wizard shows when a translation is missing. Written out, never read from the plugins.
EXPECTED: Dict[str, Tuple[frozenset, str, Tuple[str, ...]]] = {
    "no_valid_transactions": (
        frozenset(),
        "No valid transactions found in file",
        ("avanza", "bux", "disnat", "freetrade", "coinbase", "ibkr", "deblock", "fineco", "directa", "traderepublic", "finpension", "investengine", "rabobank", "relai", "parqet", "schwab", "saxo", "revolut", "cryptocom", "cointracking", "delta"),
    ),
    "row_discarded_quantity": (frozenset({"row", "type"}), "Row {row}: discarded quantity for {type}", ("avanza", "bux", "disnat")),
    # Lane K3c G3: Schwab imports the row, as INTEREST: only the way it was read is told (no link, no beta)
    "dividend_without_ticker_as_interest": (frozenset({"row", "name"}), "Row {row}: DIVIDEND '{name}' has no ticker — reclassified as INTEREST", ("schwab",)),
    # Lane K3c G5: the row IS imported (the fee as an ADJUSTMENT of the fee coin); ``amount`` with its ``currency``, so the wizard formats and masks it as money
    "crypto_fee_as_adjustment": (frozenset({"row", "amount", "currency"}), "Row {row}: crypto-denominated fee {amount} {currency} modeled as ADJUSTMENT", ("cointracking", "delta")),
    # Lane K3c G5, decision D5: a Crypto.com reward with a value and no crypto units is NOT imported, and that is not a row to report (the export is read
    # right, there is nothing to credit): the user adds it by hand if real. No link, no beta.
    "reward_without_units": (
        frozenset({"row", "name", "date", "amount", "currency"}),
        "Row {row}: reward '{name}' of {date} worth {amount} {currency} has no crypto amount to credit, not imported. Add it by hand as a Reward if you received it.",
        ("cryptocom",),
    ),
}

#: The wizard formats a context key with one of these names as money, so it must come with a ``currency`` key.
MONEY_KEYS = frozenset({"amount", "cash", "charges", "nominale", "delta", "price", "quantity", "added_quantity"})


# =============================================================================
# A. BEHAVIOUR — the real plugin parses a tiny file
# =============================================================================


@dataclass(frozen=True)
class Layout:
    """How a plugin's file is written: the plugin code, the header, the delimiter and a row the plugin imports without a notice."""

    code: str
    header: Tuple[str, ...]
    delimiter: str
    good: Dict[str, str]
    #: Raw lines written before the header (a broker that puts its account and period above the table).
    preamble: Tuple[str, ...] = ()
    #: The names a row dict uses, one per header column, when the header repeats a name (CoinTracking's three «Cur.»): the row is written by
    #: position under ``header``. Empty: the row dict is keyed by the header itself.
    keys: Tuple[str, ...] = ()


AVANZA = Layout(
    "broker_avanza",
    ("Datum", "Konto", "Typ av transaktion", "Värdepapper/beskrivning", "Antal", "Kurs", "Belopp", "Transaktionsvaluta", "Courtage (SEK)", "Valutakurs", "Instrumentvaluta", "ISIN", "Resultat"),
    ";",
    {"Datum": DAY, "Konto": "Synthetic", "Typ av transaktion": "Insättning", "Värdepapper/beskrivning": "Synthetic movement", "Belopp": "100", "Transaktionsvaluta": "SEK"},
)
BUX = Layout(
    "broker_bux",
    (
        "Transaction Time (CET)",
        "Transaction Category",
        "Transaction Type",
        "Transfer Type",
        "Transaction Amount",
        "Transaction Currency",
        "Cash Balance Amount",
        "Asset Id",
        "Asset Name",
        "Asset Quantity",
        "Asset Price",
        "Asset Currency",
        "Currency Pair",
        "Exchange Rate",
        "Profit And Loss Amount",
        "Profit And Loss Currency",
        "Dividend Currency",
        "Dividend Gross Amount",
        "Dividend Net Amount",
        "Dividend Tax Amount",
        "Transaction Description",
    ),
    ",",
    {"Transaction Time (CET)": f"{DAY} 10:00:00.000000", "Transaction Category": "transfers", "Transaction Type": "SEPA Deposit", "Transaction Amount": "100", "Transaction Currency": "EUR"},
)
DISNAT = Layout(
    "broker_disnat",
    ("Date de transaction", "Date de règlement", "Type de transaction", "Classe d'actif", "Symbole", "Description", "Marché", "Quantité", "Prix", "Devise du prix", "Commission payée", "Montant de l'opération", "Devise du compte"),
    ",",
    {"Date de transaction": DAY, "Date de règlement": DAY, "Type de transaction": "DEPOT", "Description": "Synthetic movement", "Quantité": "0", "Montant de l'opération": "100", "Devise du compte": "CAN"},
)


FREETRADE = Layout(
    "broker_freetrade",
    (
        "Title",
        "Type",
        "Timestamp",
        "Account Currency",
        "Total Amount",
        "Buy / Sell",
        "Ticker",
        "ISIN",
        "Price per Share in Account Currency",
        "Stamp Duty",
        "Quantity",
        "Venue",
        "Order ID",
        "Order Type",
        "Instrument Currency",
        "Total Shares Amount",
        "Price per Share",
        "FX Rate",
        "Base FX Rate",
        "FX Fee (BPS)",
        "FX Fee Amount",
        "Dividend Ex Date",
        "Dividend Pay Date",
        "Dividend Eligible Quantity",
        "Dividend Amount Per Share",
        "Dividend Gross Distribution Amount",
        "Dividend Net Distribution Amount",
        "Dividend Withheld Tax Percentage",
        "Dividend Withheld Tax Amount",
    ),
    ",",
    {"Title": "Synthetic movement", "Type": "TOP_UP", "Timestamp": f"{DAY}T10:00:00.000Z", "Account Currency": "GBP", "Total Amount": "100"},
)
COINBASE = Layout(
    "broker_coinbase",
    ("ID", "Timestamp", "Transaction Type", "Asset", "Quantity Transacted", "Price Currency", "Price at Transaction", "Subtotal", "Total (inclusive of fees and/or spread)", "Fees and/or Spread", "Notes"),
    ",",
    {
        "ID": "synthetic",
        "Timestamp": f"{DAY} 10:00:00 UTC",
        "Transaction Type": "Buy",
        "Asset": "BTC",
        "Quantity Transacted": "0.5",
        "Price Currency": "EUR",
        "Price at Transaction": "€1.00",
        "Total (inclusive of fees and/or spread)": "€70.00",
        "Fees and/or Spread": "€0.00",
    },
)

# Lane K3c G1: five plugins whose file is accepted but may hold no importable row. The values are invented, the header is the broker's.
IBKR = Layout(
    "broker_ibkr",
    ("Buy/Sell", "TradeDate", "ISIN", "Quantity", "TradePrice", "TradeMoney", "CurrencyPrimary", "IBCommission", "IBCommissionCurrency"),
    ",",
    {"Buy/Sell": "BUY", "TradeDate": "20240130", "ISIN": ISIN, "Quantity": "5", "TradePrice": "190", "TradeMoney": "950", "CurrencyPrimary": "USD", "IBCommission": "0", "IBCommissionCurrency": "USD"},
)
DEBLOCK = Layout(
    "broker_deblock",
    (
        "External ID",
        "Transaction Timestamp",
        "Timezone",
        "Transaction Type",
        "Transaction Description",
        "Amount Sent",
        "Currency Sent",
        "Amount Received",
        "Currency Received",
        "Gas Fee Amount",
        "Gas Fee Currency",
        "Processing Fee Amount",
        "Processing Fee Currency",
        "Source Address",
        "Transaction Hash",
    ),
    ",",
    {
        "External ID": "synthetic",
        "Transaction Timestamp": "2026-10-20T09:00:00Z",
        "Timezone": "UTC",
        "Transaction Type": "Trade",
        "Transaction Description": "onramp",
        "Amount Sent": "10.00",
        "Currency Sent": "EUR",
        "Amount Received": "0.0001",
        "Currency Received": "BTC",
    },
)
FINECO = Layout(
    "broker_fineco",
    (
        "Operazione",
        "Data valuta",
        "Descrizione",
        "Titolo",
        "Isin",
        "Segno",
        "Quantita",
        "Divisa",
        "Prezzo",
        "Cambio",
        "Controvalore",
        "Commissioni Fondi Sw/Ingr/Uscita",
        "Commissioni Fondi Banca Corrispondente",
        "Spese Fondi Sgr",
        "Commissioni amministrato",
    ),
    ",",
    {
        "Operazione": "15/01/2024",
        "Data valuta": "17/01/2024",
        "Descrizione": "Compravendita titoli",
        "Titolo": "SYNTHETIC FUND",
        "Isin": ISIN,
        "Segno": "A",
        "Quantita": "5",
        "Divisa": "EUR",
        "Prezzo": "106.30000",
        "Controvalore": "531.50",
    },
    preamble=("Dossier: 123456789,,,,,,,,,,,,,,,", "Intestatario: SYNTHETIC OWNER,,,,,,,,,,,,,,,", ",,,,,,,,,,,,,,,", "Titoli e operazioni,,,,,,,,,,,,,,,", ",,,,,,,,,,,,,,,"),
)
DIRECTA = Layout(
    "broker_directa",
    ("Data operazione", "Data valuta", "Tipo operazione", "Ticker", "Isin", "Protocollo", "Descrizione", "Quantità", "Importo euro", "Importo Divisa", "Divisa", "Riferimento ordine"),
    ",",
    {
        "Data operazione": "27-12-2024",
        "Data valuta": "27-12-2024",
        "Tipo operazione": "Provento etf",
        "Ticker": "SYN",
        "Isin": ISIN,
        "Protocollo": "YYYYYYY",
        "Descrizione": "SYNTHETIC FUND",
        "Quantità": "0",
        "Importo euro": "20.95",
        "Importo Divisa": "0",
        "Divisa": "EUR",
    },
    preamble=(
        "Conto : SYNTHETIC ACCOUNT ,,,,,,,,,,,",
        "Data estrazione : 2-1-2025 11:58:30,,,,,,,,,,,",
        ",,,,,,,,,,,",
        "Tutti i movimenti ordinati per Data Operazione,,,,,,,,,,,",
        "Dal : 01-01-2022,,,,,,,,,,,",
        "al : 01-01-2025,,,,,,,,,,,",
        ",,,,,,,,,,,",
        "Il file include i primi 3000 movimenti,,,,,,,,,,,",
        ",,,,,,,,,,,",
    ),
)
# The older Trade Republic export (``;``). Its Transaction export (``traderepublic-transactions.csv``) is covered apart, below.
TRADEREPUBLIC = Layout(
    "broker_traderepublic",
    ("Datum", "Transactietype", "Waarde (netto)", "Opmerking", "ISIN", "Aantal", "Kosten", "Belasting"),
    ";",
    {"Datum": "2025-02-03", "Transactietype": "Aankoop", "Waarde (netto)": "-10", "Opmerking": "Synthetic fund", "ISIN": "IE00BKX55T58", "Aantal": "1"},
)
# Lane K3c G2: three beta plugins (``;`` Finpension, ``,`` InvestEngine, ``;`` Rabobank), laid out by column name
FINPENSION = Layout(
    "broker_finpension",
    ("Date", "Category", "Asset Name", "ISIN", "Number of Shares", "Asset Currency", "Currency Rate", "Asset Price in CHF", "Cash Flow", "Balance"),
    ";",
    {"Date": "2025-02-03", "Category": "Buy", "Asset Name": "Synthetic fund", "ISIN": ISIN, "Number of Shares": "1.000000", "Asset Currency": "CHF", "Cash Flow": "-10.00"},
)
INVESTENGINE = Layout(
    "broker_investengine",
    ("Security / ISIN", "Transaction Type", "Quantity", "Share Price", "Total Trade Value", "Trade Date/Time", "Settlement Date", "Broker"),
    ",",
    {"Security / ISIN": f"Synthetic fund / ISIN {ISIN}", "Transaction Type": "Buy", "Quantity": "1.5", "Share Price": "£10.00", "Total Trade Value": "£15.00", "Trade Date/Time": "03/02/25 10:00:00", "Settlement Date": "05/02/25", "Broker": "None"},
)
RABOBANK = Layout(
    "broker_rabobank",
    ("Portefeuille", "Naam", "Datum", "Type mutatie", "Valuta mutatie", "Volume", "Koers", "Valuta koers", "Valuta kosten €", "Waarde", "Bedrag", "Isin code", "Tijd", "Beurs"),
    ";",
    {"Portefeuille": "12345678", "Naam": "Synthetic fund", "Datum": "03-02-2025", "Type mutatie": "Koop Fondsen", "Valuta mutatie": "EUR", "Volume": "1,5", "Koers": "10,00", "Valuta koers": "EUR", "Waarde": "15,00", "Bedrag": "-15,00", "Isin code": ISIN},
)
# Lane K3c G3: three beta plugins (``,`` Relai, ``;`` Parqet, ``,`` Schwab), laid out by column name
RELAI = Layout(
    "broker_relai",
    ("Date", "Transaction Type", "BTC Amount", "BTC Price", "Currency Pair", "Fiat Amount (excl. fees)", "Fiat Currency", "Fee", "Fee Currency", "Destination", "Operation ID", "Counterparty"),
    ",",
    {
        "Date": "2025-04-01T10:00:00Z",
        "Transaction Type": "Buy",
        "BTC Amount": "0.001",
        "BTC Price": "50000",
        "Currency Pair": "BTC/EUR",
        "Fiat Amount (excl. fees)": "50.00",
        "Fiat Currency": "EUR",
        "Fee": "0.00",
        "Fee Currency": "EUR",
        "Operation ID": "synthetic1",
    },
)
PARQET = Layout(
    "broker_parqet",
    (
        "datetime",
        "date",
        "time",
        "price",
        "shares",
        "amount",
        "tax",
        "fee",
        "realizedgains",
        "type",
        "broker",
        "assettype",
        "identifier",
        "wkn",
        "originalcurrency",
        "currency",
        "fxrate",
        "holding",
        "holdingname",
        "holdingnickname",
        "exchange",
        "avgholdingperiod",
    ),
    ";",
    {
        "datetime": "2025-04-01T07:00:00.000Z",
        "date": "01.04.2025",
        "time": "09:00:00",
        "price": "10,00",
        "shares": "1",
        "amount": "10",
        "tax": "0",
        "fee": "0",
        "type": "Buy",
        "broker": "synthetic",
        "assettype": "Security",
        "identifier": ISIN,
        "currency": "EUR",
        "holdingname": "Synthetic fund",
    },
)
SCHWAB = Layout(
    "broker_schwab",
    ("Date", "Action", "Symbol", "Description", "Quantity", "Price", "Fees & Comm", "Amount"),
    ",",
    {"Date": "04/01/2025", "Action": "Buy", "Symbol": "SYN", "Description": "Synthetic fund", "Quantity": "1", "Price": "$10.00", "Amount": "-$10.00"},
)
# Lane K3c G4: Saxo (``,``, beta) and Revolut (``,``, stable; its Invest layout, the Crypto layout is covered by test_brim_row_skips.py), laid out by column name
SAXO = Layout(
    "broker_saxo",
    ("Client ID", "Trade Date", "Value Date", "Type", "Instrument", "Instrument ISIN", "Instrument currency", "Exchange Description", "Instrument Symbol", "Event", "Amount", "Order ID", "Conversion Rate"),
    ",",
    {
        "Trade Date": "02-Apr-2025",
        "Value Date": "04-Apr-2025",
        "Type": "Trade",
        "Instrument": "Synthetic ETF",
        "Instrument ISIN": ISIN,
        "Instrument currency": "EUR",
        "Exchange Description": "Euronext Amsterdam",
        "Instrument Symbol": "SYNT:xams",
        "Event": "Buy 2 @ 10.00 EUR",
        "Amount": "-20.00",
        "Conversion Rate": "1",
    },
)
REVOLUT = Layout(
    "broker_revolut",
    ("Date", "Ticker", "Type", "Quantity", "Price per share", "Total Amount", "Currency", "FX Rate"),
    ",",
    {"Date": "2024-01-15T10:00:00.000Z", "Ticker": "AAPL", "Type": "BUY - MARKET", "Quantity": "1", "Price per share": "$100.00", "Total Amount": "$100.00", "Currency": "USD", "FX Rate": "1.0"},
)
# Lane K3c G5: three beta crypto plugins (``,`` each). CoinTracking's header repeats «Cur.» (buy, sell and fee currency), so its rows name them apart in ``keys``.
CRYPTOCOM = Layout(
    "broker_cryptocom",
    ("Timestamp (UTC)", "Transaction Description", "Currency", "Amount", "To Currency", "To Amount", "Native Currency", "Native Amount", "Native Amount (in USD)", "Transaction Kind", "Transaction Hash"),
    ",",
    {"Timestamp (UTC)": f"{DAY} 10:00:00", "Transaction Description": "Synthetic buy", "Currency": "BTC", "Amount": "0.001", "Native Currency": "EUR", "Native Amount": "50.00", "Transaction Kind": "crypto_purchase"},
)
COINTRACKING = Layout(
    "broker_cointracking",
    ("Type", "Buy", "Cur.", "Sell", "Cur.", "Fee", "Cur.", "Exchange", "Group", "Comment", "Date", "Tx-ID"),
    ",",
    {"Type": "Trade", "Buy": "0.001", "Buy Cur.": "BTC", "Sell": "50.00", "Sell Cur.": "EUR", "Exchange": "Kraken", "Date": f"{DAY} 10:00:00"},
    keys=("Type", "Buy", "Buy Cur.", "Sell", "Sell Cur.", "Fee", "Fee Cur.", "Exchange", "Group", "Comment", "Date", "Tx-ID"),
)
DELTA = Layout(
    "broker_delta",
    ("Date", "Way", "Base amount", "Base currency (name)", "Base type", "Quote amount", "Quote currency", "Exchange", "Sent/Received from", "Sent to", "Fee amount", "Fee currency (name)", "Broker", "Notes"),
    ",",
    {"Date": f"{DAY} 15:00:00-04:00", "Way": "BUY", "Base amount": "1", "Base currency (name)": "AAPL", "Base type": "STOCK", "Quote amount": "100", "Quote currency": "USD", "Exchange": "Nasdaq", "Notes": "Synthetic buy"},
)


def _write(folder: Path, layout: Layout, *rows: Dict[str, str]) -> Path:
    path = folder / f"{layout.code}.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        for line in layout.preamble:
            handle.write(line + "\n")
        if layout.keys:
            assert len(layout.keys) == len(layout.header), f"{layout.code}: one key per header column"
            positional = csv.writer(handle, delimiter=layout.delimiter)
            positional.writerow(layout.header)
            positional.writerows([row.get(key, "") for key in layout.keys] for row in rows)
            return path
        writer = csv.DictWriter(handle, fieldnames=list(layout.header), delimiter=layout.delimiter)
        writer.writeheader()
        writer.writerows({column: row.get(column, "") for column in layout.header} for row in rows)
    return path


def _parse(layout: Layout, path: Path) -> BRIMParseOutput:
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(layout.code)
    assert plugin is not None, f"no BRIM plugin is registered as {layout.code}"
    return plugin.parse(path, BROKER_ID)


# A row that triggers a notice, written as the changes to the plugin's ``good`` row. It is the second data row of its file, so the
# plugin's own counter (the header is row 1) calls it row 3: that is the ``row`` of every context below.
BAD_ROW = 3

#: layout -> {code: (changes to the good row, expected context, expected message)}. ``None`` changes = a file with a header and no row.
SITUATIONS: Dict[str, Tuple[Layout, Dict[str, Tuple[Optional[Dict[str, str]], Optional[Dict[str, Any]], str]]]] = {
    "avanza": (
        AVANZA,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "row_discarded_quantity": (
                {"Typ av transaktion": "Utdelning", "Antal": "5", "ISIN": ISIN},
                {"row": BAD_ROW, "type": "DIVIDEND"},
                "Row 3: discarded quantity for DIVIDEND",
            ),
        },
    ),
    "bux": (
        BUX,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "row_discarded_quantity": (
                {
                    "Transaction Category": "dividends",
                    "Transaction Type": "Cash Dividend",
                    "Asset Id": ISIN,
                    "Asset Name": "Synthetic security",
                    "Asset Quantity": "5",
                    "Dividend Currency": "EUR",
                    "Dividend Net Amount": "8.50",
                },
                {"row": BAD_ROW, "type": "DIVIDEND"},
                "Row 3: discarded quantity for DIVIDEND",
            ),
        },
    ),
    "disnat": (
        DISNAT,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "row_discarded_quantity": (
                {"Type de transaction": "DIVIDENDE SOCIÉTÉ FIDUCIE", "Symbole": "SYN", "Quantité": "5"},
                {"row": BAD_ROW, "type": "DIVIDEND"},
                "Row 3: discarded quantity for DIVIDEND",
            ),
        },
    ),
    # Lot L11: their rows left out are RowSkips notices (test_brim_beta_importers.py), and nothing they import drops a quantity, so the file-level notice is their only coded one
    "freetrade": (FREETRADE, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "coinbase": (COINBASE, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    # Lane K3c G1: a file the plugin accepts with no importable row says so with the shared code (Directa's text used to be Italian)
    "ibkr": (IBKR, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "deblock": (DEBLOCK, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "fineco": (FINECO, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "directa": (DIRECTA, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "traderepublic": (TRADEREPUBLIC, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    # Lane K3c G2: the three beta plugins; their rows left out are RowSkips notices (test_brim_row_skips.py)
    "finpension": (FINPENSION, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "investengine": (INVESTENGINE, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "rabobank": (RABOBANK, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    # Lane K3c G3: Relai and Parqet leave rows out through RowSkips (test_brim_row_skips.py); Schwab also tells a dividend it reads as interest (a row it imports)
    "relai": (RELAI, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "parqet": (PARQET, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    # Lane K3c G4: Saxo and Revolut leave rows out through RowSkips (test_brim_row_skips.py, test_brim_beta_importers.py, test_brim_revolut.py); only the file-level notice is coded
    "saxo": (SAXO, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "revolut": (REVOLUT, {"no_valid_transactions": (None, None, "No valid transactions found in file")}),
    "schwab": (
        SCHWAB,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "dividend_without_ticker_as_interest": (
                {"Action": "Cash Dividend", "Symbol": "", "Quantity": "", "Price": "", "Amount": "$10.00"},
                {"row": BAD_ROW, "name": "Synthetic fund"},
                "Row 3: DIVIDEND 'Synthetic fund' has no ticker — reclassified as INTEREST",
            ),
        },
    ),
    # Lane K3c G5: their rows left out are RowSkips notices (test_brim_row_skips.py, test_brim_delta.py). The coded warnings below are not a row to report:
    # the crypto fee IS imported (an ADJUSTMENT); the reward with a value and no crypto units has nothing to credit (D5), the user adds it by hand
    "cryptocom": (
        CRYPTOCOM,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "reward_without_units": (
                {"Transaction Description": "Synthetic cashback", "Currency": "", "Amount": "", "Native Amount": "1.50", "Transaction Kind": "referral_card_cashback"},
                {"row": BAD_ROW, "name": "Synthetic cashback", "date": DAY, "amount": "1.50", "currency": "EUR"},
                f"Row 3: reward 'Synthetic cashback' of {DAY} worth 1.50 EUR has no crypto amount to credit, not imported. Add it by hand as a Reward if you received it.",
            ),
        },
    ),
    "cointracking": (
        COINTRACKING,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "crypto_fee_as_adjustment": (
                {"Fee": "0.0001", "Fee Cur.": "BTC"},
                {"row": BAD_ROW, "amount": "0.0001", "currency": "BTC"},
                "Row 3: crypto-denominated fee 0.0001 BTC modeled as ADJUSTMENT",
            ),
        },
    ),
    "delta": (
        DELTA,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "crypto_fee_as_adjustment": (
                {"Fee amount": "0.001", "Fee currency (name)": "DOT (Polkadot)"},
                {"row": BAD_ROW, "amount": "0.001", "currency": "DOT"},
                "Row 3: crypto-denominated fee 0.001 DOT modeled as ADJUSTMENT",
            ),
        },
    ),
}

CASES = [pytest.param(plugin, code, id=f"{plugin}-{code}") for plugin, (_, situations) in SITUATIONS.items() for code in situations]


@pytest.mark.parametrize("plugin, code", CASES)
def test_a_coded_situation_gives_a_coded_warning(tmp_path: Path, plugin: str, code: str):
    layout, situations = SITUATIONS[plugin]
    changes, context, message = situations[code]
    rows = [] if changes is None else [layout.good, {**layout.good, **changes}]

    out = _parse(layout, _write(tmp_path, layout, *rows))

    # The file is the test's own: its one situation is the only notice it can give.
    assert [(w.code, w.severity) for w in out.warnings] == [(code, "warning")]
    notice = out.warnings[0]
    assert notice.context == context  # exact: no ``count``, no ``report_issue`` (a link to GitHub), no ``beta``
    assert notice.evidence == []
    assert notice.message == message
    assert notice.code != "legacy"


def test_the_good_row_alone_gives_no_notice(tmp_path: Path):
    """The baseline of every case above: the row they change is quiet."""
    for layout, _ in SITUATIONS.values():
        out = _parse(layout, _write(tmp_path, layout, layout.good))

        assert out.warnings == [], layout.code
        assert len(out.transactions) == 1, layout.code


def test_the_trade_republic_transaction_export_gives_the_same_coded_notice(tmp_path: Path):
    """Trade Republic's second format (``_transactions_export.py``, a header with no row) used to build a ``legacy`` notice by hand."""
    header = (PROVIDERS_DIR / "broker_traderepublic" / "sample_reports" / "traderepublic-transactions.csv").read_text(encoding="utf-8").splitlines()[0]
    path = tmp_path / "traderepublic-transactions.csv"
    path.write_text(header + "\n", encoding="utf-8")

    out = _parse(TRADEREPUBLIC, path)

    assert [(w.code, w.severity, w.context, w.message) for w in out.warnings] == [("no_valid_transactions", "warning", None, "No valid transactions found in file")]
    assert out.transactions == []


def test_every_catalogue_code_of_a_converted_plugin_has_a_behaviour_case():
    """The table above and ``EXPECTED`` say the same: nothing in the catalogue is untested for a plugin that uses it."""
    for code, (_, _, plugins) in EXPECTED.items():
        for plugin in plugins:
            assert code in SITUATIONS[plugin][1], f"{plugin} uses {code} and has no behaviour case"
    for plugin, (_, situations) in SITUATIONS.items():
        for code in situations:
            assert plugin in EXPECTED[code][2], f"{plugin} has a case for {code}, the catalogue does not list it"


# =============================================================================
# B. GATE — the source of every broker plugin
# =============================================================================


@dataclass(frozen=True)
class Site:
    """One ``coded(...)`` call: where it is, its code, its context keys and its message template (placeholders written ``{}``)."""

    plugin: str
    where: str
    code: Optional[str]
    keys: frozenset
    template: Optional[str]
    problems: Tuple[str, ...]


def _is_coded_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Attribute) and func.attr == "coded") or (isinstance(func, ast.Name) and func.id == "coded")


def _template(node: ast.AST) -> Optional[str]:
    """The message as a template: a plain string as is, an f-string with each placeholder replaced by ``{}``; anything else is None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value if isinstance(part, ast.Constant) else "{}" for part in node.values)
    return None


def scan_sites(source: str, plugin: str, filename: str) -> List[Site]:
    sites = []
    for node in ast.walk(ast.parse(source)):
        if not _is_coded_call(node):
            continue
        problems: List[str] = []
        where = f"{filename}:{node.lineno}"
        first = node.args[0] if node.args else None
        code = first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else None
        if code is None:
            problems.append("the first argument (the code) is not a string literal")
        message = node.args[1] if len(node.args) > 1 else next((kw.value for kw in node.keywords if kw.arg == "message"), None)
        template = _template(message) if message is not None else None
        if template is None:
            problems.append("the message is not a string literal or an f-string")
        if len(node.args) > 2:
            problems.append("the context is passed by position, it must be keywords")
        if any(kw.arg is None for kw in node.keywords):
            problems.append("the context is a ** expansion: its keys cannot be read")
        keys = frozenset(kw.arg for kw in node.keywords if kw.arg not in (None, "message"))
        sites.append(Site(plugin, where, code, keys, template, tuple(problems)))
    return sites


def bare_warnings(source: str, filename: str) -> List[str]:
    """The ``warnings.append(...)`` calls whose argument is a string literal or an f-string (they reach the wizard as ``legacy``)."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("append", "extend")):
            continue
        target = node.func.value
        if not ((isinstance(target, ast.Name) and target.id == "warnings") or (isinstance(target, ast.Attribute) and target.attr == "warnings")):
            continue
        for arg in node.args:
            items = arg.elts if isinstance(arg, (ast.List, ast.Tuple)) else [arg]
            if any(isinstance(item, ast.JoinedStr) or (isinstance(item, ast.Constant) and isinstance(item.value, str)) for item in items):
                found.append(f"{filename}:{node.lineno}")
    return found


def _plugin_files() -> List[Tuple[str, Path]]:
    files = [(folder.name.removeprefix("broker_"), path) for folder in sorted(PROVIDERS_DIR.glob("broker_*")) if folder.is_dir() for path in sorted(folder.rglob("*.py"))]
    assert len(files) > 20, f"the scan found {len(files)} plugin files under {PROVIDERS_DIR}: the folder moved?"
    return files


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _all_sites() -> List[Site]:
    return [site for plugin, path in _plugin_files() for site in scan_sites(_read(path), plugin, str(path.relative_to(PROJECT_ROOT)))]


def _normalised(text: str) -> str:
    """An EXPECTED text with its ``{key}`` placeholders as ``{}``, the form ``_template`` gives."""
    return re.sub(r"\{\w+\}", "{}", text)


def test_the_scan_sees_the_converted_plugins():
    """A scan that finds nothing proves nothing: each converted plugin has its sites, every code of ``EXPECTED`` is used."""
    sites = _all_sites()
    seen = {site.plugin for site in sites}
    assert set(CONVERTED) <= seen, f"no io.coded call found in: {sorted(set(CONVERTED) - seen)}"
    used = {site.code for site in sites}
    assert set(EXPECTED) <= used, f"in the catalogue, in no plugin: {sorted(set(EXPECTED) - used)}"


def test_every_call_is_readable():
    """(i) The code is a string literal (and the message a literal or an f-string, the context keywords): the gate below can read it."""
    bad = [f"{site.where}: {problem}" for site in _all_sites() for problem in site.problems]
    assert bad == []


def test_one_code_has_one_set_of_context_keys():
    """(ii) The wizard writes one translation per code and names its keys: every site of a code passes the same keys."""
    keys_by_code: Dict[str, Dict[frozenset, List[str]]] = {}
    for site in _all_sites():
        if site.code is not None:
            keys_by_code.setdefault(site.code, {}).setdefault(site.keys, []).append(f"{site.plugin} ({site.where})")
    split = {code: {tuple(sorted(keys)): where for keys, where in variants.items()} for code, variants in keys_by_code.items() if len(variants) > 1}
    assert split == {}


def test_one_code_has_one_message_template():
    """(iii) One code, one wording: the fallback text of a code is the same in every plugin that raises it."""
    templates_by_code: Dict[str, Dict[Optional[str], List[str]]] = {}
    for site in _all_sites():
        if site.code is not None:
            templates_by_code.setdefault(site.code, {}).setdefault(site.template, []).append(f"{site.plugin} ({site.where})")
    split = {code: variants for code, variants in templates_by_code.items() if len(variants) > 1}
    assert split == {}


@pytest.mark.parametrize("code", sorted(EXPECTED))
def test_the_code_says_what_the_catalogue_says(code: str):
    """(iii) The catalogue is the contract with the wizard's translations: its keys and its English text are what every site has."""
    keys, text, plugins = EXPECTED[code]
    sites = [site for site in _all_sites() if site.code == code]

    assert {site.keys for site in sites} == {keys}
    assert {site.template for site in sites} == {_normalised(text)}
    assert set(plugins) <= {site.plugin for site in sites}, "a plugin the catalogue lists does not raise this code"
    # The placeholders of the text are the keys of the context: nothing is interpolated that the translation cannot name.
    assert set(re.findall(r"\{(\w+)\}", text)) <= keys


def test_no_context_key_is_read_as_money_without_a_currency():
    """(iv) The wizard formats ``amount``, ``price``, ``quantity``... as money: a bare number under such a name needs its ``currency``."""
    bad = [f"{site.plugin} ({site.where}): {sorted(site.keys & MONEY_KEYS)}" for site in _all_sites() if site.keys & MONEY_KEYS and "currency" not in site.keys]
    assert bad == []


def bare_warning_texts(source: str, filename: str) -> List[Tuple[str, str]]:
    """Like ``bare_warnings``, with the text: ``(location, the string or f-string of the warning, placeholders written ``{}``)``."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("append", "extend")):
            continue
        target = node.func.value
        if not ((isinstance(target, ast.Name) and target.id == "warnings") or (isinstance(target, ast.Attribute) and target.attr == "warnings")):
            continue
        for arg in node.args:
            for item in arg.elts if isinstance(arg, (ast.List, ast.Tuple)) else [arg]:
                text = _template(item)
                if text is not None:
                    found.append((f"{filename}:{node.lineno}", text))
    return found


def unexpected_bare_warnings(source: str, filename: str, allowed: Tuple[str, ...]) -> List[str]:
    """The bare-string warnings of ``source`` whose text holds none of the ``allowed`` pieces."""
    return [f"{location}: {text!r}" for location, text in bare_warning_texts(source, filename) if not any(piece in text for piece in allowed)]


@pytest.mark.parametrize("plugin", CONVERTED + ROW_SKIPS_ONLY)
def test_a_converted_plugin_has_no_bare_warning_left(plugin: str):
    """(v) Every warning of a converted plugin is ``io.coded(...)`` (or a notice built elsewhere): a plain string would be ``legacy``. The only plain
    strings are the ones ``BARE_ALLOWED`` names (a note about a row that IS imported)."""
    paths = [path for name, path in _plugin_files() if name == plugin]
    assert paths, f"presence barrier: no source file of {plugin}"
    bare = [line for path in paths for line in unexpected_bare_warnings(_read(path), str(path.relative_to(PROJECT_ROOT)), BARE_ALLOWED.get(plugin, ()))]
    assert bare == []


def forbidden_coded_calls(sites: List[Site]) -> List[str]:
    """The ``io.coded`` calls the lot L10 rules forbid: a ``row_`` code other than ``row_discarded_quantity``, or a ``report_issue`` / ``beta`` key."""
    found = []
    for site in sites:
        if site.code is not None and site.code.startswith("row_") and site.code != "row_discarded_quantity":
            found.append(f"{site.plugin} ({site.where}): the code {site.code!r} is a row left out: use RowSkips")
        if site.keys & {"report_issue", "beta"}:
            found.append(f"{site.plugin} ({site.where}): io.coded passes {sorted(site.keys & {'report_issue', 'beta'})}: those belong to RowSkips and parse_file")
    return found


def test_no_io_coded_call_reports_a_row_left_out_or_sets_the_issue_flags():
    """(vi) Lot L10: a row a plugin leaves out goes through ``RowSkips`` (grouped, with the link to open an issue). ``io.coded`` keeps ``row_discarded_quantity``
    (the row is imported) and the file level codes; and it never passes ``report_issue`` (the link) or ``beta`` (set by ``parse_file`` from ``is_beta``)."""
    assert forbidden_coded_calls(_all_sites()) == []


# --- The gate has teeth: it reads source it is given, so it is tried on invented source --------------------------------------------------

BAD_SOURCE = """
def parse():
    warnings.append(f"Row {n}: invalid date, skipping")
    warnings.append("plain text")
    warnings.extend(["a", io.coded("ok", "fine")])
    self.warnings.append(io.coded(code_name, "x", row=n))
    warnings.append(io.coded("c1", "Row {n}", row=n, amount=3))
    warnings.append(io.coded("c2", "m", **extra))
    warnings.append(io.coded("c3", message_var))
"""
GOOD_SOURCE = """
def parse():
    warnings.append(io.coded("c1", f"Row {n}: {kind} left", row=n, type=kind))
    warnings.append(io.coded("c2", "No rows"))
    warnings.append(BRIMNotice(severity="info", code="x", message="m"))
"""


def test_the_scanner_finds_what_the_gate_forbids():
    sites = scan_sites(BAD_SOURCE, "invented", "invented.py")
    problems = {site.where.split(":")[1]: site.problems for site in sites if site.problems}

    assert len(problems) == 3  # a code that is not a literal, a ** expansion, a message that is not a literal
    assert any("not a string literal" in p for ps in problems.values() for p in ps)
    assert any("** expansion" in p for ps in problems.values() for p in ps)
    assert [site for site in sites if site.keys & MONEY_KEYS and "currency" not in site.keys]
    assert len(bare_warnings(BAD_SOURCE, "invented.py")) == 3  # the f-string, the string, the list holding a string


def test_the_bare_warning_gate_lets_an_allowed_note_pass_and_nothing_else():
    source = """
def parse():
    warnings.append(f"Row {n}: {kind} had quantity={q} {asset} — recorded as cash-only INTEREST")
    warnings.append(f"Row {n}: invalid date, skipping")
    warnings.append("No valid transactions found in file")
    warnings.append(io.coded("c", "m"))
"""
    texts = [text for _, text in bare_warning_texts(source, "invented.py")]
    assert texts == ["Row {}: {} had quantity={} {} — recorded as cash-only INTEREST", "Row {}: invalid date, skipping", "No valid transactions found in file"]

    unexpected = unexpected_bare_warnings(source, "invented.py", ("had quantity=",))
    assert len(unexpected) == 2 and not any("had quantity" in line for line in unexpected)
    assert len(unexpected_bare_warnings(source, "invented.py", ())) == 3


def test_the_scanner_lets_good_source_pass():
    sites = scan_sites(GOOD_SOURCE, "invented", "invented.py")

    assert [(site.code, site.keys, site.template, site.problems) for site in sites] == [
        ("c1", frozenset({"row", "type"}), "Row {}: {} left", ()),
        ("c2", frozenset(), "No rows", ()),
    ]
    assert bare_warnings(GOOD_SOURCE, "invented.py") == []


FORBIDDEN_SOURCE = """
def parse():
    warnings.append(io.coded("row_unknown_type", f"Row {n}: unknown type", row=n))
    warnings.append(io.coded("row_requires_asset_symbol", "m", row=n, type=kind))
    warnings.append(io.coded("something_else", "m", count=2, report_issue=True))
    warnings.append(io.coded("something_else", "m", beta=True))
    warnings.append(io.coded("row_discarded_quantity", f"Row {n}: discarded quantity for {kind}", row=n, type=kind))
    warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))
"""


def test_the_gate_finds_a_row_code_and_the_issue_flags_in_invented_source():
    found = forbidden_coded_calls(scan_sites(FORBIDDEN_SOURCE, "invented", "invented.py"))

    assert len(found) == 4
    assert sum("is a row left out" in line for line in found) == 2
    assert sum("report_issue" in line for line in found) == 1
    assert sum("'beta'" in line for line in found) == 1


def test_the_gate_lets_row_discarded_quantity_and_a_file_level_code_pass():
    assert forbidden_coded_calls(scan_sites(GOOD_SOURCE, "invented", "invented.py")) == []
    assert forbidden_coded_calls([site for site in scan_sites(FORBIDDEN_SOURCE, "invented", "invented.py") if site.code in ("row_discarded_quantity", "no_valid_transactions")]) == []
