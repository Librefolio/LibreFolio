# 🔐 Secrets {: #secrets }

**Where**: in LibreFolio's `.env`, or in the container's environment (`environment:` block of `docker-compose.yml`). Each secret can also be read from a file, with its `_FILE` variable ([Secrets in Files](#secret-files)). Treat them as privately as the database.

| Secret | From a file | What it is |
| --- | --- | --- |
| `JWT_SECRET` | `JWT_SECRET_FILE` | The key that signs login sessions, in the [main options](../configuration/index.md). |
| `LIBREFOLIO_INSTANCE_KEY` | `LIBREFOLIO_INSTANCE_KEY_FILE` | The [instance key](instance_key.md#instance-key). Not set: LibreFolio creates one in the data directory. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | The key of a paid search service, for the `apikey` engine of the [web search](../configuration_accounts/web_search.md#optional-web-search-for-new-assets). |
| `LIBREFOLIO_SMTP_PASSWORD` | `LIBREFOLIO_SMTP_PASSWORD_FILE` | The password of the SMTP server that sends LibreFolio's emails: [Email](../email/index.md). |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | The token of the initial administrator's setup link: [The Initial Administrator](../configuration_accounts/initial_admin.md#initial-admin). |
| `LIBREFOLIO_OIDC_CLIENT_SECRET` | `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | The secret of LibreFolio's client at your sign-in provider: [SSO](../configuration_accounts/sso.md#librefolio-oidc-client-secret). |

A plugin may have secrets of its own, such as the API key of a paid data source: [Plugin Settings](plugin_settings.md#plugin-settings).

---

## 📄 Secrets in Files {: #secret-files }

Add `_FILE` to the name of the secret and give the path of a file that holds it, for example `/run/secrets/jwt_secret`. This is how Docker and Kubernetes hand over their secrets: the secret stays out of `.env` and out of the container's environment.

Rules of the file:

- The secret is the text of the file, without the line breaks at its end and without the byte order mark that some Windows editors put at its start. Any other space counts, at the start and at the end too.
- A relative path starts from the project folder.
- A secret or its `_FILE` variable that is empty or holds only spaces counts as not set: a stray space is never used as a key.
- Set one of the two. Both set: the variable itself wins, the file is ignored and the start log has a [warning](../configuration_security/startup_checks.md#startup-checks).
- `.env` works both with `./dev.py` and with Docker Compose (`env_file: .env`): both put its values in the environment, where LibreFolio reads them.

If the file does not give the secret:

| Variable | When it is read | If the file does not give the secret |
| --- | --- | --- |
| `JWT_SECRET_FILE`, `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | at startup | **The server stops at startup.** The error names the variable and the path, never the secret. This covers a file that is missing, cannot be read, is empty or blank (only spaces and line breaks), is not UTF-8 text or is larger than 64 KiB. |
| `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | at startup, only when `LIBREFOLIO_OIDC_ISSUER` is set | **The server stops at startup**, as above. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | only when a search uses the `apikey` engine | The server does not stop: the search goes on without the web search, with a warning in the log (`web_link_finder: …; disabling`); the providers' own search keeps working. |
| `LIBREFOLIO_SMTP_PASSWORD_FILE` | only when `LIBREFOLIO_SMTP_HOST` is set | The server does not stop: email stays off, with an error in the log (`Email configuration cannot be used: email stays off`). |

??? example "🐳 A Docker secret with Docker Compose"

    1. **From a terminal, in the folder of `docker-compose.yml`**, save a new key in a file:

        ```bash
        python3 -c "import secrets; print(secrets.token_urlsafe(64))" > jwt_secret.txt
        ```

        You get `jwt_secret.txt` next to `docker-compose.yml`.

    2. **From a terminal**, make the file readable by the user of the image, `1000:1000` for the official one ([Advanced Docker](../docker_advanced/index.md)):

        ```bash
        sudo chown 1000:1000 jwt_secret.txt
        sudo chmod 600 jwt_secret.txt
        ```

        Compose mounts the file in the container as it is on the host, owner and permissions included: if the user of the image cannot read it, the server stops at startup with `cannot be read` for the file.

    3. **In `docker-compose.yml`**, add the marked lines and leave the rest of the service as it is:

        ```yaml
        services:
          librefolio:
            environment:
              - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker
              - HOST=0.0.0.0
              - JWT_SECRET_FILE=/run/secrets/jwt_secret  # added
            secrets:                                     # added
              - jwt_secret                               # added
        secrets:                                         # added
          jwt_secret:                                    # added
            file: ./jwt_secret.txt                       # added
        ```

    4. **In `.env`**, if a line gives `JWT_SECRET` a value, remove it: it would win over the file. An empty `JWT_SECRET=` line does no harm.

    5. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

    The files of `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` and `LIBREFOLIO_SMTP_PASSWORD_FILE` are mounted the same way; what each variable does when the file does not give the secret: the table in [Secrets in Files](#secret-files).
