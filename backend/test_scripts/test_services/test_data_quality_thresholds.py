"""One source for the data-quality thresholds (developer's decisions of 24/09/2026).

The portfolio's data-quality banner, the risk engine, the eligibility check and the asset list must
agree on when source data stops being ordinary, so these numbers live in `data_quality_thresholds`
and every consumer imports them. Changing one there has to change it everywhere: no module may keep
its own copy, and no statistical analytic may keep the literal floor it had before.
"""

from __future__ import annotations

import ast
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pytest

from backend.app.services.platform.data_quality_thresholds import (
    QUANTITY_DUST_THRESHOLD,
    REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE,
    RISK_MIN_OBSERVATIONS,
    STALE_PRICE_THRESHOLD_DAYS,
    TRANSACTION_IMPLIED_GRACE_DAYS,
)
from backend.app.services.portfolio import engine_facts
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk_plugins.asset_risk_return.plugin import AssetRiskReturnAnalytic
from backend.app.services.risk_plugins.asset_set_comparison.plugin import AssetSetComparisonAnalytic
from backend.app.services.risk_plugins.asset_set_kpi.plugin import AssetSetKpiAnalytic
from backend.app.services.risk_plugins.asset_set_risk_return.plugin import AssetSetRiskReturnAnalytic
from backend.app.services.risk_plugins.asset_set_var.plugin import AssetSetVarAnalytic
from backend.app.services.risk_plugins.comparison.plugin import ComparisonAnalytic
from backend.app.services.risk_plugins.correlation.plugin import CorrelationParams
from backend.app.services.risk_plugins.historical_kpi.plugin import HistoricalKpiAnalytic
from backend.app.services.risk_plugins.historical_var.plugin import HistoricalVarAnalytic
from backend.app.services.risk_plugins.risk_contribution.plugin import RiskContributionAnalytic

REPO_ROOT = Path(__file__).resolve().parents[3]
APP_ROOT = REPO_ROOT / "backend" / "app"
THRESHOLDS_MODULE = APP_ROOT / "services" / "platform" / "data_quality_thresholds.py"
THRESHOLDS_IMPORT = "backend.app.services.platform.data_quality_thresholds"
THRESHOLD_NAMES = frozenset({"STALE_PRICE_THRESHOLD_DAYS", "TRANSACTION_IMPLIED_GRACE_DAYS", "RISK_MIN_OBSERVATIONS", "REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE", "QUANTITY_DUST_THRESHOLD"})

# The analytics whose floor was a literal 20 before the thresholds were shared.
FLOOR_ANALYTICS = [
    AssetRiskReturnAnalytic,
    AssetSetComparisonAnalytic,
    AssetSetKpiAnalytic,
    AssetSetRiskReturnAnalytic,
    AssetSetVarAnalytic,
    ComparisonAnalytic,
    HistoricalKpiAnalytic,
    HistoricalVarAnalytic,
    RiskContributionAnalytic,
]
# The layers of the trajectory were born after them; looked up by code, so that one missing fails its own case.
TRAJECTORY_LAYERS = ["trajectory_benchmark", "trajectory_portfolio", "trajectory_positions", "trajectory_ratios"]

