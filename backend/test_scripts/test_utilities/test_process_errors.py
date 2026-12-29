"""Which errors speak of the process and not of the data, and where they may not become an answer
(``utils/runtime/process_errors.py``). PURE."""

from __future__ import annotations

import ast
import errno
from pathlib import Path

import pytest
from numpy._core._exceptions import _ArrayMemoryError

from backend.app.services.signals.registry import SignalPluginRegistry
from backend.app.utils.runtime.process_errors import let_process_error_leave, process_errors_leave

SERVICES = Path(__file__).resolve().parents[2] / "app" / "services"
#: Where an asset's prices and indicators are computed, in the server or in another process.
COMPUTED_ELSEWHERE = [*SERVICES.glob("signals/**/*.py"), *SERVICES.glob("signal_plugins/**/*.py"), *SERVICES.glob("assets/asset_series*.py"), SERVICES / "assets/observed_prices.py", SERVICES / "market_series.py"]


def _wrapped(cause: Exception) -> Exception:
    try:
        raise ValueError("the indicator failed") from cause
    except ValueError as error:
        return error


OF_THE_PROCESS = {
    "no memory": MemoryError(),
    "no memory for an array": _ArrayMemoryError((10,), "float64"),
    "no memory, says TA-Lib": Exception("TA_EMA function failed with error code 3: Allocation Error (TA_ALLOC_ERR)"),
    "no memory, says the system": OSError(errno.ENOMEM, "Cannot allocate memory"),
    "no file left": OSError(errno.EMFILE, "Too many open files"),
    "no process left": BlockingIOError(errno.EAGAIN, "Resource temporarily unavailable"),
    "no thread left": RuntimeError("can't start new thread"),
    "under another error": _wrapped(MemoryError()),
}
OF_THE_DATA = {
    "a division by zero": ZeroDivisionError("division by zero"),
    "a value": ValueError("not enough prices"),
    "a missing file": FileNotFoundError(errno.ENOENT, "No such file or directory"),
    "TA-Lib's other codes": Exception("TA_EMA function failed with error code 2: Bad Parameter (TA_BAD_PARAM)"),
    "an operating system error without a code": OSError("the source closed the connection"),
}


@pytest.mark.parametrize("error", OF_THE_PROCESS.values(), ids=OF_THE_PROCESS)
def test_an_error_of_the_process_leaves_only_where_the_server_would_compute_it_again(error: Exception) -> None:
    let_process_error_leave(error)
    with process_errors_leave(), pytest.raises(type(error)) as raised:
        let_process_error_leave(error)
    assert raised.value is error
    let_process_error_leave(error)


@pytest.mark.parametrize("error", OF_THE_DATA.values(), ids=OF_THE_DATA)
def test_an_error_of_the_data_is_an_answer_everywhere(error: Exception) -> None:
    with process_errors_leave():
        let_process_error_leave(error)


def _catches_everything(handler: ast.ExceptHandler) -> bool:
    caught = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return any(kind is None or (isinstance(kind, ast.Name) and kind.id in {"Exception", "BaseException", "MemoryError", "OSError", "RuntimeError"}) for kind in caught)


def _lets_leave(handler: ast.ExceptHandler) -> bool:
    first, last = handler.body[0], handler.body[-1]
    asks = isinstance(first, ast.Expr) and isinstance(first.value, ast.Call) and isinstance(first.value.func, ast.Name) and first.value.func.id == let_process_error_leave.__name__
    return asks or isinstance(last, ast.Raise)


def test_a_process_that_could_not_load_an_indicator_computes_nothing() -> None:
    """Otherwise it would answer that the indicator does not exist: a failed import leaves it out of the registry."""
    assert SignalPluginRegistry._fail_on_discovery_errors()


def test_no_calculation_done_elsewhere_keeps_an_error_of_its_process() -> None:
    """A new ``except Exception`` there would make «no memory in that process» an answer about the data."""
    handlers = [(path.relative_to(SERVICES).as_posix(), node) for path in COMPUTED_ELSEWHERE for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(node, ast.ExceptHandler) and _catches_everything(node)]
    assert len(handlers) >= 4, "barrier: the ones there are were not found"
    assert [f"{path}:{handler.lineno}" for path, handler in handlers if not _lets_leave(handler)] == []
