"""
Test Suite: the Revolut plugin — ``broker_revolut``, its linked charges (project 66, lot P4a) and Revolut X (#90, 1.5.0)

Revolut writes two exports, both read by the plugin: «Invest» (stocks) and «Crypto». The rest of Revolut (helpers, rows
left out, stock splits) is pinned in ``test_brim_providers.py``, ``test_brim_row_skips.py`` and
``test_brim_economic_rows.py``. This module pins what lot P4a adds, from the P2 contract (§2, §8) and the decisions of
16/11 (``domande-FEE.md``, «Plugin per plugin»):

- **Crypto:** the ``Fees`` column of a buy or sell row is a FEE that names the trade of that row as its parent
  (``parent_ref`` = the trade's ``ref``), on its broker. Today the plugin emits that FEE **without an asset**; linked, it
  **takes the parent's asset** (``_create_linked_charge`` fills an asset the plugin left out, never one it passed). The
  fee may be in another currency than the trade (rule 4: never judged).
- **Invest:** a «CUSTODY FEE» row is an account charge, its own row with no operation: it stays free, with or without a
  ticker.
- A trade the validation refuses is not in the output, so its fee has no parent: it is imported, free and without an
  asset, as today — never linked to the previous trade of the same coin.
- **Only the names change — with one exception, written down here (contract §8, rule 7).** Every row equals the previous
  version's (snapshot taken at HEAD a2e85db13, plugin 1.3.0) except ``ref``/``parent_ref`` and, for a crypto FEE the
  previous version emitted without an asset, ``asset_id``: it gains the asset of the trade it names, and nothing else
  changes. The reimport still recognises those fees: a saved row without an asset stays a duplicate candidate of an
  incoming one with an asset (``detect_tx_duplicates``, the branch ``asset_id == real OR asset_id IS NULL``), so
  reimporting either sample over the previous version's rows adds nothing.
- The plugin version goes up.

**Plugin 1.5.0 (#90, Revolut X) adds a second exception to «only the names change»:** the crypto sample's three «Staking
reward» rows, which 1.3.0 listed as unsupported, are now imported as REWARD rows (units received, no cash, a blocking
``reward_value`` todo each). The comparisons with the snapshot name those three rows (``ADDED_ROWS``), take them out, and
compare the rest exactly as before; the reimport over the previous version's rows adds exactly those three and nothing
else. The snapshots stay the ones taken at 1.3.0 (``brim_charge_links.py``: never re-taken after the code change; none
was taken at 1.4.0).

The second half of the module (``TestRevolutCryptoDates`` onwards) pins what 1.5.0 adds, on the synthetic Revolut X sample
``revolut-x-account-statement.csv`` (invented values) and on invented rows in ``tmp_path``:

- dates: the US 12-hour style of Revolut's app («May 5, 2020, 10:10:57 PM») and the day-first 24-hour style of Revolut X
  («22 Nov 2026, 01:12:50», full month names, the British «Sept»); the day written is used, never converted; an unreadable
  date is a ``rows_unreadable`` row (lane K3c G4, plugin 1.5.1, decision D4: no plain string is left);
- «Staking reward» → REWARD: quantity verbatim, no cash, nothing invented, the coin's placeholder, a ``reward_value``
  todo on its own index; one without a positive quantity is a ``rows_unreadable`` row;
- «Stake»/«Unstake» (any case) → left out, one info note ``revolut_staking_moves`` with the rows as evidence;
- the info note ``revolut_local_time``: every imported trade or reward within two hours of midnight (01:59:59 and
  22:00:00 in, 02:00:00 and 21:59:59 out), none when no such row;
- Send, Receive and other types are a ``rows_not_recognized`` row («unknown crypto type»); a coin met only on rows left out gets no
  placeholder;
- the wording of the two info notes in the four UI languages.

Not tested here (amounts are not P4's): the Invest sample's sale of 2023-07-14 differs by 0.02 from quantity × price
(0.1998348 × 402.13 = 80.36, ``Total Amount`` 80.34) and the file has no fee column (doubt 6 of the census): a charge
inside the total, or a rounded price.

Red before the code change: the expected crypto links (sample and invented rows), the asset the crypto fees gain, and
the version. Green before and after (guards): the custody fees stay free, the refused trade's fee stays free, the
structure, the snapshot comparison with its one exception, the reimport.

The only ADJUSTMENT the plugin emits is an Invest stock split, which carries no charge (rule 6 has no case in Revolut).

The last part of the module (``TestRevolutNumbers``) pins how numbers are read, on invented rows of both layouts: a
value carrying both separators takes the last one as the decimal mark (``€1,234.56`` and ``€1.234,56`` are both
1234.56), with one group or several, in money cells and in quantities; a lone decimal comma is read as before.

Then two rules of the Invest layout: a row that ends before a cell the plugin reads is left out, and no longer refuses the
file (``TestInvestShortRows``); an amount with no symbol and an empty ``Currency`` cell is in no currency anyone can name, so
its row is left out and never read in dollars (``TestInvestWithoutACurrency``).

Every input is a sample of ``sample_reports/`` or a file written in ``tmp_path`` (invented values). The reimport opens a
private in-memory SQLite per test and disposes it: no server, no shared database.
"""

from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

import pytest

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import BRIMExtractedAssetInfo, BRIMNotice, BRIMParseOutput
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMParseError, BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers._brim_io import REWARD_VALUE, ROWS_UNREADABLE
from backend.app.services.brim_providers.broker_revolut.plugin import LOCAL_TIME_CODE, STAKING_MOVES_CODE, _parse_revolut_crypto_datetime, _parse_revolut_crypto_moment
from backend.test_scripts.brim_charge_links import (
    LINK_FIELDS,
    RowKey,
    assert_charge_link_structure,
    assert_expected_charge_links,
    assert_sample_reimport_adds_nothing,
    changes_besides_links,
    load_previous_snapshot,
    sample_reimport_report,
    version_tuple,
)
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir
from scripts.i18n_catalog import load_catalog

PLUGIN_CODE = "broker_revolut"
SAMPLE_DIR = SampleDir()
CRYPTO_SAMPLE = "revolut-crypto-export.csv"
INVEST_SAMPLE = "revolut-invest-export.csv"
X_SAMPLE = "revolut-x-account-statement.csv"
PLUGIN_VERSION = "1.5.1"  # #90 (1.5.0): Revolut X's dates, staking rewards, Stake/Unstake and near-midnight info notes; lane K3c G4 (1.5.1): the rows it leaves out are RowSkips notices
# Not 1: every row must carry the broker parse was given, and the snapshot is rebuilt on the same one.
BROKER_ID = 7

CRYPTO_HEADER = "Symbol,Type,Quantity,Price,Value,Fees,Date"
INVEST_HEADER = "Date,Ticker,Type,Quantity,Price per share,Total Amount,Currency,FX Rate"


def _row(tx_type: str, day: str, amount: str, currency: str, symbol: str | None) -> RowKey:
    return (tx_type, day, amount, currency, symbol)


