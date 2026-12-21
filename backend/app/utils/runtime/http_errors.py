"""An HTTP error a client can act on: a stable ``code`` and an English ``message`` in ``detail``.

The ``detail`` never carries a path, a system error or a stack (`.claude/rules/backend.md`, «Errors: never lose the
cause»): the cause goes to the log, where it is caught.
"""

from fastapi import HTTPException


def coded_http_error(status_code: int, code: str, message: str, headers: dict[str, str] | None = None) -> HTTPException:
    """``HTTPException`` whose ``detail`` is ``{"code": code, "message": message}``, with optional response headers."""
    return HTTPException(status_code=status_code, detail={"code": code, "message": message}, headers=headers)
