"""
What a BRIM plugin left out: the rows of one of the two shared notices of ``RowSkips`` and the reason each one names.

Shared by the plugin test files (K3b, 15/12/2026: the wrong-sign rows of Avanza, Swissquote, BUX and Bitvavo, the Convert rows
of Coinbase). It reads the notice the way the wizard does: the code, the 1-based row numbers of its evidence, the reason in
the evidence's last column, and ``context`` ``{"count": n, "report_issue": True}``.
"""

from __future__ import annotations

from typing import Dict

from backend.app.schemas.brim import BRIMNotice, BRIMParseOutput
from backend.app.services.brim_providers._brim_io import ROWS_NOT_RECOGNIZED


def assert_left_out(out: BRIMParseOutput, reasons: Dict[int, str], code: str = ROWS_NOT_RECOGNIZED, *, exhaustive: bool = True) -> None:
    """``out`` has exactly one ``code`` notice, and it lists the rows of ``reasons`` (row number → reason): exactly those, or among
    others when ``exhaustive`` is false (a sample that holds other rows the plugin does not recognise)."""
    notices = [notice for notice in out.warnings if isinstance(notice, BRIMNotice) and notice.code == code]
    assert len(notices) == 1, f"one {code} notice expected, got {[getattr(notice, 'code', notice) for notice in out.warnings]}"
    notice = notices[0]
    assert notice.severity == "warning"
    assert notice.context.get("report_issue") is True, notice.context
    evidence = notice.evidence[0]
    listed = {number: cells[-1] for number, cells in zip(evidence.row_numbers, evidence.rows, strict=True)}
    assert notice.context.get("count") == len(listed), notice.context
    if exhaustive:
        assert listed == reasons, listed
    else:
        assert {number: listed.get(number) for number in reasons} == reasons, listed