#: Per sample: (linked (charge, parent), free charges). Every FEE/TAX of the output must be in one of the two. A crypto
#: FEE is keyed by the coin of its trade: the asset it gains with the link (none before P4a, so "0 rows match" today).
EXPECTED: Dict[str, Tuple[List[Tuple[RowKey, RowKey]], List[RowKey]]] = {
    CRYPTO_SAMPLE: (
        [
            (_row("FEE", "2022-03-08", "-0.24", "EUR", "BTC"), _row("BUY", "2022-03-08", "-10.00", "EUR", "BTC")),
            (_row("FEE", "2024-02-09", "-0.14", "EUR", "ETH"), _row("BUY", "2024-02-09", "-10.00", "EUR", "ETH")),
            (_row("FEE", "2025-05-09", "-0.24", "USD", "BTC"), _row("BUY", "2025-05-09", "-10.00", "USD", "BTC")),
        ],
        [],
    ),
    # The custody fee: an account charge, no ticker, no parent.
    INVEST_SAMPLE: ([], [_row("FEE", "2021-09-01", "-0.01", "USD", None)]),
}
SAMPLES = tuple(EXPECTED)
#: The crypto fees the previous version emitted without an asset: by P4a each gains its trade's (rule 7's exception).
CRYPTO_FEES_GAINING_AN_ASSET = {CRYPTO_SAMPLE: 3, INVEST_SAMPLE: 0}
#: The rows plugin 1.5.0 (#90) adds to a sample on purpose, as (type, day, quantity, coin): the crypto sample's «Staking
#: reward» rows (lines 11-13), which 1.3.0 listed as unsupported and 1.5.0 imports as REWARD. The second exception to
#: «only the names change»; every other row is compared with the snapshot as before.
ADDED_ROWS: Dict[str, List[Tuple[str, str, str, str]]] = {
    CRYPTO_SAMPLE: [
        ("REWARD", "2025-01-15", "0.00002061", "ETH"),
        ("REWARD", "2025-01-16", "0.00004274", "ETH"),
        ("REWARD", "2025-01-17", "0.0000478", "ETH"),
    ],
    INVEST_SAMPLE: [],
}


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _write(tmp_path: Path, header: str, rows: Sequence[str]) -> Path:
    path = tmp_path / "revolut-linked.csv"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def _changed_fields(before: TXCreateItem, after: TXCreateItem) -> Set[str]:
    old, new = (tx.model_dump(mode="json", exclude=set(LINK_FIELDS)) for tx in (before, after))
    return {field for field in old if old[field] != new[field]}


def _asset_fills(previous: Sequence[TXCreateItem], current: Sequence[TXCreateItem]) -> Tuple[List[int], List[str]]:
    """The indices of the rows where the one allowed exception happened — a FEE the previous version emitted without an
    asset, now with the asset of the row its ``parent_ref`` names, and no other field changed — and the problems of any
    row that gained an asset otherwise (no parent, another asset, another field changed too)."""
    by_ref = {tx.ref: tx for tx in current if tx.ref}
    fills: List[int] = []
    problems: List[str] = []
    for index, (before, after) in enumerate(zip(previous, current, strict=False)):
        if not (before.asset_id is None and after.asset_id is not None):
            continue
        parent = by_ref.get(after.parent_ref) if after.parent_ref else None
        if before.type != TransactionType.FEE or after.type != TransactionType.FEE:
            problems.append(f"#{index} {before.type.value} {before.date}: gained an asset, and is not a FEE")
        elif parent is None:
            problems.append(f"#{index} FEE {before.date}: gained asset {after.asset_id} without naming a parent")
        elif parent.asset_id != after.asset_id:
            problems.append(f"#{index} FEE {before.date}: gained asset {after.asset_id}, its parent's is {parent.asset_id}")
        elif _changed_fields(before, after) != {"asset_id"}:
            problems.append(f"#{index} FEE {before.date}: changed {sorted(_changed_fields(before, after))}, only asset_id may")
        else:
            fills.append(index)
    return fills, problems


def _without_the_fills(current: Sequence[TXCreateItem], fills: Sequence[int]) -> List[TXCreateItem]:
    """``current`` with the filled assets taken off again: what the comparison with the snapshot must find equal."""
    return [tx.model_copy(update={"asset_id": None}) if index in fills else tx for index, tx in enumerate(current)]


def _parse(path: Path) -> BRIMParseOutput:
    return _plugin().parse(path, BROKER_ID)


def _symbol(out: BRIMParseOutput, asset_id: Optional[int]) -> Optional[str]:
    info = out.extracted_assets.get(asset_id) if asset_id is not None else None
    return info.extracted_symbol if info else None


def _added_indices(out: BRIMParseOutput, sample: str) -> List[int]:
    """The indices of the rows 1.5.0 adds to ``sample`` (``ADDED_ROWS``), each found exactly once by its content."""
    found: List[int] = []
    for kind, day, quantity, coin in ADDED_ROWS[sample]:
        matches = [index for index, tx in enumerate(out.transactions) if (tx.type.value, tx.date.isoformat(), tx.quantity, _symbol(out, tx.asset_id)) == (kind, day, Decimal(quantity), coin)]
        assert len(matches) == 1, f"{sample}: the added row {kind} {day} {quantity} {coin} is found {len(matches)} time(s), expected once"
        found.append(matches[0])
    return found


def _with_coin_names(assets: dict[int, BRIMExtractedAssetInfo]) -> dict[int, BRIMExtractedAssetInfo]:
    """The previous version's coins, each named as ``_brim_io.crypto_asset_id`` names it since 1.5.0; every other field
    as it was, and a coin that already had a name keeps it."""
    return {asset_id: info if info.extracted_name is not None else info.model_copy(update={"extracted_name": f"{info.extracted_symbol} (Crypto)"}) for asset_id, info in assets.items()}


def _without_the_added_rows(out: BRIMParseOutput, sample: str) -> List[TXCreateItem]:
    """The output of ``sample`` without the rows 1.5.0 adds on purpose: what the snapshot of 1.3.0 is compared with."""
    added = set(_added_indices(out, sample))
    return [tx for index, tx in enumerate(out.transactions) if index not in added]


