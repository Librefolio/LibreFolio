"""
CoinTracking Broker Report Import Plugin.

Parses CoinTracking CSV exports with duplicate ``Cur.`` columns.  Columns are
read by index, not by ``DictReader``.

Supported mappings:
- Trade crypto bought with fiat → BUY; crypto sold for fiat → SELL
- Crypto deposits/withdrawals → ADJUSTMENT quantity +/- (cashless)
- Fiat deposits/withdrawals → DEPOSIT / WITHDRAWAL
- Staking rewards in crypto → REWARD (cashless; the file gives no value, so each row asks for it); in fiat → INTEREST
- Fiat fees → separate FEE transaction

Known limits:
- Crypto-to-crypto trades are left out and listed in a warning because LibreFolio cannot
  express both crypto legs as one valid cash-backed BUY/SELL transaction.
- Crypto-denominated fees are modeled as cashless negative ADJUSTMENT rows when
  possible, with a coded note; invalid/ambiguous fees are skipped.
"""

from __future__ import annotations

import csv
from datetime import date as date_type
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMExtractedAssetInfo, BRIMFieldTodo, BRIMNotice, BRIMParseOutput, BRIMValidationIssue
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as io
from backend.app.services.brim_providers._brim_io import reward_value_todo
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

COL_TYPE = 0
COL_BUY_AMOUNT = 1
COL_BUY_CUR = 2
COL_SELL_AMOUNT = 3
COL_SELL_CUR = 4
COL_FEE_AMOUNT = 5
COL_FEE_CUR = 6
COL_EXCHANGE = 7
COL_GROUP = 8
COL_COMMENT = 9
COL_DATE = 10
COL_TX_ID = 11

EXPECTED_HEADER = ["Type", "Buy", "Cur.", "Sell", "Cur.", "Fee", "Cur.", "Exchange", "Group", "Comment", "Date", "Tx-ID"]


def _parse_cointracking_date(value: str) -> Optional[date_type]:
    """Parse CoinTracking dates in dd.mm.yyyy and ISO datetime formats."""
    return io.read_date(value.strip(), ("%d.%m.%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"))


def _parse_cointracking_number(value: str) -> Optional[Decimal]:
    """Parse CoinTracking decimal numbers."""
    return io.read_decimal(value, comma="groups")


