# 🛡️ Configuration: Checks and Protections

What LibreFolio checks and how it protects its pages:

| Page | What it holds |
| --- | --- |
| [Startup Checks](startup_checks.md) | What each finding means, where to fix it and with what value |
| [The Content-Security-Policy](csp.md) | The policy every page carries, and what to do when the browser blocks something |
| [Frame Protection](frame_protection.md) | Who may show LibreFolio in a frame |
| [The Report-Only Policy](report_only.md) | A second, wider policy that only reports |
| [Stopping the Server](shutdown.md) | How LibreFolio stops, and how long it waits |

The browser protections are summed up below.

The options these checks look at are explained in [Configuration](../configuration/index.md); the secrets in
[Configuration: Secrets and Plugin Settings](../configuration_secrets/index.md).

---

## 🛡️ Browser Protections {: #browser-protections }

Every answer of LibreFolio carries headers that tell the browser how to protect its pages.

| Header | To set? | What it does |
| --- | --- | --- |
| `X-Content-Type-Options: nosniff` | No, always there | The browser uses the type LibreFolio sends: an uploaded file is never run as a script or shown as a page. |
| `Referrer-Policy: strict-origin-when-cross-origin` | No, always there | Another site learns at most LibreFolio's address (`https://librefolio.example.com`), never the page a request came from. |
| `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()` | No, always there | LibreFolio's pages cannot use the camera, microphone, location, payment or USB. Uploading a photo from a phone still works, as do fullscreen and the copy buttons. |
| `Content-Security-Policy` | No, on every page in every profile, with no switch | [The Content-Security-Policy](csp.md#csp). |
| `X-Frame-Options` + `frame-ancestors` | On by default. `LIBREFOLIO_FRAME_ANCESTORS` in `.env` allows other pages | [Frame Protection](frame_protection.md#frame-protection). |
| `Content-Security-Policy-Report-Only` | `LIBREFOLIO_CSP_REPORT_ONLY` in `.env`, off on an install of your own | [The Report-Only Policy](report_only.md#csp-report-only). |

The two switches are read at startup: after a change, restart LibreFolio. With Docker Compose, run
`docker compose up -d`. For developers: [Response Headers](../../developer/architecture/security/response-headers.md#response-headers).

---

## 🔗 Related {: #related }

- 📄 **[Configuration](../configuration/index.md)** — Create the `.env` File, Main Options, Parameters Set by the Tools, …
- 📄 **[Configuration: Secrets and Plugin Settings](../configuration_secrets/index.md)** — Secrets, Plugin Settings
- 📄 **[Configuration: Accounts and Asset Search](../configuration_accounts/index.md)** — Accounts and Sign-ups, The Order of the Price Providers in the Search, Optional: Web Search for New Assets
- 📄 **[Global Settings](../settings/security_tab.md#security-tab)** — The Security Tab
