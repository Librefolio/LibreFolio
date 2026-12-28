# 👥 Users, Authentication, and Brokers

How a user signs in, the two system-level roles, and how data is split between users and brokers. Who may do what on
a broker, and how accounts are administered, is in [Access Control and User Administration](access_control/index.md).

## 🔐 Authentication Model (Stateless JWT Cookie)

LibreFolio authenticates with a **signed JWT** kept in an HTTP-only cookie. The server keeps no record of sessions,
neither in memory nor in the database. Its one piece of session state is a version per account,
`users.session_version`, raised by one to end all of the account's sessions at once.

An account starts at the time of its creation, and a restore sets every account to the restore time, both in
milliseconds: a time, not a counter, which the next change still raises by one
([Session Revocation](security/sessions.md#session-revocation)).

### 🔄 How it Works

1. **Login**: the user sends a `username` (or email) and `password` to `/api/v1/auth/login`. An identifier with `@`
   names the account with that email address, in any A–Z case, or, only when no account has it, the account with
   exactly that username. One without `@` is a username only, compared exactly
   (`user_service.get_user_by_username_or_email()`, see [Which Account an Identifier Names](security/sign-in.md#sign-in-identifier)).
2. **Token creation**: the server verifies the credentials (bcrypt) and signs a JWT with `JWT_SECRET` (HS256). It
   carries the user ID (`sub`), the account's session version (`sv`), the issue time (`iat`) and the expiry (`exp`):
   `create_jwt_token()` in `backend/app/services/accounts/auth_service.py`.
3. **Cookie**: the answer sets the `session` cookie, which holds the JWT; its `max_age` matches the token's lifetime.
    - **`HttpOnly`**: JavaScript cannot read the cookie (no token theft through XSS).
    - **`SameSite=Lax`**: protection against CSRF.
    - **`Secure`**: decided by `session_cookie_secure()` in `backend/app/api/v1/auth.py` from `SESSION_COOKIE_SECURE`.
      `auto`, the default, sets it on HTTPS, seen directly or as the first `X-Forwarded-Proto` value of a reverse
      proxy; `always` and `never` force it. Login, password change, email change, logout and account deletion use the
      same rule ([Configuration](../../admin/configuration/index.md)).
4. **Authenticated requests**: the browser sends the session cookie with every request.
5. **Validation**: on every request, `get_current_user()` verifies the token's signature and expiry, then loads the
   user. A missing or deactivated user gets `401` even with a valid token, and so does a token whose `sv` is not the
   account's current `session_version`.

### 💾 Session State, Restarts & TTL

- 🧠 **Stateless**: the version check reads `users.session_version` from the user row every request loads anyway, so
  any uvicorn worker can validate any token, provided all workers share the same `JWT_SECRET`.
- 🔑 **Restarts**: sessions survive a restart only if `JWT_SECRET`, or the file named by `JWT_SECRET_FILE`, holds a
  fixed value. Otherwise every start generates a new random key and everyone is signed out
  ([JWT Secret](security/sign-in.md#jwt-secret)).
- ⏱️ **TTL**: the `session_ttl_hours` global setting (default 24 hours), read whenever a session cookie is issued: at
  login, and when a password or email change re-issues it. There is no refresh: after expiry the user signs in again.
  A session from the sign-in provider ends [after 24 hours](security/sign-in.md#short-sessions) whatever the setting.
- 🚪 **Revocation**: logout only deletes the cookie. A password, email or account change that raises
  `session_version` gives every older session `401` at its next request, and a later reactivation does not bring them
  back. Deleting the user cuts access at the next request; changing `JWT_SECRET` signs everyone out. The full list:
  [Session Revocation](security/sessions.md#session-revocation).

## 👤 User Roles

There are two system-level roles:

1. 👤 **Normal user**:
    - 📝 Manages their own profile and settings.
    - 🏦 Creates and manages their own brokers.
    - 🤝 Can be granted access to other users' brokers.

2. 👑 **Superuser (administrator)**:
    - ✅ Has all permissions of a normal user.
    - ⚙️ Manages the **Global Settings**, the registration mode included, unless `LIBREFOLIO_REGISTRATION` pins it.
    - 🔧 Manages the other accounts through `/api/v1/users`: list, activate or deactivate, promote or demote, delete a
      regular account, issue a password-reset link, sign an account out, restart its onboarding, and create, list or
      revoke invitations. The API never sets a password: the user chooses it through the reset link
      ([The Administrator API](access_control/admin_api.md#admin-user-api)).
    - 🔍 Can access *any* broker and transaction for support purposes.

Whoever has a shell on the server manages accounts with the user CLI (`./dev.py user …`), no account needed
([Superusers and the User CLI](access_control/superusers.md#superusers)):

- it lists, creates, activates or deactivates, promotes or demotes accounts;
- it sets a password directly (`user reset`), changes an address (`user set-email`), creates invitations and
  password-reset links, gives the [initial administrator](access_control/initial_admin.md#initial-admin) a new setup
  link (`user setup-link`), and restarts a user's onboarding;
- it has no command to list or revoke invitations, to sign an account out without another change, or to delete an
  account ([Command-Line Tools](../../admin/cli_tools/index.md)).

## 🏗️ User-Broker Mapping and Data Segregation

Data is split by a clear ownership hierarchy, and shared through the broker roles.

```mermaid
graph TD
    UserA["User A (Owner)"] --> BrokerA1["Broker 1 (Degiro)"]
    UserA --> BrokerA2["Broker 2 (IBKR)"]

    UserB["User B (Viewer)"] -.-> BrokerA1

    BrokerA1 --> TxA1["Transaction X"]
    BrokerA2 --> TxA2["Transaction Y"]

    Asset["Global Asset (e.g., Apple Inc.)"]
    TxA1 -- "involves" --> Asset
```

- 👑 **Ownership**: a **Broker** is created by a **User**, its first `OWNER`.
- 🤝 **Sharing**: an `OWNER` grants other users a role on the broker
  ([Broker Roles and Rules](access_control/broker_roles.md)).
- 💰 **Transactions**: a **Transaction** belongs to exactly one **Broker**.
- 🏷️ **Names**: broker names are unique across the whole instance (`Broker.name` is a unique column), whoever owns
  them ([Duplicate names](../frontend/components/features/brokers/forms.md#duplicate-broker-names)).

### 🔍 Discovery {: #discovery }

The brokers a user cannot access still appear by name on the Brokers page (`BrokerDiscoveryCard`, under *Other
Existing Brokers*). Their sharing view is read-only: `GET /brokers/{id}/access` loads the broker with
`as_user_id="all"` and answers any signed-in user.

- **Why**: the users of one instance are not strangers. Seeing who has access lets a user ask an `OWNER`, or choose
  whom to share with.
- **What it returns**: each user's username, email, role, share and avatar (`BrokerService.list_accesses()`). The
  frontend shows usernames and avatars, not emails.

### 🗑️ Deleting an Account {: #account-deletion }

An account is deleted by its holder or by an administrator, broker by broker by the last-owner rule. The rule, the
shared helper, the preview and the refusals are in [Deleting an Account](access_control/account_deletion.md).

### 🌐 Global vs. User-Specific Data

- 👤 **User-specific**: `User`, `UserSettings`.
- 🏦 **Broker-specific**: `Broker`, `Transaction`, `BrokerUserAccess`.
- 🌍 **Global**: `Asset`, `PriceHistory`, `FxRate`, `GlobalSettings`.

**Assets** are global because the facts about a financial instrument (such as Apple stock) are the same for everyone.
A user's *transactions* on that asset stay private, scoped to their broker.