class TestRevolutLinkedCharges:
    @pytest.mark.parametrize("sample", SAMPLES)
    def test_each_crypto_fee_names_its_trade_and_the_custody_fee_stays_free(self, sample: str):
        """RED before P4a (crypto): every ``Fees`` FEE names the trade of its row and carries its coin. Green before and
        after (invest): the custody fee names nothing."""
        linked, free = EXPECTED[sample]
        out = _parse(SAMPLE_DIR / sample)

        assert out.validation_issues == [], f"{sample}: {out.validation_issues}"
        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{sample}]", linked=linked, free=free)

    def test_a_crypto_fee_in_another_currency_and_on_a_sale_names_its_trade(self, tmp_path: Path):
        """RED before P4a. Rule 4: a USD fee on a EUR buy is linked (the currency is never judged); the fee of a sale names
        the sale. Both take their trade's coin. Invented rows: the sample has only buys, each fee in its trade's currency."""
        path = _write(
            tmp_path,
            CRYPTO_HEADER,
            [
                'BTC,Buy,0.0001,"€60,000.00",€6.00,$0.10,"Mar 8, 2024, 2:08:54 PM"',
                'ETH,Sell,0.002,"€3,000.00",€6.00,€0.09,"Mar 9, 2024, 2:08:54 PM"',
            ],
        )

        out = _parse(path)

        assert out.validation_issues == [], out.validation_issues
        assert_expected_charge_links(
            out,
            "Revolut crypto: invented",
            linked=[
                (_row("FEE", "2024-03-08", "-0.10", "USD", "BTC"), _row("BUY", "2024-03-08", "-6.00", "EUR", "BTC")),
                (_row("FEE", "2024-03-09", "-0.09", "EUR", "ETH"), _row("SELL", "2024-03-09", "6.00", "EUR", "ETH")),
            ],
            free=[],
        )

    def test_a_refused_crypto_trade_leaves_its_fee_free_and_without_an_asset(self, tmp_path: Path):
        """Guard: a buy the validation refuses (``Quantity`` 0: ``qtyPositive``) is not in the output, so its fee has no
        parent to name and no asset to take. It is still imported, free and without an asset, as today; it never names the
        buy of an earlier row of the same coin, which is in the output just before it. Invented rows."""
        path = _write(
            tmp_path,
            CRYPTO_HEADER,
            [
                'BTC,Buy,0.0001,"€60,000.00",€6.00,€0.08,"Mar 8, 2024, 2:08:54 PM"',
                'BTC,Buy,0,"€60,000.00",€6.00,€0.11,"Mar 10, 2024, 2:08:54 PM"',
            ],
        )

        out = _parse(path)

        assert [(issue.row, issue.code) for issue in out.validation_issues] == [(3, "qtyPositive")], out.validation_issues
        assert [tx.type.value for tx in out.transactions] == ["BUY", "FEE", "FEE"], [tx.type.value for tx in out.transactions]
        # Not exhaustive: the fee of the valid buy is linked after P4a, the subject of the other tests.
        assert_expected_charge_links(out, "Revolut crypto: refused buy", linked=[], free=[_row("FEE", "2024-03-10", "-0.11", "EUR", None)], exhaustive=False)

    def test_a_custody_fee_with_a_ticker_stays_free(self, tmp_path: Path):
        """Guard (contract §8, revolut): a «CUSTODY FEE» row is an account charge — even with a ticker, the day after a buy
        of that ticker, it names nothing and keeps its own asset. Invented rows."""
        path = _write(
            tmp_path,
            INVEST_HEADER,
            [
                "2024-03-01T08:00:00.000Z,AAPL,BUY - MARKET,1,$180,$180,USD,1.08",
                "2024-03-02T08:00:00.000Z,AAPL,CUSTODY FEE,,,-$0.02,USD,1.08",
            ],
        )

        out = _parse(path)

        assert out.validation_issues == [], out.validation_issues
        assert_expected_charge_links(out, "Revolut invest: custody fee with a ticker", linked=[], free=[_row("FEE", "2024-03-02", "-0.02", "USD", "AAPL")])

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_the_crypto_fees_gain_their_trades_asset_and_nothing_else(self, sample: str):
        """RED before P4a (crypto): rule 7's exception, stated on its own — the three crypto fees of the sample, emitted
        without an asset by the previous version, now carry the asset of the trade they name, and no other field of theirs
        changes. Green before and after (invest): no row gains an asset.

        1.5.0 (#90): the three REWARD rows the crypto sample gains are taken out first (``ADDED_ROWS``): the comparison is
        row by row, and they would shift the rows after them."""
        previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
        out = _parse(SAMPLE_DIR / sample)

        fills, problems = _asset_fills(previous.transactions, _without_the_added_rows(out, sample))
        assert not problems, f"{sample}: an asset gained outside the rule:\n  " + "\n  ".join(problems)
        assert len(fills) == CRYPTO_FEES_GAINING_AN_ASSET[sample], f"{sample}: {len(fills)} fee(s) gained their trade's asset, expected {CRYPTO_FEES_GAINING_AN_ASSET[sample]} (rows {fills})"

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_the_links_are_well_formed(self, sample: str):
        """Guard: every ``ref`` unique, every ``parent_ref`` names a ``ref`` of the output (vacuous before P4a)."""
        assert_charge_link_structure(_parse(SAMPLE_DIR / sample), f"{PLUGIN_CODE} [{sample}]")

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_only_the_names_change_from_the_previous_version_besides_the_filled_assets(self, sample: str):
        """Guard: every row equals the snapshot's, in order, but for ``ref``/``parent_ref`` — and for the asset a crypto
        fee takes from the trade it names (rule 7's exception, checked field by field by ``_asset_fills``): with those
        assets taken off again, nothing differs (type, date, quantity, cash, broker, description, tags).

        1.5.0 (#90): besides the rows the crypto sample gains on purpose (``ADDED_ROWS``, its three «Staking reward» rows
        as REWARD), each found exactly once and taken out before the comparison. The extracted assets stay the same but
        for a coin's name, «<symbol> (Crypto)» as Bitvavo and Crypto.com name it (D0-bis K3-7, IP, 16/12/2026)."""
        previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
        out = _parse(SAMPLE_DIR / sample)
        current = _without_the_added_rows(out, sample)

        fills, problems = _asset_fills(previous.transactions, current)
        problems += changes_besides_links(previous.transactions, _without_the_fills(current, fills))
        expected_assets = _with_coin_names(previous.extracted_assets) if sample == CRYPTO_SAMPLE else previous.extracted_assets
        if out.extracted_assets != expected_assets:
            problems.append(f"extracted assets {out.extracted_assets} → expected {expected_assets}")
        assert not problems, f"{sample}: the output changed besides its links (snapshot HEAD {previous.source_head}):\n  " + "\n  ".join(problems)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("sample", SAMPLES)
    async def test_reimport_over_the_previous_version_adds_only_the_new_rewards(self, sample: str):
        """Guard (P2 contract §2.1, §8): the sample, reimported over the rows the previous version saved (without links,
        the crypto fees without an asset), adds no row — a fee that gained its trade's asset is still recognised.

        1.5.0 (#90): except the rows the crypto sample gains on purpose (``ADDED_ROWS``): the three staking rewards the
        previous version never imported are the only new rows, and every other row is recognised as a duplicate."""
        if not ADDED_ROWS[sample]:
            out = await assert_sample_reimport_adds_nothing(_plugin(), sample)
            assert out.transactions, f"{sample}: the criterion ran on an empty output"
            return

        report = await sample_reimport_report(_plugin(), sample)

        added = _added_indices(report.output, sample)
        assert sorted(report.unique) == sorted(added), f"{sample}: new rows {sorted(report.unique)}, expected only the added rewards {sorted(added)}"
        assert report.duplicates == frozenset(range(len(report.output.transactions))) - set(added), f"{sample}: recognised {sorted(report.duplicates)}"

    def test_the_version_is_above_the_previous_one(self):
        """RED before P4a: every touched plugin goes up a version (contract §8). 1.5.0 (#90) is pinned on its own below."""
        plugin = _plugin()
        for sample in SAMPLES:
            previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
            assert version_tuple(plugin.plugin_version) > version_tuple(previous.plugin_version), f"{PLUGIN_CODE} {plugin.plugin_version}: not above the snapshot's {previous.plugin_version} ({sample})"

    def test_the_version_is_1_5_1(self):
        """RED before #90: Revolut X's dates, the staking rewards and the two info notes change the output for the same
        file (the crypto sample gains three rows), so the version goes up and the files already parsed offer a new parse."""
        assert _plugin().plugin_version == PLUGIN_VERSION


# =============================================================================
# REVOLUT X (#90, plugin 1.5.0)
# =============================================================================


def _file_rows(path: Path) -> Dict[int, List[str]]:
    """The cells of each line of a CSV whose cells hold no line break, by 1-based physical line (the header is line 1)."""
    with path.open(encoding="utf-8", newline="") as handle:
        return dict(enumerate(csv.reader(handle), start=1))


def _notices(out: BRIMParseOutput, code: str) -> List[BRIMNotice]:
    return [notice for notice in out.warnings if notice.code == code]


def _the_notice(out: BRIMParseOutput, code: str) -> BRIMNotice:
    found = _notices(out, code)
    assert len(found) == 1, f"{code}: {len(found)} notice(s), expected one — {[(n.code, n.message) for n in out.warnings]}"
    return found[0]


def _legacy(out: BRIMParseOutput) -> List[str]:
    return [notice.message for notice in out.warnings if notice.code == "legacy"]


