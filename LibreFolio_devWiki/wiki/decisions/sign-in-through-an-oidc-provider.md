---
title: "Sign-in through the operator's own provider (OpenID Connect): the provider says who, LibreFolio decides what"
category: decision
status: resolved
date: 2026-12-24
tags: [backend, auth, oidc, sso, security, accounts, release-1.5]
related:
  - decisions/attempt-limits-by-the-date-in-one-file
  - decisions/link-tokens-in-the-url-fragment
  - decisions/email-change-waits-for-confirmation
---

# Decision: sign-in through a provider

## Context

Whoever already runs a sign-in server (Authelia, Authentik, Keycloak, Rauthy, Pocket ID, or any other that speaks OpenID
Connect) wants people to come in with the account they have there. Release 1.5 adds one such provider, turned on by
`LIBREFOLIO_OIDC_ISSUER`; passwords stay beside it.

One rule shapes the rest: **the provider says who a person is; LibreFolio decides whether they have an account and what
they may do with it.**

## Decision

### A new account follows the registration mode

A first sign-in of somebody with no linked account creates one under the rule of every registration: open, by invitation
(the default) or closed, with the user limit, and the first account of an empty instance an administrator. An optional
required group is read at every sign-in.

- **Why:** one rule on who may create an account, not two.
- **Rejected:** a switch of its own for automatic creation. With registration by invitation and the switch on, a person
  would come in without an invitation.
- **Cost:** open registration without a group lets in everyone the provider knows. The start log warns.

### An email address never links two accounts

A new person whose address is already an account's is refused, and nothing is linked: whoever controls an address at the
provider would take over the account that has it here. An existing account is linked on purpose, in one of two ways:

- **from the Profile, with the current password.** The round starts with an authenticated `POST`, not with a link: with a
  link, another site could start it and attach a stranger's identity to the account. Without the password, whoever steals a
  session could make a door that outlives a password change;
- **by spending a password-reset link**: one an administrator made, or one of an account that no password opens
  (`link_offered`).

Unlinking is refused when no password would open the account.

### Only LibreFolio makes administrators

Neither the role nor the status of an account follows the provider: it does not make administrators and does not
deactivate. An administrators' group at the provider was left out of 1.5; it can come later without a schema change.
Removing somebody at the provider is therefore not enough: an administrator deactivates the account in Users.

### Password sign-in: everyone, administrators only, nobody

The `password_login` global setting, shown only with a provider; `LIBREFOLIO_PASSWORD_LOGIN` pins it.

- `admins` is the spare door when the provider is down. It is saved only while an active administrator has a password.
- `off` is saved only by an administrator who has already come in from today's provider: the proof that it works.
- A saved `off` never reopens by itself. `LIBREFOLIO_PASSWORD_LOGIN=on` and the command line are the way back.
- A closed password opens no session, but still confirms who somebody is (change of email, link to the provider).
- `admins` or `off` pinned without a provider stops the server at startup.

### A session from the provider lasts 24 hours at most

The provider does not tell LibreFolio who was removed or disabled: only the next sign-in finds out. A password session
keeps the instance's duration; a cookie renewed from a provider session keeps the same end (`renew_session_cookie`).

- **Rejected:** the instance's duration for both. One rule and one click less, but with long sessions, disabling somebody
  at the provider would not be enough.
- Nothing is deleted automatically: LibreFolio cannot tell a removed person from a suspended one or a broken provider.

### What is believed, and where a round lives

- The ID token is believed only when a key of the provider signed it, with an asymmetric algorithm of LibreFolio's own
  list (never `none`, never HMAC), and it names the issuer, the client and the nonce of the round. PKCE (S256) is always
  used; the client secret is optional.
- A round lives in the signed, `HttpOnly` cookie `oidc_flow` for 10 minutes and nothing stays in the process, so any
  worker can finish it.
- A round that carries a secret of the app (invitation, reset link), or acts on the signed-in account, starts with a
  `POST`: the secret never stands in an address a proxy logs.
- Returns that fail their checks are limited per client address, as in
  [[decisions/attempt-limits-by-the-date-in-one-file]].
- The provider is configured by environment variables, not in the app: the client secret never passes through the
  database or the interface. Only the password mode is chosen in the app.

### The email address follows the provider

An account without a password follows the address the provider says it verified, and the old address is
told. An account with a password changes its own, from the Profile.

## Consequences

- One provider, with identities stored as (`issuer`, `subject`) in `user_identities`: a second provider needs no schema
  change.
- Another issuer is another provider: the links to the old one open nothing, and accounts without a password need a link
  to get back in.
- Signing out is local: the session at the provider stays.

## Source files

| Role | Path |
|------|------|
| Variables of the provider | `backend/app/config/oidc.py` |
| Routes and the codes the sign-in page explains | `backend/app/api/v1/auth_oidc.py` |
| What is believed (ticket, PKCE) | `backend/app/services/accounts/oidc_client.py` |
| The round in the cookie | `backend/app/services/accounts/oidc_flow.py` |
| Who comes in, new accounts, address | `backend/app/services/accounts/oidc_identity.py` |
| Link, unlink, reset link | `backend/app/services/accounts/oidc_linking.py` |
| Registration rule shared with passwords | `backend/app/services/accounts/registration_service.py` |
| Password mode and its guards | `backend/app/services/accounts/password_login.py` |
| 24-hour limit | `backend/app/services/accounts/auth_service.py`, `backend/app/api/v1/auth.py` |
| Startup refusals and warnings | `backend/app/services/platform/config_audit.py` |
| Identity table | `backend/app/db/models/users.py` |
| Profile row | `frontend/src/lib/features/settings/SsoAccountRow.svelte` |
| Tests | `backend/test_scripts/test_services/test_config_oidc.py`, `backend/test_scripts/test_services/test_oidc_client.py`, `backend/test_scripts/test_services/test_oidc_identity.py`, `backend/test_scripts/test_services/test_oidc_link.py`, `backend/test_scripts/test_services/test_oidc_login.py`, `backend/test_scripts/test_services/test_password_login_policy.py`, `frontend/e2e/settings/sso-account.spec.ts` |
| Guide | `mkdocs_src/docs/admin/configuration_accounts/sso.en.md`, `mkdocs_src/docs/admin/configuration_accounts/sso_people.en.md`, `mkdocs_src/docs/admin/configuration_accounts/password_login.en.md`, `mkdocs_src/docs/user/settings/profile/sso.en.md` |
| Plan (choices and rejected options) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/06_oidcAccess/plan-phase1.5OidcAccess.prompt.md` |
