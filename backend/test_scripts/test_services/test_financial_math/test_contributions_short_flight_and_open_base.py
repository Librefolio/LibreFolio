"""The annualized column of the Performance table: the days a position's return is annualized over.

Module under test: ``backend/app/services/financial_math/portfolio/contributions.py`` — ``annualization_window`` and
``annualized_on_base``. The return is the period's, on the period's one base (PB-1); only the days change:

* a position held at the end: from its oldest open lot, or the period's start when that is later, to the period's end;
* a position closed in the period: its flight, from its first opening clamped to the period's start to its last close; the
  period's own days when a unit left it in a way its result does not cover (MF-A5). A
  flight under the 30 days ``returns.annualizes`` needs has no annualized return (MF-A3), never the period's own days, which
  would spread ten days held over a year.

Pure: no database, no server, no network, no clock.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.services.financial_math.portfolio.contributions import annualization_window, annualized_on_base
from backend.app.services.financial_math.returns import annualizes

D = Decimal

DATE_FROM = date(2025, 1, 1)
END = date(2025, 12, 31)
OPENED = date(2025, 1, 10)
SOLD = date(2025, 4, 20)
LONG_AGO = date(2024, 6, 1)


class TestWindow:
    @pytest.mark.parametrize(
        ("date_from", "oldest", "expected"),
        [
            pytest.param(DATE_FROM, LONG_AGO, (DATE_FROM, END), id="held-before-the-period"),
            pytest.param(DATE_FROM, OPENED, (OPENED, END), id="opened-in-the-period"),
            pytest.param(DATE_FROM, None, (DATE_FROM, END), id="no-open-lot"),
            pytest.param(None, LONG_AGO, (LONG_AGO, END), id="no-start"),
            pytest.param(None, None, (None, END), id="neither"),
        ],
    )
    def test_held_at_the_end_from_its_oldest_lot(self, date_from, oldest, expected):
        """The dates of the flight are not read: a position closed once and opened again is held."""
        assert annualization_window(date_from, END, is_closed=False, oldest_open_lot=oldest, opened=LONG_AGO, closed=SOLD) == expected

    @pytest.mark.parametrize(
        ("date_from", "opened", "expected"),
        [
            pytest.param(DATE_FROM, OPENED, (OPENED, SOLD), id="opened-in-the-period"),
            pytest.param(DATE_FROM, LONG_AGO, (DATE_FROM, SOLD), id="clamped-to-the-start"),
            pytest.param(None, LONG_AGO, (LONG_AGO, SOLD), id="no-start"),
        ],
    )
    def test_closed_over_its_flight(self, date_from, opened, expected):
        assert annualization_window(date_from, END, is_closed=True, opened=opened, closed=SOLD) == expected

    def test_closed_by_an_exit_its_result_does_not_cover_over_the_period(self):
        """MF-A5: units moved out of the scope, or still in transit at the end, take their gain with them: the result is not
        whole, and the days held would only make it look larger."""
        assert annualization_window(DATE_FROM, END, is_closed=True, result_covers_exits=False, opened=OPENED, closed=SOLD) == (DATE_FROM, END)

    def test_opened_in_the_period_and_closed_by_such_an_exit_it_has_no_window(self):
        """Not held at the start: the whole period would count days before it was opened, its own days would enlarge a result
        that is not whole. No annualized return."""
        window = annualization_window(DATE_FROM, END, is_closed=True, result_covers_exits=False, held_at_start=False, opened=OPENED, closed=SOLD)
        assert window == (None, None)
        assert annualized_on_base(D("100"), D("1000"), window) is None

    def test_opened_in_the_period_with_every_exit_covered_over_its_flight(self):
        assert annualization_window(DATE_FROM, END, is_closed=True, held_at_start=False, opened=OPENED, closed=SOLD) == (OPENED, SOLD)

    def test_the_general_rule_never_stands_for_a_flight_too_short(self):
        """MF-A3 holds whatever way the units left: under thirty days held, no annualized return."""
        window = annualization_window(DATE_FROM, END, is_closed=True, result_covers_exits=False, opened=OPENED, closed=OPENED + timedelta(days=29))
        assert annualized_on_base(D("100"), D("1000"), window) is None

    def test_held_at_the_end_the_exits_are_not_asked(self):
        assert annualization_window(DATE_FROM, END, is_closed=False, result_covers_exits=False, oldest_open_lot=OPENED) == (OPENED, END)


class TestAnnualized:
    def test_a_closed_position_over_its_flight(self):
        """−100 on 1 000 over 100 days."""
        assert (SOLD - OPENED).days == 100
        assert annualized_on_base(D("-100"), D("1000"), (OPENED, SOLD)) == D("-0.319254")

    def test_the_floor_is_the_annualization_s(self):
        for days in (0, 1, 29, 30, 31, 365):
            shown = annualized_on_base(D("100"), D("1000"), (OPENED, OPENED + timedelta(days=days)))
            assert (shown is not None) is annualizes(days), days

    @pytest.mark.parametrize(
        ("pnl", "base", "window"),
        [
            pytest.param(None, D("1000"), (OPENED, SOLD), id="no-result"),
            pytest.param(D("100"), None, (OPENED, SOLD), id="base-unknown"),
            pytest.param(D("100"), D("0"), (OPENED, SOLD), id="no-base"),
            pytest.param(D("100"), D("1000"), (None, SOLD), id="no-opening"),
            pytest.param(D("100"), D("1000"), (OPENED, None), id="no-close"),
            pytest.param(D("-1200"), D("1000"), (OPENED, SOLD), id="more-than-the-base-lost"),
        ],
    )
    def test_without_a_figure_no_annualized_return(self, pnl, base, window):
        assert annualized_on_base(pnl, base, window) is None
