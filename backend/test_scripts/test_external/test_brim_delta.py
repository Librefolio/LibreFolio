"""
Test Suite: the Delta plugin — ``broker_delta``, its linked charges (project 66, wave P4a)

The rest of Delta (detection, the parse of its sample) is pinned by the suite parametrized over every plugin, ``test_brim_providers.py``. This module pins what wave
P4a adds, from the P2 contract (§2, §8) and the decisions D10/D10b of 16/11 (``domande-FEE.md``, «Plugin per plugin»,
«Regole che valgono per ogni plugin»):

- the fiat ``Fee amount`` of a row names the operation of that same row as its parent (``parent_ref`` = its ``ref``),
  with its asset and its broker: a fiat-backed BUY or SELL, a DIVIDEND, a fiat DEPOSIT or WITHDRAW; the currency of the
  fee is never judged (rule 4);
- a row whose operation is an ADJUSTMENT (a crypto-to-crypto BUY/SELL, a crypto DEPOSIT or WITHDRAW) gives no parent:
  its fiat fee stays free (an ADJUSTMENT is not a parent type; ``_create_linked_charge`` decides it);
- a crypto-denominated fee is itself an ADJUSTMENT, not a charge: it names nothing;
- the link adds names only: every row equals the previous version's (snapshot at HEAD a2e85db13, plugin 1.0.0) except
  ``ref``/``parent_ref``, and reimporting the sample over the previous version's rows adds nothing;
- the plugin version goes up.

Lane K3c G5, decision D1 (plugin 1.2.0, a MINOR bump: a row stops being imported): a BUY or SELL whose quote currency is a crypto
(crypto-to-crypto) is LEFT OUT WHOLE, with its fee, and listed in the shared ``rows_not_recognized`` notice; it used to be half
imported as an ADJUSTMENT of its base leg. So the sample's lines 2 (BUY ETH for BTC, fee 0.1 BNB) and 3 (SELL SOL for ETH) give
nothing any more: 7 transactions instead of 10, one crypto fee (line 4's 0.001 DOT, the coded ``crypto_fee_as_adjustment``), and
the fake asset ids of the rows left shift (ETH, BNB and SOL are no longer extracted), so the snapshot is compared by symbol.

The sample has one fiat fee (the dividend's); its other fees are in crypto. The fiat BUY/SELL, DEPOSIT/WITHDRAW, the fees
beside an ADJUSTMENT and the fee in another currency are INVENTED rows written in ``tmp_path``, never in the
repository's sample.

No simple input makes a Delta parent fail the validation while its fee passes (the plugin skips, before creating it, a
row whose amount or quantity would be refused): the refused-parent path has no test here.

Red before the code change: the expected links (sample and invented rows) and the version. Green before and after
(guards): the structure, the snapshot comparison, the reimport, the free charges, the crypto fees.

The reimport opens a private in-memory SQLite per test and disposes it: no server, no shared database.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import pytest

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMParseOutput
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_charge_links import (
    PreviousOutput,
    RowKey,
    assert_charge_link_structure,
    assert_expected_charge_links,
    assert_reimport_adds_nothing,
    changes_besides_links,
    load_previous_snapshot,
    private_broker,
    version_tuple,
)
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_delta"
ROWS_NOT_RECOGNIZED = "rows_not_recognized"
CRYPTO_FEE_CODE = "crypto_fee_as_adjustment"
#: Decision D1 (lane K3c G5, plugin 1.2.0): the sample lines that are crypto-to-crypto trades, left out whole with their fee. The
#: snapshot of 1.0.0 holds their rows (two ADJUSTMENTs of the base leg and the 0.1 BNB fee ADJUSTMENT), dated these days.
D1_SAMPLE_LINES = {2: "crypto-to-crypto BUY (ETH/BTC): not imported yet", 3: "crypto-to-crypto SELL (SOL/ETH): not imported yet"}
D1_SNAPSHOT_DAYS = {"2023-06-02", "2023-06-01"}
D1_SNAPSHOT_ROWS = 3
SAMPLE_DIR = SampleDir()
# Not 1: every row must carry the broker parse was given, and the snapshot is rebuilt on the same one.
BROKER_ID = 7


def _row(tx_type: str, day: str, amount: str, currency: str, symbol: str | None) -> RowKey:
    """A row of the output: Delta assets have no ISIN, they are named by their symbol."""
    return (tx_type, day, amount, currency, symbol)


#: Per sample: (linked (charge, parent), free charges). Every FEE/TAX of the output must be in one of the two. The
#: crypto fees of the sample (0.1 BNB, 0.001 DOT) are ADJUSTMENTs, not charges: the exhaustive check also proves they
#: name no parent.
EXPECTED: Dict[str, Tuple[List[Tuple[RowKey, RowKey]], List[RowKey]]] = {
    "delta-export.csv": (
        [(_row("FEE", "2023-05-08", "-0.5", "USD", "AAPL"), _row("DIVIDEND", "2023-05-08", "2.5", "USD", "AAPL"))],
        [],
    ),
}
SAMPLES = tuple(EXPECTED)

_HEADER = "Date,Way,Base amount,Base currency (name),Base type,Quote amount,Quote currency,Exchange,Sent/Received from,Sent to,Fee amount,Fee currency (name),Broker,Notes"

# INVENTED rows (amounts, dates and symbols made up), one per case the sample lacks; every key below is unique.
_INVENTED = [
    "2024-01-02 15:00:00-04:00,BUY,2,MSFT,STOCK,800,USD,Nasdaq,,,1.00,USD,eToro,",
    "2024-01-03 15:00:00-04:00,SELL,1,MSFT,STOCK,420,USD,Nasdaq,,,1.10,USD,eToro,",
    "2024-01-04 15:00:00-04:00,DEPOSIT,1000,EUR,FIAT,,,,,,2.00,EUR,eToro,",
    "2024-01-05 15:00:00-04:00,WITHDRAW,200,EUR,FIAT,,,,,,1.25,EUR,eToro,",
    # A crypto-to-crypto BUY with a fiat fee: left out whole, with its fee (D1, 1.2.0; it was an ADJUSTMENT and a free FEE). File line 6.
    "2024-01-06 15:00:00-04:00,BUY,1,ETH,CRYPTO,0.05,BTC,Binance,,,1.40,USD,,",
    # A crypto withdrawal and a crypto deposit (ADJUSTMENTs) with a fiat fee.
    "2024-01-07 15:00:00-04:00,WITHDRAW,0.5,ETH,CRYPTO,,,,MY_WALLET,OTHER,0.60,EUR,,",
    "2024-01-08 15:00:00-04:00,DEPOSIT,0.2,ETH,CRYPTO,,,,OTHER,MY_WALLET,0.30,EUR,,",
    # A fiat-backed BUY with a crypto fee (an ADJUSTMENT, not a charge).
    "2024-01-09 15:00:00-04:00,BUY,0.1,ETH,CRYPTO,300,EUR,Kraken,,,0.001,ETH,,",
    # A USD trade with a EUR fee.
    "2024-01-10 15:00:00-04:00,BUY,3,NVDA,STOCK,450,USD,Nasdaq,,,0.80,EUR,eToro,",
]
_INVENTED_LINKED: List[Tuple[RowKey, RowKey]] = [
    (_row("FEE", "2024-01-02", "-1.00", "USD", "MSFT"), _row("BUY", "2024-01-02", "-800", "USD", "MSFT")),
    (_row("FEE", "2024-01-03", "-1.10", "USD", "MSFT"), _row("SELL", "2024-01-03", "420", "USD", "MSFT")),
    (_row("FEE", "2024-01-04", "-2.00", "EUR", None), _row("DEPOSIT", "2024-01-04", "1000", "EUR", None)),
    (_row("FEE", "2024-01-05", "-1.25", "EUR", None), _row("WITHDRAWAL", "2024-01-05", "-200", "EUR", None)),
    # Rule 4: the currency of a charge is never judged.
    (_row("FEE", "2024-01-10", "-0.80", "EUR", "NVDA"), _row("BUY", "2024-01-10", "-450", "USD", "NVDA")),
]
#: The fiat fees beside an ADJUSTMENT. The plugin gives them the crypto's asset; a free charge keeps the plugin's values. The fee of the
#: crypto-to-crypto BUY of 2024-01-06 is no longer one of them: the row is left out with its fee (D1).
_INVENTED_FREE: List[RowKey] = [
    _row("FEE", "2024-01-07", "-0.60", "EUR", "ETH"),
    _row("FEE", "2024-01-08", "-0.30", "EUR", "ETH"),
]
# D1 (1.2.0): the crypto-to-crypto BUY of line 6 and its fee give nothing (they were "ADJUSTMENT", "FEE" after the WITHDRAWAL's FEE).
_INVENTED_TYPES = ["BUY", "FEE", "SELL", "FEE", "DEPOSIT", "FEE", "WITHDRAWAL", "FEE", "ADJUSTMENT", "FEE", "ADJUSTMENT", "FEE", "BUY", "ADJUSTMENT", "BUY", "FEE"]
_INVENTED_D1_LINE = 6


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _write(tmp_path: Path, rows: Sequence[str]) -> Path:
    path = tmp_path / "delta-linked.csv"
    path.write_text("\n".join([_HEADER, *rows]) + "\n", encoding="utf-8")
    return path


def _parse_invented(tmp_path: Path):
    """The invented file, with its presence barrier: no refused row, and the types in order (the crypto-to-crypto BUY gives nothing, D1)."""
    out = _plugin().parse(_write(tmp_path, _INVENTED), BROKER_ID)
    assert out.validation_issues == [], out.validation_issues
    assert [tx.type.value for tx in out.transactions] == _INVENTED_TYPES, [tx.type.value for tx in out.transactions]
    return out


def _listed(out: BRIMParseOutput, code: str) -> List[Tuple[int, str]]:
    """``(file line, reason)`` of every row the notices of ``code`` list, in their order."""
    return [(number, cells[-1]) for notice in out.warnings if notice.code == code for evidence in notice.evidence for number, cells in zip(evidence.row_numbers, evidence.rows, strict=True)]


def _symbols(out: BRIMParseOutput) -> Dict[int, str]:
    return {fake_id: info.extracted_symbol for fake_id, info in out.extracted_assets.items() if info.extracted_symbol}


def _previous_on_the_new_ids(previous: PreviousOutput, out: BRIMParseOutput, rows: Sequence[TXCreateItem]) -> List[TXCreateItem]:
    """``rows`` of the snapshot with each fake asset id moved to the id the new output gives the same symbol.

    D1 (1.2.0) leaves ETH, BNB and SOL out, so the fake ids of DOT, BTC and AAPL shift (the plugin numbers its assets in the order it meets
    them): an id compared raw would read as a changed asset. A symbol the new output no longer extracts gets an id of its own, below every
    id of the new output, so it can never fall on one of them. On 1.1.0 the mapping is the identity."""
    new_by_symbol = {symbol: fake_id for fake_id, symbol in _symbols(out).items()}
    spare = iter(range(FAKE_ASSET_ID_BASE - 1000, FAKE_ASSET_ID_BASE - 2000, -1))
    moved: Dict[int, int] = {}
    for fake_id, info in previous.extracted_assets.items():
        moved[fake_id] = new_by_symbol.get(info.extracted_symbol) or next(spare)
    return [tx.model_copy(update={"asset_id": moved.get(tx.asset_id, tx.asset_id) if tx.asset_id is not None else None}) for tx in rows]


def test_the_icon_is_the_sites_own():
    """PV-I3 (Privacy): asked to Delta's own site, by the instance; it used to be asked to Google's favicon service, which so
    learned that this instance shows Delta."""
    assert _plugin().icon_url == "https://delta.app/favicon.ico"


class TestDeltaLinkedCharges:
    @pytest.mark.parametrize("sample", SAMPLES)
    def test_the_dividend_fee_names_the_dividend(self, sample: str):
        """RED before P4a: the fiat fee of the dividend row names that dividend; the crypto fees are ADJUSTMENTs and name nothing."""
        linked, free = EXPECTED[sample]
        out = _plugin().parse(SAMPLE_DIR / sample, BROKER_ID)

        assert out.validation_issues == [], f"{sample}: {out.validation_issues}"
        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{sample}]", linked=linked, free=free)

    def test_invented_rows_link_every_parent_type_of_the_file(self, tmp_path: Path):
        """RED before P4a. Invented rows: the fiat fee of a fiat BUY, a SELL, a fiat DEPOSIT, a fiat WITHDRAW and of a trade
        paid in another currency names its row; the fees beside an ADJUSTMENT stay free; the crypto fee names nothing
        (exhaustive)."""
        out = _parse_invented(tmp_path)

        assert_expected_charge_links(out, "invented rows", linked=_INVENTED_LINKED, free=_INVENTED_FREE)

    def test_a_fee_beside_an_adjustment_stays_free(self, tmp_path: Path):
        """Guard (contract §8): a crypto-to-crypto trade, a crypto deposit and a crypto withdrawal are ADJUSTMENTs, not
        parents, so their fiat fees stay free — before and after the link."""
        out = _parse_invented(tmp_path)

        assert_expected_charge_links(out, "invented rows: fees beside an ADJUSTMENT", linked=[], free=_INVENTED_FREE, exhaustive=False)

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_the_crypto_fees_of_the_sample_name_nothing(self, sample: str):
        """The sample's one crypto fee (0.001 DOT, line 4) is an ADJUSTMENT of quantity, not a charge: no ``parent_ref``. The 0.1 BNB fee
        of line 2 is no longer created: its crypto-to-crypto BUY is left out whole, with its fee (D1, 1.2.0; there were two crypto fees)."""
        out = _plugin().parse(SAMPLE_DIR / sample, BROKER_ID)
        crypto_fees = [tx for tx in out.transactions if tx.type == TransactionType.ADJUSTMENT and (tx.description or "").startswith("Delta crypto fee")]
        assert len(crypto_fees) == 1, f"one crypto fee (DOT); {[(tx.type.value, tx.description) for tx in out.transactions]}"

        assert _symbols(out).get(crypto_fees[0].asset_id) == "DOT" and crypto_fees[0].quantity == Decimal("-0.001"), crypto_fees[0]
        assert crypto_fees[0].parent_ref is None, crypto_fees[0].parent_ref
        assert "BNB" not in _symbols(out).values(), "the fee of a row left out registers no asset"

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_the_crypto_fee_note_is_coded_and_the_sample_keeps_no_plain_string(self, sample: str):
        """Lane K3c G5: the note of the DOT fee is ``crypto_fee_as_adjustment`` with its row, amount and currency (no link, no ``beta``);
        the crypto-to-crypto lines are one ``rows_not_recognized`` notice; no «Summary: …» line and no plain string is left."""
        out = _plugin().parse(SAMPLE_DIR / sample, BROKER_ID)

        assert sorted(notice.code for notice in out.warnings) == sorted([CRYPTO_FEE_CODE, ROWS_NOT_RECOGNIZED]), [(notice.code, notice.message) for notice in out.warnings]
        (fee_note,) = [notice for notice in out.warnings if notice.code == CRYPTO_FEE_CODE]
        assert (fee_note.severity, fee_note.context, fee_note.message) == ("warning", {"row": 4, "amount": "0.001", "currency": "DOT"}, "Row 4: crypto-denominated fee 0.001 DOT modeled as ADJUSTMENT")
        assert _listed(out, ROWS_NOT_RECOGNIZED) == sorted(D1_SAMPLE_LINES.items())

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_the_links_are_well_formed(self, sample: str):
        """Guard: every ``ref`` unique, every ``parent_ref`` names a ``ref`` of the output (vacuous before P4a)."""
        assert_charge_link_structure(_plugin().parse(SAMPLE_DIR / sample, BROKER_ID), f"{PLUGIN_CODE} [{sample}]")

    def test_the_links_of_the_invented_rows_are_well_formed(self, tmp_path: Path):
        """Guard: the structure on the invented rows too (vacuous before P4a)."""
        assert_charge_link_structure(_parse_invented(tmp_path), "invented rows")

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_only_the_names_change_from_the_previous_version(self, sample: str):
        """The link adds ``ref``/``parent_ref`` and nothing else — every row equals the snapshot's, in order (type, date, quantity, cash,
        asset, broker, description, tags) — but for the declared change of 1.2.0 (D1): the rows of the two crypto-to-crypto lines and the
        BNB fee of line 2 are taken off the snapshot first, and the assets are compared by symbol (their fake ids shift)."""
        previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
        out = _plugin().parse(SAMPLE_DIR / sample, BROKER_ID)
        kept = [tx for tx in previous.transactions if tx.date.isoformat() not in D1_SNAPSHOT_DAYS]
        assert len(previous.transactions) - len(kept) == D1_SNAPSHOT_ROWS, f"presence barrier: the snapshot holds {D1_SNAPSHOT_ROWS} rows of the crypto-to-crypto lines"

        problems = changes_besides_links(_previous_on_the_new_ids(previous, out, kept), out.transactions)
        assert not problems, f"{sample}: the output changed besides its links and D1 (snapshot HEAD {previous.source_head}):\n  " + "\n  ".join(problems)
        assert sorted(_symbols(out).values()) == ["AAPL", "BTC", "DOT"], "D1: ETH, BNB and SOL were only on the rows left out"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("sample", SAMPLES)
    async def test_reimport_over_the_previous_version_adds_nothing(self, sample: str):
        """Guard (P2 contract §2.1, §8): the sample, reimported over the rows the previous version saved (without links), adds no row.
        The previous rows are saved whole (the three D1 left out too); their fake ids are moved to the new output's by symbol first, so each
        asset is the same real asset on both sides (D1 shifts the fake ids)."""
        plugin = _plugin()
        out = plugin.parse(SAMPLE_DIR / sample, BROKER_ID)
        async with private_broker(f"Reimport {PLUGIN_CODE}") as (session, broker_id):
            previous = load_previous_snapshot(PLUGIN_CODE, sample, broker_id)
            reimported = await assert_reimport_adds_nothing(_previous_on_the_new_ids(previous, out, previous.transactions), plugin, SAMPLE_DIR / sample, broker_id, session)

        assert reimported.transactions, f"{sample}: the criterion ran on an empty output"

    def test_the_crypto_to_crypto_buy_of_the_invented_rows_is_listed_with_its_reason(self, tmp_path: Path):
        """D1: the invented crypto-to-crypto BUY (line 6, a fiat fee) is one ``rows_not_recognized`` row; nothing of it is imported."""
        out = _parse_invented(tmp_path)

        assert _listed(out, ROWS_NOT_RECOGNIZED) == [(_INVENTED_D1_LINE, "crypto-to-crypto BUY (ETH/BTC): not imported yet")]
        assert not [tx for tx in out.transactions if tx.date.isoformat() == "2024-01-06"], "the row and its fee give nothing"

    def test_d1_a_crypto_to_crypto_buy_is_left_out_whole_and_the_fiat_buy_next_to_it_imports(self, tmp_path: Path):
        """Decision D1 (lane K3c G5, plugin 1.2.0): a fiat BUY next to a crypto-to-crypto BUY that pays a crypto fee. The fiat BUY gives
        its one transaction; the crypto-to-crypto row gives nothing — no ADJUSTMENT of its base leg, no fee ADJUSTMENT, no coded fee note —
        and no asset is extracted for its base (SOL), its quote (BTC) or its fee coin (BNB); it is one ``rows_not_recognized`` row."""
        rows = [
            "2024-02-01 15:00:00-04:00,BUY,2,MSFT,STOCK,800,USD,Nasdaq,,,,,eToro,",  # line 2: imported
            "2024-02-02 15:00:00-04:00,BUY,4,SOL (Solana),CRYPTO,0.01,BTC,Binance,,,0.2,BNB,,",  # line 3: left out whole (D1)
        ]

        out = _plugin().parse(_write(tmp_path, rows), BROKER_ID)

        assert [(tx.type.value, tx.date.isoformat()) for tx in out.transactions] == [("BUY", "2024-02-01")], [(tx.type.value, tx.date.isoformat()) for tx in out.transactions]
        assert sorted(_symbols(out).values()) == ["MSFT"], f"no asset of the row left out: {_symbols(out)}"
        assert [(notice.code, notice.severity, notice.context) for notice in out.warnings] == [(ROWS_NOT_RECOGNIZED, "warning", {"count": 1, "report_issue": True})], [(n.code, n.message) for n in out.warnings]
        assert _listed(out, ROWS_NOT_RECOGNIZED) == [(3, "crypto-to-crypto BUY (SOL/BTC): not imported yet")]

    def test_the_version_is_above_the_previous_one(self):
        """RED before P4a: every touched plugin goes up a version (contract §8). Lane K3c G5: 1.2.0, a MINOR bump (a row stops importing, D1)."""
        plugin = _plugin()
        assert plugin.plugin_version == "1.2.0", plugin.plugin_version
        for sample in SAMPLES:
            previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
            assert version_tuple(plugin.plugin_version) > version_tuple(previous.plugin_version), f"{PLUGIN_CODE} {plugin.plugin_version}: not above the snapshot's {previous.plugin_version} ({sample})"