def _skipped(out: BRIMParseOutput, code: str) -> List[Tuple[int, str]]:
    """(file line, reason) of every row listed by the shared notice ``code`` (the reason is the last cell of its evidence row), in order."""
    return [(number, cells[-1]) for notice in out.warnings if notice.code == code for evidence in notice.evidence for number, cells in zip(evidence.row_numbers, evidence.rows, strict=True)]


def _crypto_row(symbol: str, kind: str, quantity: str, stamp: str, *, price: str = "€10.00", value: str = "€5.00", fees: str = "€0.00") -> str:
    """A row of the crypto layout; a «Staking reward» row leaves Price, Value and Fees empty, as Revolut X writes it."""
    if kind.strip().lower() == "staking reward":
        price = value = fees = ""
    cells = [symbol, kind, quantity, price, value, fees, stamp]
    return ",".join(f'"{cell}"' if "," in cell else cell for cell in cells)


#: The Revolut X sample, row by row: (type, day, quantity, cash amount or None, cash currency or None, coin). Line 1 is
#: the header; the Stake rows (4, 6) and the Unstake row (10) give nothing; each trade's ``Fees`` is a FEE right after it.
X_EXPECTED_ROWS: List[Tuple[str, str, str, Optional[str], Optional[str], str]] = [
    ("BUY", "2026-11-03", "1.25", "-150.00", "EUR", "SOL"),  # line 2
    ("FEE", "2026-11-03", "0", "-0.15", "EUR", "SOL"),
    ("BUY", "2026-11-04", "0.05", "-140.00", "EUR", "ETH"),  # line 3, a price with a thousands separator
    ("FEE", "2026-11-04", "0", "-0.14", "EUR", "ETH"),
    ("BUY", "2026-11-06", "200", "-80.00", "EUR", "ADA"),  # line 5
    ("FEE", "2026-11-06", "0", "-0.08", "EUR", "ADA"),
    ("REWARD", "2026-11-08", "0.001234", None, None, "SOL"),  # line 7, 00:41:09
    ("REWARD", "2026-11-10", "0.0451", None, None, "ADA"),  # line 8
    ("REWARD", "2026-11-12", "0.00000082", None, None, "ETH"),  # line 9, 23:18:27
    ("SELL", "2026-11-21", "-0.5", "59.50", "EUR", "SOL"),  # line 11
    ("FEE", "2026-11-21", "0", "-0.06", "EUR", "SOL"),
    ("REWARD", "2026-09-24", "0.00000007", None, None, "ETH"),  # line 12, «24 Sept 2026»
]
#: Each reward of the sample: (its index in the output, its line in the file, its coin).
X_REWARDS = [(6, 7, "SOL"), (7, 8, "ADA"), (8, 9, "ETH"), (11, 12, "ETH")]
X_STAKING_MOVE_LINES = [4, 6, 10]
X_NEAR_MIDNIGHT_LINES = [7, 9]


class TestRevolutCryptoDates:
    """#90: the two date styles of the crypto layout — Revolut's app (US, 12-hour) and Revolut X (day first, 24-hour) —
    read as the local moment written, never converted (the file names no time zone)."""

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            # Revolut's app: US, 12-hour, abbreviated or full month
            ("May 5, 2020, 10:10:57 PM", datetime(2020, 5, 5, 22, 10, 57)),
            ("Jan 15, 2025, 12:23:31 AM", datetime(2025, 1, 15, 0, 23, 31)),
            ("Jun 1, 2020, 12:05:00 PM", datetime(2020, 6, 1, 12, 5, 0)),
            ("September 24, 2026, 8:12:40 AM", datetime(2026, 9, 24, 8, 12, 40)),
            ("Sept 24, 2026, 8:12:40 AM", datetime(2026, 9, 24, 8, 12, 40)),
            # Revolut X: day first, 24-hour, abbreviated or full month, the British «Sept»
            ("22 Nov 2026, 01:12:50", datetime(2026, 11, 22, 1, 12, 50)),
            ("3 Nov 2026, 09:14:05", datetime(2026, 11, 3, 9, 14, 5)),
            ("24 Sept 2026, 08:12:40", datetime(2026, 9, 24, 8, 12, 40)),
            ("24 Sep 2026, 08:12:40", datetime(2026, 9, 24, 8, 12, 40)),
            ("24 September 2026, 08:12:40", datetime(2026, 9, 24, 8, 12, 40)),
            ("1 January 2027, 00:00:00", datetime(2027, 1, 1, 0, 0, 0)),
            ("31 Dec 2026, 23:59:59", datetime(2026, 12, 31, 23, 59, 59)),
            # The CSV quotes and stray spaces around or inside the cell
            ('"22 Nov 2026,  01:12:50"', datetime(2026, 11, 22, 1, 12, 50)),
            ("  May 5, 2020, 10:10:57 PM  ", datetime(2020, 5, 5, 22, 10, 57)),
        ],
    )
    def test_both_styles_give_the_moment_written(self, text: str, expected: datetime):
        assert _parse_revolut_crypto_moment(text) == expected
        assert _parse_revolut_crypto_datetime(text) == expected.date(), "the day written, never converted"

    @pytest.mark.parametrize(
        "text",
        [
            "",
            "   ",
            "2026-11-22 01:12:50",  # ISO: the Invest layout's, not the crypto one's
            "2026-11-22T01:12:50.000Z",
            "22/11/2026 01:12:50",
            "31 Feb 2026, 10:00:00",  # no such day
            "22 Nov 2026, 25:00:00",  # no such hour
            "22 Nov 2026",  # no time
            "May 5, 2020, 22:10:57 PM",  # a 24-hour time with a 12-hour mark
            "May 5, 2020, 10:10:57",  # US order without AM/PM
            "22 Nov 2026, 10:10:57 PM",  # day first with a 12-hour mark
            "Sept",
        ],
    )
    def test_an_unreadable_date_gives_none(self, text: str):
        assert _parse_revolut_crypto_moment(text) is None
        assert _parse_revolut_crypto_datetime(text) is None

    def test_a_row_with_an_unreadable_date_is_a_rows_unreadable_row_and_gives_nothing(self, tmp_path: Path):
        """A trade or a reward whose date cannot be read is left out and listed by ``rows_unreadable`` (lane K3c G4); the readable row still imports."""
        path = _write(
            tmp_path,
            CRYPTO_HEADER,
            [
                _crypto_row("BTC", "Buy", "0.001", "22 Nov 2026, 10:00:00"),
                _crypto_row("ETH", "Buy", "0.01", "31 Feb 2026, 10:00:00"),
                _crypto_row("SOL", "Staking reward", "0.5", "2026-11-22 10:00:00"),
            ],
        )

        out = _parse(path)

        assert [(tx.type.value, tx.date) for tx in out.transactions] == [("BUY", date(2026, 11, 22))]
        assert _skipped(out, "rows_unreadable") == [(3, "invalid date"), (4, "invalid date")]
        assert _legacy(out) == []
        assert out.field_todos == []
        assert {info.extracted_symbol for info in out.extracted_assets.values()} == {"BTC"}, "no placeholder for a coin met only on rows left out"