@register_provider(BRIMProviderRegistry)
class CoinTrackingBrokerProvider(BRIMProvider):
    """CoinTracking CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_cointracking"

    @property
    def provider_name(self) -> str:
        return "CoinTracking"

    @property
    def description(self) -> str:
        return "Import transactions from CoinTracking CSV exports. Supports fiat-backed crypto trades, transfers, staking rewards, and fiat fees."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://cointracking.info/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/cointracking/"

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — the fiat fee of a row is linked to that row's booking (project 66, P4).
        # 1.2.0 — a staking reward in crypto is a REWARD whose value the row asks for; its fee stays free (project 79, STK-4b).
        # 1.3.0 — the rows it leaves out are in the shared notices (``RowSkips``), with the invitation to open an issue (beta);
        #   the crypto fee note is coded; the «Summary» lines are gone;
        #   a «NaN» leaves out its row, no longer refuses the file;
        #   SOL is Solana, no longer the old Peruvian sol: its rows are imported, no longer refused.
        return "1.3.0"

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "cointracking"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect CoinTracking format by its exact duplicate-column header."""
        if file_path.suffix.lower() != ".csv":
            return False

        try:
            content = self._read_file_head(file_path, num_lines=2)
            first_line = content.splitlines()[0] if content else ""
            header = next(csv.reader([first_line]))
            return header == EXPECTED_HEADER
        except Exception:
            return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row-variant dispatch (if/elif over tx types), no nested decisions
        """Parse CoinTracking CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str | BRIMNotice] = []
        skips = io.RowSkips()
        validation_issues: List[BRIMValidationIssue] = []
        field_todos: List[BRIMFieldTodo] = []
        extracted_assets_raw: Dict[int, Dict[str, Optional[str]]] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        def get_asset_id(symbol: str) -> int:
            nonlocal next_fake_id
            symbol = io.read_code(symbol)
            if symbol in asset_to_fake_id:
                return asset_to_fake_id[symbol]
            asset_id = next_fake_id
            asset_to_fake_id[symbol] = asset_id
            extracted_assets_raw[asset_id] = {
                "extracted_symbol": symbol,
                "extracted_isin": None,
                "extracted_name": f"{symbol} (Crypto)",
            }
            next_fake_id -= 1
            return asset_id

        def create_fee(row_num: int, tx_date: date_type, fee: Optional[Decimal], fee_cur: str, asset_id: Optional[int], context: str, parent: Optional[TXCreateItem]) -> None:
            """The fee of a row: a fiat FEE linked to the row's booking (``parent``, project 66 P4; an ADJUSTMENT is no
            parent, so the fee of a crypto deposit or withdrawal stays free; a REWARD may have linked charges, but the file never proves
            that a fee belongs to the staking reward, so that fee stays free too), or a crypto fee as an ADJUSTMENT."""
            if fee is None or fee <= 0 or not fee_cur:
                return
            if io.is_money(fee_cur):
                self._create_charge_of(
                    parent,
                    row_num=row_num,
                    transactions=transactions,
                    validation_issues=validation_issues,
                    context=f"Fee: {context}",
                    broker_id=broker_id,
                    asset_id=asset_id,
                    type=TransactionType.FEE,
                    date=tx_date,
                    quantity=Decimal("0"),
                    cash=Currency(code=fee_cur, amount=-fee),
                    description=f"CoinTracking fee: {context}",
                    tags=["import", "cointracking", "fee"],
                )
                return
            fee_asset_id = get_asset_id(fee_cur)
            warnings.append(io.coded("crypto_fee_as_adjustment", f"Row {row_num}: crypto-denominated fee {fee} {fee_cur} modeled as ADJUSTMENT", row=row_num, amount=fee, currency=fee_cur))
            self._create_transaction(
                row_num=row_num,
                transactions=transactions,
                validation_issues=validation_issues,
                context=f"Crypto fee: {context}",
                broker_id=broker_id,
                asset_id=fee_asset_id,
                type=TransactionType.ADJUSTMENT,
                date=tx_date,
                quantity=-fee,
                cash=None,
                description=f"CoinTracking crypto fee: {context}",
                tags=["import", "cointracking", "fee"],
            )

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.reader(f, delimiter=detected_delim)
                header = next(reader, None)
                if header != EXPECTED_HEADER:
                    raise BRIMParseError("Unexpected CoinTracking header", details={"code": "header_mismatch"})
                skips.set_headers(header)

                row_num = 1
                for row in reader:
                    row_num += 1
                    if not row or all(not cell.strip() for cell in row):
                        continue
                    if len(row) <= COL_TX_ID:
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue

                    tx_date = _parse_cointracking_date(row[COL_DATE])
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid date")
                        continue

                    tx_type_raw = row[COL_TYPE].strip()
                    buy_amount = _parse_cointracking_number(row[COL_BUY_AMOUNT])
                    buy_cur = io.read_code(row[COL_BUY_CUR])
                    sell_amount = _parse_cointracking_number(row[COL_SELL_AMOUNT])
                    sell_cur = io.read_code(row[COL_SELL_CUR])
                    fee_amount = _parse_cointracking_number(row[COL_FEE_AMOUNT])
                    fee_cur = io.read_code(row[COL_FEE_CUR])
                    if io.fee_is_unreadable(row[COL_FEE_AMOUNT], fee_amount, row[COL_FEE_CUR], coins=True):
                        skips.unreadable(row_num, row, "invalid fee")
                        continue
                    exchange = row[COL_EXCHANGE].strip()
                    comment = row[COL_COMMENT].strip()
                    context = f"{tx_type_raw}: {exchange}" if exchange else tx_type_raw
                    if comment:
                        context = f"{context} — {comment}"

                    tx_type_lower = tx_type_raw.lower()
                    asset_id = None
                    parent: Optional[TXCreateItem] = None  # the row's booking, which its fee is linked to

                    if tx_type_lower == "trade":
                        if buy_amount is None or sell_amount is None or not buy_cur or not sell_cur:
                            skips.unreadable(row_num, row, "incomplete trade")
                            continue

                        if skips.invalid_symbol(row_num, row, buy_cur) or skips.invalid_symbol(row_num, row, sell_cur):
                            continue
                        buy_is_fiat = io.is_money(buy_cur)
                        sell_is_fiat = io.is_money(sell_cur)
                        if not buy_is_fiat and sell_is_fiat:
                            asset_id = get_asset_id(buy_cur)
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.BUY,
                                date=tx_date,
                                quantity=abs(buy_amount),
                                cash=Currency(code=sell_cur, amount=-abs(sell_amount)),
                                description=f"CoinTracking trade buy {buy_cur} on {exchange}" if exchange else f"CoinTracking trade buy {buy_cur}",
                                tags=["import", "cointracking"],
                            )
                        elif buy_is_fiat and not sell_is_fiat:
                            asset_id = get_asset_id(sell_cur)
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.SELL,
                                date=tx_date,
                                quantity=-abs(sell_amount),
                                cash=Currency(code=buy_cur, amount=abs(buy_amount)),
                                description=f"CoinTracking trade sell {sell_cur} on {exchange}" if exchange else f"CoinTracking trade sell {sell_cur}",
                                tags=["import", "cointracking"],
                            )
                        else:
                            skips.unknown(row_num, row, f"crypto-to-crypto or fiat-to-fiat trade ({buy_cur}/{sell_cur}): not imported yet")
                            continue

                    elif tx_type_lower == "deposit":
                        if buy_amount is None or buy_amount <= 0 or not buy_cur:
                            skips.unreadable(row_num, row, "invalid deposit")
                            continue
                        if skips.invalid_symbol(row_num, row, buy_cur):
                            continue
                        if io.is_money(buy_cur):
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=None,
                                type=TransactionType.DEPOSIT,
                                date=tx_date,
                                quantity=Decimal("0"),
                                cash=Currency(code=buy_cur, amount=abs(buy_amount)),
                                description=f"CoinTracking fiat deposit {buy_cur}",
                                tags=["import", "cointracking"],
                            )
                        else:
                            asset_id = get_asset_id(buy_cur)
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.ADJUSTMENT,
                                date=tx_date,
                                quantity=abs(buy_amount),
                                cash=None,
                                description=f"CoinTracking crypto deposit {buy_cur}",
                                tags=["import", "cointracking"],
                            )

                    elif tx_type_lower == "withdrawal":
                        if sell_amount is None or sell_amount <= 0 or not sell_cur:
                            skips.unreadable(row_num, row, "invalid withdrawal")
                            continue
                        if skips.invalid_symbol(row_num, row, sell_cur):
                            continue
                        if io.is_money(sell_cur):
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=None,
                                type=TransactionType.WITHDRAWAL,
                                date=tx_date,
                                quantity=Decimal("0"),
                                cash=Currency(code=sell_cur, amount=-abs(sell_amount)),
                                description=f"CoinTracking fiat withdrawal {sell_cur}",
                                tags=["import", "cointracking"],
                            )
                        else:
                            asset_id = get_asset_id(sell_cur)
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.ADJUSTMENT,
                                date=tx_date,
                                quantity=-abs(sell_amount),
                                cash=None,
                                description=f"CoinTracking crypto withdrawal {sell_cur}",
                                tags=["import", "cointracking"],
                            )

                    elif tx_type_lower == "staking":
                        if buy_amount is None or buy_amount <= 0 or not buy_cur:
                            skips.unreadable(row_num, row, "invalid staking reward")
                            continue
                        if skips.invalid_symbol(row_num, row, buy_cur):
                            continue
                        if io.is_money(buy_cur):
                            parent = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=None,
                                type=TransactionType.INTEREST,
                                date=tx_date,
                                quantity=Decimal("0"),
                                cash=Currency(code=buy_cur, amount=abs(buy_amount)),
                                description=f"CoinTracking staking interest {buy_cur}",
                                tags=["import", "cointracking"],
                            )
                        else:
                            # A reward in kind (project 79, STK-4b): the file gives no value, so the row asks for it
                            # (decision S4-Q4). A REWARD may have linked charges (IP-7a), but a CoinTracking row never proves that its fee
                            # belongs to the reward: the fee stays a free FEE (decision S4-Q3 (a)).
                            asset_id = get_asset_id(buy_cur)
                            reward = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=context,
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.REWARD,
                                date=tx_date,
                                quantity=abs(buy_amount),
                                cash=None,
                                description=f"CoinTracking staking reward {buy_cur}",
                                tags=["import", "cointracking"],
                            )
                            if reward is not None:
                                field_todos.append(reward_value_todo(len(transactions) - 1, row_num, buy_cur))
                            parent = None

                    else:
                        skips.unknown(row_num, row, f"unknown type: '{tx_type_raw}'")
                        continue

                    create_fee(row_num, tx_date, fee_amount, fee_cur, asset_id, context, parent)

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except BRIMParseError:
            raise
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        extracted_assets_typed: Dict[int, BRIMExtractedAssetInfo] = {
            fake_id: BRIMExtractedAssetInfo(
                extracted_symbol=info.get("extracted_symbol"),
                extracted_isin=info.get("extracted_isin"),
                extracted_name=info.get("extracted_name"),
            )
            for fake_id, info in extracted_assets_raw.items()
        }

        logger.info(
            "CoinTracking file parsed",
            transaction_count=len(transactions),
            warning_count=len(warnings),
            asset_count=len(extracted_assets_typed),
        )

        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets_typed, field_todos=field_todos)
