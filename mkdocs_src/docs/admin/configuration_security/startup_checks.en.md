# 🩺 Startup Checks {: #startup-checks }

Right after the `Starting LibreFolio` line, the server checks its own configuration without changing anything.

**Where you read them:**

| Where | How |
| --- | --- |
| The server log | One line per finding, at the matching level, with the name of the check in `check` (e.g. `platform.jwt_secret`). |
| **Settings › Administration › Security** (administrators only) | The same checks, in the language of the app; a number on the tab counts errors and warnings. Once you have fixed and restarted, click **Check again** ([Security](../settings/security_tab.md#security-tab)). |

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="The Security tab: the findings of the checks, the most serious first, each with its Guide link, then the folded list of passed checks"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Where you fix them:** unless the table says otherwise, in LibreFolio's **`.env` file**.
Then restart LibreFolio. With Docker Compose, run `docker compose up -d`.

| Level | The log says (`check`) | Where | What to do |
| --- | --- | --- | --- |
| ℹ️ `info` | `The session key is random: every restart signs everyone out. To stay signed in, set JWT_SECRET.` | `.env` | Nothing, if signing everyone out at every restart is fine. Otherwise set `JWT_SECRET`: [Keep users signed in](../index.md#session-persistence). |
| ⚠️ `warning` | `The session signing key from JWT_SECRET is … characters long: use at least 32 random characters` (or `from JWT_SECRET_FILE (<path>)`) | `.env`, or the file the line names | Generate a key of at least 32 random characters, as in [Keep users signed in](../index.md#session-persistence), and put it where the line says. |
| ⚠️ `warning` | `Set both directly and through a *_FILE variable: …` | `.env` | For each secret listed, keep only one of the two: the variable itself wins, the file is ignored. |
| ❌ `error` | `The instance key cannot be used: …`, ending with `cannot be reached (Permission denied)` or `cannot be read (…)` | Command line, on the server: the `secrets/` folder and `instance.key` | They belong to another user, or their permissions keep LibreFolio out. Give both back to the user that runs LibreFolio (`chown`), then `chmod 700` on the folder and `chmod 600` on the file. Never replace the key with a new one. The server starts anyway. |
| ❌ `error` | `The instance key cannot be used: …`, with another reason, such as `is empty or blank` | The `secrets/instance.key` file | It is damaged: restore it from a backup, never replace it with a new key. The server starts anyway. |
| ⚠️ `warning` | `… is open to other users (…): the folder should be 0700 and the file 0600` | Command line, on the server | `chmod 700` on the `secrets/` folder, `chmod 600` on `instance.key`. |
| ⚠️ `warning` | `SESSION_COOKIE_SECURE=never: the session cookie is sent over plain HTTP too; prefer auto` | `.env` | Go back to `auto`, unless you really need `never`: [`SESSION_COOKIE_SECURE`](../configuration/sessions.md#session-cookie-secure). |
| ⚠️ `warning` | `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. …` (`platform.client_address`; this one comes later, at the first such request, with the names of the headers) | `.env` | List the proxy in `FORWARDED_ALLOW_IPS`, or name its header in `LIBREFOLIO_CLIENT_IP_HEADER`: [When LibreFolio Does Not Trust Your Proxy](../connection_proxy/untrusted_proxy.md#untrusted-proxy). |
| ℹ️ `info` | `Forwarding headers from a public address were ignored: …` (`platform.client_address`; also at the first such request) | `.env` | Nothing, unless a proxy on a public address forwards the requests: then list it in `FORWARDED_ALLOW_IPS` ([The Visitor's Address](../connection_proxy/visitor_address.md#client-address)). |
| ℹ️ `info` | `LIBREFOLIO_FRAME_PROTECTION is off: any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Remove the variable, and list the pages that may frame LibreFolio instead: [Frame Protection](frame_protection.md#frame-protection). |
| ⚠️ `warning` | `LIBREFOLIO_FRAME_PROTECTION is off: LIBREFOLIO_FRAME_ANCESTORS has no effect, and any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Remove `LIBREFOLIO_FRAME_PROTECTION=false`, so that only your list can frame it: [Turn the protection off](frame_protection.md#frame-protection-off). |
| ℹ️ `info` | `The log level is DEBUG: the log records operational detail; …` (or `TRACE`) | `.env` | Go back to `INFO` once you are done troubleshooting. |
| ❌ `error` | `LIBREFOLIO_TEST_MODE is on outside a test lane: test-only providers are served, the data are kept in the test data directory <path> and .env is not read; unset it on a production instance` (`platform.test_mode`) | The server's environment, not `.env`: look where it comes from, for example a service unit | Remove `LIBREFOLIO_TEST_MODE`, or set it to `0`, then restart. Test mode is for LibreFolio's own tests (`./dev.py test`, `./dev.py server --test`), which turn it on and off by themselves. Until then the server works on the folder the line names, not on your [data directory](../filesystem.md): what you enter meanwhile is saved there. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore uploads answer 503 until it is fixed` (`backup.upload_limit`) | `.env` | A whole number of megabytes, `0` for no limit, or remove the variable ([The Upload Limit of a Restore](../backup_restore/restore_limits.md#restore-upload-limit)). Until then Settings › Administration › Backup cannot upload an archive to restore; the command line still restores one. The server starts anyway. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore checks answer 503 until it is fixed` (`backup.restore_limit`) | `.env` | As above, in the variable the line names. Until then every check of a restore is refused with `backup_restore_unavailable`, from Settings › Administration › Backup and from the command line, where `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` in front of `backup restore` lifts the limit for that command. The server starts anyway. |
| ❌ `error` | `LIBREFOLIO_BACKUP_RECIPIENTS: item 2 is not an age recipient: …; the hosting panel's backups answer 503 until it is fixed` (or `expected at most 2 recipients`, `repeats an earlier recipient`) (`backup.recipients`) | `.env` | One or two `age1…` public keys, comma-separated, as `backup keygen` gives them ([Sealed Backups](../backup_sealed.md#sealed)). The server starts anyway. |
| ⚠️ `warning` | `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance` (`accounts.login_limit`) | `.env` | Nothing, on an instance kept for tests. Otherwise remove the variable, or set it to `on`: [Failed Sign-ins](../configuration_accounts/login_limit.md#login-limit). |
| ❌ `error` | `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` (`email.smtp`) | `.env`, the variable the line names | Only email is off, nothing else. What each code means: [Configuration Problems](../email_troubleshooting/configuration.md#configuration-problems). The server starts anyway. |
| ⚠️ `warning` | `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `.env` | `LIBREFOLIO_SMTP_TLS=starttls` or `tls`, or send through a relay on your own network: [Security Notes](../email_troubleshooting/security.md#security). |
| ℹ️ `info` | `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Nothing, if no link has to go out by email. Otherwise set `LIBREFOLIO_PUBLIC_URL` to the address your users open LibreFolio at ([Accounts and Sign-ups](../configuration_accounts/sign_ups.md#accounts), [Email](../email/index.md)). |
| ⚠️ `warning` | `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Write the address with `http://` or `https://` and a host name, without user name, password, `?` or `#`, such as `https://librefolio.example.com` ([Email](../email/index.md)). |
| ❌ `error` | `Stored plugin secrets that the instance key cannot read: <N>. Enter them again in the plugin settings, or restore the instance key they were saved with` (`platform.plugin_secrets`; this one comes later, once the database is ready) | `secrets/instance.key` or `LIBREFOLIO_INSTANCE_KEY`; only as a last resort **Settings › Plugins** | The instance key changed after these [plugin secrets](../configuration_secrets/plugin_settings.md#plugin-secrets) were saved: procedure below. The server starts anyway. |

??? note "🔑 Unreadable plugin secrets: put the old key back"

    Causes: a lost `secrets/instance.key` that LibreFolio replaced with a new one, data restored without its
    `secrets/`, or another `LIBREFOLIO_INSTANCE_KEY`.

    If the log also says `The instance key cannot be used: …`, fix that first (table above).

    1. **Do you still have the old key?** Your copy of `secrets/instance.key`, backed up together with the data
       directory as [The Instance Key](../configuration_secrets/instance_key.md#instance-key) says, or the old value of the
       variable. A clear archive made with **Back up the instance** leaves the key out; a
       [secure](../backup_restore/secure.md#secure) one carries the key LibreFolio generated, and its restore re-encrypts
       these secrets.
    2. **Stop LibreFolio**, put the old key in place of the new one, start again.
       The secrets are readable again.

    !!! warning "⚠️ Before anyone enters a secret again"

        A secret entered again is saved under the new key, and becomes unreadable once the old one is back in
        use.

    Only if the old key is lost: enter the secrets again in **Settings › Plugins**. From then on, the key to
    back up is the new one.

    Personal secrets are not counted: each user sees theirs in their own tab.

**Errors that stop the start.** The server does not start, and the error is in the console output (with Docker,
`docker compose logs librefolio`): it names the variable and, when there is one, the file, never the secret. Fix it, then
start again.

| Cause | Where |
| --- | --- |
| A `JWT_SECRET_FILE` or a `LIBREFOLIO_INSTANCE_KEY_FILE` that cannot give its secret | The file the variable points to ([Secrets in Files](../configuration_secrets/secrets.md#secret-files)) |
| An instance key of your own shorter than 32 characters | `.env`, `LIBREFOLIO_INSTANCE_KEY` |
| A `LIBREFOLIO_LOGIN_LIMIT` other than `on` or `off` | `.env` ([Failed Sign-ins](../configuration_accounts/login_limit.md#login-limit)) |
| A `LIBREFOLIO_OIDC_…` variable that cannot be used, or `LIBREFOLIO_OIDC_ISSUER` without `LIBREFOLIO_OIDC_CLIENT_ID` or a usable `LIBREFOLIO_PUBLIC_URL` | `.env` ([SSO: The Variables](../configuration_accounts/sso.md#variables)) |
| A `LIBREFOLIO_PASSWORD_LOGIN` other than `on`, `admins` or `off`; `admins` or `off` without a sign-in provider; `off` on a managed instance | `.env` ([`LIBREFOLIO_PASSWORD_LOGIN`](../configuration_accounts/password_login.md#librefolio-password-login)) |
| A work or cache folder that is a link, belongs to another user, can be read by others, lies inside the data directory or is not an absolute path | `.env`, `LIBREFOLIO_WORK_DIR` or `LIBREFOLIO_CACHE_DIR` ([Server, data and logs](../configuration/server.md#librefolio-work-dir)) |
