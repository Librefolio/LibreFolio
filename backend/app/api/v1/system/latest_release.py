"""``GET /system/latest-release``: the check for a newer release, which the server makes for the browser (PV-U1)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.auth import get_current_user
from backend.app.api.v1.system.profile_gate import self_hosted_only
from backend.app.db.models import User
from backend.app.db.session import get_session_generator
from backend.app.schemas.system import LatestReleaseResponse
from backend.app.services.accounts.global_settings_service import get_update_check_enabled
from backend.app.services.platform.release_check import latest_release

latest_release_router = APIRouter()


@latest_release_router.get("/latest-release", response_model=LatestReleaseResponse, dependencies=[Depends(self_hosted_only)])
async def get_latest_release(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session_generator)],
    manual: Annotated[bool, Query(description="An explicit «Check now»: GitHub is asked again if the kept answer is more than a minute old")] = False,
) -> LatestReleaseResponse:
    """The latest stable release of LibreFolio. With the check switched off, only an administrator's ``manual`` call asks."""
    if not await get_update_check_enabled(session) and not (manual and current_user.is_superuser):
        return LatestReleaseResponse(status="disabled")
    return await latest_release(manual=manual)
