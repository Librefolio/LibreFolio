"""A fake answer of `LotsAnalysisService.get_lots_analysis_methods` for the AI Export tests written on one reading.

Since EX-B1 (release 1.5) every lot table of the AI Export gives FIFO and LIFO side by side, and its loaders ask the
lots analysis for both methods in one call (`payloads/lot_methods.py`). A test that doubles the lots analysis with one
flat `LotsAnalysisResponse` wraps it with `both_methods`: the same reading in both methods (an asset with no exits,
whose lots are identical), or a LIFO reading of its own.
"""

from __future__ import annotations

from backend.app.schemas.portfolio.lots import LotsAnalysisCommon, LotsAnalysisMethodsResponse, LotsAnalysisResponse, LotsMethodAnalysis
from backend.app.services.financial_math.fifo.models import LotMatchingMethod


def both_methods(fifo: LotsAnalysisResponse, lifo: LotsAnalysisResponse | None = None) -> LotsAnalysisMethodsResponse:
    """`fifo` read in FIFO and `lifo` (by default `fifo` again) in LIFO, with the common parts of `fifo`."""
    lifo = fifo if lifo is None else lifo
    common = {name: getattr(fifo, name) for name in LotsAnalysisCommon.model_fields if name in fifo.model_fields_set}

    def block(reading: LotsAnalysisResponse) -> LotsMethodAnalysis:
        return LotsMethodAnalysis(**{name: getattr(reading, name) for name in LotsMethodAnalysis.model_fields if name in reading.model_fields_set})

    return LotsAnalysisMethodsResponse(**common, methods={LotMatchingMethod.FIFO: block(fifo), LotMatchingMethod.LIFO: block(lifo)})
