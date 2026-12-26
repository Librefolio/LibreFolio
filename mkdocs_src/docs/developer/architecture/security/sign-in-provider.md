# 🪪 Sign-in through an External Provider {: #sign-in-provider }

An instance can let people in through its own OpenID Connect provider (Authelia, Keycloak, Pocket ID…). LibreFolio is
an ordinary client: Authorization Code flow with PKCE, no session kept on the server between the two halves of a round.

| Module | What it holds |
|---|---|
| `backend/app/config/oidc.py` | The `LIBREFOLIO_OIDC_*` variables and their checks |
| `backend/app/services/accounts/oidc_client.py` | The conversation with the provider, and what is believed of its answers |
| `backend/app/services/accounts/oidc_flow.py` | The cookie of a round and the page to land on |
| `backend/app/services/accounts/oidc_identity.py` | Who comes in, once the ticket is believed |
| `backend/app/services/accounts/oidc_linking.py` | An account and its links: link, unlink, synchronise, an administrator's link |
| `backend/app/api/v1/auth_oidc.py` | The routes |

## 🔄 A Round {: #provider-round }

```mermaid
sequenceDiagram
    participant B as Browser
    participant L as LibreFolio
    participant P as Provider
    B->>L: GET /auth/oidc/start?redirect=/assets
    L->>P: discovery (kept 30 s)
    L-->>B: 302 to the provider, cookie oidc_flow
    B->>P: the person signs in
    P-->>B: 302 to /auth/oidc/callback?code&state
    B->>L: callback, with the cookie
    L->>P: code + PKCE secret
    P-->>L: ID token
    L-->>B: 302 to /assets, session cookie
```

- **`start` and `callback` are pages, not calls.** They always answer with a redirect. A refusal is
  `/?auth_error=<CODE>`, a code of a closed list; the reason is in the log.
