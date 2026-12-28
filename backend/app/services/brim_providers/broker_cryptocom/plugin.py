"""
Crypto.com Broker Report Import Plugin.

Best-effort parser for Crypto.com CSV exports. The export mixes purchases,
internal transfers, swaps, card operations, lockups, and rewards in one format.
This plugin stays conservative: it imports only clearly classifiable buys,
sells, and crypto/cash rewards. A transfer between the App wallet and the
Exchange and a lock/unlock row move the user's own coins inside Crypto.com: they
are left out in silence, with a log line. Swaps, exchanges, deposits, card
top-ups and unknown kinds are left out and listed in one warning (D3).

A reward paid in a crypto asset (staking, earn interest, card cashback) is a
REWARD: units with no cash, valued on receipt at Native Amount ÷ Amount in the
Native Currency (project 79, STK-4a). A reward paid in fiat is cash INTEREST. A
reward with no crypto units to credit is not imported: a coded warning names it (D5).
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
from backend.app.services.brim_providers._brim_io import reward_unit_value, reward_value_todo
from backend.app.services.platform.provider_registry import register_provider

logger = structlog.get_logger(__name__)

COL_TIMESTAMP = "Timestamp (UTC)"
COL_DESCRIPTION = "Transaction Description"
COL_CURRENCY = "Currency"
COL_AMOUNT = "Amount"
COL_NATIVE_CURRENCY = "Native Currency"
COL_NATIVE_AMOUNT = "Native Amount"
COL_KIND = "Transaction Kind"
COL_HASH = "Transaction Hash"

#: The cells a row must reach: one that ends before any of them (a «Total» line, a cut file) is listed. The hash,
#: the last column, only adds to the description.
READ_COLUMNS = (COL_TIMESTAMP, COL_CURRENCY, COL_AMOUNT, COL_NATIVE_CURRENCY, COL_NATIVE_AMOUNT, COL_KIND)

BUY_KINDS = {"viban_purchase", "crypto_purchase"}
SELL_KINDS = {"viban_sell", "crypto_sell", "crypto_sale"}
# The user's own coins moving inside Crypto.com (App wallet <-> Exchange, lock and unlock): no economic effect, so they are left
# out in silence with a log line (D3, 15/12/2026). A transfer with a side outside Crypto.com is not here: it is an unknown row.
INTERNAL_TRANSFER_KINDS = {"crypto_to_exchange_transfer", "exchange_to_crypto_transfer"}
# Lock and unlock of the user's own coins (a card tier, a staking lock): named one by one, so a new lockup kind (a penalty, a fee)
# is never dropped in silence but listed as unknown.
LOCKUP_KINDS = {"lockup_lock", "lockup_unlock", "lockup_upgrade", "finance.lockup.dpos_lock.crypto_wallet", "finance.lockup.dpos_unlock.crypto_wallet"}
# Kinds the plugin knows but does not import yet: each one moves value (a swap, an exchange, a deposit, a card top-up), so it is
# listed in the shared warning with the link to open an issue, never dropped in silence (D3).
NOT_IMPORTED_YET_KIND_PARTS = ["crypto_wallet_swap_", "crypto_exchange", "crypto_deposit", "card_top_up"]
REWARD_KIND_PARTS = ["reward", "interest", "cashback"]


def _parse_cryptocom_datetime(value: str) -> Optional[date_type]:
    """Parse Crypto.com UTC timestamp."""
    return io.read_date(value.strip(), ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"))


@register_provider(BRIMProviderRegistry)
class CryptoComBrokerProvider(BRIMProvider):
    """Crypto.com CSV export import plugin."""

    @property
    def provider_code(self) -> str:
        return "broker_cryptocom"

    @property
    def provider_name(self) -> str:
        return "Crypto.com"

    @property
    def description(self) -> str:
        return "Best-effort Crypto.com CSV import. Imports clear buys, sells, and rewards; leaves out internal transfers and lockups, and lists swaps and other rows in a warning."

    @property
    def supported_extensions(self) -> List[str]:
        return [".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def plugin_version(self) -> str:
        # 1.1.0 — a reward in a crypto asset is a REWARD at its Native Amount; a reward with no crypto units is no longer
        # cash INTEREST but a warning (project 79, STK-4a).
        # 1.1.1 — the rows it leaves out are in the shared notices (``RowSkips``), with the invitation to open an issue (beta);
        #   internal transfers and lockups are left out in silence (D3); the reward without units is a coded warning (D5);
        #   SOL is Solana, no longer the old Peruvian sol: its rows are imported, no longer left out or refused.
        # 1.1.1, also — a row in a currency code that does not exist is listed, no longer the reason the whole file is refused.
        # 1.1.1, also — so is a row that ends too early.
        return "1.1.1"

    @property
    def icon_url(self) -> str:
        return "https://crypto.com/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/cryptocom/"

    @property
    def is_beta(self) -> bool:
        """🧪 Beta: built from sample files, with no user behind it. The parse adds ``beta`` to the notices that invite a report."""
        return True

    def can_parse(self, file_path: Path) -> bool:
        """Detect Crypto.com format by distinctive headers."""
        return io.first_line_has(file_path, ("timestamp (utc)", "transaction description", "native currency", "transaction kind"))

    @staticmethod
    def _internal_reason(kind: str) -> Optional[str]:
        """The reason a row moves the user's own coins inside Crypto.com, or None."""
        if kind in INTERNAL_TRANSFER_KINDS:
            return "internal_transfer"
        if kind in LOCKUP_KINDS:  # a lockup swap (e.g. MCO -> CRO) changes the coin: not here, so it is unknown
            return "lockup"
        return None

    @staticmethod
    def _is_reward_kind(kind: str) -> bool:
        return kind == "crypto_earn_interest_paid" or any(part in kind for part in REWARD_KIND_PARTS)

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:  # noqa: C901 — flat row-variant dispatch (if/elif over tx kinds), no nested decisions
        """Parse Crypto.com CSV export file."""
        transactions: List[TXCreateItem] = []
        warnings: List[str | BRIMNotice] = []
        skips = io.RowSkips()
        left_out: Dict[str, int] = {}  # rows left out in silence, by reason (D3)
        validation_issues: List[BRIMValidationIssue] = []
        field_todos: List[BRIMFieldTodo] = []
        extracted_assets: Dict[int, BRIMExtractedAssetInfo] = {}
        asset_to_fake_id: Dict[str, int] = {}
        next_fake_id = FAKE_ASSET_ID_BASE

        detected_delim = self.detect_csv_delimiter(file_path)

        try:
            with self._open_text(file_path) as f:
                reader = csv.DictReader(f, delimiter=detected_delim)
                skips.set_headers(reader.fieldnames)
                for row in reader:
                    row_num = reader.line_num  # the file's line: DictReader skips blank lines, a counter would drift
                    if io.lacks_a_cell(row, READ_COLUMNS):
                        skips.unreadable(row_num, row, "insufficient columns")
                        continue
                    kind = row.get(COL_KIND, "").strip().lower()
                    if not kind:
                        continue

                    tx_date = _parse_cryptocom_datetime(row.get(COL_TIMESTAMP, ""))
                    if not tx_date:
                        skips.unreadable(row_num, row, "invalid timestamp")
                        continue

                    description = row.get(COL_DESCRIPTION, "").strip() or kind
                    tx_hash = (row.get(COL_HASH) or "").strip()
                    desc_suffix = f" ({tx_hash})" if tx_hash else ""
                    symbol = row.get(COL_CURRENCY, "").strip().upper()
                    amount = io.to_decimal_symbols(row.get(COL_AMOUNT, "")) or Decimal("0")
                    native_currency = row.get(COL_NATIVE_CURRENCY, "").strip().upper()
                    native_amount = io.to_decimal_symbols(row.get(COL_NATIVE_AMOUNT, "")) or Decimal("0")

                    if kind in BUY_KINDS:
                        if not io.is_coin(symbol):
                            skips.unreadable(row_num, row, "buy without a crypto currency")
                            continue
                        if native_amount == 0 or not native_currency:
                            skips.unreadable(row_num, row, "buy without a native amount")
                            continue
                        if skips.invalid_currency(row_num, row, native_currency):
                            continue
                        asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                        self._create_transaction(
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"{kind}: {symbol}",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.BUY,
                            date=tx_date,
                            quantity=abs(amount),
                            cash=Currency(code=native_currency, amount=-abs(native_amount)),
                            description=f"{description}{desc_suffix}",
                            tags=["import", "cryptocom", "crypto"],
                        )
                    elif kind in SELL_KINDS:
                        if not io.is_coin(symbol):
                            skips.unreadable(row_num, row, "sell without a crypto currency")
                            continue
                        if native_amount == 0 or not native_currency:
                            skips.unreadable(row_num, row, "sell without a native amount")
                            continue
                        if skips.invalid_currency(row_num, row, native_currency):
                            continue
                        asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                        self._create_transaction(
                            row_num=row_num,
                            transactions=transactions,
                            validation_issues=validation_issues,
                            context=f"{kind}: {symbol}",
                            broker_id=broker_id,
                            asset_id=asset_id,
                            type=TransactionType.SELL,
                            date=tx_date,
                            quantity=-abs(amount),
                            cash=Currency(code=native_currency, amount=abs(native_amount)),
                            description=f"{description}{desc_suffix}",
                            tags=["import", "cryptocom", "crypto"],
                        )
                    elif self._is_reward_kind(kind):
                        if skips.invalid_symbol(row_num, row, symbol):
                            continue
                        if io.is_coin(symbol) and amount > 0:
                            # A reward in kind: its value on receipt per unit from the Native Amount (decision S4-Q1); a
                            # blank Native Amount or Currency leaves the value to the user, with a blocking todo.
                            raw_native = io.to_decimal_symbols(row.get(COL_NATIVE_AMOUNT, ""))
                            unit_value = reward_unit_value(raw_native, amount) if native_currency else None
                            if unit_value is not None and skips.invalid_currency(row_num, row, native_currency):
                                continue
                            asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                            created = self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=f"{kind}: {symbol}",
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.REWARD,
                                date=tx_date,
                                quantity=amount,
                                cash=None,
                                cost_basis_override=Currency(code=native_currency, amount=unit_value) if unit_value is not None else None,
                                description=f"{description}{desc_suffix}",
                                tags=["import", "cryptocom", "reward", "crypto"],
                            )
                            if created is not None and unit_value is None:
                                field_todos.append(reward_value_todo(len(transactions) - 1, row_num, symbol))
                        elif io.is_coin(symbol) and amount < 0:
                            # Units taken back from a reward (a reversal): an outgoing ADJUSTMENT, as before 1.1.0
                            asset_id, next_fake_id = io.crypto_asset_id(symbol, asset_to_fake_id, extracted_assets, next_fake_id)
                            self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=f"{kind}: {symbol}",
                                broker_id=broker_id,
                                asset_id=asset_id,
                                type=TransactionType.ADJUSTMENT,
                                date=tx_date,
                                quantity=amount,
                                cash=None,
                                description=f"{description} (Value: {native_amount} {native_currency}){desc_suffix}" if native_amount and native_currency else f"{description}{desc_suffix}",
                                tags=["import", "cryptocom", "reward", "crypto"],
                            )
                        elif io.is_money(symbol) and amount > 0:
                            self._create_transaction(
                                row_num=row_num,
                                transactions=transactions,
                                validation_issues=validation_issues,
                                context=f"{kind}: {symbol}",
                                broker_id=broker_id,
                                asset_id=None,
                                type=TransactionType.INTEREST,
                                date=tx_date,
                                quantity=Decimal("0"),
                                cash=Currency(code=symbol, amount=abs(amount)),
                                description=f"{description}{desc_suffix}",
                                tags=["import", "cryptocom", "reward"],
                            )
                        elif native_currency and native_amount != 0:
                            # No crypto units to credit, only a value (decision S4-Q2): never cash INTEREST, which would be
                            # money that never arrived, and never a guessed asset. The user adds it by hand if it is real.
                            warnings.append(
                                io.coded(
                                    "reward_without_units",
                                    f"Row {row_num}: reward '{description}' of {tx_date.isoformat()} worth {native_amount} {native_currency} has no crypto amount to credit, not imported. Add it by hand as a Reward if you received it.",
                                    row=row_num,
                                    name=description,
                                    date=tx_date.isoformat(),
                                    amount=native_amount,
                                    currency=native_currency,
                                )
                            )
                        else:
                            skips.unreadable(row_num, row, "reward without an amount")
                    elif internal := self._internal_reason(kind):
                        left_out[internal] = left_out.get(internal, 0) + 1
                    elif any(part in kind for part in NOT_IMPORTED_YET_KIND_PARTS):
                        skips.unknown(row_num, row, f"not imported yet: '{kind}'")
                    else:
                        skips.unknown(row_num, row, f"unknown kind: '{kind}'")

        except FileNotFoundError:
            raise BRIMParseError(f"File not found: {file_path}", details={"code": "file_not_found", "context": {"file": file_path.name}}) from None
        except Exception as e:
            raise BRIMParseError(f"Error parsing file: {e}", details={"code": "file_unreadable", "context": {"error": str(e)}}) from e

        if not transactions:
            warnings.append(io.coded("no_valid_transactions", "No valid transactions found in file"))

        for reason, count in left_out.items():
            logger.info("Crypto.com rows left out", reason=reason, count=count)
        logger.info("Crypto.com file parsed", transaction_count=len(transactions), warning_count=len(warnings), asset_count=len(extracted_assets))

        return BRIMParseOutput(transactions=transactions, warnings=[*warnings, *skips.notices()], validation_issues=validation_issues, extracted_assets=extracted_assets, field_todos=field_todos)

    @property
    def test_file_pattern(self) -> Optional[str]:
        """Filename pattern for auto-detection tests."""
        return "cryptocom"
