# 🔒 Security Architecture {: #security-architecture }

How LibreFolio protects accounts, secrets, backups and requests, and what it leaves to the host. Each subject has its
own page; this one gives the threat model and the map.

## 🎯 Threat Model and Scope {: #threat-model-and-scope }

LibreFolio is a **self-hosted** application. The primary assumption is that the **host system is secure**.

### ✅ In Scope {: #in-scope }

- **🔐 Authentication**: stateless JWT in an HTTP-only session cookie, with an expiry,
  [session revocation](sessions.md#session-revocation) per account, a [limit on failed sign-ins](passwords.md#login-limit),
  and an identifier that names [one account only](sign-in.md#sign-in-identifier).
- **🛡️ Data segregation**: strict isolation between users through Role-Based Access Control
  ([Access Control](../access_control/index.md)).
- **✏️ Input validation**: strict Pydantic schemas; a request that fails them gets a `422` that never sends its input
  back ([Validation Errors Without the Input](requests-and-errors.md#validation-errors)).
- **🧼 Output escaping**: text from users and providers is escaped or sanitised before the browser can render it as
  HTML ([Output Escaping](logs-and-output.md#output-escaping)).
- **📁 File uploads**: MIME type validation, executable blocking, size limits, and a
  [scope](requests-and-errors.md#upload-scope) per file: common, or personal to its uploader and the administrators.
- **🚫 Endpoint protection**: **all** data and file endpoints need a valid session cookie, uploaded files and plugin
  assets included ([Endpoint Protection](endpoints.md)).

### ⚠️ Out of Scope {: #out-of-scope }

- **💻 Host compromise**: an attacker with a shell on the server can read the database file. The database is not
  encrypted at rest.
- **🔗 TLS termination**: the application server (Uvicorn) speaks HTTP. HTTPS belongs to the reverse proxy
  ([HTTPS and Deployment](deployment.md)).

---

## 🗺️ The Pages {: #pages }

| Page | What it covers |
|---|---|
| 🔑 [Sign-in and the Session Cookie](sign-in.md)<span id="authentication-jwt-cookies"></span><span id="sign-in-identifier"></span><span id="username-refusal-codes"></span><span id="jwt-secret"></span><span id="token-expiration"></span> | The login flow, which account an identifier names, the JWT secret, expiry, logout, `curl` |
| 🪪 [Sign-in through an External Provider](sign-in-provider.md) | A round with an OpenID Connect provider, what is believed of its ticket, who comes in |
| 🔁 [Sessions and the Email Address](sessions.md)<span id="session-revocation"></span><span id="email-change"></span> | Ending every session of an account; changing the email address |
| 🔏 [Passwords and the Sign-in Limit](passwords.md)<span id="password-rules"></span><span id="login-limit"></span> | The password rules; the limit on failed sign-ins |
| 🎟️ [Single-use Account Tokens](account-tokens.md)<span id="account-tokens"></span><span id="account-token-revocation"></span> | How a token is made, stored, checked, spent and revoked |
| 🔗 [Links That Carry a Token](account-token-links.md)<span id="setup-link-lifecycle"></span><span id="account-token-links"></span> | The setup link of the first administrator; invitations, resets and verification links in use |
| 🔐 [Secrets and the Instance Key](secrets.md)<span id="secrets-from-files"></span><span id="test-lanes-and-the-instances-configuration"></span><span id="instance-key"></span><span id="instance-key-check"></span> | Secrets read from files, the instance key and its check |
| 🩺 [Configuration Checks](configuration-checks.md)<span id="configuration-checks"></span><span id="plugin-secrets-check"></span><span id="security-checks-endpoint"></span> | The startup checks, the plugin secrets check, the checks on demand |
| 🛡️ [Endpoint Protection](endpoints.md)<span id="first-account-open"></span><span id="open-registration-warning"></span><span id="system-info-and-readiness"></span><span id="file-serving"></span><span id="panel-access"></span> | Public and private endpoints, the hosting panel's access |
| ✏️ [Requests and Validation](requests-and-errors.md)<span id="request-numbers"></span><span id="upload-scope"></span><span id="validation-errors"></span> | Numbers in requests, upload scope, validation errors |
| 🧯 [Error Answers](error-answers.md)<span id="error-answers"></span><span id="asset-fx-error-answers"></span> | What a `5xx` and a refusal tell the client, and what the log gets |
| 🚧 [Instance Block and Restore Gates](instance-block.md)<span id="instance-block"></span><span id="await-restore"></span><span id="restore-interrupted"></span> | A blocked instance, one awaiting a restore, a restore stopped half way |
| 💾 [Secure Backups (`.lfbk`)](secure-backups.md)<span id="secure-backups"></span> | The encrypted backup: envelope, password, instance key entry |
| 🧹 [Backup Leftovers and Configuration Checks](secure-backups-leftovers.md)<span id="backup-leftovers"></span><span id="backup-config-checks"></span> | What a killed run leaves and how the start sweeps it; the backup's configuration checks |
| 📦 [Sealed Backups (`.tar`)](sealed-backups.md)<span id="sealed-backups"></span> | The sealed archive for the hosting provider |
| 🧱 [What a Restore Refuses](restore-check.md)<span id="backup-restore-foreign-objects"></span><span id="trusted-schema-server"></span><span id="backup-restore-limit"></span> | Triggers, views and virtual tables in an archive; `trusted_schema`; the size limit |
| ♻️ [Restoring a Backup](backup-restore.md)<span id="backup-restore"></span><span id="backup-restore-routes"></span><span id="backup-restore-restart"></span><span id="backup-restore-outcome"></span> | The routes, the checks before the restore, the restart, the outcome ticket |
| 🔄 [Applying a Restore](backup-restore-apply.md)<span id="backup-restore-state"></span><span id="backup-restore-swap"></span> | The restore state, the safety backup, the replacement with its journal, the rollback, the boot |
| 📡 [Address Probe](address-probe.md)<span id="address-probe"></span><span id="address-probe-threat-model"></span><span id="address-probe-nonce"></span><span id="address-probe-verification"></span><span id="address-probe-cors"></span> | Checking that an address reaches this instance, with a signed nonce |
| 📜 [Logs and Output](logs-and-output.md)<span id="output-escaping"></span><span id="request-logs"></span><span id="browser-console"></span><span id="error-code"></span> | Output escaping, request logs, the browser console |
| 🏷️ [Response Headers](response-headers.md)<span id="response-headers"></span><span id="managed-headers"></span><span id="csp-build-hashes"></span><span id="csp-injected-script"></span><span id="csp-report-only-policy"></span><span id="csp-address-probe"></span> | The headers, the Content-Security-Policy and frame protection |
| 🌍 [Third-Party Files: API Docs and PDF Fonts](response-headers-third-party.md)<span id="api-docs-libraries"></span><span id="pdf-fonts"></span> | The pinned libraries of the API docs and the PDF viewer's CJK fonts, under the policy |
| 🎨 [Icons Served by the Instance](icons.md)<span id="served-icons"></span> | Signed icon addresses, the guard on what the server fetches, the copies on disk, the fallback to the original |
| 🌐 [HTTPS and Deployment](deployment.md)<span id="client-address"></span><span id="untrusted-proxy"></span><span id="container-image-check"></span> | TLS at the proxy, the client's address, the container image check |

Each row also carries the anchors of its subjects, hidden: an address such as `security/#login-limit` lands on the row
that leads to the page.

---

## 🐛 Reporting a Vulnerability {: #reporting-a-vulnerability }

Open a **GitHub Issue** on the project repository, with:

- the steps to reproduce it;
- the potential impact;
- any suggested mitigation.
