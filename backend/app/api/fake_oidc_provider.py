"""A sign-in provider for the tests that need a real page to go through (plan 06_oidcAccess of release 1.5).

It says whatever its page is told, about anyone: outside a test lane it has **no route at all**. ``install_fake_provider``
asks ``in_test_lane()``, which test mode alone does not satisfy.

``LIBREFOLIO_OIDC_ISSUER=<address of the lane>/test-lane/oidc`` turns it on. Nothing is kept but its key and the codes
already used: a code is the person it stands for, signed. A public client, always with PKCE.
"""

import base64
import hashlib
import json
from datetime import timedelta
from html import escape
from typing import Any
from urllib.parse import parse_qs, urlencode
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from backend.app.config.oidc import oidc_issuer
from backend.app.config.platform import in_test_lane
from backend.app.services.accounts.oidc_client import redirect_uri
from backend.app.utils.datetime_utils import utcnow

FAKE_PROVIDER_PATH = "/test-lane/oidc"
#: What the page asks, besides the person's id: the claims of the ticket.
_CLAIMS = ("email", "preferred_username", "groups")


def install_fake_provider(app: FastAPI) -> None:
    """Mount the provider on ``app`` in a test lane; do nothing anywhere else."""
    if in_test_lane():
        app.include_router(_FakeProvider().router, prefix=FAKE_PROVIDER_PATH, include_in_schema=False)


class _FakeProvider:
    """The provider's six answers, with a key of its own."""

    def __init__(self) -> None:
        self._key = ec.generate_private_key(ec.SECP256R1())
        self._used: set[str] = set()
        self.router = APIRouter()
        self.router.add_api_route("/.well-known/openid-configuration", self.discovery)
        self.router.add_api_route("/jwks", self.jwks)
        self.router.add_api_route("/authorize", self.page, response_class=HTMLResponse)
        self.router.add_api_route("/decide", self.decide, response_class=RedirectResponse)
        self.router.add_api_route("/token", self.token, methods=["POST"])
        self.router.add_api_route("/userinfo", self.userinfo)

    def _signed(self, claims: dict[str, Any], audience: str, seconds: int) -> str:
        now = utcnow()
        return jwt.encode({**claims, "iss": oidc_issuer(), "aud": audience, "iat": now, "exp": now + timedelta(seconds=seconds)}, self._key, algorithm="ES256", headers={"kid": "test-lane"})

    def _opened(self, token: str, audience: str) -> dict[str, Any] | None:
        try:
            return jwt.decode(token, self._key.public_key(), algorithms=["ES256"], audience=audience)
        except jwt.PyJWTError:
            return None

    def discovery(self) -> JSONResponse:
        issuer = oidc_issuer() or ""
        base = issuer.rstrip("/")
        endpoints = {"authorization_endpoint": "authorize", "token_endpoint": "token", "jwks_uri": "jwks", "userinfo_endpoint": "userinfo"}
        return JSONResponse({"issuer": issuer, "authorization_response_iss_parameter_supported": True, **{name: f"{base}/{path}" for name, path in endpoints.items()}})

    def jwks(self) -> JSONResponse:
        public = json.loads(jwt.get_algorithm_by_name("ES256").to_jwk(self._key.public_key()))
        return JSONResponse({"keys": [{**public, "kid": "test-lane", "use": "sig"}]})

    def page(self, request: Request) -> HTMLResponse:
        """Who to be: a person's id and claims, or a refusal."""
        asked = "".join(f'<input type="hidden" name="{escape(name)}" value="{escape(value)}">' for name, value in request.query_params.items())
        fields = "".join(f'<p><label>{name} <input name="as_{name}" data-testid="fake-provider-{name}"></label></p>' for name in ("sub", *_CLAIMS))
        return HTMLResponse(
            f'<!doctype html><title>Test provider</title><h1>Test provider</h1><form action="{FAKE_PROVIDER_PATH}/decide">{asked}{fields}'
            '<p><label><input type="checkbox" name="as_email_verified" value="true" checked data-testid="fake-provider-email-verified"> email verified</label></p>'
            '<button name="decision" value="enter" data-testid="fake-provider-enter">Enter</button> '
            '<button name="decision" value="deny" data-testid="fake-provider-deny">Deny</button></form>'
        )

    def decide(self, request: Request) -> Response:
        said = request.query_params
        if said.get("redirect_uri") != redirect_uri():
            return JSONResponse({"error": "invalid_request"}, status_code=400)
        back = {"state": said.get("state", ""), "iss": oidc_issuer() or ""}
        if said.get("decision") != "enter" or not said.get("as_sub"):
            return RedirectResponse(f"{redirect_uri()}?{urlencode({**back, 'error': 'access_denied'})}", status_code=302)
        person: dict[str, Any] = {"sub": said["as_sub"], "email_verified": said.get("as_email_verified") == "true"} | {name: said[f"as_{name}"] for name in _CLAIMS if said.get(f"as_{name}")}
        if "groups" in person:
            person["groups"] = person["groups"].split()
        code = self._signed({"person": person, "nonce": said.get("nonce"), "challenge": said.get("code_challenge"), "client": said.get("client_id"), "jti": uuid4().hex}, "code", 60)
        return RedirectResponse(f"{redirect_uri()}?{urlencode({**back, 'code': code})}", status_code=302)

    async def token(self, request: Request) -> JSONResponse:
        form = {name: values[0] for name, values in parse_qs((await request.body()).decode()).items()}
        code = self._opened(form.get("code", ""), "code")
        challenge = base64.urlsafe_b64encode(hashlib.sha256(form.get("code_verifier", "").encode()).digest()).rstrip(b"=").decode()
        if code is None or code["jti"] in self._used or (code["challenge"], code["client"], redirect_uri()) != (challenge, form.get("client_id"), form.get("redirect_uri")):
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        self._used.add(code["jti"])
        ticket = self._signed({**code["person"], "nonce": code["nonce"]}, code["client"], 300)
        return JSONResponse({"token_type": "Bearer", "id_token": ticket, "access_token": self._signed({"person": code["person"]}, "userinfo", 300)})

    def userinfo(self, request: Request) -> JSONResponse:
        access = self._opened(request.headers.get("authorization", "").removeprefix("Bearer "), "userinfo")
        return JSONResponse({"error": "invalid_token"}, status_code=401) if access is None else JSONResponse(access["person"])
