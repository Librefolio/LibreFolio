"""
Settings API endpoints.

Endpoints for managing user and global settings.
"""

from datetime import UTC, datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.auth import get_current_user
from backend.app.db.models import OnboardingFlow, OnboardingStatus, User
from backend.app.db.session import get_async_engine, get_session_generator
from backend.app.schemas.settings import (
    SETTINGS_REGISTRY,
    CacheClearResponse,
    CacheStatusEntry,
    CacheStatusResponse,
    GlobalSettingBulkUpdate,
    GlobalSettingRead,
    GlobalSettingsListResponse,
    OnboardingProgressItem,
    OnboardingProgressResponse,
    OnboardingStepTransitionRequest,
    OnboardingTransitionRequest,
    PasswordLoginAccountRead,
    PasswordLoginChoiceRead,
    PasswordLoginRead,
    SchedulerLogResponse,
    SchedulerStateResponse,
    UserSettingsRead,
    UserSettingsUpdate,
)
from backend.app.services.accounts import password_login
from backend.app.services.accounts.global_settings_service import get_setting_value
from backend.app.services.accounts.onboarding_service import (
    OnboardingVersionMismatchError,
    complete_welcome_onboarding,
    get_onboarding_progress,
    transition_onboarding_progress,
    transition_onboarding_step_progress,
)
from backend.app.services.accounts.settings_service import (
    GlobalSettingLockedError,
    GlobalSettingNotFoundError,
    GlobalSettingUnavailableError,
    GlobalSettingValueError,
    UIPreferencesTooLargeError,
    get_all_global_settings,
    get_or_create_user_settings,
    update_global_settings,
    update_user_settings,
)
from backend.app.services.platform.scheduler import read_job_log
from backend.app.services.platform.scheduler.state import JobState, load_state
from backend.app.utils.runtime.cache import clear_all_caches, clear_cache, list_caches

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/settings", tags=["Settings"])


# ============================================================================
# ADMIN DEPENDENCY
# ============================================================================


async def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Dependency that requires the user to be an admin."""
    if not current_user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user


# ============================================================================
# USER SETTINGS ENDPOINTS
# ============================================================================


@router.get("/user", response_model=UserSettingsRead)
async def get_user_settings_endpoint(
    current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> UserSettingsRead:
    """
    Get current user's settings.

    Creates default settings if they don't exist.
    """
    return await get_or_create_user_settings(current_user.id, session)


@router.put("/user", response_model=UserSettingsRead)
async def update_user_settings_endpoint(
    updates: UserSettingsUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> UserSettingsRead:
    """
    Update current user's settings.

    All fields are optional. Only provided fields will be updated. ``ui_preferences`` merges key by key: a key with a
    value is set, a key sent as ``null`` is removed (it follows its global default again), a key left out is kept. An
    unknown field or preference key answers 422, and so does a write that would leave the preferences over their size cap.
    """
    logger.info(
        "Updating user settings",
        user_id=current_user.id,
        updates=updates.model_dump(exclude_none=True),
    )
    try:
        return await update_user_settings(current_user.id, updates, session)
    except UIPreferencesTooLargeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from None


@router.get(
    "/onboarding",
    response_model=OnboardingProgressResponse,
    response_model_exclude_none=True,
)
async def get_onboarding_progress_endpoint(
    current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> OnboardingProgressResponse:
    """Get current user's versioned onboarding progress."""
    return await get_onboarding_progress(current_user.id, session)