# Who reads which threshold, and must read it from the shared module.
CONSUMERS = {
    # The daily state holds a position only above the dust threshold (MF6-2), as the holdings do.
    "backend/app/services/financial_math/portfolio/daily_state.py": {"QUANTITY_DUST_THRESHOLD"},
    # ...and values a price no older than the stale threshold (its valuation half, cut out of daily_state.py by K8 of 1.5).
    "backend/app/services/financial_math/portfolio/daily_state_valuation.py": {"STALE_PRICE_THRESHOLD_DAYS"},
    # The holdings read positions through the dust threshold...
    "backend/app/services/portfolio/engine_facts.py": {"QUANTITY_DUST_THRESHOLD"},
    "backend/app/services/portfolio/summary.py": {"TRANSACTION_IMPLIED_GRACE_DAYS"},
    # ...and so do the asset list's held-now flags.
    "backend/app/services/assets/crud_list.py": {"QUANTITY_DUST_THRESHOLD"},
    "backend/app/services/market_series.py": {"is_stale"},
    "backend/app/services/risk/eligibility.py": {"RISK_MIN_OBSERVATIONS", "STALE_PRICE_THRESHOLD_DAYS"},
    # The trajectory asks the floor of each asset's own sessions, window by window.
    "backend/app/services/risk/trajectory.py": {"RISK_MIN_OBSERVATIONS"},
    # ...and of the portfolio's own series.
    "backend/app/services/risk/portfolio_track.py": {"RISK_MIN_OBSERVATIONS"},
    "backend/app/services/risk/service.py": {"RISK_MIN_OBSERVATIONS", "STALE_PRICE_THRESHOLD_DAYS"},
    # A risk result's data quality states the threshold in its stale warnings and the banner's FX issue.
    "backend/app/services/risk/data_quality.py": {"STALE_PRICE_THRESHOLD_DAYS"},
    # The two stale replay exclusions state the threshold in their sentence; the replay warns past
    # the excluded share.
    "backend/app/services/risk_plugins/stress/plugin.py": {"STALE_PRICE_THRESHOLD_DAYS", "REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE"},
    **{
        f"backend/app/services/risk_plugins/{name}/plugin.py": {"RISK_MIN_OBSERVATIONS"}
        for name in ("asset_risk_return", "asset_set_comparison", "asset_set_kpi", "asset_set_risk_return", "asset_set_var", "comparison", "correlation", "historical_kpi", "historical_var", "risk_contribution", *TRAJECTORY_LAYERS)
    },
}


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _assigned_names(node: ast.AST) -> list[ast.Name]:
    if isinstance(node, ast.Assign):
        targets = node.targets
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        targets = [node.target]
    else:
        return []
    return [name for target in targets for name in ast.walk(target) if isinstance(name, ast.Name)]


def _threshold_definitions(tree: ast.Module) -> list[tuple[str, int]]:
    """Every binding of a shared threshold name by assignment, at any depth of the module."""
    return [(name.id, node.lineno) for node in ast.walk(tree) for name in _assigned_names(node) if name.id in THRESHOLD_NAMES]


def _is_int(node: ast.AST, literal: int) -> bool:
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value == literal


def _is_field_defaulting_to(node: ast.AST, literal: int) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if not ((isinstance(func, ast.Name) and func.id == "Field") or (isinstance(func, ast.Attribute) and func.attr == "Field")):
        return False
    defaults = [*node.args[:1], *(keyword.value for keyword in node.keywords if keyword.arg == "default")]
    return any(_is_int(default, literal) for default in defaults)


def _literal_floors(tree: ast.Module, literal: int = 20) -> list[int]:
    """`min_observations = 20`, `min_observations: int = 20` or a `Field(20, ...)` default."""
    lines = []
    for node in ast.walk(tree):
        value = getattr(node, "value", None)
        if value is None or "min_observations" not in {name.id for name in _assigned_names(node)}:
            continue
        if _is_int(value, literal) or _is_field_defaulting_to(value, literal):
            lines.append(node.lineno)
    return lines


def _imported_from_thresholds(tree: ast.Module) -> set[str]:
    return {alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module == THRESHOLDS_IMPORT for alias in node.names}


def _dust_literals(tree: ast.Module) -> list[int]:
    """A literal worth the dust threshold, in any spelling: `Decimal("0.00001")`, `1e-05`, `0.00001`."""
    lines = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and type(node.value) is float and node.value == float(QUANTITY_DUST_THRESHOLD):
            lines.append(node.lineno)
        elif isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", None)) == "Decimal" and len(node.args) == 1 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            try:
                if Decimal(node.args[0].value) == QUANTITY_DUST_THRESHOLD:
                    lines.append(node.lineno)
            except InvalidOperation:
                continue
    return lines


def test_the_thresholds_hold_the_values_the_developer_decided():
    assert STALE_PRICE_THRESHOLD_DAYS == 7
    assert TRANSACTION_IMPLIED_GRACE_DAYS == 14
    assert RISK_MIN_OBSERVATIONS == 20
    assert REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE == 0.5
    # An exact Decimal, the type the portfolio compares open quantities with.
    assert isinstance(QUANTITY_DUST_THRESHOLD, Decimal)
    assert QUANTITY_DUST_THRESHOLD == Decimal("0.00001")


