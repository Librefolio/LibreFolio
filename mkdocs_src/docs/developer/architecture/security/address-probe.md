# 📡 Address Probe {: #address-probe }

The Invite dialog prefills the server's address and lets the administrator edit it. When the address is edited, the
browser checks that *this* instance answers there, not merely something.
`backend/app/services/accounts/address_probe.py` does it with a signed nonce and two routes.

```mermaid
flowchart LR
    B["Admin's browser"] -->|"1. POST /users/address-probe"| O["Own instance"]
    O -->|"nonce"| B
    B -->|"2. GET address-probe.png?nonce"| T["Edited address"]
    T -->|"1×1 or 2×1 PNG"| B
```

1. **The browser asks its own instance for a nonce**: `POST /api/v1/users/address-probe`, administrators only
   (`require_admin`). It answers `200` `{nonce, expires_at}` (`AddressProbeIssued`), a new nonce at every call.
2. **It sends the nonce, without credentials, to the edited address**:
   `GET <address>/api/v1/auth/address-probe.png?nonce=…`, public. The PNG is 1×1 only when the instance there issued
   the nonce, 2×1 otherwise ([The Address Check Is an Image](response-headers.md#csp-address-probe)).
3. **A JSON route answers the same question**, for `curl` and any client that reads JSON:
   `GET <address>/api/v1/auth/address-probe?nonce=…` answers `200` `{"match": true}` or `{"match": false}`
   (`AddressProbeResult`), and nothing else. The CORS rules [below](#address-probe-cors) are about this route.

**In the app.** `LinkShare`, the panel of the Users tab's invitation and password-reset dialogs, runs the check
through `checkAddress()` (`frontend/src/lib/features/settings/users/addressProbe.ts`), only for an address the
administrator changed, 500 ms after the last keystroke.

- The nonce comes through the Zodios client.
- The check loads an `Image` of the address (`referrerPolicy = 'no-referrer'`, no `crossOrigin`), abandoned after 8 s,
  and reads its size (`naturalWidth`): 1×1 reads *match*, 2×1 *mismatch*.
- Any other size, a failed load or the timeout reads *unverifiable*, never *no*. An image, not a `fetch`: an enforced
  `connect-src` blocks a `fetch` to another origin.
- No verdict stops the administrator from copying the link. Component side:
  [LinkShare](../../frontend/components/features/settings/account-links.md#linkshare).

## 🎯 Why a Signed Nonce {: #address-probe-threat-model }

A stable instance id readable from any origin would be simpler, but it is a fingerprint. Any page visited by someone
on the instance's network could read it from a LibreFolio on the LAN, and recognise the same instance at two
addresses. With the nonce, the public answer is one bit about a value only an administrator of this instance can
obtain:

- issuing needs an administrator's session, and its answer carries no `Access-Control-Allow-Origin`: no other origin
  can read a nonce;
- the check answers `match` and nothing else: no id, no version, no configuration;
- any page can still tell that *a* LibreFolio answers at an address, since the check answers `{"match": false}` (or a
  2×1 image) to anyone, but not *which* one.

Unlike an [account token](account-token-links.md#account-token-links), the nonce rides in the query string, so it
reaches the request log: the [request-log filter](logs-and-output.md#request-logs) masks credential-like parameters,
and `nonce` is not one. There it is worth the same bit, for at most two minutes.

## 🧾 The Nonce {: #address-probe-nonce }

`issue_probe_nonce()` returns the nonce and `expires_at`:

```text
base64url( rand16 ‖ expiry_be8 ‖ HMAC-SHA256(derive_key("accounts.address-probe.v1"), rand16 ‖ expiry_be8) )
```

| Part | Bytes | Content |
|------|-------|---------|
| `rand16` | 16 | `secrets.token_bytes(16)` |
| `expiry_be8` | 8 | The expiry in Unix seconds, big-endian: the second of the issue plus 120 (`PROBE_TTL_SECONDS`) |
| MAC | 32 | HMAC-SHA256 of the first 24 bytes, under the key `derive_key()` gives the purpose `accounts.address-probe.v1` (`PROBE_PURPOSE`): see [Instance Key](secrets.md#instance-key) |

- The 56 bytes are written in base64url without padding: 75 characters.
- **Nothing is stored.** The nonce carries everything its check needs, so any worker verifies a nonce any worker
  issued.
- **A check consumes nothing**: a nonce matches as often as it is asked until it expires.
- ***This instance* means *this instance key***: a copy running with the same key, such as a restored backup, matches
  too.
- Without a configured key, issuing a nonce, or checking a well-formed one, can be the first use that generates the
  key file.

## 🔍 Verification {: #address-probe-verification }

`verify_probe_nonce(nonce)` is `True` only for a nonce this instance issued that has not expired, `False` for anything
else, and never raises:

1. **Shape**: a text over 256 characters (`MAX_NONCE_LENGTH`) is refused at once; otherwise it must be exactly 75
   characters of the base64url alphabet (`A–Z`, `a–z`, `0–9`, `-`, `_`). The alphabet is checked before decoding
   because Python's base64 decoder is lenient: it skips characters outside its alphabet, and its URL-safe variant also
   reads `+` and `/`.
2. **One spelling per nonce**: the text must decode to 56 bytes that encode back to the very same text. The last
   character carries two bits the decoder ignores, so four texts would otherwise pass for one nonce.
3. **The MAC** is recomputed and compared with `hmac.compare_digest`, the only judge of the signature.
4. **The expiry** is read only once the MAC holds: the nonce matches up to `expires_at`, included.

**An instance key that cannot be used** makes every check `False`, with one warning per process (*Address probe: the
instance key cannot be used, every probe answers no match*). The
[configuration checks](configuration-checks.md#configuration-checks) give the reason at startup.

Issuing has no such fallback: `POST /users/address-probe` then answers `503` `INSTANCE_KEY_UNAVAILABLE`, with no
nonce, and logs one warning per refused call, *Address probe: the instance key cannot be used, no nonce issued*, with
`admin_id`.

**No value gets a `422`.** `GET /auth/address-probe` reads `nonce` from the query string, `""` when absent, with no
length constraint. An empty, malformed, oversized, non-canonical, forged, expired or foreign nonce is `200`
`{"match": false}`. A session cookie, valid or not, changes nothing.

**Key changes and threads.** A change of the instance key invalidates the nonces issued before it: harmless, for a
value that lives two minutes. `derive_key()` reads the instance key at every call, from a file unless
`LIBREFOLIO_INSTANCE_KEY` holds it. So both routes are plain `def` functions, which FastAPI runs in a worker thread,
off the event loop.

## 🌐 One Route Readable from Any Origin {: #address-probe-cors }

The check is cross-origin by nature: the page runs at the address the administrator is using, the check goes to the
edited one. The image needs no CORS header: a page reads an image's size from any origin. The JSON route,
`answer_address_probe()` (`backend/app/api/v1/auth.py`), sets two headers on every answer, `true` or `false`:

- `Access-Control-Allow-Origin: *`, once: no other route of the backend sets this header;
- `Cache-Control: no-store`.

The global `CORSMiddleware` (the `cors` entry of `MIDDLEWARE_STACK`, `backend/app/services/platform/middleware.py`:
`allow_credentials=True`, no allowed origin) leaves that header in place on a simple `GET`. It only adds
`Access-Control-Allow-Credentials: true`, which the browser ignores for a request without credentials. Every other
route answers a request from another origin without `Access-Control-Allow-Origin`.

!!! warning "A browser check of the JSON route must be a CORS simple request"

    `GET`, no custom header, no `Content-Type: application/json`, and `credentials: 'omit'`: a bare `fetch`, not the
    Zodios client, whose Axios instance sends cookies (`withCredentials: true`). The browser does not let a request
    with credentials read an answer with `Access-Control-Allow-Origin: *`. Anything else makes the browser send an
    `OPTIONS` preflight first, which the middleware refuses with `400 Disallowed CORS origin`
    (`CORSMiddleware.preflight_response()` in Starlette).

### 🚧 When the Answer Is «Cannot Verify» {: #address-probe-limits }

Only a readable answer counts: a 1×1 or 2×1 image, or a `200` `{"match": …}`. *Mismatch* (`false`) means that a
LibreFolio answers there but did not issue the nonce, or that the nonce has expired. Anything else reads «cannot
verify», not «no»; among the cases:

- a network error: nothing answers, the connection is refused, DNS or TLS fails;
- an HTTPS page checking an `http://` address: mixed content, which the browser blocks;
- a page on a public origin checking a LAN address, which Chrome guards. A Private Network Access preflight is refused
  by the middleware like any other; Local Network Access, its successor, lets the request through only once the user
  grants a permission;
- anything at that address but a LibreFolio with this route, including one too old to have it;
- a [blocked instance](instance-block.md#instance-block): the check is a public route outside
  `ALLOWED_WHEN_BLOCKED`, so, without a session as always, it gets the guard's `401`, with no
  `Access-Control-Allow-Origin`. There, issuing a nonce answers `423`, like every route outside the list for a
  signed-in caller.

## 🧪 Tests {: #address-probe-tests }

- `./dev.py test services address-probe` (`backend/test_scripts/test_services/test_address_probe.py`): the layout
  under the derived key, the expiry, every altered, malformed, oversized, non-canonical or foreign nonce refused,
  `hmac.compare_digest`, never raises.
- `./dev.py test api address-probe` (`backend/test_scripts/test_api/test_address_probe_api.py`): `401`, `403` and
  `200` for the nonce; the exact `{match}` with both headers; a `GET` from another origin through the `CORSMiddleware`
  of the lane's server; cookies ignored; another instance, in process.
- The same file, an unusable instance key, in process, with the probe module's `derive_key` replaced by one that
  raises `InstanceKeyError`: `503` `INSTANCE_KEY_UNAVAILABLE` for the nonce, its warning logged exactly once and
  nothing at error level, while the public check still answers `{"match": false}`, even for a nonce this instance
  issued.
- No test sends a preflight: its refusal is the middleware's.
