#!/usr/bin/env python3
"""Measure the Rebalancer with sales and taxes: time, proof and memory (lot PN-C3 of release 1.5).

A diagnostic, not a test: it is not registered in the runner. Every variant is planned as the Tool's job plans it, by
``plan_rebalancing`` with three seeded searches in processes and the limits of ``tool_plugins/pac_allocator/plugin.py``, in
a fresh process of its own. This process stays outside and samples the memory of the whole tree, as the Tool platform does
(``services/tools/process_tree.py``): the job and its three searches count together. One JSON line per run goes to
``--out``, flushed at once, so an interrupted measure goes on with ``--resume``.

    pipenv run python backend/test_scripts/diagnostics/rebalancer_sales_probe.py --tiny
    ... --plan                                   # what would run, and the worst-case minutes; runs nothing
    ... --out c3.jsonl [--sets judged,grid]      # the measure
    ... --out c3.jsonl --resume                  # only what the file does not hold yet
    ... --report c3.jsonl                        # the tables and the verdicts on Q1, Q2, Q3 and Q5; runs nothing

A variant is ``b-<assets>x<brokers>-<currencies>c-<mode>``: ``io`` «Invest only»; ``is`` «Invest and sell», every rate at
zero; ``tax`` one basket, 26 % and 12.5 %, a carried loss, the first Broker withholding and the others declared; ``adm`` and
``dec`` the same with every Broker withholding, or every one declared (where the split of one tax over several Brokers is a
decision). ``big-<a>-<b>-<fidelity>-<mode>`` are the round amounts traded in cents on which SCIP's feasibility tolerance shows.

The PAC is not measured here: ``pac_solver_robustness_probe.py`` does it.

How to read it: the wall seconds are the plan alone, without Python's start. ``cpu`` is the share of one CPU the searches had, on
average, from their own CPU time: near 1, nothing else slowed them. ``busy`` (the machine's CPU in the half second before) and
``load`` are there for the reader only. Every run imports the code from this checkout: do not change it during a measure.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import signal
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

import psutil

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.environ.setdefault("LIBREFOLIO_TEST_MODE", "1")

from backend.app.schemas.pac_allocator.request import RebalancerPlannerRequest  # noqa: E402
from backend.app.services.pac_allocator import planner, solver  # noqa: E402
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view  # noqa: E402
from backend.app.services.pac_allocator.normalize import normalize_rebalancer_plan  # noqa: E402
from backend.app.services.tool_plugins.pac_allocator.plugin import RUN_LIMIT_MS, plan_policy, turns_for  # noqa: E402
from backend.test_scripts.test_services._pac_synthetic_requests import CASH, FEES, PRICES, RAW_WEIGHTS  # noqa: E402
from backend.test_scripts.test_services._reb_small_requests import request as small_request  # noqa: E402
from backend.test_scripts.test_services._reb_small_requests import selling  # noqa: E402

_AT = "2026-12-22T08:00:00Z"
_PROVENANCE = "prov-sales-probe"
_BASKET = "basket-other-income"
_CURRENCIES = ("EUR", "USD", "CHF")
#: The EUR value of one unit of each currency, coherent with the rates below.
_EUR_VALUE = {"EUR": Decimal(1), "USD": 1 / Decimal("1.085"), "CHF": Decimal("1.06")}
_FX_RATES = {"EUR": {}, "USD": {"EUR/USD": "1.085"}, "CHF": {"CHF/EUR": "1.06", "CHF/USD": "1.1501"}}
_WEALTH = Decimal(40_000)
_SHAPES = ((3, 2), (5, 2), (8, 2), (12, 2), (3, 3), (5, 3), (8, 3), (10, 3))
#: The platform's cap on a job is 1 GiB, and half of it is this measure's threshold (Q3).
_MEMORY_THRESHOLD_MIB = 512
#: The share of one CPU a run's searches must have had, on average, for the run to count for Q1 and Q5: below it something else
#: was taking their time. The machine's load cannot say it: it still holds the searches of the run before.
_FULL_CPU_SHARE = 0.9
#: Past the engine's window: Python's start, the model, the last run's grace, the report.
_START_ALLOWANCE = 25.0


# -- the requests ------------------------------------------------------------------------------------------------------


def _money(amount: Decimal | str, currency: str = "EUR") -> dict:
    return {"amount": format(amount, "f") if isinstance(amount, Decimal) else amount, "currency": currency}


def grid_request(n_assets: int, n_brokers: int, n_currencies: int, mode: str) -> dict:
    """A portfolio of about 40 000 EUR away from its target, in whole units, at the realistic prices and fees of the PAC's grid.

    Asset ``i`` is held at Broker ``i mod n`` alone, can be bought at every Broker and, when the mode sells, sold where it is
    held. Every second Asset is above its target; the average costs are alternately below and above the price.
    """

    sells = mode != "io"
    raw = RAW_WEIGHTS[:n_assets]
    weights = [(Decimal(x) / sum(raw)).quantize(Decimal("0.0001")) for x in raw]
    weights[0] += 1 - sum(weights)
    currency_of = [_CURRENCIES[i % 3] if i % 3 < n_currencies else "EUR" for i in range(n_assets)]
    used = sorted(set(currency_of) | {"EUR"})

    assets, holdings, routes, tax_assets, cost_bases = [], [], [], [], []
    for i in range(n_assets):
        asset_id, holding_id, currency = f"asset-{i:02d}", f"holding-{i:02d}", currency_of[i]
        price = Decimal(PRICES[i])
        assets.append(
            {
                "asset_id": asset_id,
                "identity": {"kind": "manual_asset", "name": f"Probe asset {i:02d}", "ticker": None, "asset_class": "etf"},
                "quote": {**_money(price, currency), "quote_base_quantity": "1", "provenance_id": _PROVENANCE},
                "exposures": [{"dimension": "asset_type", "provenance_id": _PROVENANCE, "category_ids": ["equity"], "weights": ["1"]}],
            }
        )
        skew = Decimal("1.45") if i % 2 == 0 else Decimal("0.35")
        quantity = max(Decimal(1), (_WEALTH * weights[i] * skew / (price * _EUR_VALUE[currency])).to_integral_value())
        holdings.append({"holding_id": holding_id, "asset_id": asset_id, "broker_id": f"broker-{i % n_brokers}", "custody_quantity": str(quantity), "economic_share": "1", "planning_quantity": str(quantity), "quantity_unit": "asset_unit", "provenance_id": _PROVENANCE})
        # Pairs, not single Assets: the ones above their target are every second one, and both kinds must sell at a gain and at a loss.
        cost = (price * _EUR_VALUE[currency] * (Decimal("0.70") if (i // 2) % 2 == 0 else Decimal("1.15"))).quantize(Decimal("0.0001"))
        cost_bases.append({"holding_id": holding_id, "average_unit_cost": _money(cost), "provenance_id": _PROVENANCE})
        rate = "0" if mode == "is" else ("0.125" if i % 4 == 3 else "0.26")
        basket = None if mode == "is" else _BASKET
        tax_assets.append({"asset_id": asset_id, "gain_basket_id": basket, "loss_basket_id": basket, "tax_rate": rate, "provenance_id": _PROVENANCE})
        for j in range(n_brokers):
            for side in ("buy", "sell"):
                if side == "sell" and not (sells and i % n_brokers == j):
                    continue
                routes.append({"route_id": f"route-{i:02d}-{j}-{side}", "asset_id": asset_id, "broker_id": f"broker-{j}", "capability_id": f"cap-{j}-{currency}", "side": side, "priority": j + 1, "fee_schedule_id": f"fee-{j}-{currency}-{side}", "provenance_id": _PROVENANCE})

    brokers, cash = [], []
    for j in range(n_brokers):
        fixed, rate, floor, cap = FEES[j]
        brokers.append(
            {
                "broker_id": f"broker-{j}",
                "identity": {"kind": "manual_broker", "name": f"Probe broker {j}"},
                "provenance_id": _PROVENANCE,
                "capabilities": [{"kind": "whole_quantity", "capability_id": f"cap-{j}-{currency}", "quantity_unit": "asset_unit", "quantity_step": "1"} for currency in used],
                "fee_schedules": [
                    {"fee_schedule_id": f"fee-{j}-{currency}-{side}", "capability_id": f"cap-{j}-{currency}", "side": side, "fixed_fee": _money(fixed, currency), "rate": rate, "variable_floor": _money(floor, currency), "variable_cap": {"kind": "amount", "amount": _money(cap, currency)}}
                    for currency in used
                    for side in ("buy", "sell")
                ],
                "conversion_mode": "manual",
            }
        )
        cash.append({"cash_id": f"cash-{j}", "broker_id": f"broker-{j}", "available": _money(CASH[j]), "selected": _money(CASH[j]), "provenance_id": _PROVENANCE})

    payload = _frame(f"b-{n_assets}x{n_brokers}-{n_currencies}c-{mode}", "invest_and_sell" if sells else "invest_only", {"kind": "level", "level": "balanced"})
    payload |= {
        "assets": assets,
        "exposure_labels": [{"dimension": "asset_type", "category_id": "equity", "label": "Equity"}],
        "brokers": brokers,
        "holdings": holdings,
        "existing_cash": cash,
        "order_routes": routes,
        "target_weights": [{"kind": "asset", "asset_id": f"asset-{i:02d}", "weight": str(weight)} for i, weight in enumerate(weights)],
    }
    if len(used) > 1:
        payload |= {"fx_rates": {pair: rate for currency in used for pair, rate in _FX_RATES[currency].items()}, "fx_spread_rate": "0.002"}
    if sells:
        withholds = {j: mode == "adm" or (mode == "tax" and j == 0) for j in range(n_brokers)}
        payload["tax"] = {"assets": tax_assets, "brokers": [{"broker_id": f"broker-{j}", "tax_regime": "administered" if withholds[j] else "declarative", "provenance_id": _PROVENANCE} for j in range(n_brokers)], "cost_bases": cost_bases}
        if mode != "is":
            scope = {"kind": "broker", "broker_id": "broker-0"} if withholds[0] else {"kind": "declared"}
            payload["tax"] |= {"baskets": [{"basket_id": _BASKET, "name": "Other income", "reference_rate": "0.26"}], "carried_losses": [{"scope": scope, "basket_id": _BASKET, "amount": _money("250.00"), "provenance_id": _PROVENANCE}]}
    return payload


def _frame(name: str, policy: str, fidelity: dict) -> dict:
    """The fields every request of the probe shares."""
    return {
        "operation": "plan",
        "snapshot": {"snapshot_id": f"snapshot-{name}", "draft_revision": 1, "captured_at": _AT},
        "as_of": "2026-12-22",
        "valuation_currency": "EUR",
        "provenance": [{"kind": "manual", "provenance_id": _PROVENANCE, "label": "Sales probe", "entered_at": _AT}],
        "policy": policy,
        "target_fidelity": fidelity,
    }


def big_request(first: int, second: int, fidelity: str, mode: str) -> dict:
    """Three Assets at 1 EUR a unit in amounts of tens of thousands, traded in cents with a fee in proportion alone."""

    weights = {"asset-a": "0.5", "asset-b": "0.25", "asset-c": "0.25"}
    chosen = {"kind": "target_first"} if fidelity == "first" else {"kind": "level", "level": "balanced"}
    payload = small_request(f"big-{first}-{second}", holdings={"asset-a": str(first), "asset-b": str(second), "asset-c": "20000"}, cash="617", weights=weights, amount_step="0.01", fidelity=chosen)
    for fee in payload["brokers"][0]["fee_schedules"]:
        fee |= {"fixed_fee": _money("0"), "rate": "0.0019"}
    return selling(payload, assets=tuple(weights), costs=dict.fromkeys(weights, "0.8"), tax_rate="0" if mode == "is" else "0.26")


def request_of(name: str) -> dict:
    """The wire request of a variant, read from its name."""
    parts = name.split("-")
    if parts[0] == "big":
        return big_request(int(parts[1]), int(parts[2]), parts[3], parts[4])
    assets, brokers = parts[1].split("x")
    return grid_request(int(assets), int(brokers), int(parts[2].removesuffix("c")), parts[3])


# -- what runs ---------------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Run:
    """One run: a variant, the usable CPUs (0: all the machine's), SCIP's feasibility tolerance (None: the engine's), and the round, which
    fixes the seeds."""

    variant: str
    cpus: int = 0
    tolerance: float | None = None
    round: int = 1

    @property
    def key(self) -> str:
        return f"{self.variant}|cpus={self.cpus or 'all'}|tol={self.tolerance or 'engine'}|round={self.round}"


_Q1 = tuple(f"b-{a}x{b}-{c}c-tax" for a, b in ((3, 2), (5, 2)) for c in (1, 2))
_Q5 = ("b-12x2-1c-io", "b-8x3-1c-io")
_GRID = tuple(f"b-{a}x{b}-{c}c-{mode}" for a, b in _SHAPES for c in (1, 2, 3) for mode in ("io", "is", "tax"))
_TURNS = ("b-5x2-1c-tax", "b-5x2-2c-tax", "b-8x2-1c-tax", "b-12x2-1c-io", "b-8x3-1c-io")
_SPLIT = tuple(f"b-{a}x3-1c-{mode}" for a in (5, 8) for mode in ("adm", "dec"))
_BIG = tuple(f"big-{a}-{b}-{fidelity}-{mode}" for a, b in ((31000, 70001), (10000, 95000)) for fidelity in ("balanced", "first") for mode in ("is", "tax"))
_TINY = (Run("b-3x2-1c-tax"), Run("big-31000-70001-balanced-tax", tolerance=1e-9))

#: The sets, in the order they run. ``judged`` holds what Q1 and Q5 read, three times (two good runs out of three).
SETS: dict[str, tuple[Run, ...]] = {
    "judged": tuple(Run(name, round=turn) for turn in (1, 2, 3) for name in (*_Q1, *_Q5)),
    "grid": tuple(Run(name) for name in _GRID if name not in (*_Q1, *_Q5)),
    "turns": tuple(Run(name, cpus=cpus) for cpus in (1, 2) for name in _TURNS),
    "split": tuple(Run(name) for name in _SPLIT),
    "tolerance": tuple(Run(name, tolerance=tolerance) for name in _BIG for tolerance in (None, 1e-7, 1e-9)),
}


def seeds_of(turn: int) -> tuple[int, int, int]:
    """The three seeds of a round: fixed, so two runs of a round differ only in what is measured."""
    return (1000 * turn + 11, 1000 * turn + 22, 1000 * turn + 33)


def _limits(cpus: int, budget: float | None) -> tuple[float, float]:
    """A search's limit and the window of its turns, in seconds: the Tool's own rule, on ``cpus`` usable CPUs."""

    limit_ms = RUN_LIMIT_MS if budget is None else int(budget * 1000)
    return limit_ms / 1000, plan_policy(turns_for(cpus or os.cpu_count() or 1), run_limit_ms=limit_ms).engine_timeout_ms / 1000


# -- one variant, in its own process -----------------------------------------------------------------------------------


def _pin(cpus: int) -> None:
    """Leave this process ``cpus`` CPUs, one per physical core, so that two searches never share a core."""
    if not cpus:
        return
    cores: dict[str, int] = {}
    for cpu in sorted(os.sched_getaffinity(0)):
        siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        cores.setdefault(siblings.read_text().strip() if siblings.exists() else str(cpu), cpu)
    if len(cores) < cpus:
        raise SystemExit(f"{cpus} cores asked, {len(cores)} usable")
    os.sched_setaffinity(0, list(cores.values())[:cpus])


def _model_size(payload: dict, compile_policy_program) -> dict:

    scenario = normalize_rebalancer_plan(RebalancerPlannerRequest.model_validate(payload)).normalized
    view = build_exact_policy_view(scenario, purpose="primary")
    program = compile_policy_program(scenario, view)  # kept alive while its variables are read
    kinds = [variable.vtype() for variable in program.model.getVars()]
    return {"decisions": len(view.decisions), "variables": len(kinds), "binaries": kinds.count("BINARY"), "rows": program.model.getNConss()}


def run_child(run: Run, budget: float | None, record: Path) -> None:
    """Plan one variant and write what came back to ``record``. A failure is an answer: its class, never its message."""
    _pin(run.cpus)

    limit, window = _limits(run.cpus, budget)
    searches: list[dict] = []
    compile_policy_program, merged_outcome = planner.compile_policy_program, planner._merged_outcome

    def compile_with_tolerance(*args, **kwargs):
        program = compile_policy_program(*args, **kwargs)
        program.model.setParam("numerics/feastol", run.tolerance)
        return program

    def merge_and_record(runs, scenario):
        for item in runs:
            outcome = item.result
            found = {} if outcome is None else {"origin": outcome.origin, "closed": outcome.closed, "refused": outcome.refused, "value": None if outcome.value is None else float(outcome.value)}
            searches.append({"seconds": item.seconds, "failure": item.failure} | found)
        return merged_outcome(runs, scenario)

    # The tolerance each search ran with, read back from SCIP by the engine: the published result does not carry it, so a search,
    # which is a process of its own, notes it in a file beside the record.
    read_tolerances, notes = solver._read_tolerances, record.with_name("tolerances.txt")

    def read_and_note(model):
        tolerances = read_tolerances(model)
        with notes.open("a") as sink:
            sink.write(f"{tolerances.feasibility!r}\n")
        return tolerances

    # Seams of the engine, patched before the searches are forked, so they inherit them.
    planner._merged_outcome = merge_and_record
    solver._read_tolerances = read_and_note
    if run.tolerance is not None:
        planner.compile_policy_program = compile_with_tolerance

    payload = request_of(run.variant)
    request = RebalancerPlannerRequest.model_validate(payload)
    row: dict = {"limit": limit, "window": window, "import_rss_mib": round(psutil.Process().memory_info().rss / 2**20, 1)}
    started, used = time.perf_counter(), _searches_cpu()
    try:
        result = planner.plan_rebalancing(request, solver_time_budget_seconds=limit, solver_window_seconds=window, seeds=seeds_of(run.round))
        cpu = _searches_cpu()
    except Exception as error:  # a probe reports every failure and goes on with the grid
        cpu = _searches_cpu()
        row |= {"wall": time.perf_counter() - started, "error": type(error).__name__, "searches": searches}
    else:
        row |= {"wall": time.perf_counter() - started, "error": None, "searches": searches} | _facts(result.model_dump(mode="json"))
        row["size"] = _model_size(payload, compile_policy_program)
    searched = sum(item["seconds"] or 0 for item in searches)
    row["feasibility_tolerances"] = sorted(float(line) for line in notes.read_text().splitlines()) if notes.exists() else []
    row["cpu_share"] = round((cpu - used) / searched, 3) if searched else None
    record.write_text(json.dumps(row))


def _searches_cpu() -> float:
    """The CPU seconds of the searches of this process that have ended."""
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def _facts(result: dict) -> dict:
    """What a published result says, as counts, states and sums of an invented portfolio."""
    solution = result.get("primary_solution") or {}
    orders = solution.get("order_rows") or []
    sales = [order for order in orders if order["kind"] == "sell"]
    proof = result.get("proof") or {}
    return {
        "state": result["result_state"],
        "stop": result.get("stop_reason"),
        "proof": proof.get("kind"),
        "margin": (proof.get("margin") or {}).get("amount"),
        "stages": [{key: stage.get(key) for key in ("objective_code", "status", "absolute_gap", "relative_gap")} for stage in (result.get("solver_evidence") or {}).get("stages") or []],
        "orders": len(orders),
        "sales": len(sales),
        "taxed_sales": sum(1 for sale in sales if Decimal(sale["tax"]["amount"]) > 0),
        "conversions": len(solution.get("conversions") or []),
        "transfers": len(solution.get("transfers") or []),
    }


# -- the measure, from outside -----------------------------------------------------------------------------------------


def _tree_memory(root: psutil.Process) -> tuple[int, int, int]:
    """The tree's resident memory summed over its processes (what the platform observes), the same with every shared page counted once
    (closer to a cgroup's count), and how many processes there are."""
    resident = proportional = count = 0
    try:
        members = [root, *root.children(recursive=True)]
    except psutil.NoSuchProcess:
        return 0, 0, 0
    for process in members:
        try:
            memory = process.memory_full_info()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        resident, proportional, count = resident + memory.rss, proportional + memory.pss, count + 1
    return resident, proportional, count


def measure(run: Run, budget: float | None, scratch: Path | None = None) -> dict:
    """Plan ``run`` in a fresh process and return its row: the child's record, its memory seen from here, how it ended.
    ``scratch`` holds the child's files while it runs (None: the system's temporary folder)."""
    row = asdict(run) | {"key": run.key, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "load": round(os.getloadavg()[0], 2), "busy": psutil.cpu_percent(interval=0.5)}
    allowed = _limits(run.cpus, budget)[1] + _START_ALLOWANCE
    peak_rss = peak_pss = processes = 0
    with tempfile.TemporaryDirectory(prefix="sales-probe-", dir=scratch) as folder:
        record, log = Path(folder) / "record.json", Path(folder) / "log.txt"
        command = [sys.executable, str(Path(__file__).resolve()), "--child", run.variant, "--cpus", str(run.cpus), "--round", str(run.round), "--record", str(record)]
        command += [] if run.tolerance is None else ["--tolerance", repr(run.tolerance)]
        command += [] if budget is None else ["--budget", str(budget)]
        with log.open("wb") as sink:  # a file, not a pipe: with a tight tolerance the LP solver prints thousands of lines
            child = subprocess.Popen(command, stdout=sink, stderr=subprocess.STDOUT, start_new_session=True, cwd=PROJECT_ROOT)
            root, started = psutil.Process(child.pid), time.monotonic()
            while child.poll() is None:
                resident, proportional, count = _tree_memory(root)
                peak_rss, peak_pss, processes = max(peak_rss, resident), max(peak_pss, proportional), max(processes, count)
                if time.monotonic() - started > allowed:
                    os.killpg(child.pid, signal.SIGKILL)  # its own session: this child and its searches, nothing else
                    row["overrun"] = True
                time.sleep(0.1)
        tail = log.read_text(errors="replace")[-1500:]
        row |= {"returncode": child.returncode, "log_bytes": log.stat().st_size, "peak_rss_mib": round(peak_rss / 2**20, 1), "peak_pss_mib": round(peak_pss / 2**20, 1), "processes": processes}
        if record.exists():
            return row | json.loads(record.read_text())
        return row | {"error": "no record", "log_tail": tail}


def print_row(row: dict) -> None:
    size = row.get("size") or {}
    closed = "".join("x" if item["failure"] else ("C" if item["closed"] else "-") for item in row.get("searches") or [])
    values = [item["value"] for item in row.get("searches") or [] if item.get("value") is not None]
    outcome = f"FAILED {row['error']} (rc {row['returncode']})" if row.get("error") else f"{row['state']} {row['proof']} [{closed}]" + (f" best {min(values):.4f}" if values else "")
    print(f"{row['key']:<58} cpu {row.get('cpu_share') or 0:4.2f}  wall {row.get('wall', 0):6.2f}s  rss {row['peak_rss_mib']:6.1f}  pss {row['peak_pss_mib']:6.1f} MiB  {size.get('binaries', 0):>4} bin  {row.get('sales', 0)} sales  {outcome}", flush=True)


# -- reading the measure -----------------------------------------------------------------------------------------------


def _proven(row: dict) -> bool:
    return row.get("proof") == "optimal_proven"


def _verdict(rows: list[dict], variants: tuple[str, ...], need: int) -> list[str]:
    """One line per variant: proven in at least ``need`` of its quiet runs, on all the machine's CPUs and the engine's tolerance."""
    lines = []
    for name in variants:
        runs = [row for row in rows if row["variant"] == name and not row["cpus"] and row["tolerance"] is None]
        quiet = [row for row in runs if (row.get("cpu_share") or 0) >= _FULL_CPU_SHARE]
        proven = sum(_proven(row) for row in quiet)
        state = "not measured enough" if len(quiet) < need else ("holds" if proven >= need else "EXCEEDED")
        lines.append(f"  {name}: {state} ({proven} proven of {len(quiet)} quiet runs, {len(runs)} in all)")
    return lines


def report(path: Path) -> None:
    rows = list(_latest(path).values())
    print(f"{len(rows)} runs in {path}\n\nProven, or the best plan found, by shape (all CPUs, the engine's tolerance; seconds of the slowest run)")
    cells: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in rows:
        if row["variant"].startswith("b-") and not row["cpus"] and row["tolerance"] is None:
            shape, column = row["variant"].split("-", 2)[1:]
            cells[shape, column].append(row)
    columns = sorted({column for _shape, column in cells})
    print("| shape | " + " | ".join(columns) + " |\n|" + "---|" * (len(columns) + 1))
    for shape in dict.fromkeys(shape for shape, _column in cells):
        texts = []
        for column in columns:
            runs = cells.get((shape, column), [])
            word = "—" if not runs else ("proven" if all(map(_proven, runs)) else ("no plan" if any(not _has_plan(row) for row in runs) else "found"))
            texts.append(word if not runs else f"{word} {max(row.get('wall', 0) for row in runs):.0f} s")
        print(f"| {shape} | " + " | ".join(texts) + " |")

    print(f"\nQ1. With taxes, up to 5x2 and one or two currencies: proven in two quiet runs out of three (its searches had at least {_FULL_CPU_SHARE:.0%} of a CPU each)")
    print("\n".join(_verdict(rows, _Q1, 2)))
    without = [row["key"] for row in rows if not _has_plan(row)]
    print(f"\nQ2. Every run publishes a plan: {'holds' if not without else 'EXCEEDED: ' + ', '.join(without)}")
    heaviest = max(rows, key=lambda row: row["peak_rss_mib"], default=None)
    if heaviest is not None:
        over = [row["key"] for row in rows if row["peak_rss_mib"] > _MEMORY_THRESHOLD_MIB]
        print(f"\nQ3. The whole job within {_MEMORY_THRESHOLD_MIB} MiB: {'holds' if not over else f'EXCEEDED by {len(over)} runs'}; the heaviest is {heaviest['key']}, {heaviest['peak_rss_mib']} MiB summed ({heaviest['peak_pss_mib']} MiB with shared pages once)")
    print("\nQ5. «Invest only» at the October shapes, as today's reference: proven in two quiet runs out of three")
    print("\n".join(_verdict(rows, _Q5, 2)))

    print("\nTurns, the split of a tax, tolerances")
    for row in rows:
        if row["cpus"] or row["tolerance"] is not None or row["variant"].startswith("big") or row["variant"].endswith(("-adm", "-dec")):
            print_row(row)


def _has_plan(row: dict) -> bool:
    return row.get("error") is None and row.get("state") in ("ready_incumbent", "ready_no_op")


def _latest(path: Path) -> dict[str, dict]:
    """The file's rows by run, the last one of each."""
    return {row["key"]: row for row in (json.loads(line) for line in path.read_text().splitlines() if line.strip())} if path.exists() else {}


# -- the self-check ----------------------------------------------------------------------------------------------------


def tiny() -> int:
    """Every request of the sets is accepted with no blocking issue, and one small taxed case, in a few seconds, sells and pays a tax."""

    names = dict.fromkeys(run.variant for runs in SETS.values() for run in runs)
    refused = 0
    for name in names:
        outcome = normalize_rebalancer_plan(RebalancerPlannerRequest.model_validate(request_of(name)))
        if not outcome.ready:
            refused += 1
            print(f"FAIL {name}: {sorted({issue.code for issue in outcome.issues})}")
    print(f"{'PASS' if not refused else 'FAIL'} {len(names) - refused} of {len(names)} requests normalize")
    row = measure(_TINY[0], budget=4.0)
    print_row(row)
    checks = {"publishes a plan": _has_plan(row), "sells": row.get("sales", 0) > 0, "pays a tax": row.get("taxed_sales", 0) > 0, "three searches answered": len(row.get("searches") or []) == 3, "memory of the four processes seen": row["processes"] >= 4}
    tight = measure(_TINY[1], budget=2.0)
    print_row(tight)
    # At least one reading a search: the refinement of the plan builds its own model, at the engine's tolerance.
    checks["and its tolerance reaches the searches"] = (tight.get("feasibility_tolerances") or []).count(1e-9) >= len(tight.get("searches") or []) > 0
    for what, holds in checks.items():
        print(f"{'PASS' if holds else 'FAIL'} the small case {what}")
    if row.get("error"):
        print(row.get("log_tail", ""))
    return 0 if not refused and all(checks.values()) else 1


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sets", metavar="NAME[,NAME...]", default=",".join(SETS), help=f"what to run: {', '.join(SETS)} (default: all, in this order)")
    parser.add_argument("--out", metavar="PATH", type=Path, help="the JSON lines file the runs are added to")
    parser.add_argument("--resume", action="store_true", help="skip the runs --out already holds")
    parser.add_argument("--plan", action="store_true", help="print the runs and the worst-case minutes, and stop")
    parser.add_argument("--report", metavar="PATH", type=Path, help="print the tables and the verdicts of a file, and stop")
    parser.add_argument("--tiny", action="store_true", help="the light self-check: every request, and one small case")
    parser.add_argument("--budget", metavar="SECONDS", type=float, help="a search's limit (default: the Tool's, 30)")
    parser.add_argument("--child", metavar="VARIANT", help=argparse.SUPPRESS)
    parser.add_argument("--cpus", type=int, default=0, help=argparse.SUPPRESS)
    parser.add_argument("--round", type=int, default=1, help=argparse.SUPPRESS)
    parser.add_argument("--tolerance", type=float, help=argparse.SUPPRESS)
    parser.add_argument("--record", type=Path, help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.child:
        run_child(Run(args.child, args.cpus, args.tolerance, args.round), args.budget, args.record)
        return 0
    if args.report:
        report(args.report)
        return 0
    if args.tiny:
        return tiny()
    unknown = [name for name in args.sets.split(",") if name not in SETS]
    if unknown:
        raise SystemExit(f"unknown set(s) {', '.join(unknown)}; known: {', '.join(SETS)}")
    held = set(_latest(args.out)) if args.resume and args.out else set()
    runs = {name: [run for run in SETS[name] if run.key not in held] for name in args.sets.split(",")}
    total = 0.0
    for name, chosen in runs.items():
        worst = sum(_limits(run.cpus, args.budget)[1] + 6 for run in chosen) / 60  # 6 s: Python's start and the last run's grace
        total += worst
        print(f"{name:<10} {len(chosen):>3} runs, at most {worst:5.1f} minutes")
    print(f"{'in all':<10} {sum(map(len, runs.values())):>3} runs, at most {total:5.1f} minutes", flush=True)
    if args.plan:
        return 0
    if args.out is None:
        raise SystemExit("--out is needed: the runs are written there")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    with args.out.open("a") as sink:
        for run in (run for chosen in runs.values() for run in chosen):
            row = measure(run, args.budget, args.out.parent)
            sink.write(json.dumps(row) + "\n")
            sink.flush()
            failures += not _has_plan(row)
            print_row(row)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