- **The session is the one of a password sign-in**: same cookie, same
  [revocation](sessions.md#session-revocation), but [24 hours at most](sign-in.md#short-sessions).
- **The return address** is `LIBREFOLIO_PUBLIC_URL` + `/api/v1/auth/oidc/callback`. A request's `Host` never decides it.

### 🍪 The cookie `oidc_flow` {: #provider-flow-cookie }

It carries what the return is compared with: `state`, `nonce`, the PKCE secret, the issuer, the page to land on and,
for an invitation, its token. It is a JWT signed with the instance's secret and marked `purpose: oidc_flow`, so it is
never accepted as a session, nor a session as a round.

- **Signed, not encrypted.** Its own browser could read it; a script cannot (HttpOnly).
- **Ten minutes inside, an hour in the browser.** Who comes back late still sends it, and reads *too late* instead of a
  generic error.
- **Another browser has no round.** A return address sent to somebody else signs nobody in.

### ✉️ An invitation starts with a POST {: #provider-invite }

`POST /auth/oidc/invite` takes the token in its body and answers `authorization_url`, which the app then opens. The
token stands in no address, so no proxy logs it. The app must be open at `LIBREFOLIO_PUBLIC_URL`, or the cookie would
not be there at the return: another `Origin` gets `409` `OIDC_WRONG_ADDRESS` with the address to open.

## 🔏 What Is Believed {: #provider-ticket }

| Checked | Rule |
|---|---|
| Discovery | Its `issuer` is `LIBREFOLIO_OIDC_ISSUER` character by character; every endpoint is `https` |
| Any call | No redirect followed, 5 seconds in all, 512 KiB at most |
| Signature | A key of the provider, with an algorithm of our own list: RS, PS, ES 256–512, EdDSA |
| Claims | `iss`, `aud`, `azp`, `exp` and `iat` (60 seconds of tolerance), `nonce`, `sub` of 1–255 characters |
| `userinfo` | Asked only for an email or groups the ticket lacks; refused when its `sub` is another person's |

- **Why our own list of algorithms.** A ticket names its algorithm itself. Accepting `none`, or `HS256` with the
  provider's public key as the secret, would let anybody write one.
- **One code for every fault.** Before the ticket is checked the browser reads `OIDC_FAILED` and nothing more. The log
  names the check that failed, never a claim, a token or a code.
- **`OIDC_UNAVAILABLE`** is kept for a provider that does not answer. The failure is remembered for 5 seconds, so
  opening the page does not make the server knock at every request.
- **A certificate of a home authority** goes in `SSL_CERT_FILE`, which replaces the public ones.

## 🚪 Who Comes In {: #provider-who }

```mermaid
flowchart TD
    G{In the required group?} -->|no| G1[OIDC_GROUP_REQUIRED]
    G -->|yes| L{Already linked?}
    L -->|active| IN[Signed in]
    L -->|waits for its email| W[Link sent again, or active<br>if the provider verified it]
    L -->|deactivated| D[ACCOUNT_DISABLED]
    L -->|no| E{Email address?}
    E -->|none| E1[OIDC_EMAIL_MISSING]
    E -->|yes| R[Registration rule] --> N[New account, linked]
```

An account is found by **issuer and subject** (`user_identities`), never by its email address. So an address already in
use is refused with `OIDC_EMAIL_TAKEN`, and nothing is linked: whoever controls an address at the provider would
otherwise take over the account that has it here.

- **When «taken» is said.** An address the provider verified belongs to the person: they are told first. An address it
  did not verify goes through the registration rule before, so nobody can ask which addresses have an account.
- **A new account** follows the [registration rule](../access_control/registration.md) of any other: the mode, the
  invitation, the user limit, the first account an administrator. `registration_service.admission()` decides and
  `open_account()` writes, for both ways in. It has no password.
- **An invitation is spent only by the account it opens.** A refusal, or a person already linked, leaves it valid.
- **The email verification** is skipped when the provider did it. Otherwise the account waits, and each return sends the
  link again within the usual limits.
- **The email address follows the provider** at each sign-in, when the provider verified it and the account has no
  password. Never for the owner of a managed instance, and never onto another account's address. The mailbox it leaves
  [is told](../../backend/email/email-change.md#flow-email-changed).
- **The provider never decides a role or a status.** Leaving the group closes this door only: a session already open
  lasts until it expires, and a password still works.

### 🚧 On a closed instance {: #provider-closed }

An instance is closed when its host [blocks it](instance-block.md#instance-block) or it is
[over its user limit](../access_control/registration.md#over-the-limit). The provider may be somebody's only way in, so
`start` and `callback` still answer. The rounds that begin with a POST do not.

| Who comes back | What happens |
|---|---|
| Not in the required group | `OIDC_GROUP_REQUIRED`, as always |
| Linked and active | Signed in, to the block page or the choice of who stays |
| Deactivated | `ACCOUNT_DISABLED`, as always |
| Linked, waiting for its email verification | The code of the closing; it keeps waiting |
| Not linked | The code of the closing, whatever the registration rule |
| In a round that links or synchronises, begun before | The code of the closing; nothing written, no link spent |

- **The code** is `instance_blocked` or `USER_LIMIT_REACHED`. When both hold, the block wins.
- **Why a waiting account stays so.** Waking it up would add a user to an instance that has too many.
- **The address does not follow the provider** until the first sign-in after the reopening, and no email goes.

## 🔗 Linking an Account {: #provider-link }

One callback serves five kinds of round. The kind is in the signed cookie, and an unknown one does nothing.

| Round | Begins with | Its proof | Ends on |
|---|---|---|---|
| Sign in | `GET /auth/oidc/start` | the ticket | the page asked for, or `/?auth_error=` |
| Invitation | `POST /auth/oidc/invite` | the invitation | the same, with `auth_from=invite` beside the error |
| Link | `POST /auth/oidc/link` | the current password | the page it began from, with `auth_done=linked` or `auth_error=` |
| Synchronise | `POST /auth/oidc/sync` | the session | the same, with `auth_done=email_updated` or `email_unchanged` |
| Administrator's link | `POST /auth/oidc/reset-link` | the reset link | `/?auth_done=linked`, or `/?auth_error=` with `auth_from=reset_link` |

- **Why `auth_from`.** The button of the login page begins a plain sign-in, which does not use the link. The page can so
  tell the person to open their link again. It names the kind of round, never the token.
- **Why the password.** A stolen session could otherwise add a door that stays open after the password is changed. A
  password that no longer signs in here still counts: it says who somebody is.
- **The same session at both ends.** The cookie names the account and its session version. Another account, a sign-out
  or a password changed meanwhile gives `OIDC_SESSION_CHANGED`, and nothing is written.
- **Linking is not a sign-in.** `last_login_at` stays empty until somebody comes in through the link.
- **`GET /auth/oidc/link`** says what Profile may offer: `can_unlink`, `can_sync`.

**Unlinking** (`DELETE /auth/oidc/link`) is refused with `OIDC_LAST_WAY_IN` when no password would open the account. It
takes every link away, earlier providers' included. A link to an earlier provider opens nothing, so it never counts as a
way in.

**A restore** deletes the links of an account whose password it closes, and no other
([the rule](backup-restore-apply.md#backup-restore-owner-links)).

**Synchronising** repeats the round to update the address of an account without a password, since LibreFolio keeps no key
of the provider. Another person at the provider changes nothing (`OIDC_OTHER_IDENTITY`). A new address ends the other
sessions; this browser gets a new cookie.

### 🧑‍💼 An administrator's link {: #provider-reset-link }

Somebody deleted and made again at the provider comes back with another `sub`: no account is linked to it. The
[password-reset link](account-token-links.md#account-token-links) of the Users tab brings them back, with a new link in
the place of every other.

- **Who may use it so**: whoever holds a link an administrator made, or a link to an account no password would open.
  `POST /auth/tokens/inspect` says it in `provider_link`. One asked for with «forgot password» only sets a password.
- **It does what a new password does**: the sessions end and the other links die, in one transaction. A refusal leaves
  the link valid.
- **It opens no session.** The person then signs in from the login page.

## 🧮 The Limit of the Returns {: #provider-limit }

A return that fails its checks counts for the client's address: past 50 in 15 minutes the answer is
`OIDC_TOO_MANY_ATTEMPTS`. A good return, a refusal of the rules above and a provider that is down do not count.
`LIBREFOLIO_LOGIN_LIMIT=off` turns it off with the limit on passwords.

## 🧪 The Fake Provider {: #fake-provider }

`backend/app/api/fake_oidc_provider.py` is a whole provider whose page signs in whoever it is told to. It exists for
the browser tests, at `/test-lane/oidc`.

`install_fake_provider()` adds its routes only when `in_test_lane()` is true: test mode **and** a lane id. Test mode
alone is not enough, and elsewhere there is no route at all.

Tests: `./dev.py test services oidc-client`, `oidc-identity`, `oidc-login`, `oidc-link`; in a browser,
`front-utility auth-oidc` and [`auth-oidc-round`](../../test-walkthrough/front-utility.md#auth-oidc-round).
