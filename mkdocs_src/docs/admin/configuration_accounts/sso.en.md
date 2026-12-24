# 🪪 Sign-in with Your Own Provider (SSO) {: #sso }

If you already run a sign-in server (Authelia, Authentik, Keycloak, Rauthy, Pocket ID or any other that speaks **OpenID
Connect**), LibreFolio can let people in with the account they have there. The passwords keep working beside it, until
you [reserve or turn them off](password_login.md#password-login).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="login-sso"
         alt="The sign-in card: the username and password fields, the Login button and, under it, the button Sign in with Family ID"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

```mermaid
sequenceDiagram
    participant P as Person
    participant L as LibreFolio
    participant S as Your provider
    P->>L: Sign in with …
    L-->>P: to the provider's page
    P->>S: signs in there
    S-->>P: back to LibreFolio
    P->>L: signed in
```

LibreFolio never sees the password typed at the provider: it reads a signed ticket that says who the person is.

---

## ▶️ Set It Up {: #set-up }

You need LibreFolio reachable at one address, set in
[`LIBREFOLIO_PUBLIC_URL`](sign_ups.md#librefolio-public-url), and a provider at an `https://` address that the server of
LibreFolio reaches too.

1. **At the provider**, create a client for LibreFolio ([Examples by Provider](sso_examples.md#sso-examples)), with this
   redirect address, your own in place of `https://librefolio.example.com`:

    ```text
    https://librefolio.example.com/api/v1/auth/oidc/callback
    ```

2. **From a terminal**, read the issuer, the name the provider gives itself:

    ```bash
    curl -s https://auth.example.com/.well-known/openid-configuration
    ```

    Copy the value of `issuer` exactly as it is, a final `/` included.

3. **In LibreFolio's `.env`**, write what you got:

    ```env
    LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
    LIBREFOLIO_OIDC_ISSUER=https://auth.example.com
    LIBREFOLIO_OIDC_CLIENT_ID=librefolio
    LIBREFOLIO_OIDC_CLIENT_SECRET=the-secret-of-the-client
    LIBREFOLIO_OIDC_BUTTON_LABEL=Authelia
    ```

4. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

    The login page has a new button, **Sign in with Authelia**.

5. **If you already have an account**, link it: sign in with your password, then **Settings › Profile › Link SSO
   account** ([SSO Account](../../user/settings/profile/sso.md#sso-account)).

!!! warning "The first account of a new instance is an administrator"

    On an instance without accounts, the first person who comes in from the provider becomes its administrator, as with
    **Register here**. Come in yourself before you give the address to anybody.

---

## 🔧 The Variables {: #variables }

A value that cannot be used stops the server at startup, with an error that names the variable. Without
`LIBREFOLIO_OIDC_ISSUER` the others do nothing, and the start log says so.

### `LIBREFOLIO_OIDC_ISSUER` {: #librefolio-oidc-issuer }

The provider's address, and what turns this sign-in on. `https://` only, written exactly as the provider writes it.

**Default**: not set: no provider.

Changing it later means another provider: read [Changing or Removing the Provider](sso_people.md#change-provider) first.

### `LIBREFOLIO_OIDC_CLIENT_ID` {: #librefolio-oidc-client-id }

The name of the client you created at the provider. Mandatory with the issuer.

**Default**: not set.

### `LIBREFOLIO_OIDC_CLIENT_SECRET` {: #librefolio-oidc-client-secret }

The client's secret, only if you created a *confidential* client. `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` reads it from a
file instead ([Secrets](../configuration_secrets/secrets.md#secrets)).

**Default**: not set: a *public* client. LibreFolio protects every sign-in with PKCE (S256), with or without a secret.

### `LIBREFOLIO_OIDC_BUTTON_LABEL` {: #librefolio-oidc-button-label }

The provider's name, at most 40 characters. **Set it**: it is on the button and in every message about signing in, and
your users know the provider by that name.

**Default**: `SSO`.

### `LIBREFOLIO_OIDC_ALLOWED_GROUP` {: #librefolio-oidc-allowed-group }

Only the members of this group come in from the provider. It is checked at every sign-in, for whoever already has an
account too.

**Default**: not set: everyone the provider lets through.

The name is compared as the provider sends it, capitals included. Most providers send the groups only when asked: see
`LIBREFOLIO_OIDC_SCOPES`.

### `LIBREFOLIO_OIDC_SCOPES` {: #librefolio-oidc-scopes }

What LibreFolio asks the provider for, separated by spaces. `openid` is always added.

**Default**: `email profile`.

If you set it, write `email` and `profile` again: `LIBREFOLIO_OIDC_SCOPES=email profile groups`.

### `LIBREFOLIO_OIDC_GROUPS_CLAIM` {: #librefolio-oidc-groups-claim }

Where the provider writes the person's groups.

**Default**: `groups`, right for the five providers of the [examples](sso_examples.md#sso-examples).

---

## 🩺 When It Does Not Work {: #sso-problems }

The person reads a short message; the reason is in the server log (with Docker, `docker compose logs librefolio`), in
`reason`:

| `reason` in the log | What to do |
| --- | --- |
| `discovery: its issuer is not LIBREFOLIO_OIDC_ISSUER, character by character (look at a trailing slash)` | Copy the issuer again, as in step 2 |
| `discovery: no answer in 5 seconds`, or `discovery: ConnectError: …` | The server of LibreFolio does not reach the provider: check the address from there, its DNS and its firewall |
| `ticket: signed with hs256, not with an algorithm of a public key` | Give the client a signing key at the provider (RSA, ECDSA or Ed25519) |
| `token endpoint: status 401, error invalid_client` | The client's name or its secret is wrong, or the secret is missing |

- **The provider refuses the redirect address**: the one registered there is not `LIBREFOLIO_PUBLIC_URL` followed by
  `/api/v1/auth/oidc/callback`.
- ***Your user is not allowed to use LibreFolio***: the person is not in `LIBREFOLIO_OIDC_ALLOWED_GROUP`. If they are,
  `groups_received` in the log says how many groups arrived: `0` means that the provider sends none.

??? info "A certificate from your own authority"

    LibreFolio trusts the public certificate authorities. For a provider with a certificate of your own, set
    `SSL_CERT_FILE` in the environment to a file that holds your authority **and** the public ones. With yours alone,
    LibreFolio's other connections, such as those to the price sources, could fail.

---

## 🔗 Related {: #related }

- 👥 **[Who Comes In from the Provider](sso_people.md)** — New accounts, people who leave, another provider
- 🔑 **[Reserving or Turning Off the Password](password_login.md)** — And how to get back in
- 🪪 **[SSO Account](../../user/settings/profile/sso.md)** — What your users find in their Profile
