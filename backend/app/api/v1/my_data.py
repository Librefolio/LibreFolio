"""«Download my data» (``/my-data``): the caller's own data as a ZIP, and whether it may be asked for now.

There is no user parameter: an administrator downloads their own data too, nobody else's.
"""

from __future__ import annotations

import weakref
from urllib.parse import quote

import anyio
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse
from starlette.types import Receive, Scope, Send

from backend.app.api.file_fetch_guard import refuse_script_destination
from backend.app.api.v1.auth import get_current_user
from backend.app.db.models import User
from backend.app.db.session import get_session_generator
from backend.app.schemas.my_data import MyDataExportStatus
from backend.app.services.accounts.settings_service import get_or_create_user_settings
from backend.app.services.my_data.export import ExportOwner, MyDataExport
from backend.app.services.my_data.limits import ExportLease, export_gate
from backend.app.utils.datetime_utils import utcnow

router = APIRouter(prefix="/my-data", tags=["My data"])

NO_STORE = {"Cache-Control": "no-store"}
#: The ``detail.code`` of the 429, by the reason of the refusal.
REFUSAL_CODES = {"running": "my_data_export_running", "recent": "my_data_export_recent"}


class MyDataResponse(StreamingResponse):
    """The ZIP as it is made. Whatever ends the download — its end, an error, the browser that leaves — gives the user's place back."""

    def __init__(self, export: MyDataExport, lease: ExportLease) -> None:
        ascii_name = export.name.encode("ascii", "ignore").decode().replace('"', "") or "librefolio"
        disposition = f"attachment; filename=\"{ascii_name}.zip\"; filename*=UTF-8''{quote(export.name, safe='')}.zip"
        super().__init__(export.stream(), media_type="application/zip", headers={**NO_STORE, "Content-Disposition": disposition})
        self._export = export
        self._lease = lease
        # A response the server never starts to send has no ``finally`` below: its place is freed when it is collected.
        weakref.finalize(self, lease.release).atexit = False

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            # A browser that leaves cancels the sending, not the generator, which would keep its files open until collected.
            with anyio.CancelScope(shield=True):
                await self.body_iterator.aclose()  # type: ignore[attr-defined]  # an async generator, never a plain iterator
            self._lease.release(succeeded=self._export.finished)


@router.get(
    "/export",
    response_class=StreamingResponse,
    responses={
        200: {"description": "The ZIP, sent while it is made", "content": {"application/zip": {"schema": {"type": "string", "format": "binary"}}}},
        429: {"description": "A download of this user is in progress, or the last one succeeded less than five minutes ago; ``Retry-After`` says when to try again"},
    },
    dependencies=[Depends(refuse_script_destination)],
)
async def export_my_data(session: AsyncSession = Depends(get_session_generator), user: User = Depends(get_current_user)) -> StreamingResponse:
    """Download the caller's own data: transactions, reports, prices, exchange rates and uploaded files, each to be imported back."""
    owner = ExportOwner(user_id=user.id, username=user.username, language=(await get_or_create_user_settings(user.id, session)).language)
    # The download can last minutes: this session must not keep its connection open meanwhile.
    await session.close()
    availability, lease = export_gate.enter(owner.user_id)
    if lease is None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": REFUSAL_CODES[availability.reason], "retry_after": availability.retry_after},
            headers={**NO_STORE, "Retry-After": str(availability.retry_after)},
        )
    return MyDataResponse(MyDataExport(owner, utcnow()), lease)


@router.get("/export/status", response_model=MyDataExportStatus)
def get_my_data_export_status(user: User = Depends(get_current_user)) -> MyDataExportStatus:
    """Whether the caller may download their data now."""
    availability = export_gate.availability(user.id)
    return MyDataExportStatus(available=availability.available, retry_after=availability.retry_after, reason=availability.reason)