class TestRevolutXSample:
    """#90, end to end on the synthetic Revolut X sample (invented values): types, signs, quantities verbatim, currencies,
    fees linked to their trade, the staking rewards with their todo, the two info notes."""

    def test_every_row_has_the_type_sign_quantity_cash_and_coin_of_its_line(self):
        out = _parse(SAMPLE_DIR / X_SAMPLE)

        assert out.validation_issues == [], out.validation_issues
        got = [(tx.type.value, tx.date.isoformat(), tx.quantity, tx.cash.amount if tx.cash else None, tx.cash.code if tx.cash else None, _symbol(out, tx.asset_id)) for tx in out.transactions]
        expected = [(kind, day, Decimal(quantity), Decimal(amount) if amount is not None else None, currency, coin) for kind, day, quantity, amount, currency, coin in X_EXPECTED_ROWS]
        assert got == expected
        assert all(tx.broker_id == BROKER_ID for tx in out.transactions)

    def test_the_tiny_reward_quantities_are_kept_verbatim(self):
        """0.00000082 and 0.00000007 ETH: exact decimals, never rounded or turned into a float."""
        out = _parse(SAMPLE_DIR / X_SAMPLE)
        eth_rewards = [tx.quantity for tx in out.transactions if tx.type == TransactionType.REWARD and _symbol(out, tx.asset_id) == "ETH"]

        assert eth_rewards == [Decimal("0.00000082"), Decimal("0.00000007")]
        assert all(isinstance(quantity, Decimal) for quantity in eth_rewards)
        assert [format(quantity, "f") for quantity in eth_rewards] == ["0.00000082", "0.00000007"]

    def test_each_fee_names_the_trade_of_its_row_and_takes_its_coin(self):
        out = _parse(SAMPLE_DIR / X_SAMPLE)

        assert_expected_charge_links(
            out,
            f"{PLUGIN_CODE} [{X_SAMPLE}]",
            linked=[
                (_row("FEE", "2026-11-03", "-0.15", "EUR", "SOL"), _row("BUY", "2026-11-03", "-150.00", "EUR", "SOL")),
                (_row("FEE", "2026-11-04", "-0.14", "EUR", "ETH"), _row("BUY", "2026-11-04", "-140.00", "EUR", "ETH")),
                (_row("FEE", "2026-11-06", "-0.08", "EUR", "ADA"), _row("BUY", "2026-11-06", "-80.00", "EUR", "ADA")),
                (_row("FEE", "2026-11-21", "-0.06", "EUR", "SOL"), _row("SELL", "2026-11-21", "59.50", "EUR", "SOL")),
            ],
            free=[],
        )
        assert_charge_link_structure(out, f"{PLUGIN_CODE} [{X_SAMPLE}]")

    def test_a_reward_invents_nothing_and_shares_its_coins_placeholder(self):
        """A reward carries units only: no cash, no cost, no mode, no link, no fee after it; the file gives no value. Its
        asset is the placeholder of its coin, the same one the coin's trades use."""
        out = _parse(SAMPLE_DIR / X_SAMPLE)
        placeholder = {symbol: asset_id for asset_id, info in out.extracted_assets.items() for symbol in [info.extracted_symbol]}

        assert len(out.extracted_assets) == 3 and sorted(placeholder) == ["ADA", "ETH", "SOL"], "one placeholder per coin, none for a coin only staked"
        trade_asset = {_symbol(out, tx.asset_id): tx.asset_id for tx in out.transactions if tx.type in (TransactionType.BUY, TransactionType.SELL)}
        for index, _line, coin in X_REWARDS:
            tx = out.transactions[index]
            assert tx.type == TransactionType.REWARD, f"#{index}: {tx.type.value}"
            assert (tx.cash, tx.cost_basis_override, tx.cost_basis_mode, tx.ref, tx.parent_ref, tx.link_uuid) == (None, None, None, None, None, None), f"#{index}: {tx}"
            assert tx.quantity > 0
            assert tx.asset_id == placeholder[coin] == trade_asset[coin], f"#{index}: the reward's asset is not its coin's trades'"
            assert {"import", "revolut", "staking"} <= set(tx.tags or [])
            follower = out.transactions[index + 1] if index + 1 < len(out.transactions) else None
            assert follower is None or follower.type != TransactionType.FEE, f"#{index}: a FEE follows the reward"

    def test_each_reward_asks_for_its_value_on_its_own_index(self):
        """One blocking ``reward_value`` todo per reward, on the reward's index, naming its line and its coin; no other todo."""
        out = _parse(SAMPLE_DIR / X_SAMPLE)

        assert [(todo.tx_index, todo.field, todo.severity, todo.reason_code) for todo in out.field_todos] == [(index, "cost_basis_override", "blocker", REWARD_VALUE) for index, _, _ in X_REWARDS]
        for todo, (_index, line, coin) in zip(out.field_todos, X_REWARDS, strict=True):
            assert out.transactions[todo.tx_index].type == TransactionType.REWARD
            assert todo.message.startswith(f"Line {line}:") and f"this {coin} reward" in todo.message, todo.message

    def test_the_sample_gives_the_two_info_notes_and_no_warning(self):
        out = _parse(SAMPLE_DIR / X_SAMPLE)

        assert sorted(notice.code for notice in out.warnings) == sorted([STAKING_MOVES_CODE, LOCAL_TIME_CODE]), [(n.code, n.message) for n in out.warnings]
        assert all(notice.severity == "info" and not (notice.context or {}).get("report_issue") for notice in out.warnings)
        assert _legacy(out) == []

    def test_the_staking_moves_note_lists_the_stake_and_unstake_rows_with_their_lines(self):
        out = _parse(SAMPLE_DIR / X_SAMPLE)
        lines = _file_rows(SAMPLE_DIR / X_SAMPLE)

        notice = _the_notice(out, STAKING_MOVES_CODE)
        assert notice.context == {"count": 3}
        assert ": 3." in notice.message  # English fallback, «…: n.» (the UI words it in four languages)
        (evidence,) = notice.evidence
        assert evidence.headers == lines[1]
        assert evidence.row_numbers == X_STAKING_MOVE_LINES
        assert evidence.rows == [lines[line] for line in X_STAKING_MOVE_LINES], "each evidence row is the file's line it names"
        assert [row[1] for row in evidence.rows] == ["Stake", "Stake", "Unstake"]

    def test_the_local_time_note_lists_the_imported_rows_near_midnight(self):
        """Lines 7 (00:41:09) and 9 (23:18:27); line 8 (06:56:01) and every trade are far from midnight."""
        out = _parse(SAMPLE_DIR / X_SAMPLE)
        lines = _file_rows(SAMPLE_DIR / X_SAMPLE)

        notice = _the_notice(out, LOCAL_TIME_CODE)
        assert notice.context == {"count": 2}
        assert ": 2." in notice.message  # English fallback, «…: n.»
        (evidence,) = notice.evidence
        assert evidence.headers == lines[1]
        assert evidence.row_numbers == X_NEAR_MIDNIGHT_LINES
        assert evidence.rows == [lines[line] for line in X_NEAR_MIDNIGHT_LINES]

    def test_the_sample_is_parsed_the_same_twice(self):
        assert _parse(SAMPLE_DIR / X_SAMPLE).model_dump(mode="json") == _parse(SAMPLE_DIR / X_SAMPLE).model_dump(mode="json")


