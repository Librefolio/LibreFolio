"""
Test Suite: SOL is Solana — Bitvavo, CoinTracking, Crypto.com and Delta

«SOL» is the ticker of Solana and also an old ISO 4217 code (the Peruvian sol of 1985): in a crypto report it is always the coin.
What is pinned, wherever one of the four importers asks whether a code is money: a trade, a deposit, a withdrawal, a staking
reward and a fee in SOL move units of the coin, never cash, exactly as the same row in ETH does.

RED before the change: a deposit, a withdrawal, a reward and a fee in SOL were read as money, and refused because «SOL» is no
currency of today; a CoinTracking purchase or sale of SOL was left out as «fiat-to-fiat», a Crypto.com one as «without a crypto currency».

Every row is INVENTED, on the columns of the plugin's sample, and written in ``tmp_path``. No server, no database.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Optional, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers._brim_io import ROWS_NOT_RECOGNIZED
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir

BROKER_ID = 7

#: (type, quantity, «amount currency» or None, the coin or None)
Shape = Tuple[str, str, Optional[str], Optional[str]]


def _parse(folder: Path, name: str, row: str) -> BRIMParseOutput:
    header = (SampleDir() / f"{name}-export.csv").read_text(encoding="utf-8-sig").splitlines()[0]
    assert len(next(csv.reader([header]))) == len(next(csv.reader([row]))), "the row has the cells of the header"
    path = folder / f"{name}.csv"
    path.write_text(f"{header}\n{row}\n", encoding="utf-8")
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(f"broker_{name}")
    assert plugin is not None, f"no BRIM plugin is registered as broker_{name}"
    return plugin.parse(path, BROKER_ID)


def _shapes(out: BRIMParseOutput) -> List[Shape]:
    assert out.validation_issues == []
    return [(tx.type.value, str(tx.quantity), f"{tx.cash.amount} {tx.cash.code}" if tx.cash else None, out.extracted_assets[tx.asset_id].extracted_symbol if tx.asset_id else None) for tx in out.transactions]


#: (plugin, a row with ``{coin}`` where the code stands, what it gives)
CASES = [
    pytest.param("bitvavo", "Europe/Amsterdam,2025-04-10,10:00:00,deposit,{coin},2,,,,,,,Completed,id-1,", [("ADJUSTMENT", "2", None, "{coin}")], id="bitvavo-deposit"),
    pytest.param("bitvavo", "Europe/Amsterdam,2025-04-10,10:00:00,withdrawal,{coin},-2,,,,,,,Completed,id-2,", [("ADJUSTMENT", "-2", None, "{coin}")], id="bitvavo-withdrawal"),
    pytest.param(
        "bitvavo",
        "Europe/Amsterdam,2025-04-10,10:00:00,buy,BTC,0.001,EUR,50000,EUR,-50,{coin},0.01,Completed,id-3,",
        [("BUY", "0.001", "-50 EUR", "BTC"), ("ADJUSTMENT", "-0.01", None, "{coin}")],
        id="bitvavo-fee",
    ),
    pytest.param("cointracking", "Trade,2,{coin},200,EUR,,,Kraken,,,2025-04-10 09:00:00,", [("BUY", "2", "-200 EUR", "{coin}")], id="cointracking-buy"),
    pytest.param("cointracking", "Trade,200,EUR,2,{coin},,,Kraken,,,2025-04-10 09:00:00,", [("SELL", "-2", "200 EUR", "{coin}")], id="cointracking-sell"),
    pytest.param("cointracking", "Deposit,2,{coin},,,,,Kraken,,,2025-04-10 09:00:00,", [("ADJUSTMENT", "2", None, "{coin}")], id="cointracking-deposit"),
    pytest.param("cointracking", "Withdrawal,,,2,{coin},,,Kraken,,,2025-04-10 09:00:00,", [("ADJUSTMENT", "-2", None, "{coin}")], id="cointracking-withdrawal"),
    pytest.param("cointracking", "Staking,2,{coin},,,,,Kraken,,,2025-04-10 09:00:00,", [("REWARD", "2", None, "{coin}")], id="cointracking-staking"),
    pytest.param(
        "cointracking",
        "Trade,0.001,BTC,50,EUR,0.01,{coin},Kraken,,,2025-04-10 09:00:00,",
        [("BUY", "0.001", "-50 EUR", "BTC"), ("ADJUSTMENT", "-0.01", None, "{coin}")],
        id="cointracking-fee",
    ),
    pytest.param("cryptocom", "2025-04-10 10:00:00,Buy,{coin},2,,,EUR,200,220,viban_purchase,", [("BUY", "2", "-200 EUR", "{coin}")], id="cryptocom-buy"),
    pytest.param("cryptocom", "2025-04-10 10:00:00,Sell,{coin},-2,,,EUR,200,220,crypto_sale,", [("SELL", "-2", "200 EUR", "{coin}")], id="cryptocom-sell"),
    pytest.param("cryptocom", "2025-04-10 10:00:00,Earn,{coin},0.5,,,EUR,50,55,crypto_earn_interest_paid,", [("REWARD", "0.5", None, "{coin}")], id="cryptocom-reward"),
    pytest.param("cryptocom", "2025-04-10 10:00:00,Reversal,{coin},-0.5,,,EUR,-50,-55,card_cashback_reverted,", [("ADJUSTMENT", "-0.5", None, "{coin}")], id="cryptocom-reward-taken-back"),
    pytest.param("delta", "2025-04-10 10:00:00+02:00,DEPOSIT,2,{coin},CRYPTO,,,Kraken,,,,,,", [("ADJUSTMENT", "2", None, "{coin}")], id="delta-deposit"),
    pytest.param("delta", "2025-04-10 10:00:00+02:00,WITHDRAW,2,{coin},CRYPTO,,,Kraken,,,,,,", [("ADJUSTMENT", "-2", None, "{coin}")], id="delta-withdrawal"),
    pytest.param(
        "delta",
        "2025-04-10 10:00:00+02:00,BUY,0.001,BTC,CRYPTO,50,EUR,Kraken,,,0.01,{coin},,",
        [("BUY", "0.001", "-50 EUR", "BTC"), ("ADJUSTMENT", "-0.01", None, "{coin}")],
        id="delta-fee",
    ),
]


@pytest.mark.parametrize("coin", ["ETH", "SOL"])
@pytest.mark.parametrize(("name", "row", "expected"), CASES)
def test_a_row_in_sol_moves_units_as_one_in_eth_does(tmp_path: Path, name: str, row: str, expected: List[Shape], coin: str):
    """ETH is the control: green before the change."""
    out = _parse(tmp_path, name, row.replace("{coin}", coin))

    assert _shapes(out) == [(tx_type, quantity, cash, coin if symbol == "{coin}" else symbol) for tx_type, quantity, cash, symbol in expected]


@pytest.mark.parametrize(
    ("name", "row", "reason"),
    [
        pytest.param("cointracking", "Trade,0.01,BTC,2,SOL,,,Kraken,,,2025-04-10 09:00:00,", "crypto-to-crypto or fiat-to-fiat trade (BTC/SOL): not imported yet", id="cointracking"),
        pytest.param("delta", "2025-04-10 10:00:00+02:00,BUY,0.01,BTC,CRYPTO,2,SOL,Kraken,,,,,,", "crypto-to-crypto BUY (BTC/SOL): not imported yet", id="delta"),
    ],
)
def test_a_coin_paid_in_sol_is_a_swap(tmp_path: Path, name: str, row: str, reason: str):
    """A swap of two coins is not imported yet: before the change it was a purchase paid with money in «SOL», and refused."""
    out = _parse(tmp_path, name, row)

    assert _shapes(out) == []
    assert_left_out(out, {2: reason}, ROWS_NOT_RECOGNIZED)
