"""The icons of brokers, assets and sources, served by the instance: ``GET /icons/{token}`` (lot PV-I2).

The browser asks here, not the icon's site: ``served_icon_url`` (``services/icons/signing.py``) made the token, and only an
address this instance signed is ever fetched. A signed-in user only. Out of the OpenAPI schema: an ``<img>`` reads it,
never the generated client.

What the route answers (rule D15 of release 1.5), always decided here because only the server knows why an icon is missing:

- a copy, however old: the image. An SVG gets a policy of its own: opened as a page, it can run and load nothing;
- the site says there is no such icon (404, 410): 404, and the page shows its generic icon;
- any other failure: 302 to the original address, and the browser tries by itself. Only for an image: who saves an address
  gets a signed one, and could send it as a link that seems to lead to this instance.
"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from backend.app.api.v1.auth import get_current_user
from backend.app.db.models import User
from backend.app.services.icons.cache import StoredFailure, StoredIcon
from backend.app.services.icons.fetch import IconFailure
from backend.app.services.icons.service import IconSource, browser_address, icon_source
from backend.app.services.icons.signing import address_of_token

router = APIRouter(prefix="/icons", tags=["Icons"])

#: Private: the answer needs a session.
ICON_CACHE_CONTROL = "private, max-age=86400"
#: An hour, so that an icon that is back is not missing for a day.
FALLBACK_CACHE_CONTROL = "private, max-age=3600"
SVG_POLICY = "default-src 'none'; style-src 'unsafe-inline'; sandbox"

_NO_SUCH_ICON = frozenset({status.HTTP_404_NOT_FOUND, status.HTTP_410_GONE})


@router.get("/{token}", response_class=Response, include_in_schema=False)
async def get_icon(token: str, request: Request, _user: User = Depends(get_current_user), icons: IconSource = Depends(icon_source)) -> Response:
    """The icon whose address ``token`` holds, or where the browser can find it."""
    address = await asyncio.to_thread(address_of_token, token)
    if address is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    found = await icons.icon(address)
    if isinstance(found, StoredFailure):
        return _without_icon(address, found, request)
    return _image(found)


def _image(icon: StoredIcon) -> Response:
    headers = {"Cache-Control": ICON_CACHE_CONTROL, "X-Content-Type-Options": "nosniff"}
    if icon.media_type == "image/svg+xml":
        headers["Content-Security-Policy"] = SVG_POLICY
    return Response(icon.body, media_type=icon.media_type, headers=headers)


def _without_icon(address: str, failure: StoredFailure, request: Request) -> Response:
    # Vary on both answers: the 404 a navigation gets must not be the one the browser then shows for the image
    headers = {"Cache-Control": FALLBACK_CACHE_CONTROL, "Vary": "Sec-Fetch-Dest, Accept"}
    missing = failure.reason == IconFailure.HTTP_STATUS and failure.status in _NO_SUCH_ICON
    location = browser_address(address)
    if missing or location is None or not _wants_an_image(request):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found", headers=headers)
    # The browser applies the policy to the request the redirect starts: the site does not learn which instance sent it
    return Response(status_code=status.HTTP_302_FOUND, headers={**headers, "Location": location, "Referrer-Policy": "no-referrer"})


def _wants_an_image(request: Request) -> bool:
    """Whether the browser asks for an image; one that does not say what for (plain ``http``) is asked what it accepts."""
    destination = request.headers.get("sec-fetch-dest")
    if destination is not None:
        return destination == "image"
    return "text/html" not in request.headers.get("accept", "").lower()