class TestRevolutStakingRows:
    """#90 on invented rows: Stake and Unstake in any case, rewards without a positive quantity, unsupported types."""

    def test_stake_and_unstake_in_any_case_are_one_info_note(self, tmp_path: Path):
        path = _write(
            tmp_path,
            CRYPTO_HEADER,
            [
                _crypto_row("BTC", "Buy", "0.001", "22 Nov 2026, 10:00:00"),  # line 2: the presence barrier
                _crypto_row("DOT", "stake", "3", "22 Nov 2026, 11:00:00"),
                _crypto_row("DOT", "UNSTAKE", "1", "23 Nov 2026, 23:30:00"),  # near midnight, but not imported: not listed
                _crypto_row("BTC", "unStake", "0.001", "24 Nov 2026, 11:00:00"),
                _crypto_row("BTC", " Stake ", "0.001", "25 Nov 2026, 11:00:00"),
            ],
        )

        out = _parse(path)

        assert [tx.type.value for tx in out.transactions] == ["BUY"]
        notice = _the_notice(out, STAKING_MOVES_CODE)
        assert notice.context == {"count": 4}
        assert notice.evidence[0].row_numbers == [3, 4, 5, 6]
        assert [row[1] for row in notice.evidence[0].rows] == ["stake", "UNSTAKE", "unStake", " Stake "]
        assert _legacy(out) == [], "a staking move is no warning"
        assert _notices(out, LOCAL_TIME_CODE) == [], "a row left out is not listed near midnight"
        assert {info.extracted_symbol for info in out.extracted_assets.values()} == {"BTC"}, "DOT is only staked: no placeholder"

    def test_a_coin_is_named_as_bitvavo_and_cryptocom_name_it(self, tmp_path: Path):
        """The placeholder of a coin comes from ``_brim_io.crypto_asset_id`` (D0-bis K3-7, IP's answer «a», 16/12/2026):
        the same name in the asset matching whatever broker it comes from, once per symbol."""
        out = _parse(_write(tmp_path, CRYPTO_HEADER, [_crypto_row("BTC", "Buy", "0.001", "22 Nov 2026, 10:00:00"), _crypto_row("BTC", "Buy", "0.002", "23 Nov 2026, 10:00:00")]))

        assert [(info.extracted_symbol, info.extracted_isin, info.extracted_name) for info in out.extracted_assets.values()] == [("BTC", None, "BTC (Crypto)")]

    def test_a_file_without_staking_moves_has_no_staking_note(self, tmp_path: Path):
        out = _parse(_write(tmp_path, CRYPTO_HEADER, [_crypto_row("BTC", "Buy", "0.001", "22 Nov 2026, 10:00:00")]))

        assert out.warnings == []

    def test_a_reward_in_any_case_is_a_reward(self, tmp_path: Path):
        out = _parse(_write(tmp_path, CRYPTO_HEADER, [_crypto_row("SOL", "STAKING REWARD", "0.5", "22 Nov 2026, 10:00:00"), _crypto_row("SOL", "staking Reward", "0.25", "23 Nov 2026, 10:00:00")]))

        assert [(tx.type.value, tx.quantity) for tx in out.transactions] == [("REWARD", Decimal("0.5")), ("REWARD", Decimal("0.25"))]
        assert [todo.tx_index for todo in out.field_todos] == [0, 1]

    @pytest.mark.parametrize("quantity", ["0", "-0.5", "", "abc"])
    def test_a_reward_without_a_positive_quantity_is_a_rows_unreadable_row(self, tmp_path: Path, quantity: str):
        """Nothing imported, no todo, no placeholder, not listed near midnight (00:30): one ``rows_unreadable`` row only."""
        path = _write(tmp_path, CRYPTO_HEADER, [_crypto_row("BTC", "Buy", "0.001", "22 Nov 2026, 10:00:00"), _crypto_row("AVAX", "Staking reward", quantity, "23 Nov 2026, 00:30:00")])

        out = _parse(path)

        assert [tx.type.value for tx in out.transactions] == ["BUY"]
        assert _skipped(out, "rows_unreadable") == [(3, "staking reward without a positive quantity")]
        assert _legacy(out) == []
        assert out.field_todos == []
        assert {info.extracted_symbol for info in out.extracted_assets.values()} == {"BTC"}
        assert _notices(out, LOCAL_TIME_CODE) == []

    @pytest.mark.parametrize("kind", ["Send", "Receive", "Exchange", "Airdrop"])
    def test_other_types_are_a_rows_not_recognized_row_without_a_placeholder(self, tmp_path: Path, kind: str):
        path = _write(tmp_path, CRYPTO_HEADER, [_crypto_row("BTC", "Buy", "0.001", "22 Nov 2026, 10:00:00"), _crypto_row("XRP", kind, "10", "23 Nov 2026, 23:30:00")])

        out = _parse(path)

        assert [tx.type.value for tx in out.transactions] == ["BUY"]
        assert _skipped(out, "rows_not_recognized") == [(3, f"unknown crypto type: '{kind}'")], "the original casing"
        assert [notice.code for notice in out.warnings] == ["rows_not_recognized"], "neither info note: no staking move, the row near midnight is not imported"
        assert out.warnings[0].severity == "warning" and (out.warnings[0].context or {}).get("report_issue") is True and "beta" not in (out.warnings[0].context or {}), "stable plugin: asks for a report, no beta key"
        assert {info.extracted_symbol for info in out.extracted_assets.values()} == {"BTC"}


#: A row's time and whether it lies within two hours of midnight (hour < 2 or ≥ 22), in both styles.
_X_TIMES = [("00:00:00", True), ("01:59:59", True), ("02:00:00", False), ("12:00:00", False), ("21:59:59", False), ("22:00:00", True), ("23:59:59", True)]
_US_TIMES = [
    ("12:00:00 AM", True),  # midnight
    ("12:30:00 AM", True),
    ("1:59:59 AM", True),
    ("2:00:00 AM", False),
    ("12:30:00 PM", False),  # noon: where 12-hour parsing usually slips
    ("9:59:59 PM", False),
    ("10:00:00 PM", True),
    ("11:59:59 PM", True),
]
#: (the probe's stamp, whether it is listed, a row of the same style at noon two days before: the presence barrier)
NEAR_MIDNIGHT_CASES = [pytest.param(f"22 Nov 2026, {clock}", listed, "20 Nov 2026, 12:00:00", id=f"x-{clock}") for clock, listed in _X_TIMES] + [pytest.param(f"Nov 22, 2026, {clock}", listed, "Nov 20, 2026, 12:00:00 PM", id=f"us-{clock}") for clock, listed in _US_TIMES]


class TestRevolutNearMidnight:
    """#90: the file writes the user's local time without naming its zone, so an imported row within two hours of midnight
    is listed in the info note ``revolut_local_time`` (another zone could put it on another day). Its day stays the one
    written."""

    @pytest.mark.parametrize(("stamp", "listed", "noon"), NEAR_MIDNIGHT_CASES)
    @pytest.mark.parametrize("kind", ["Buy", "Staking reward"])
    def test_the_boundaries_of_the_two_hours(self, tmp_path: Path, stamp: str, listed: bool, noon: str, kind: str):
        path = _write(tmp_path, CRYPTO_HEADER, [_crypto_row("BTC", "Buy", "0.001", noon), _crypto_row("ETH", kind, "0.01", stamp)])

        out = _parse(path)

        assert [tx.date for tx in out.transactions if tx.type != TransactionType.FEE] == [date(2026, 11, 20), date(2026, 11, 22)], "presence barrier: both rows imported, on the days written"
        notes = _notices(out, LOCAL_TIME_CODE)
        if listed:
            assert len(notes) == 1 and notes[0].evidence[0].row_numbers == [3] and notes[0].context == {"count": 1}, [(n.code, n.message) for n in out.warnings]
        else:
            assert notes == [], [(n.code, n.message) for n in out.warnings]

    def test_the_day_written_is_kept_on_both_sides_of_midnight(self, tmp_path: Path):
        path = _write(
            tmp_path,
            CRYPTO_HEADER,
            [
                _crypto_row("BTC", "Buy", "0.001", "22 Nov 2026, 23:30:00"),
                _crypto_row("BTC", "Sell", "0.001", "23 Nov 2026, 00:30:00"),
                _crypto_row("BTC", "Buy", "0.001", "Nov 23, 2026, 11:30:00 PM"),
                _crypto_row("BTC", "Sell", "0.001", "Nov 24, 2026, 12:30:00 AM"),
            ],
        )

        out = _parse(path)

        assert [(tx.type.value, tx.date) for tx in out.transactions] == [("BUY", date(2026, 11, 22)), ("SELL", date(2026, 11, 23)), ("BUY", date(2026, 11, 23)), ("SELL", date(2026, 11, 24))]
        assert _the_notice(out, LOCAL_TIME_CODE).evidence[0].row_numbers == [2, 3, 4, 5]