async def _transition_onboarding_endpoint(
    flow: OnboardingFlow,
    target_status: OnboardingStatus,
    request: OnboardingTransitionRequest,
    current_user: User,
    session: AsyncSession,
) -> OnboardingProgressItem:
    try:
        if request.welcome_settings is not None:
            if flow != OnboardingFlow.WELCOME or target_status != OnboardingStatus.COMPLETED:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="welcome_settings is valid only when completing the welcome flow",
                )
            return await complete_welcome_onboarding(
                user_id=current_user.id,
                expected_version=request.expected_version,
                welcome_settings=request.welcome_settings,
                session=session,
            )
        return await transition_onboarding_progress(
            user_id=current_user.id,
            flow=flow,
            target_status=target_status,
            expected_version=request.expected_version,
            session=session,
        )
    except OnboardingVersionMismatchError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "onboarding_version_mismatch",
                "flow": exc.flow.value,
                "expected_version": exc.expected_version,
                "current_version": exc.current_version,
            },
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.post(
    "/onboarding/{flow}/complete",
    response_model=OnboardingProgressItem,
    response_model_exclude_none=True,
)
async def complete_onboarding_flow_endpoint(
    flow: OnboardingFlow,
    request: OnboardingTransitionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> OnboardingProgressItem:
    """Mark one flow completed for the current content version."""
    return await _transition_onboarding_endpoint(
        flow,
        OnboardingStatus.COMPLETED,
        request,
        current_user,
        session,
    )


@router.post(
    "/onboarding/{flow}/skip",
    response_model=OnboardingProgressItem,
    response_model_exclude_none=True,
)
async def skip_onboarding_flow_endpoint(
    flow: OnboardingFlow,
    request: OnboardingTransitionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> OnboardingProgressItem:
    """Permanently skip one flow until the user explicitly replays it."""
    return await _transition_onboarding_endpoint(
        flow,
        OnboardingStatus.SKIPPED,
        request,
        current_user,
        session,
    )


async def _transition_onboarding_step_endpoint(
    flow: OnboardingFlow,
    step_id: str,
    target_status: OnboardingStatus,
    request: OnboardingStepTransitionRequest,
    current_user: User,
    session: AsyncSession,
) -> OnboardingProgressItem:
    try:
        return await transition_onboarding_step_progress(
            user_id=current_user.id,
            flow=flow,
            step_id=step_id,
            target_status=target_status,
            expected_version=request.expected_version,
            session=session,
        )
    except OnboardingVersionMismatchError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "onboarding_version_mismatch",
                "flow": exc.flow.value,
                "expected_version": exc.expected_version,
                "current_version": exc.current_version,
            },
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.post(
    "/onboarding/{flow}/steps/{step_id}/complete",
    response_model=OnboardingProgressItem,
    response_model_exclude_none=True,
)
async def complete_onboarding_step_endpoint(
    flow: OnboardingFlow,
    step_id: str,
    request: OnboardingStepTransitionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> OnboardingProgressItem:
    """Mark one step completed for the current content version."""
    return await _transition_onboarding_step_endpoint(
        flow,
        step_id,
        OnboardingStatus.COMPLETED,
        request,
        current_user,
        session,
    )


@router.post(
    "/onboarding/{flow}/steps/{step_id}/skip",
    response_model=OnboardingProgressItem,
    response_model_exclude_none=True,
)
async def skip_onboarding_step_endpoint(
    flow: OnboardingFlow,
    step_id: str,
    request: OnboardingStepTransitionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> OnboardingProgressItem:
    """Skip one step for the current content version."""
    return await _transition_onboarding_step_endpoint(
        flow,
        step_id,
        OnboardingStatus.SKIPPED,
        request,
        current_user,
        session,
    )


# ============================================================================
# GLOBAL SETTINGS ENDPOINTS
# ============================================================================


@router.get("/global", response_model=GlobalSettingsListResponse)
async def list_global_settings(
    _current_user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_session_generator),
) -> GlobalSettingsListResponse:
    """
    List all global settings.

    Any signed-in user may read them, administrators write them (decision 36). The login page needs none of them: it
    reads the public ``GET /system/instance``.
    """
    settings = await get_all_global_settings(session)
    return GlobalSettingsListResponse(items=settings)


@router.get("/global/password-login", response_model=PasswordLoginRead)
async def get_password_login(
    admin: Annotated[User, Depends(require_admin)],
    session: AsyncSession = Depends(get_session_generator),
) -> PasswordLoginRead:
    """Who may sign in with a password: what is chosen, what counts now and why, and for each choice whether this
    administrator may save it and which accounts it would leave without a way in. Admin only.

    404 while no sign-in provider is configured, as the ``password_login`` setting itself does not exist then.
    """
    if password_login.configured_issuer() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Setting 'password_login' not found")
    state = await password_login.password_login_state(session)
    choices = [
        PasswordLoginChoiceRead(
            mode=mode,
            refusal=await password_login.choice_refusal(session, mode, admin.id),
            left_out=[PasswordLoginAccountRead(id=user.id, username=user.username) for user in accounts],
        )
        for mode, accounts in (await password_login.left_out(session)).items()
    ]
    return PasswordLoginRead(chosen=state.chosen, mode=state.mode, reason=state.reason, locked=state.locked, choices=choices)


@router.patch("/global/bulk", response_model=list[GlobalSettingRead])
async def bulk_update_global_settings(
    update: GlobalSettingBulkUpdate,
    admin: Annotated[User, Depends(require_admin)],
    session: AsyncSession = Depends(get_session_generator),
) -> list[GlobalSettingRead]:
    """Bulk update global settings. Admin only.

    All or nothing: an unknown key answers 404, a value its setting refuses answers 422 with a ``detail``
    string naming every refused key, a setting an environment variable pins answers 409 ``SETTING_LOCKED_BY_ENV``,
    and email verification turned on while no email with a link can go out answers 409
    ``EMAIL_VERIFICATION_UNAVAILABLE``. A ``password_login`` that would leave no sure way in answers 409 with
    ``PASSWORD_LOGIN_NO_ADMIN``, ``PASSWORD_LOGIN_NOT_PROVEN`` or ``PASSWORD_LOGIN_OFF_MANAGED``. In every case nothing is
    saved.
    """
    try:
        return await update_global_settings([(item.key, item.value) for item in update.items], admin.id, session)
    except GlobalSettingNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Setting '{exc.key}' not found") from None
    except GlobalSettingLockedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": "SETTING_LOCKED_BY_ENV", "message": str(exc), "key": exc.key, "variable": exc.variable}) from None
    except GlobalSettingUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error_code": exc.code, "message": str(exc), "key": exc.key}) from None
    except GlobalSettingValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from None


@router.get("/scheduler/state", response_model=SchedulerStateResponse)
async def get_scheduler_state(
    admin: Annotated[User, Depends(require_admin)],
) -> dict:
    """
    Get scheduler state (last execution info) — admin only.

    Returns last run timestamps, durations, and item counts
    for both current-price refresh and history sync jobs.
    """
    state = load_state()

    # Read scheduler timezone from GlobalSettings
    engine = get_async_engine()
    async with AsyncSession(engine) as db_session:
        tz_value = await get_setting_value(db_session, SETTINGS_REGISTRY.global_.SCHEDULER_TIMEZONE.key)
    scheduler_tz = str(tz_value) if tz_value else "UTC"

    # UTC wall clock (HH:MM)
    now_utc = datetime.now(UTC)
    server_now_utc = now_utc.strftime("%H:%M")

    def job_info(job: JobState) -> dict:
        return {
            "last_run_at": job.last_run_at,
            "last_duration_s": job.last_duration_s,
            "last_status": job.last_status,
            "last_items_ok": job.last_items_ok,
            "last_items_err": job.last_items_err,
            "last_items_deferred": job.last_items_deferred,
            "retry_at": job.retry_at,
            "consecutive_failures": job.consecutive_failures,
            "next_attempt_at": job.next_attempt_at,
        }

    return {
        "current_price": job_info(state.current_price),
        "history_sync": job_info(state.history_sync),
        "profile_read": job_info(state.profile_read),
        "server_tz": "UTC",
        "server_now_utc": server_now_utc,
        "scheduler_timezone": scheduler_tz,
    }


@router.get("/scheduler/log", response_model=SchedulerLogResponse)
async def get_scheduler_log(
    admin: Annotated[User, Depends(require_admin)],
    since: str | None = None,
) -> dict:
    """
    Get scheduler job log entries (newest first) — admin only.

    Returns per-item detail for each scheduler job run, including
    which assets/pairs succeeded or failed and why.

    Args:
        since: ISO-8601 timestamp. Only entries with ts >= since are returned.
               If omitted, all entries are returned (capped at 500 by JSONL rotation).
    """
    entries = read_job_log(since=since)
    return {"entries": entries}


# ============================================================================
# CACHE ADMIN ENDPOINTS
# ============================================================================


@router.get("/cache/status", response_model=CacheStatusResponse)
async def get_cache_status(
    current_user: Annotated[User, Depends(get_current_user)],
) -> CacheStatusResponse:
    """
    List all registered caches with their current stats.

    Readable by any authenticated user (user decision 03/09: "il leggere è per tutti").
    """
    items = [
        CacheStatusEntry(
            name=stats["name"],
            current_size=stats["current_size"],
            maxsize=stats["maxsize"],
            ttl_seconds=stats["ttl"],
        )
        for stats in list_caches()
    ]
    return CacheStatusResponse(items=items)


@router.post("/cache/clear-all", response_model=CacheClearResponse)
async def clear_all_caches_endpoint(
    admin: Annotated[User, Depends(require_admin)],
) -> CacheClearResponse:
    """
    Clear ALL registered caches. Admin only.

    After a clear, the next fetch of the affected data will hit the providers
    again — expect slowdowns comparable to a server restart.
    """
    count = clear_all_caches()
    logger.info("All caches cleared via API", admin_user_id=admin.id, admin_username=admin.username, cleared_count=count)
    return CacheClearResponse(
        cleared_count=count,
        name=None,
        message=f"Cleared {count} caches",
    )


@router.post("/cache/clear/{name}", response_model=CacheClearResponse)
async def clear_cache_endpoint(
    name: str,
    admin: Annotated[User, Depends(require_admin)],
) -> CacheClearResponse:
    """
    Clear a single named cache. Admin only.

    After a clear, the next fetch of the affected data will hit the providers
    again — expect slowdowns comparable to a server restart.
    """
    if not clear_cache(name):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Cache '{name}' not found")
    logger.info("Cache cleared via API", admin_user_id=admin.id, admin_username=admin.username, cache_name=name)
    return CacheClearResponse(
        cleared_count=1,
        name=name,
        message=f"Cache '{name}' cleared",
    )
