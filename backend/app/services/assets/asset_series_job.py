"""``compute_asset_series`` for any process: a packed task in, the result out (``platform/calculation_pool.py``).

What a calculation needs is loaded when this module is imported, not at the first asset: the process that shares the work
out imports it once, and the helpers it forks find the indicators in memory. Nothing here may open a thread, since a
process with a second thread never forks.
"""

from __future__ import annotations

import pickle

from backend.app.schemas.prices import FAPriceQueryResult
from backend.app.services.assets.asset_series import compute_asset_series
from backend.app.services.signals.registry import SignalPluginRegistry
from backend.app.services.signals.runtime import validate_signal_runtime

validate_signal_runtime()
SignalPluginRegistry.auto_discover()


def compute(packed_task: bytes) -> FAPriceQueryResult:
    """The result of one packed task. Both sides of the pipe are this app's own processes."""
    return compute_asset_series(pickle.loads(packed_task))
