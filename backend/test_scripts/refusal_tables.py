"""Tables of refusals: for each validator, one payload it accepts and the edits it must refuse.

A case is one edit of an accepted payload, so what is refused is the edit and nothing else. A case names the rule by where
it lives, never by its sentence: the function of ``backend/app`` that raised, and for a Pydantic model the type and the
location of the single error it reports.
"""

from __future__ import annotations

import traceback
from collections.abc import Callable, Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

_APP = str(Path(__file__).resolve().parents[1] / "app")

#: As the value of an edit: the key is taken out of the payload.
ABSENT = object()


@dataclass(frozen=True)
class Refusal:
    """One case: its name and its edit, ``{"path.to.0.field": value}``; a callable value receives the old one, and the empty
    path is the whole payload."""

    name: str
    edit: Mapping[str, Any]
    rule: str | None = None  # the function that refuses it, when it is not the table's
    loc: tuple[int | str, ...] | None = None  # where the error is reported, when it is not the table's


@dataclass(frozen=True)
class RefusalTable:
    """The cases of one validator: what reads the payload, one payload it accepts, the function that refuses the cases."""

    rule: str
    accept: Callable[[Any], Any]
    valid: Any
    cases: list[Refusal]
    subject: str = ""  # in the test ids, when one rule serves more than one model
    loc: tuple[int | str, ...] = ()
    raises: type[Exception] = field(default=ValidationError)

    def __str__(self) -> str:
        return f"{self.subject}.{self.rule}" if self.subject else self.rule


def edited(payload: Any, edit: Mapping[str, Any]) -> Any:
    """A copy of ``payload`` with ``edit`` applied; a path that is not there is an error of the case, never a new key deep down."""
    payload = deepcopy(payload)
    for path, value in edit.items():
        if not path:
            payload = value(payload) if callable(value) else value
            continue
        *parents, last = [int(step) if step.isdigit() else step for step in path.split(".")]
        node = payload
        for step in parents:
            node = node[step]
        if value is ABSENT:
            del node[last]
        else:
            node[last] = value(node[last]) if callable(value) else value
    return payload


def refusing_function(error: BaseException) -> str:
    """The innermost named function of ``backend/app`` in the error's traceback: the rule that raised it.

    It must have raised the error itself. An error of the same type out of NumPy or of a builtin, such as ``min`` of nothing,
    is what is left when the rule's check is gone, not a refusal.
    """
    frames = [frame for frame in traceback.extract_tb(error.__traceback__) if frame.filename.startswith(_APP) and not frame.name.startswith("<")]
    assert frames, f"nothing of backend/app raised {error!r}"
    assert (frames[-1].line or "").startswith("raise "), f"not a refusal: {error!r} came out of «{frames[-1].line}» in {frames[-1].name}"
    return frames[-1].name


def refusal_cases(tables: Iterable[RefusalTable]) -> list:
    """Every case of ``tables`` as pytest parameters."""
    return [pytest.param(table, case, id=f"{table}-{case.name}") for table in tables for case in table.cases]


def assert_refused(table: RefusalTable, case: Refusal) -> None:
    """``table.valid`` is accepted; with the case's edit it is refused once, by the case's own rule."""
    table.accept(deepcopy(table.valid))
    with pytest.raises(table.raises) as refused:
        table.accept(edited(table.valid, case.edit))
    error: BaseException = refused.value
    if isinstance(error, ValidationError):
        (reported,) = error.errors(include_url=False)
        assert (reported["type"], reported["loc"]) == ("value_error", table.loc if case.loc is None else case.loc), reported
        error = reported["ctx"]["error"]
    else:
        assert type(error) is table.raises, repr(error)
    assert refusing_function(error) == (case.rule or table.rule), repr(error)
