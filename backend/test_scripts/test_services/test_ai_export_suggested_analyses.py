"""78 R2b — an analysis can point the user to another analysis of its domain; the catalog carries the id, never text.

WHAT. `AnalysisSpec.suggested_analyses` holds analysis ids, like `suggested_tools` holds tool codes. The runtime catalog
publishes them on the analysis entry (`suggested_analyses`, empty by default). The frontend writes the pointer in the
interface language: the analysis' name, one sentence of what it does, and where to find it.

WHY. «Market regime» chooses a course and sends the sizing of a hedge to «Protection Strategies»: two analyses, one
verdict on hedging. A pointer to an analysis the user cannot open would send them nowhere, so the registry refuses an
unknown id, one of another domain, a non-public one from a public analysis, and the analysis itself.

The cases:
- SA-01: only «Market regime» points to an analysis, «Protection Strategies».
- SA-02: the runtime catalog entry carries the ids; an analysis without pointers carries an empty tuple.
- SA-03: an analysis cannot point to itself; a malformed or duplicate id is refused at declaration.
- SA-04: the registry refuses an unknown id and one of another domain.

Isolation: PURE. Registries in process, no database, no server, no network.

Runs in ``./dev.py test services ai-export-pure``; alone:
``pipenv run python -m pytest -q backend/test_scripts/test_services/test_ai_export_suggested_analyses.py``.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from backend.app.services.ai_export.analyses.catalog import PUBLIC_ANALYSES, build_analysis_registry
from backend.app.services.ai_export.analyses.spec import AnalysisRegistry, AnalysisRegistryError, AnalysisSpecError
from backend.app.services.ai_export.datasets.catalog import build_dataset_registry
from backend.app.services.ai_export.runtime_service import AiExportSnapshotService

MARKET_REGIME = "portfolio.market_regime"
PROTECTION = "portfolio.protection_strategies"


def _registry_with(analysis_id: str, suggested: tuple[str, ...]) -> AnalysisRegistry:
    datasets = build_dataset_registry()
    specs = [replace(spec, suggested_analyses=suggested) if spec.analysis_id == analysis_id else spec for spec in PUBLIC_ANALYSES]
    return AnalysisRegistry(specs, dataset_registry=datasets)


def test_sa01_only_market_regime_points_to_an_analysis():
    pointing = {analysis.analysis_id: analysis.suggested_analyses for analysis in build_analysis_registry() if analysis.suggested_analyses}
    assert pointing == {MARKET_REGIME: (PROTECTION,)}


def test_sa02_the_runtime_catalog_carries_the_ids():
    by_id = {entry.id: entry for entry in AiExportSnapshotService.get_catalog().analyses}
    assert by_id[MARKET_REGIME].suggested_analyses == (PROTECTION,)
    assert by_id[PROTECTION].suggested_analyses == ()
    assert by_id[MARKET_REGIME].model_dump(mode="json")["suggested_analyses"] == [PROTECTION]


def test_sa03_itself_a_malformed_or_a_duplicate_id_is_refused():
    spec = build_analysis_registry().get(MARKET_REGIME)
    with pytest.raises(AnalysisSpecError, match="itself"):
        replace(spec, suggested_analyses=(MARKET_REGIME,))
    with pytest.raises(AnalysisSpecError, match="unique"):
        replace(spec, suggested_analyses=(PROTECTION, PROTECTION))
    with pytest.raises(AnalysisSpecError, match="invalid format"):
        replace(spec, suggested_analyses=("Protection Strategies",))


@pytest.mark.parametrize("suggested", ["portfolio.no_such_analysis", "broker.review"])
def test_sa04_the_registry_refuses_an_unknown_id_or_another_domain(suggested):
    with pytest.raises(AnalysisRegistryError):
        _registry_with(MARKET_REGIME, (suggested,))
