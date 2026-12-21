"""
Danske Bank (Finland) report-set import plugin.

An equity savings account (osakesäästötili) at Danske Bank is exported as two files, and
neither is enough on its own:

- the custody transactions (XLSX, at most one year): trades with quantity and price,
  income (``Tuotto``) and demergers (``Jakautuminen``), but no deposit and no balance;
- the cash statement (CSV, at most five years): every cash movement with the running
  balance, but no quantity.

This is a report-set plugin: the exports uploaded together are combined into one derived
file (``combine``), and that file is what ``parse`` imports. The combined file pairs each
trade with its cash movement, states where every row goes and why (the ``lf_*`` columns),
and carries the truth points the bank's files prove: the balance on the eve of each
custody period, the positions some rows reveal, and a final balance to compare.

The pieces, in the order a file goes through them:

- ``_common.py``: the constants, the logger, and the text, number and date helpers;
- ``_rows.py``: the source rows of the two exports, how they are read and how a file is told apart;
- ``_classify.py``: the class of a custody row and of a cash row;
- ``_pairing.py``: pairing, segments and zones, the balance chain, the position proofs;
- ``_analysis.py``: the analysis of the exports (``_Analysis``);
- ``_table.py``: the combined table (``_TableBuilder``);
- ``_parse.py``: the parse of the combined file (``_CombinedParser``), its notices and todos.

This file holds the provider, which the registry loads.

Design: ``LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/26_brimDanskeBank/design-phase00BrimReportSets.md``
(sections 3.4 and 7.1); implementation choices in
``plan-phase00BrimDanskeBankStep4Implementation.prompt.md`` (section 4, B0).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List, Optional

from backend.app.schemas.brim import BRIMCombinedTable, BRIMCoverage, BRIMMemberSummary, BRIMParseOutput, BRIMReportRole, BRIMSetShape
from backend.app.schemas.common import DateRangeModel
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider, BRIMSetRequiredError
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers.broker_danske_bank._analysis import _Analysis
from backend.app.services.brim_providers.broker_danske_bank._common import LAG_BUSINESS_DAYS, _to_decimal, logger  # noqa: F401  (``plugin._to_decimal`` and ``plugin.logger`` are read by the suites)
from backend.app.services.brim_providers.broker_danske_bank._parse import _CombinedParser, _read_combined
from backend.app.services.brim_providers.broker_danske_bank._rows import _file_kind, _read_cash, _read_custody
from backend.app.services.brim_providers.broker_danske_bank._table import _TableBuilder
from backend.app.services.platform.provider_registry import register_provider

# =============================================================================
# THE PLUGIN
# =============================================================================


@register_provider(BRIMProviderRegistry)
class DanskeBankBrokerProvider(BRIMProvider):
    """Danske Bank Finland equity savings account: custody XLSX + cash CSV, combined into one import."""

    @property
    def provider_code(self) -> str:
        return "broker_danske_bank"

    @property
    def provider_name(self) -> str:
        return "Danske Bank"

    @property
    def description(self) -> str:
        return "Import a Danske Bank (Finland) equity savings account: the custody transactions (XLSX) and the cash statement (CSV), uploaded together and combined into one import."

    @property
    def supported_extensions(self) -> List[str]:
        return [".xlsx", ".csv"]

    @property
    def detection_priority(self) -> int:
        return 100

    @property
    def icon_url(self) -> Optional[str]:
        return "https://danskebank.fi/favicon.ico"

    @property
    def docs_url(self) -> Optional[str]:
        return "/mkdocs/user/transactions/import/danske-bank/"

    @property
    def plugin_version(self) -> str:
        # 1.0.1 — excluded_not_yet_settled is an info note, no longer a warning (N74: only settled rows).
        # 1.0.2 — a reservation («Varaus») is left out without a notice; excluded_status asks for an issue (W-B85).
        # 1.1.0 — trades dated with the trade date, Kauppapäivä; truths in operation-date terms (B-52).
        # 1.2.0 — a trade whose sum quantity × price explains is booked at quantity × price with its commission as a linked FEE;
        #         the tax of a withdrawal is linked to it (project 66, P2c).
        # 1.2.1 — the notes of the plugin are in English, worded by their codes; the demerger todos name their security.
        #         The split FEE's description is English too («Fee: …»; imports before 1.2.1 wrote «Palkkio: …»).
        return "1.2.1"

    @property
    def test_file_pattern(self) -> Optional[str]:
        return "danske_bank"

    @property
    def test_sample_sets(self) -> List[Dict[str, List[str]]]:
        return [
            {"custody": ["danske_bank-custody.xlsx"], "cash": ["danske_bank-cash.csv"]},
            {"custody": ["danske_bank-gap-custody-1.xlsx", "danske_bank-gap-custody-2.xlsx"], "cash": ["danske_bank-gap-cash.csv"]},
        ]

    # ----------------------------------------------------------------- report set contract

    @property
    def report_roles(self) -> List[BRIMReportRole]:
        return [
            BRIMReportRole(
                code="custody",
                required=True,
                multiple=True,
                extensions=[".xlsx"],
                description="Custody transactions (Sijoitukset → Tapahtumat), exported as Excel: trades, income and demergers, dated by trade date",
                max_history="P1Y",
            ),
            BRIMReportRole(
                code="cash",
                required=True,
                multiple=True,
                extensions=[".csv"],
                description="Cash account statement of the equity savings account, exported as CSV: every cash movement with the running balance",
                max_history="P5Y",
                must_cover="custody",
            ),
        ]

    @property
    def settlement_lag_business_days(self) -> int:
        return LAG_BUSINESS_DAYS

    @property
    def pre_checkpoint_policy(self) -> str:
        return "summarize"

    def can_parse(self, file_path: Path) -> bool:
        return _file_kind(file_path) is not None

    def detect_role(self, file_path: Path) -> Optional[str]:
        kind = _file_kind(file_path)
        return kind if kind in ("custody", "cash") else None

    def describe_member(self, file_path: Path) -> BRIMMemberSummary:
        role = self.detect_role(file_path)
        if role == "custody":
            rows = _read_custody(file_path, 1, 1)
            span = core.coverage(rows, lambda row: row.trade)
            accounts = sorted({row.account for row in rows if row.account})
            fingerprint = hashlib.sha256("\n".join(accounts).encode("utf-8")).hexdigest() if accounts else None
            coverage = [BRIMCoverage(axis="trade", start=span[0], end=span[1])] if span else []
            return BRIMMemberSummary(role=role, rows=len(rows), coverage=coverage, account_fingerprint=fingerprint)
        if role == "cash":
            rows = _read_cash(file_path, 1, 1)
            span = core.coverage(rows, lambda row: row.value)
            coverage = [BRIMCoverage(axis="value", start=span[0], end=span[1])] if span else []
            return BRIMMemberSummary(role=role, rows=len(rows), coverage=coverage)
        return BRIMMemberSummary(role=None, rows=0)

    def describe_set(self, members: Dict[str, List[Path]]) -> BRIMSetShape:
        analysis = _Analysis(members)
        segments = [DateRangeModel(start=segment.start, end=segment.end) for segment in analysis.timeline]
        return BRIMSetShape(segments=segments, gaps=analysis.gaps(), notices=analysis.set_notices())

    def combine(self, members: Dict[str, List[Path]]) -> BRIMCombinedTable:
        analysis = _Analysis(members)
        if not analysis.timeline:
            raise BRIMParseError("The custody exports have no dated rows: there is nothing to combine", details={"code": "danske_no_dated_rows"})
        return _TableBuilder(analysis).build()

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        kind = _file_kind(file_path)
        if kind in ("custody", "cash"):
            raise BRIMSetRequiredError(
                "This Danske Bank export is one file of a report set: upload the custody transactions (XLSX) and the cash statement (CSV) together, and import the set",
                missing_roles=[role.code for role in self.report_roles if role.code != kind],
            )
        if kind != "combined":
            raise BRIMParseError("Not a Danske Bank combined file", details={"code": "danske_not_combined_file"})
        parser = _CombinedParser(self, broker_id)
        for line, row in _read_combined(file_path):
            parser.add(line, row)
        return parser.output()
