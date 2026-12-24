# 🧩 SSO: Examples by Provider {: #sso-examples }

How to create LibreFolio's client at five providers, and what to write in `.env`. The common steps are in
[Set It Up](sso.md#set-up).

In every example LibreFolio is at `https://librefolio.example.com`, the client is called `librefolio`, and only the group
`librefolio-users` may come in. To let everyone in, leave out `LIBREFOLIO_OIDC_ALLOWED_GROUP`.

=== "Authelia"

    1. **From a terminal**, create a secret as
       [Authelia's guide](https://www.authelia.com/integration/openid-connect/frequently-asked-questions/#client-secret)
       says. You get the secret, for LibreFolio, and its digest, for Authelia.
    2. **In Authelia's `configuration.yml`**, add the client, then restart Authelia:

        ```yaml
        identity_providers:
          oidc:
            clients:
              - client_id: librefolio
                client_name: LibreFolio
                client_secret: '$pbkdf2-sha512$…'  # the digest
                redirect_uris:
                  - https://librefolio.example.com/api/v1/auth/oidc/callback
                scopes: [openid, email, profile, groups]
                require_pkce: true
                pkce_challenge_method: S256
        ```

    3. **In LibreFolio's `.env`**:

        ```env
        LIBREFOLIO_OIDC_ISSUER=https://auth.example.com
        LIBREFOLIO_OIDC_CLIENT_ID=librefolio
        LIBREFOLIO_OIDC_CLIENT_SECRET=the-secret-not-the-digest
        LIBREFOLIO_OIDC_SCOPES=email profile groups
        LIBREFOLIO_OIDC_ALLOWED_GROUP=librefolio-users
        LIBREFOLIO_OIDC_BUTTON_LABEL=Authelia
        ```

=== "Authentik"

    1. **In Authentik**, open **Applications › Applications**, create a new application and choose **OAuth2/OIDC** as its
       provider. Give it the slug `librefolio`.
    2. In the provider's settings:
        - **Redirect URIs**: `https://librefolio.example.com/api/v1/auth/oidc/callback`;
        - **Signing Key**: choose one. Without it Authentik signs with the client's secret, and LibreFolio refuses the
          ticket;
        - **Encryption Key**: leave it empty.
    3. **In LibreFolio's `.env`**, with the client's ID and secret that Authentik shows:

        ```env
        LIBREFOLIO_OIDC_ISSUER=https://auth.example.com/application/o/librefolio/
        LIBREFOLIO_OIDC_CLIENT_ID=the-id-authentik-shows
        LIBREFOLIO_OIDC_CLIENT_SECRET=the-secret-authentik-shows
        LIBREFOLIO_OIDC_ALLOWED_GROUP=librefolio-users
        LIBREFOLIO_OIDC_BUTTON_LABEL=Authentik
        ```

    The final `/` of the issuer counts. The groups come with `profile`, so no other scope is needed.

    ??? info "📧 Authentik says that no email address is verified"

        Its standard `email` mapping says so for everyone. LibreFolio then treats the address as unverified
        ([The Email Address](sso_people.md#sso-email)): a new account waits for LibreFolio's own link when **Require
        Email Verification** is on, and an address changed in Authentik does not change here.

        If your Authentik does check the addresses, give the provider an `email` mapping of your own that returns
        `email_verified` as true.

=== "Keycloak"

    1. **In Keycloak's admin console**, in your realm, open **Clients** and click **Create client**. Leave **OpenID
       Connect** as the type and write `librefolio` as **Client ID**.
    2. Turn on **Client authentication** and leave **Standard flow** on. In **Valid redirect URIs** write
       `https://librefolio.example.com/api/v1/auth/oidc/callback`. The secret is in the client's **Credentials** tab.
    3. Keycloak sends no groups by itself. In the client's **Client scopes** tab open `librefolio-dedicated` and add a
       **Group Membership** mapper:
        - **Token Claim Name**: `groups`;
        - **Full group path**: off. On, the group arrives as `/librefolio-users`, and that is what you would have to
          write in `.env`.
    4. **In LibreFolio's `.env`**, with your realm in place of `home`:

        ```env
        LIBREFOLIO_OIDC_ISSUER=https://auth.example.com/realms/home
        LIBREFOLIO_OIDC_CLIENT_ID=librefolio
        LIBREFOLIO_OIDC_CLIENT_SECRET=the-secret-of-the-client
        LIBREFOLIO_OIDC_ALLOWED_GROUP=librefolio-users
        LIBREFOLIO_OIDC_BUTTON_LABEL=Keycloak
        ```

    No scope for the groups: the mapper sends them to this client every time.

=== "Rauthy"

    1. **In Rauthy's admin page**, open **Clients › Add New**: **Client ID** `librefolio`, **Confidential** ticked,
       **Redirect URIs** `https://librefolio.example.com/api/v1/auth/oidc/callback`.
    2. Save, open the client and copy the **Client Secret** under **Login › Client Credentials**. The other settings of a
       new client are right as they are.
    3. **In LibreFolio's `.env`**:

        ```env
        LIBREFOLIO_OIDC_ISSUER=https://auth.example.com/auth/v1/
        LIBREFOLIO_OIDC_CLIENT_ID=librefolio
        LIBREFOLIO_OIDC_CLIENT_SECRET=the-secret-of-the-client
        LIBREFOLIO_OIDC_SCOPES=email profile groups
        LIBREFOLIO_OIDC_ALLOWED_GROUP=librefolio-users
        LIBREFOLIO_OIDC_BUTTON_LABEL=Rauthy
        ```

    The final `/` of the issuer counts.

=== "Pocket ID"

    1. **In Pocket ID**, open **Administration › Clients** and click **Add client**. Leave **Confidential** as the type
       and write `https://librefolio.example.com/api/v1/auth/oidc/callback` as **Callback URL**.
    2. In the client's **Access** tab, choose who can sign in. Until you do, a new client lets nobody in.
    3. **In LibreFolio's `.env`**, with the client's ID and secret of **Connection details** (the secret shows once):

        ```env
        LIBREFOLIO_OIDC_ISSUER=https://id.example.com
        LIBREFOLIO_OIDC_CLIENT_ID=the-id-pocket-id-shows
        LIBREFOLIO_OIDC_CLIENT_SECRET=the-secret-pocket-id-shows
        LIBREFOLIO_OIDC_BUTTON_LABEL=Pocket ID
        ```

    The groups are chosen in the **Access** tab, so LibreFolio needs none. To check one here as well, add
    `LIBREFOLIO_OIDC_SCOPES=email profile groups` and `LIBREFOLIO_OIDC_ALLOWED_GROUP=librefolio-users`.

Then restart LibreFolio (with Docker Compose, `docker compose up -d`) and try the new button. If it does not let you in:
[When It Does Not Work](sso.md#sso-problems).

!!! tip "Another provider"

    Any provider with OpenID Connect works when it has the *authorization code* flow, signs its tickets with a public
    key (RSA, ECDSA or Ed25519) and sends an email address. Check the issuer with step 2 of [Set It Up](sso.md#set-up).
