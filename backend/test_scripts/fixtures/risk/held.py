"""The backend's own round trip of a risk model, for the tests that validate one back from JSON."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from pydantic_core import to_jsonable_python


def held(model: BaseModel) -> dict[str, Any]:
    """Every field the model holds, on the wire or not, as JSON.

    CF-6a (15/12/2026) took the fields no client reads off the wire with `exclude=True`: `model_dump` drops them, so
    the wire payload alone no longer validates back into the model. The backend keeps them in memory, and this is
    that in-memory state.
    """

    def walk(value: Any) -> Any:
        if isinstance(value, BaseModel):
            return {name: walk(getattr(value, name)) for name in type(value).model_fields}
        if isinstance(value, (list, tuple)):
            return [walk(item) for item in value]
        if isinstance(value, dict):
            return {key: walk(item) for key, item in value.items()}
        return to_jsonable_python(value)

    return walk(model)
