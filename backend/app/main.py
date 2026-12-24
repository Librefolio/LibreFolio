"""
LibreFolio FastAPI application.
Main entry point for the backend API: the app, its middleware and its routes.

Startup and shutdown live in ``services/platform/app_lifespan.py``, the middleware stack in
``services/platform/middleware.py``, the web app and the documentation in ``services/platform/static_site.py``.
"""

import warnings

# Suppress pycountry warnings about duplicate currency names (leone, bolívar soberano)
# These are ISO 4217 duplicates (old SLL + new SLE, old VEF + new VES) — harmless.
warnings.filterwarnings("ignore", message=".*already taken in index.*")


def _point_sqlite_tmp_dir() -> None:
    """SQLite's temporary files in ``.sqlite-tmp/`` of the data directory: SQLite reads ``SQLITE_TMPDIR`` when
    ``sqlite3`` is imported, so before the imports below load it. A data directory that cannot be read yet leaves the
    start to fail on it later, with its own message."""
    from backend.app.config import get_data_dir  # noqa: PLC0415 — imports no sqlite3
    from backend.app.config.work_dir import point_sqlite_tmp_dir  # noqa: PLC0415

    try:
        point_sqlite_tmp_dir(get_data_dir())
    except (OSError, ValueError):
        pass


_point_sqlite_tmp_dir()

from fastapi import FastAPI

from backend.app.api.api_docs import install_api_docs
from backend.app.api.fake_oidc_provider import install_fake_provider
from backend.app.api.response_validation import install_response_validation_handler
from backend.app.api.server_errors import install_server_error_handler
from backend.app.api.v1.router import router as api_v1_router
from backend.app.api.validation_errors import install_validation_error_handler
from backend.app.config import (
    API_V1_PREFIX,
    PROJECT_NAME,
    api_docs_enabled,
    get_settings,
    get_version,
    is_test_mode,
    set_test_mode,
)
from backend.app.logging_config import configure_logging
from backend.app.services.platform.app_lifespan import lifespan
from backend.app.services.platform.middleware import install_middleware
from backend.app.services.platform.static_site import install_static_site

# Check for test mode via environment variable ONLY
# NOTE: Do NOT check sys.argv here - it causes issues when this module is imported
# by other scripts (like test_runner). The --test flag is handled by dev.py which
# sets LIBREFOLIO_TEST_MODE env var before starting uvicorn.
if is_test_mode():
    set_test_mode(True)
    print("[LibreFolio] 🧪 Test mode enabled (LIBREFOLIO_TEST_MODE env var)")

# Get settings after test mode is set
settings = get_settings()

# Configure logging with settings
configure_logging(settings.LOG_LEVEL)


# Create FastAPI app. The API's documentation only where it is switched on (H-55 R5: LIBREFOLIO_API_DOCS or test mode):
# FastAPI's own pages never (they load moving versions from a CDN), ours from api/api_docs.py. app.openapi() works
# either way (dev.py api schema).
app = FastAPI(
    title=PROJECT_NAME,
    version=get_version(),
    openapi_url=f"{API_V1_PREFIX}/openapi.json" if api_docs_enabled() else None,
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)

# Middleware, outermost first: services/platform/middleware.py
install_middleware(app)

# A 422 never sends the request's input back (A-35): api/validation_errors.py
install_validation_error_handler(app)

# A response that breaks its model is logged without its content (H-33): api/response_validation.py
install_response_validation_handler(app)

# A 5xx answers with a request id and the failure's type, and its cause reaches the log once (H-60): api/server_errors.py
install_server_error_handler(app)

# Mount API v1 router
app.include_router(api_v1_router, prefix=API_V1_PREFIX)

# The API's documentation pages, where it is switched on (H-55 R5)
install_api_docs(app, enabled=api_docs_enabled())

# The sign-in provider the browser tests go through: in a test lane only, no route anywhere else
install_fake_provider(app)

# The documentation and the web app, after every API route: the SPA catch-all stays last
install_static_site(app)
