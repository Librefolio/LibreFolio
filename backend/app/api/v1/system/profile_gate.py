"""The routes a managed instance does not have (PV-U1): its hosting provider updates it, so it checks for no release."""

from fastapi import HTTPException, status

from backend.app.config import get_settings


def self_hosted_only() -> None:
    """404 on a managed instance, as for a path that does not exist."""
    if get_settings().LIBREFOLIO_PROFILE == "managed":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
