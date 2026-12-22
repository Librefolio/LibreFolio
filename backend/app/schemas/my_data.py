"""«Download my data»: whether the user may ask for the ZIP now."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field

from backend.app.schemas.common import StrictModel


class MyDataExportStatus(StrictModel):
    """Whether a download may start now; when it may not, why and for how long."""

    available: bool = Field(..., description="A download may start now")
    retry_after: int = Field(..., ge=0, description="Seconds to wait before trying again; 0 when available")
    reason: Optional[Literal["running", "recent"]] = Field(None, description="running: a download of this user is in progress; recent: the last one succeeded less than five minutes ago; null when available")
