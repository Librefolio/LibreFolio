# 👑 The Initial Administrator {: #initial-admin }

LibreFolio can create the administrator of a new instance by itself, at its first start, for the address you
give it: nobody can register first and take its place.

It is meant for installs made with a script or Docker
Compose. Without these variables nothing changes, and the first account registered becomes the administrator
([Who Can Sign Up](../settings/registration.md)).

## 🔧 The Variables {: #variables }

### `LIBREFOLIO_ADMIN_EMAIL` {: #librefolio-admin-email }

The email address of the administrator. Setting it turns the initial administrator on.

**Default**: not set.

### `LIBREFOLIO_ADMIN_USERNAME` {: #librefolio-admin-username }

The administrator's username: 3 to 50 characters, without `@`, as at registration. On a managed instance it is also the username of [an account created for the owner](../cli_backup/pending.md#pending-new-owner) after a restore.

**Default**: `admin`.

### `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` {: #librefolio-admin-bootstrap-token }

Optional: the token of the setup link, for a script that delivers the link itself. See
[Secrets](../configuration_secrets/secrets.md#secrets).

**Default**: not set: LibreFolio generates it.

32 to 200 characters, only letters, digits and `-` `.` `_` `~`, such as the output of `openssl rand -hex 32`.
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` reads it from a file instead.

An empty value counts as not set. Spaces around the email and the username do not matter; the token is used
exactly as written, so a space in it, even at the end, makes it unusable.

## ▶️ Set It Up {: #set-up }

**Where**: in LibreFolio's `.env`, before the instance's first start.

1. Set the administrator's address; the username and the token only if you do not want the generated ones:

    ```env
    LIBREFOLIO_ADMIN_EMAIL=admin@example.com
    # LIBREFOLIO_ADMIN_USERNAME=admin
    # LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN=
    ```

2. Start LibreFolio. At the first start of an instance **without any account**, LibreFolio:

    1. creates the administrator, not yet active, with a random password nobody knows: nobody can sign in
       with it yet;
    2. sets the **Registration** [global setting](../settings/registration.md) to **By invitation**; `LIBREFOLIO_REGISTRATION`,
       when set, still decides;
    3. issues a **setup link**, `/setup#token=…`, that works once, for 72 hours.

3. Hand the link over to the administrator. Who hands it over depends on the token:

    ```mermaid
    flowchart LR
        T{Token set<br>in .env?} -- yes --> S[Your script<br>delivers the link]
        T -- no --> L[LibreFolio writes it<br>once in its log]
        L --> M{Email works?}
        M -- yes --> E[...and emails it to<br>LIBREFOLIO_ADMIN_EMAIL]
    ```

    A token you choose stays yours: LibreFolio neither logs nor emails it, so only your script knows the link.

    - **With `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`**: the link is the instance's address followed by `/setup#token=` and
      the token.
    - **Without it**, the log has the warning
      `Setup link of the initial administrator, single use: open it to choose the password`, with the link in `link`
      (with Docker: `docker compose logs librefolio`).

        The link is the full address when `LIBREFOLIO_PUBLIC_URL` is set; otherwise it is the path, and `note` asks
        you to put the address of your server in front of it.

    - **Email works** when an SMTP server is set up ([Email](../email/index.md)) and `LIBREFOLIO_PUBLIC_URL` is set. The
      email is in the instance's default language and goes out once the server is up, so a slow mail server never
      delays the start.

        If it cannot be sent, the log has `Setup link of the initial administrator not emailed`, with the reason,
        and the link in the log still works.

4. The administrator opens the link: the instance's setup page, where they choose the password and sign in.
   From then on the variables create nothing more: each start logs
   `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts`, as on an instance that already has accounts
   and no administrator waiting.

**While the administrator waits**: nobody can register as the first account, and the administrator takes a
place of `LIBREFOLIO_MAX_USERS`. A restart issues nothing new and does not write the link in the log again.

**With `LIBREFOLIO_PASSWORD_LOGIN=off`**, the administrator links the account to the sign-in provider before the first
session ends ([why](password_login.md#with-initial-admin)).

**When no link works any more**, each start logs a warning:

| Warning in the log | When |
| --- | --- |
| `The initial administrator's setup link has expired: run ./dev.py user setup-link…` | The link has expired |
| `The initial administrator's setup link was withdrawn (cancelled, or its address changed): run ./dev.py user setup-link…` | The link was [cancelled](../users/waiting.md#cancel-setup) or the administrator's address changed |

That command prints a new link ([A New Setup Link](../users/command_line/setup_link.md#setup-link)). A new value of
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` also gives a new link, at the next start.

**Unusable value**: **stops the server at startup**, on any instance, one that already has accounts included:

- `LIBREFOLIO_ADMIN_USERNAME` or `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` set without `LIBREFOLIO_ADMIN_EMAIL`;
- an email that is not an address;
- a username shorter than 3 or longer than 50 characters, or with an `@` in it: the sign-in reads a name with
  `@` as an email address, and the administrator signs in with the address of `LIBREFOLIO_ADMIN_EMAIL` anyway;
- a token shorter than 32 or longer than 200 characters, or with a character other than letters, digits and `-` `.` `_`
  `~`, a space included;
- a `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` that cannot give the token
  ([Secrets in Files](../configuration_secrets/secrets.md#secret-files)).

The error is in the server's console output (`docker compose logs librefolio` with Docker): it names the
variable, never the token. Fix the value, then start again.
