# 🛡️ Security {: #security-tab }

**Where:** **Settings › Administration › Security**. Only administrators have the tab. It checks how the instance is configured and lists first what needs your attention.
It is not the 🛡️ **Security** category of Global Settings, which holds **Registration** and **Require Email Verification**.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="The Security tab: the findings, then the passed checks"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 What It Lists {: #security-findings }

Each finding says what is wrong, with an icon and a colour: ❌ an **error**, ⚠️ a **warning** or ℹ️ an **information finding**. Errors first, then warnings, then information; at equal severity, the order of this table.

| Check | A finding when | Its link |
|---|---|---|
| Session signing key | ℹ️ The key is random: every restart signs everyone out; set `JWT_SECRET` to stay signed in. ⚠️ The key is shorter than 32 characters. ❌ Its `JWT_SECRET_FILE` cannot be read | — |
| Secrets set twice | ⚠️ A secret is set both directly and through its `_FILE` variable: the direct value wins | — |
| Instance key | ❌ It cannot be used. ⚠️ Its folder or its file is open to other users | — |
| Session cookie | ⚠️ `SESSION_COOKIE_SECURE=never`: the cookie also travels over plain HTTP | — |
| Visitor's address | ⚠️ Since the start, requests came through a reverse proxy that LibreFolio does not trust: the limits per visitor's address do not apply to them. ℹ️ Since the start, forwarding headers from a public address were ignored. What to do: [The Visitor's Address](../connection_proxy/visitor_address.md#client-address) | — |
| Frame protection | ℹ️ `LIBREFOLIO_FRAME_PROTECTION=false`: any site can show LibreFolio in a frame. ⚠️ The same while `LIBREFOLIO_FRAME_ANCESTORS` lists pages: the list has no effect | — |
| Log level | ℹ️ `DEBUG` or `TRACE` | — |
| Test mode | ❌ `LIBREFOLIO_TEST_MODE` is on outside LibreFolio's test runs: data providers that exist only for the tests are served and the data are kept in the test data folder | — |
| Upload limit of a restore | ❌ `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` cannot be used (a whole number of megabytes, `0` for no limit): restore uploads are refused until it is fixed. Passed with a limit, such as *A restore accepts archives of up to 500 MB.*, or with none | — |
| Unpacked size of a restore | ❌ `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` cannot be used (a whole number of megabytes, `0` for no limit): restore checks are refused until it is fixed. Passed with a limit, such as *A restore check accepts archives that unpack to up to 4000 MB.*, or with none | — |
| Failed sign-ins | ⚠️ The limit is off: `LIBREFOLIO_LOGIN_LIMIT=off` | — |
| Email server | ❌ A `LIBREFOLIO_SMTP_*` value cannot be used: email stays off until it is fixed | **Open the Email tab** |
| Email encryption | ⚠️ Emails, their links and the SMTP password travel unencrypted to a server outside your local network | **Open the Email tab** |
| Links in emails | ℹ️ Email works, but `LIBREFOLIO_PUBLIC_URL` is not set. ⚠️ `LIBREFOLIO_PUBLIC_URL` cannot be used at the start of a link | **Open the Email tab** |
| Plugin secrets | ❌ Instance-wide plugin secrets cannot be read with the instance key | **Open the plugin settings**, in **Settings › Plugins** |
| Key check | ❌ The instance key is not the one this instance's data was written with: put the right key back, or accept the new one on purpose ([The Key Check](../configuration_secrets/instance_key.md#instance-key-check)) | **Open the plugin settings**, in **Settings › Plugins** |
| Open registration, checked by your browser | ⚠️ **Registration** is **Open** and you reached LibreFolio at an address outside your local network, as for [the warning above the pages](registration.md#open-registration-warning) | **Change who can sign up**, in **Global Settings**. None when `LIBREFOLIO_REGISTRATION` sets the mode: the finding names that variable instead |
| A blocked script, checked by your browser | ⚠️ A script that LibreFolio did not send, added by a proxy, a CDN or a browser extension, was blocked in this browser tab: the finding names its sources. It goes when you close the tab. Not fixed on the server, but in the proxy, the CDN or the extension: [A Script You Did Not Send](../configuration_security/csp.md#csp-blocked-script) | — |

Every row has a help button, chosen by who can solve the check:

- 📖 **Guide**: you can solve it alone, on the server. The button, shown on passed checks too, opens the page of this guide that explains that check, in a new tab and in your language when it is translated.

A check without a page of its own and without support has no button.

The findings without a link are fixed in the server's configuration (**`.env` file**) and need a restart: what to do for each one is in the table of [Startup Checks](../configuration_security/startup_checks.md#startup-checks), where the server's log reports the same checks.

---

## 🔢 The Number on the Tab {: #security-badge }

**Security** shows how many errors and warnings it lists; **Administration** shows the same number, visible from every tab of Settings. Information is listed but never counted: with information only there is no number, and the tab does not say *Nothing needs your attention.* either.

Outside Settings, the same count follows you on every page, as a dot on the connection line at the bottom of the sidebar: red with at least one error, amber with warnings only, none with information only.

Click the line: after its reason, the details link to this tab with the count, for example **2 security warnings**, errors included. On a phone, the menu button carries the dot too. What it looks like: [Security Warnings for Administrators](../../user/connection-security.md#security-warnings).

---

## 🔄 When It Checks {: #security-refresh }

LibreFolio reads the checks once, as soon as it opens in your browser, whatever the page: the sidebar's connection line asks for them, so the dot and the number on the tab are already there when you open **Settings**. If that read fails, opening **Settings** tries again.

The checks stay the same while you use the app: after changing the server's configuration (`.env` file) and restarting, click **Check again**, at the top of the tab, or reload the page.

The open-registration finding follows **Registration** at once: saving it in Global Settings updates the list, the number and the dot.

- ⏳ Until the first answer, the tab shows placeholder rows.
- ⚠️ When the checks cannot be read, the tab says *The security checks could not be loaded.*, with **Try again**. After a **Check again** that fails, the last results stay listed below.

---

## ✅ Passed Checks {: #security-passed }

With no finding, the tab says *Nothing needs your attention.*

Below the findings, a folded section, **N checks passed**, lists the passed checks, each with its own sentence (for example *Sessions are signed with a key set by the administrator.*): click it to unfold it. Email that is off, or sent unencrypted to a server of your own network, counts as passed and says so there.
