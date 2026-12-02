"""78 R1 — an analysis can ask the user to accept a notice before the interface prepares it.

WHAT. `AnalysisSpec.requires_acceptance` (off by default) says that the analysis asks the AI for suggestions LibreFolio
takes no responsibility for. The runtime catalog publishes it on the analysis entry; the frontend opens the notice
before the request (`AiExportMenu`), the developer's text in four languages.

WHY. The developer (01/12, D15): the notice only on the prompts that expressly ask the AI to do things; the analyses
that analyse and assist have none. So the flag lives in the analysis' definition, and a future analysis turns it on
without touching the interface. Only `portfolio.market_regime` turns it on (78 R2).

The cases:
- RA-01: only «Market regime» asks for the notice.
- RA-02: the runtime catalog publishes the flag on every analysis entry, true only there.
- RA-03: an analysis declared with the flag carries it into the runtime catalog entry.
- RA-04: a value that is not a bool is refused at declaration.

Isolation: PURE. Registries in process, no database, no server, no network.

Runs in ``./dev.py test services ai-export-pure``; alone:
``pipenv run python -m pytest -q backend/test_scripts/test_services/test_ai_export_requires_acceptance.py``.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from backend.app.services.ai_export.analyses.catalog import PUBLIC_ANALYSES, build_analysis_registry
from backend.app.services.ai_export.analyses.spec import AnalysisRegistry, AnalysisSpecError
from backend.app.services.ai_export.datasets.catalog import build_dataset_registry
from backend.app.services.ai_export.runtime_service import AiExportSnapshotService

MARKET_REGIME = "portfolio.market_regime"
FLAGGED = "portfolio.protection_strategies"


def test_ra01_only_market_regime_asks_for_the_notice():
    assert [analysis.analysis_id for analysis in build_analysis_registry() if analysis.requires_acceptance] == [MARKET_REGIME]


def test_ra02_the_runtime_catalog_publishes_the_flag_true_only_on_market_regime():
    catalog = AiExportSnapshotService.get_catalog()
    assert catalog.analyses, "premise: the catalog lists analyses"
    for entry in catalog.analyses:
        assert entry.model_dump(mode="json")["requires_acceptance"] is (entry.id == MARKET_REGIME), entry.id


def test_ra03_a_flagged_analysis_carries_the_flag_into_the_catalog():
    datasets = build_dataset_registry()
    specs = [replace(spec, requires_acceptance=True) if spec.analysis_id == FLAGGED else spec for spec in PUBLIC_ANALYSES]
    catalog = AiExportSnapshotService._catalog_response(datasets, AnalysisRegistry(specs, dataset_registry=datasets))
    flags = {entry.id: entry.requires_acceptance for entry in catalog.analyses}
    assert flags.pop(FLAGGED) is True and flags.pop(MARKET_REGIME) is True
    assert set(flags.values()) == {False}


@pytest.mark.parametrize("value", [1, "yes", None])
def test_ra04_a_value_that_is_not_a_bool_is_refused(value):
    spec = build_analysis_registry().get(FLAGGED)
    with pytest.raises(AnalysisSpecError, match="requires_acceptance"):
        replace(spec, requires_acceptance=value)  # type: ignore[arg-type]