# The info notes of the crypto layout, and the UI languages they must be worded in.
INFO_NOTES = (STAKING_MOVES_CODE, LOCAL_TIME_CODE)
UI_LANGUAGES = ("en", "it", "fr", "es")


def _entry(catalogue: Dict[str, object], key: str) -> object:
    """The entry at a dotted i18n key, or None when a part of the path is missing."""
    node: object = catalogue
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


class TestWhatTheWizardWords:
    """#90: the two info notes are in the four languages — ``importWizard.brimNotice.<code>`` for the message and
    ``importWizard.brimEvidence.<code>`` for the comment under the evidence — read from the catalogue sources without the
    English fallback (``load_catalog(language, fallback=False)``), as test_brim_traderepublic.py section E does."""

    def test_the_notes_listed_here_are_the_ones_the_plugin_gives(self):
        """Positive control: the Revolut X sample gives both codes, as info notes that ask for no report."""
        out = _parse(SAMPLE_DIR / X_SAMPLE)

        assert sorted(notice.code for notice in out.warnings) == sorted(INFO_NOTES)
        assert all(notice.severity == "info" and not (notice.context or {}).get("report_issue") for notice in out.warnings)

    @pytest.mark.parametrize("language", UI_LANGUAGES)
    def test_every_note_and_its_evidence_comment_have_a_wording(self, language: str):
        catalogue = load_catalog(language, fallback=False)
        keys = [f"importWizard.{family}.{code}" for code in INFO_NOTES for family in ("brimNotice", "brimEvidence")]

        missing = [key for key in keys if not (isinstance(_entry(catalogue, key), str) and str(_entry(catalogue, key)).strip())]

        assert not missing, f"{language}.json: {missing} missing or empty — the wizard would show the plugin's English"

    @pytest.mark.parametrize("language", UI_LANGUAGES)
    def test_the_count_reaches_the_message(self, language: str):
        """Each message names ``{count}``: the notice's ``context.count`` is its only value."""
        catalogue = load_catalog(language, fallback=False)

        assert all("{count" in str(_entry(catalogue, f"importWizard.brimNotice.{code}")) for code in INFO_NOTES)


# =============================================================================
# NUMBERS — with both separators, the decimal mark is the last one
# =============================================================================


def _numbers(out: BRIMParseOutput) -> List[Tuple[str, Decimal, Optional[Decimal]]]:
    """Each transaction as (type, quantity, cash amount or None)."""
    return [(tx.type.value, tx.quantity, tx.cash.amount if tx.cash else None) for tx in out.transactions]


def _assert_numbers(out: BRIMParseOutput, expected: Sequence[Tuple[str, str, str]]) -> None:
    """The output is exactly ``expected`` (type, quantity, cash amount), nothing refused and nothing warned."""
    got = _numbers(out)
    context = f"validation issues {[(issue.row, issue.code) for issue in out.validation_issues]}, warnings {[notice.message for notice in out.warnings]}"
    assert got == [(kind, Decimal(quantity), Decimal(amount)) for kind, quantity, amount in expected], context
    assert out.validation_issues == [] and out.warnings == [], context


class TestRevolutNumbers:
    """Money cells and quantities of both layouts. Invented rows, all far from midnight.

    RED before the fix: a money cell with a dot then a comma; a quantity with both separators, in either order. Guards,
    green before and after: a money cell with a comma then a dot, a lone decimal comma.
    """

    @pytest.mark.parametrize(
        ("written", "read"),
        [
            pytest.param("€1.234,56", "1234.56", id="dot-then-comma"),
            pytest.param("€1.234.567,89", "1234567.89", id="dot-groups-then-comma"),
            pytest.param("€1,234.56", "1234.56", id="comma-then-dot"),
            pytest.param("€1,234,567.89", "1234567.89", id="comma-groups-then-dot"),
            pytest.param("€0,01", "0.01", id="lone-comma"),
        ],
    )
    def test_invest_amount(self, tmp_path: Path, written: str, read: str):
        """``Total Amount`` of a cash top-up."""
        out = _parse(_write(tmp_path, INVEST_HEADER, [f'2024-03-01T08:00:00.000Z,,CASH TOP-UP,,,"{written}",EUR,1.00']))

        _assert_numbers(out, [("DEPOSIT", "0", read)])

    @pytest.mark.parametrize(
        ("written", "read"),
        [
            pytest.param("1.000,5", "1000.5", id="dot-then-comma"),
            pytest.param("1.234.567,5", "1234567.5", id="dot-groups-then-comma"),
            pytest.param("1,000.5", "1000.5", id="comma-then-dot"),
            pytest.param("1,234,567.5", "1234567.5", id="comma-groups-then-dot"),
            pytest.param("0,5", "0.5", id="lone-comma"),
        ],
    )
    @pytest.mark.parametrize(("kind", "quantity_sign", "amount"), [pytest.param("BUY", "", "-500", id="buy"), pytest.param("SELL", "-", "500", id="sell")])
    def test_invest_quantity(self, tmp_path: Path, kind: str, quantity_sign: str, amount: str, written: str, read: str):
        """``Quantity`` of a buy and of a sale."""
        out = _parse(_write(tmp_path, INVEST_HEADER, [f'2024-03-01T08:00:00.000Z,AAPL,{kind} - MARKET,"{written}",€0.50,€500,EUR,1.00']))

        _assert_numbers(out, [(kind, f"{quantity_sign}{read}", amount)])

    @pytest.mark.parametrize(
        ("value", "fee", "read_value", "read_fee"),
        [
            pytest.param("€1.234,56", "€1.002,50", "1234.56", "1002.50", id="dot-then-comma"),
            pytest.param("€1.234.567,89", "€1.234.000,25", "1234567.89", "1234000.25", id="dot-groups-then-comma"),
            pytest.param("€1,234.56", "€1,002.50", "1234.56", "1002.50", id="comma-then-dot"),
        ],
    )
    def test_crypto_value_and_fee(self, tmp_path: Path, value: str, fee: str, read_value: str, read_fee: str):
        """``Value`` and ``Fees`` of a crypto buy."""
        out = _parse(_write(tmp_path, CRYPTO_HEADER, [_crypto_row("BTC", "Buy", "0.5", "22 Nov 2026, 12:00:00", value=value, fees=fee)]))

        _assert_numbers(out, [("BUY", "0.5", f"-{read_value}"), ("FEE", "0", f"-{read_fee}")])

    @pytest.mark.parametrize(
        ("written", "read"),
        [
            pytest.param("1.000,5", "1000.5", id="dot-then-comma"),
            pytest.param("1,000.5", "1000.5", id="comma-then-dot"),
            pytest.param("0,5", "0.5", id="lone-comma"),
        ],
    )
    @pytest.mark.parametrize(("kind", "tx_type", "quantity_sign", "amount"), [pytest.param("Buy", "BUY", "", "-5", id="buy"), pytest.param("Sell", "SELL", "-", "5", id="sell")])
    def test_crypto_quantity(self, tmp_path: Path, kind: str, tx_type: str, quantity_sign: str, amount: str, written: str, read: str):
        """``Quantity`` of a crypto buy and sale."""
        out = _parse(_write(tmp_path, CRYPTO_HEADER, [_crypto_row("BTC", kind, written, "22 Nov 2026, 12:00:00")]))

        _assert_numbers(out, [(tx_type, f"{quantity_sign}{read}", amount)])


