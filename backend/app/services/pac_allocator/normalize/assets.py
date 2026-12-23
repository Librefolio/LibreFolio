"""Snapshot, provenance and assets: their checks and their exact records."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import NamedTuple

from backend.app.schemas.pac_allocator.issues import IdIssueParam, TextIssueParam
from backend.app.schemas.pac_allocator.request import DomainAssetIdentity, DomainCopyProvenance, ManualProvenance
from backend.app.services.pac_allocator.issues import field_path, section_path
from backend.app.services.pac_allocator.models import ExactAsset, ExactAssetQuote, ExactExposure, ExactMoney, ExactProvenance
from backend.app.services.pac_allocator.normalize.base import _NormalizerBase
from backend.app.services.pac_allocator.numeric import ExactRatio


class _ExposureRow(NamedTuple):
    """One category of one Asset, read back from its group: the form every exposure rule and the exact scenario use."""

    dimension: str
    category_id: str
    weight: str
    provenance_id: str


def _exposure_rows(item) -> list[_ExposureRow]:
    return [_ExposureRow(group.dimension, category_id, weight, group.provenance_id) for group in item.exposures for category_id, weight in zip(group.category_ids, group.weights, strict=True)]


class _AssetRules(_NormalizerBase):
    """Snapshot, provenance, assets, quotes and exposures."""

    def validate_snapshot_and_provenance(self) -> None:
        self.provenance_ids = self.duplicates(
            self.request.provenance,
            lambda item: item.provenance_id,
            lambda _item, _item_id: field_path("input", "scenario", self.request.snapshot.snapshot_id, "provenance.provenance_id"),
        )
        for item in self.request.provenance:
            if isinstance(item, ManualProvenance):
                continue
            if isinstance(item, DomainCopyProvenance) and self.timestamp(item.captured_at) > self.timestamp(self.request.snapshot.captured_at):
                self.issue("allocation.provenance_not_found", field_path("input", "scenario", self.request.snapshot.snapshot_id, "provenance.captured_at"))
        if self.request.as_of > self.request.snapshot.captured_at[:10]:
            self.issue("allocation.reference_not_found", field_path("input", "scenario", self.request.snapshot.snapshot_id, "as_of"))
        self.currency(self.request.valuation_currency, field_path("input", "scenario", self.request.snapshot.snapshot_id, "valuation_currency"))

    def validate_assets(self) -> None:
        self.asset_ids = self.duplicates(
            self.request.assets,
            lambda item: item.asset_id,
            lambda _item, item_id: field_path("assets", "asset", item_id, "asset_id"),
        )
        self.asset_by_id = {item.asset_id: item for item in self.request.assets}
        self.duplicate_groups(
            (item for item in self.request.assets if isinstance(item.identity, DomainAssetIdentity)),
            lambda item: item.identity.source_asset_id,
            lambda item: item.asset_id,
            lambda item: field_path("assets", "asset", item.asset_id, "identity.source_asset_id"),
            lambda source_asset_id: (TextIssueParam(kind="text", name="source_asset_id", value=source_asset_id),),
        )
        if not self.request.assets:
            self.issue("allocation.target_weight_missing", section_path("targets"))
        for item in self.request.assets:
            self.validate_asset_quote(item)
            self.validate_asset_exposures(item)

    def validate_asset_quote(self, item) -> None:
        if item.quote is None:
            self.issue("allocation.price_missing", field_path("assets", "asset", item.asset_id, "quote.amount"))
            self.issue("allocation.quote_base_quantity_missing", field_path("assets", "asset", item.asset_id, "quote.quote_base_quantity"))
            return
        price_path = field_path("assets", "asset", item.asset_id, "quote.amount")
        basis_path = field_path("assets", "asset", item.asset_id, "quote.quote_base_quantity")
        self.currency(item.quote.currency, price_path)
        self.provenance(item.quote.provenance_id, field_path("assets", "asset", item.asset_id, "quote.provenance_id"))
        if self.ratio(item.quote.amount, price_path) <= ExactRatio(0):
            self.issue("allocation.nonpositive_price", price_path)
        if self.ratio(item.quote.quote_base_quantity, basis_path) <= ExactRatio(0):
            self.issue("allocation.invalid_quote_basis", basis_path)

    def validate_asset_exposures(self, item) -> None:
        rows = _exposure_rows(item)
        self.duplicate_groups(
            rows,
            lambda exposure: (exposure.dimension, exposure.category_id),
            lambda exposure: (exposure.dimension, exposure.category_id, exposure.provenance_id),
            lambda _exposure: field_path("assets", "asset", item.asset_id, "exposures.dimension_category"),
            lambda key: (
                TextIssueParam(kind="text", name="dimension", value=key[0]),
                IdIssueParam(kind="id", name="category_id", value=key[1]),
            ),
        )
        exposure_path = field_path("assets", "asset", item.asset_id, "exposures.weight")
        totals: dict[str, ExactRatio] = defaultdict(lambda: ExactRatio(0))
        out_of_range_dimensions: set[str] = set()
        for exposure in rows:
            self.provenance(exposure.provenance_id, field_path("assets", "asset", item.asset_id, "exposures.provenance_id"))
            weight = self.ratio(exposure.weight, exposure_path)
            totals[exposure.dimension] += weight
            if not self._ratio_in_unit_interval(weight):
                out_of_range_dimensions.add(exposure.dimension)
                self.issue("allocation.exposure_weight_out_of_range", exposure_path)
        # A dimension may stay below one (the report keeps the residual); above
        # one is contradictory. An out-of-range weight is already the root cause.
        for dimension, total in sorted(totals.items()):
            if dimension not in out_of_range_dimensions and total > ExactRatio(1):
                self.issue("allocation.exposure_total_exceeds_one", exposure_path, params=(TextIssueParam(kind="text", name="dimension", value=dimension),))

    def build_provenance(self) -> tuple[ExactProvenance, ...]:
        result = []
        for item in sorted(self.request.provenance, key=lambda value: value.provenance_id):
            if isinstance(item, ManualProvenance):
                result.append(
                    ExactProvenance(
                        provenance_id=item.provenance_id,
                        kind="manual",
                        label=item.label,
                        entered_at=self.timestamp(item.entered_at),
                        domain=None,
                        source_ref=None,
                        source_label=None,
                        captured_at=None,
                    )
                )
            else:
                result.append(
                    ExactProvenance(
                        provenance_id=item.provenance_id,
                        kind="domain_copy",
                        label=None,
                        entered_at=None,
                        domain=item.domain,
                        source_ref=item.source_ref,
                        source_label=item.source_label,
                        captured_at=self.timestamp(item.captured_at),
                    )
                )
        return tuple(result)

    def build_assets(self) -> tuple[ExactAsset, ...]:
        labels = {(item.dimension, item.category_id): item.label for item in self.request.exposure_labels}
        result = []
        for item in sorted(self.request.assets, key=lambda value: value.asset_id):
            if item.quote is None:
                raise RuntimeError("Ready Planner v2 asset has no quote")
            identity_kind = "domain" if isinstance(item.identity, DomainAssetIdentity) else "manual"
            source_asset_id = item.identity.source_asset_id if isinstance(item.identity, DomainAssetIdentity) else None
            exposures = tuple(
                ExactExposure(
                    dimension=exposure.dimension,
                    category=exposure.category_id,
                    label=labels[(exposure.dimension, exposure.category_id)],
                    weight=ExactRatio.from_decimal(Decimal(exposure.weight)),
                    provenance_id=exposure.provenance_id,
                )
                for exposure in sorted(_exposure_rows(item), key=lambda value: (value.dimension, value.category_id))
            )
            result.append(
                ExactAsset(
                    asset_id=item.asset_id,
                    identity_kind=identity_kind,
                    source_asset_id=source_asset_id,
                    name=item.identity.name,
                    ticker=item.identity.ticker,
                    asset_class=item.identity.asset_class,
                    quote=ExactAssetQuote(
                        price=ExactMoney(amount=ExactRatio.from_decimal(Decimal(item.quote.amount)), currency=item.quote.currency),
                        quote_base_quantity=ExactRatio.from_decimal(Decimal(item.quote.quote_base_quantity)),
                        provenance_id=item.quote.provenance_id,
                    ),
                    exposures=exposures,
                )
            )
        return tuple(result)