def test_the_portfolio_reads_the_shared_dust_threshold_under_its_old_name():
    # Kept as an alias so the portfolio's many readers need not change; an alias, not a copy.
    assert engine_facts._QUANTITY_DUST_THRESHOLD is QUANTITY_DUST_THRESHOLD


@pytest.mark.parametrize("analytic", FLOOR_ANALYTICS, ids=lambda analytic: analytic.analytic_code)
def test_the_statistical_analytics_share_the_project_observation_floor(analytic):
    assert analytic.min_observations == RISK_MIN_OBSERVATIONS


@pytest.mark.parametrize("code", TRAJECTORY_LAYERS)
def test_the_trajectory_layers_share_the_project_observation_floor(code):
    layer = RiskAnalyticRegistry.get_plugin(code)

    assert layer is not None, f"{code} is not registered"
    assert layer.min_observations == RISK_MIN_OBSERVATIONS


def test_correlation_pairs_default_to_the_project_observation_floor():
    assert CorrelationParams.model_fields["min_observations"].default == RISK_MIN_OBSERVATIONS
    assert CorrelationParams().min_observations == RISK_MIN_OBSERVATIONS


def test_the_source_detectors_see_what_they_look_for():
    # Presence barrier: the scan below proves an absence, so first prove it would see a presence.
    assert {name for name, _line in _threshold_definitions(_parse(THRESHOLDS_MODULE))} == THRESHOLD_NAMES
    literal_floors = ast.parse(
        "\n".join(
            [
                "class A:",
                "    min_observations = 20",
                "",
                "class B(BaseModel):",
                "    min_observations: int = Field(20, ge=2)",
                "",
                "class C(BaseModel):",
                "    min_observations: int = pydantic.Field(default=20)",
            ]
        )
    )
    assert sorted(_literal_floors(literal_floors)) == [2, 5, 8]
    unrelated = ast.parse("class D:\n    min_observations = 30\n\nclass E:\n    horizon_days = 20\n\nclass F:\n    min_observations = RISK_MIN_OBSERVATIONS\n")
    assert _literal_floors(unrelated) == []
    # The dust detector sees every spelling of the value, and nothing else.
    assert len(_dust_literals(_parse(THRESHOLDS_MODULE))) == 1
    dust = ast.parse('A = Decimal("0.00001")\nB = decimal.Decimal("1E-5")\nC = 1e-05\nD = 0.00001\nE = Decimal("0.0001")\nF = 1e-9\nG = Decimal("dust")\n')
    assert sorted(_dust_literals(dust)) == [1, 2, 3, 4]


def test_no_module_keeps_its_own_threshold_or_a_literal_floor_of_twenty():
    modules = sorted(path for path in APP_ROOT.rglob("*.py") if path != THRESHOLDS_MODULE)
    assert len(modules) > 100, "the scan must walk the whole backend/app tree"

    redefinitions: list[str] = []
    literal_floors: list[str] = []
    dust_copies: list[str] = []
    for path in modules:
        tree = _parse(path)
        where = path.relative_to(REPO_ROOT)
        redefinitions.extend(f"{where}:{line} {name}" for name, line in _threshold_definitions(tree))
        literal_floors.extend(f"{where}:{line}" for line in _literal_floors(tree))
        dust_copies.extend(f"{where}:{line}" for line in _dust_literals(tree))

    assert redefinitions == [], "threshold defined outside data_quality_thresholds.py"
    assert literal_floors == [], "literal observation floor instead of RISK_MIN_OBSERVATIONS"
    # A copy under another name (`_QUANTITY_DUST_THRESHOLD = Decimal("0.00001")`) escapes the name
    # scan above; its value does not.
    assert dust_copies == [], "dust threshold written as a literal instead of QUANTITY_DUST_THRESHOLD"


@pytest.mark.parametrize(("module", "names"), sorted(CONSUMERS.items()))
def test_consumers_import_the_thresholds_from_the_shared_module(module, names):
    assert names <= _imported_from_thresholds(_parse(REPO_ROOT / module))