# =============================================================================
# INVEST — short rows, and rows with no currency
# =============================================================================


def _invest(ticker: str, kind: str, quantity: str, total: str, currency: str) -> str:
    return f"2024-03-01T08:00:00.000Z,{ticker},{kind},{quantity},,{total},{currency},1.00"


#: The good row on both sides of the row under test.
_INVEST_GOOD = _invest("AAPL", "BUY - MARKET", "2", "€200", "EUR")


def _parse_between(tmp_path: Path, row: str) -> BRIMParseOutput:
    """``row`` on line 3, between two good rows, with their barrier: they are imported, and theirs is the only security."""
    try:
        out = _parse(_write(tmp_path, INVEST_HEADER, [_INVEST_GOOD, row, _INVEST_GOOD]))
    except BRIMParseError as error:
        pytest.fail(f"one row refuses the whole file: {error}")
    assert _numbers(out) == [("BUY", Decimal("2"), Decimal("-200"))] * 2, "the row is left out whole, the rows beside it are imported"
    assert out.validation_issues == []
    assert [asset.extracted_symbol for asset in out.extracted_assets.values()] == ["AAPL"], "the security of a row left out is not offered"
    return out


class TestInvestShortRows:
    """RED before the change: one short row refused the whole file."""

    @pytest.mark.parametrize("cells", range(1, 7))
    def test_a_row_cut_before_a_cell_it_needs_is_listed(self, tmp_path: Path, cells: int):
        """Cut after ``Date``, ``Ticker``… and, last, after ``Total Amount``: ``Currency`` is the last cell it needs."""
        out = _parse_between(tmp_path, ",".join(_invest("MSFT", "BUY - MARKET", "3", "€300", "EUR").split(",")[:cells]))

        assert_left_out(out, {3: "insufficient columns"}, ROWS_UNREADABLE)
        assert [notice.code for notice in out.warnings] == [ROWS_UNREADABLE]

    def test_a_total_line_is_listed(self, tmp_path: Path):
        out = _parse_between(tmp_path, "Total,400")

        assert_left_out(out, {3: "insufficient columns"}, ROWS_UNREADABLE)

    def test_a_row_without_its_fx_rate_is_imported(self, tmp_path: Path):
        """Guard, green before and after: nobody reads ``FX Rate``."""
        out = _parse(_write(tmp_path, INVEST_HEADER, [_INVEST_GOOD.rsplit(",", 1)[0]]))

        _assert_numbers(out, [("BUY", "2", "-200")])

    def test_a_row_without_its_price_is_imported(self, tmp_path: Path):
        """Guard, green before and after: nobody reads ``Price per share`` either; the header puts it last, so that a row can lack it."""
        header = "Date,Ticker,Type,Quantity,Total Amount,Currency,FX Rate,Price per share"
        out = _parse(_write(tmp_path, header, ["2024-03-01T08:00:00.000Z,AAPL,BUY - MARKET,2,€200,EUR"]))

        _assert_numbers(out, [("BUY", "2", "-200")])

    def test_a_file_without_the_currency_column_has_no_short_row(self, tmp_path: Path):
        """Guard, green before and after: a column the file does not have is not a missing cell; the symbol names the currency."""
        header = "Date,Ticker,Type,Quantity,Price per share,Total Amount,FX Rate"
        out = _parse(_write(tmp_path, header, ["2024-03-01T08:00:00.000Z,AAPL,BUY - MARKET,2,,€200,1.00"]))

        _assert_numbers(out, [("BUY", "2", "-200")])
        assert out.transactions[0].cash.code == "EUR"


class TestInvestWithoutACurrency:
    """An empty ``Currency`` cell: the symbol of ``Total Amount`` names the currency, and without one nobody does."""

    ROWS = {
        "purchase": ("MSFT", "BUY - MARKET", "3"),
        "sale": ("MSFT", "SELL - MARKET", "3"),
        "dividend": ("MSFT", "DIVIDEND", ""),
        "top-up": ("", "CASH TOP-UP", ""),
        "custody fee": ("", "CUSTODY FEE", ""),
    }

    @pytest.mark.parametrize(("total", "code"), [("$200", "USD"), ("€200", "EUR"), ("£200", "GBP")])
    def test_the_symbol_names_the_currency(self, tmp_path: Path, total: str, code: str):
        """Guard, green before and after."""
        out = _parse(_write(tmp_path, INVEST_HEADER, [_invest("MSFT", "BUY - MARKET", "3", total, "")]))

        _assert_numbers(out, [("BUY", "3", "-200")])
        assert out.transactions[0].cash.code == code

    @pytest.mark.parametrize("name", ROWS)
    def test_an_amount_with_no_symbol_is_listed(self, tmp_path: Path, name: str):
        """RED before the change: the amount was read in US dollars."""
        ticker, kind, quantity = self.ROWS[name]
        total = "-200" if name == "custody fee" else "200"
        out = _parse_between(tmp_path, _invest(ticker, kind, quantity, total, ""))

        assert_left_out(out, {3: "missing currency"}, ROWS_UNREADABLE)
        assert [notice.code for notice in out.warnings] == [ROWS_UNREADABLE]

    @pytest.mark.parametrize("total", ["", "0", "0.00"])
    @pytest.mark.parametrize("name", ROWS)
    def test_with_no_amount_the_currency_is_not_asked(self, tmp_path: Path, name: str, total: str):
        """Guard, green before and after: the row gives what it gives with its currency written."""
        ticker, kind, quantity = self.ROWS[name]
        named, unnamed = (_parse(_write(tmp_path, INVEST_HEADER, [_INVEST_GOOD, _invest(ticker, kind, quantity, total, currency)])) for currency in ("EUR", ""))

        assert unnamed == named
        assert _skipped(unnamed, ROWS_UNREADABLE) == []


class TestInvestSplitWithoutACurrency:
    """A split's zero cost takes the row's currency, else the file's most frequent, else the symbol's (``test_brim_economic_rows.py``)."""

    @pytest.mark.parametrize("total", ["", "0"])
    def test_with_none_of_the_three_the_split_is_listed(self, tmp_path: Path, total: str):
        """RED before the change: the cost was in US dollars. No row of the file has a ``Currency``."""
        good = _invest("AAPL", "BUY - MARKET", "2", "€200", "")
        out = _parse(_write(tmp_path, INVEST_HEADER, [good, _invest("MSFT", "STOCK SPLIT", "10", total, ""), good]))

        assert _numbers(out) == [("BUY", Decimal("2"), Decimal("-200"))] * 2
        assert_left_out(out, {3: "missing currency"}, ROWS_UNREADABLE)
        assert [asset.extracted_symbol for asset in out.extracted_assets.values()] == ["AAPL"]
        assert out.field_todos == []

    def test_a_code_that_is_no_currency_is_not_the_most_frequent_one(self, tmp_path: Path):
        """RED before the change: two rows in «XXX» gave the split a cost in XXX. Now they are listed, and the one EUR row decides."""
        bad = _invest("AAPL", "BUY - MARKET", "2", "€200", "XXX")
        out = _parse(_write(tmp_path, INVEST_HEADER, [bad, bad, _INVEST_GOOD, _invest("AAPL", "STOCK SPLIT", "10", "", "")]))

        assert _numbers(out) == [("BUY", Decimal("2"), Decimal("-200")), ("ADJUSTMENT", Decimal("10"), None)]
        assert out.transactions[-1].cost_basis_override.code == "EUR"
        assert_left_out(out, {2: "invalid currency: 'XXX'", 3: "invalid currency: 'XXX'"}, ROWS_UNREADABLE)
