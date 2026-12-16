"""The transaction ledger (one unified model).

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import field_validator
from sqlalchemy import (
    Column,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Text,
    text,
)
from sqlmodel import Field, Relationship, SQLModel

from backend.app.db.models.enums import TransactionType, _validate_currency_field
from backend.app.db.real_decimal import RealDecimal
from backend.app.db.utc_datetime import UtcDateTime
from backend.app.utils.datetime_utils import utcnow

# ============================================================================
# TRANSACTION MODEL (UNIFIED)
# ============================================================================


class Transaction(SQLModel, table=True):
    """
    Unified transaction record for all asset and cash movements.

    This is the single source of truth for all financial operations.
    Replaces the old Transaction + CashMovement dual-table model.

    Key design decisions:
    - quantity and amount use signed values (+ in, - out)
    - Both default to 0 and are NOT NULL for easier SUM calculations
    - currency is required only when amount != 0
    - related_transaction_id links paired transactions (transfers, FX)
    - parent_transaction_id links a charge (FEE, TAX) to the transaction it belongs to, one-way
    - tags stored as comma-separated string for simple queries

    Field semantics:
    - quantity: Asset delta (positive = buy/in, negative = sell/out)
    - amount: Cash delta (positive = receive, negative = spend)
    - date: Trade date (the day the operation was made, not the day its cash settles; B-52)

    Relationship rules:
    - TRANSFER: quantity != 0, amount = 0, related_transaction_id REQUIRED
    - FX_CONVERSION: quantity = 0, amount != 0, related_transaction_id REQUIRED
    - ADJUSTMENT: quantity != 0, amount = 0, related_transaction_id only on pairs stored before 22/10/2026 (a new
      pair of ADJUSTMENTs is refused: a move of units between brokers is a TRANSFER)
    - FEE, TAX: parent_transaction_id OPTIONAL, the transaction the charge belongs to (project 66)
    """

    __tablename__ = "transactions"
    __table_args__ = (
        Index("idx_transactions_broker_date", "broker_id", "date", "id"),
        Index("idx_transactions_asset_date", "asset_id", "date"),
        Index("idx_transactions_related", "related_transaction_id"),
        # Partial: only linked charges (project 66, migration 006 step charge_links).
        Index("idx_transactions_parent", "parent_transaction_id", sqlite_where=text("parent_transaction_id IS NOT NULL")),
        Index("idx_transactions_asset_event", "asset_event_id"),
        {"sqlite_autoincrement": True},  # ids leave the backend: never reuse one (plan 34)
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    broker_id: int = Field(foreign_key="brokers.id", nullable=False)
    asset_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("assets.id"), nullable=True),
        description="Asset ID, NULL for pure cash transactions",
    )

    type: TransactionType = Field(sa_type=Enum(TransactionType, length=32), nullable=False)  # VARCHAR(32), as 001 declares it
    date: date_type = Field(nullable=False, description="Trade date: the day the operation was made")

    # Signed values: + in, - out. Default 0, NOT NULL for SUM calculations
    quantity: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(RealDecimal(22, 10), nullable=False, default=0, server_default=text("0")),
        description="Asset quantity delta (+ in, - out)",
    )
    amount: Decimal = Field(
        default=Decimal("0"),
        # W-B60: a REAL read back as the decimal written; a plain Numeric read it through '%.6f', the double's noise
        # in the decimals from about 11 integer digits (123456789012.345 read 123456789012.345001). Same DDL.
        sa_column=Column(RealDecimal(18, 6), nullable=False, default=0, server_default=text("0")),
        description="Cash amount delta (+ in, - out)",
    )
    currency: Optional[str] = Field(default=None, max_length=3, description="ISO 4217 currency code, required if amount != 0")

    # Link for paired transactions (TRANSFER, FX_CONVERSION)
    # BIDIRECTIONAL: Both transactions point to each other (A->B and B->A)
    # Uses DEFERRABLE INITIALLY DEFERRED FK - constraint checked only at COMMIT
    # This allows creating both records in the same transaction without FK violations
    related_transaction_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("transactions.id", deferrable=True, initially="DEFERRED"),
            nullable=True,
        ),
        description="Links to paired transaction (for TRANSFER, FX_CONVERSION). Bidirectional.",
    )

    # Link of a charge to its parent (project 66, issue #25): a FEE or a TAX points at the BUY, SELL, DIVIDEND,
    # INTEREST, DEPOSIT or WITHDRAWAL it belongs to; the parent knows nothing. ONE-WAY, unlike related_transaction_id,
    # which stays the link of the three pairs. DEFERRABLE INITIALLY DEFERRED like it: a batch that deletes a parent and
    # its charges does not depend on their order. Read and written only through services/transactions/charges.py
    # (from lot R2 of project 66).
    parent_transaction_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("transactions.id", deferrable=True, initially="DEFERRED"),
            nullable=True,
        ),
        description="The transaction this FEE or TAX belongs to. One-way: the parent does not point back.",
    )

    # Relationship for ORM access (post_update=True for bidirectional self-reference)
    # This tells SQLAlchemy to INSERT first with NULL, then UPDATE to set the link
    related_transaction: Optional["Transaction"] = Relationship(
        sa_relationship_kwargs={
            "foreign_keys": "[Transaction.related_transaction_id]",
            "remote_side": "[Transaction.id]",
            "post_update": True,
        }
    )

    # User-defined tags for filtering and grouping
    tags: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="Comma-separated tags (e.g., 'tag1,tag2,tag3')",
    )

    description: Optional[str] = Field(default=None, sa_column=Column(Text))

    # Frozen cost basis for TRANSFER_IN transactions.
    # IMPORTANT: this is a PER-UNIT value (weighted-average cost per single unit),
    # NOT a total. The portfolio engine and lot analysis multiply it by quantity to
    # obtain the total cost basis. If a source reports a TOTAL countervalue, divide
    # it by quantity before storing here.
    # When set, this value is used as acquisition price instead of calculating
    # from source broker history. Enables "snapshot" architecture for transfers:
    # - Backend calculates PMC on source broker at transfer time
    # - Saves it here so destination broker never needs to query source history
    # - Can be manually overridden (e.g., Exit Tax, inheritances use market value)
    cost_basis_override: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(RealDecimal(24, 12), nullable=True),
        description="Frozen PER-UNIT cost basis (WAC per single unit) for TRANSFER_IN / opening ADJUSTMENT. Multiplied by quantity to get the total cost basis. Overrides calculated cost basis.",
    )

    # Currency code for cost_basis_override (ISO 4217).
    # Always set together with cost_basis_override (both null or both non-null).
    cost_basis_currency: Optional[str] = Field(default=None, max_length=3, description="Currency code for cost_basis_override.")

    # Link to AssetEvent (global asset-level event realized in this portfolio).
    # NULL = stand-alone transaction. When set, validates that
    # asset_id == asset_event.asset_id (via service layer DB lookup) and
    # that transaction type is "event_compatible" (DIVIDEND, INTEREST, ADJUSTMENT).
    # ondelete=RESTRICT: event cannot be deleted while referenced by transactions.
    # This is consistent with Asset↔Transaction integrity policy (preserves user data).
    asset_event_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("asset_events.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        description="FK to AssetEvent this transaction realizes. RESTRICT on delete.",
    )

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    @field_validator("currency", "cost_basis_currency", mode="before")
    @classmethod
    def validate_currency(cls, v: Any) -> Optional[str]:
        """Validate currency against ISO 4217. Allows None."""
        return _validate_currency_field(v)
