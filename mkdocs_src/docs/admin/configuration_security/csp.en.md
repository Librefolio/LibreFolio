# 🛡️ The Content-Security-Policy {: #csp }

It tells the browser what a page may run and what it may connect to. LibreFolio **always enforces** one, in every
profile, with no setting to turn it off.

In the usual case it asks nothing of you: it matters only when something between
LibreFolio and the browser adds a script to the page ([A Script You Did Not Send](#csp-blocked-script)).

| What | Policy | Effect |
|---|---|---|
| Every page of LibreFolio: the web app, the documentation (`/mkdocs`) and, where they are on, the API's own pages at `/api/v1/docs` and `/api/v1/redoc` | `object-src 'none'; base-uri 'self'; form-action 'self'` | No plugin content (`<object>`, `<embed>`), no `<base>` and no form towards another site: LibreFolio uses none of them. A PDF is not a page: it carries none of these. |
| The pages of the web app | `script-src`: only LibreFolio's own scripts; its inline scripts are allowed by their hash, worked out from the web app's files | A script written into the page by anyone else does not run. |
| The pages of the web app | `worker-src 'self' blob:` | The workers of the PDF viewer. |
| The API's own pages at `/api/v1/docs` and `/api/v1/redoc`, only where `LIBREFOLIO_API_DOCS` is on | `script-src 'self' https://cdn.jsdelivr.net`, `worker-src 'self' blob:`, `connect-src 'self'` | LibreFolio's own pages, not FastAPI's: Swagger UI and ReDoc from `cdn.jsdelivr.net` at a fixed version, with a checksum the browser verifies (Subresource Integrity). Start scripts from your instance: no inline script, no Google Fonts. The worker is ReDoc's search. With the pages off, none of this exists. |
| The scripts of the web app's build, the files under `/_app/` | `script-src 'self'`, the same `connect-src` as the pages, `worker-src 'self' blob:`, `object-src 'none'`, `base-uri 'self'` | It applies only if a browser runs one of these files as a **worker**: it loads LibreFolio's scripts and nothing else, and connects only where the pages may. Today the only worker started from a file is the one that processes prices; the PDF viewer's worker starts from a `blob:` and keeps the page's policy. |
| The pages of the web app | `connect-src 'self'`, the origin of [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) when it is set, and `https://api.github.com` on a self-hosted install only | Where the page may send requests. GitHub is for the check for a new release, which your browser makes when an administrator signs in (never in the `managed` profile). |
| Every response, with [Frame Protection](frame_protection.md#frame-protection) on (the default) | `frame-ancestors 'self'`, then the addresses of `LIBREFOLIO_FRAME_ANCESTORS` | Only LibreFolio's own pages, and the pages you list, may show it in a frame. |

It does **not** enforce `default-src`, `style-src`, `img-src`, `font-src` and `frame-src`: images (the icons of assets and
brokers are a link to any address), styles, fonts and frames stay free. Whether another page may show LibreFolio in a
frame is decided by [Frame Protection](frame_protection.md#frame-protection) alone.

When you rebuild the web app from the sources while LibreFolio is running, the hashes follow the new build: you do not
need to restart it.

??? note "📄 The PDF preview asks nothing of a third party"

    The viewer's engine is LibreFolio's own copy, and `connect-src` stays limited to LibreFolio's own address. If that
    copy cannot be reached, the preview shows your browser's own PDF viewer.

    The one thing the viewer downloads is Chinese, Japanese and Korean text, and it asks your instance for it
    (`/api/v1/files/pdf-fonts/…`, for signed-in users only).

    The first time, **the server** downloads the font from
    `cdn.jsdelivr.net` (fixed address and version), keeps it only if its checksum (sha256) matches the list shipped
    with LibreFolio, and stores it in `pdf-fonts/` of the [cache folder](../filesystem.md#cache), outside the data
    directory.

    - You can delete that folder: the fonts are downloaded again when a PDF needs them. It is not part of a
      backup.
    - An instance that cannot reach `cdn.jsdelivr.net` shows that PDF without those characters.
    - A file that does not match the list is thrown away, and the log has a warning naming it.

## 🕵️ A Script You Did Not Send {: #csp-blocked-script }

A proxy, a CDN or a browser extension that **adds a script** to LibreFolio's pages is blocked, as anything else
that LibreFolio did not send.

**What you see:**

- the page works, but may lose the piece that script provided: a counter, an obfuscated address, a widget of the
  extension;
- the browser's console shows, once per page load:

    ```text
    LibreFolio blocked a script it did not send (<source>): a proxy, a CDN or a browser extension adds it. Guide: https://<your address>/mkdocs/admin/configuration_security/#csp
    ```

    `<source>` is the origin of the script's address (such as `https://cdn.example.com`), `inline` for a script
    written into the page, or `eval`;

- in **Settings › Administration › Security** ([Security](../settings/security_tab.md#security-tab)), the browser that met it shows
  the warning *This browser tab blocked a script LibreFolio did not send (…)*, with the sources. The warning belongs to that browser tab and goes when you
  close it.

Nothing is sent to your server: no report, no request. The console and the tab are the only places where the
browser says it.

**What to do:** turn the addition off for LibreFolio's address. No setting widens the policy.

| Who adds the script | Where to fix it | What to do |
| --- | --- | --- |
| **Cloudflare**: Rocket Loader, Email Address Obfuscation, the automatic setup of Web Analytics | The Cloudflare dashboard, for LibreFolio's host name | Turn off Rocket Loader (*Speed › Optimization*), Email Address Obfuscation (*Scrape Shield*) and the automatic setup of Web Analytics (*Analytics & Logs › Web Analytics*). A *Configuration Rule* does it for that host alone and leaves your other sites as they are. The names of the menus change from time to time. |
| **Nginx**: a `sub_filter` that writes a `<script>` into the pages | The Nginx configuration, in the `server` or the `location` that proxies LibreFolio | Remove that `sub_filter`. |
| **A browser extension** that adds a script of its own to every page | The browser | Turn it off for LibreFolio's address, or try the page in a private window, which usually runs without extensions. |

Then reload the page: the line is gone from the console. The warning in the Security tab stays until you close that
browser tab.

## 🔗 A Public Address That Cannot Be Used {: #csp-public-url }

`LIBREFOLIO_PUBLIC_URL` adds its origin (`scheme://host`, with the port only when it is not the default one) to
`connect-src`. A value that cannot be used (without `http://` or `https://`, or with a user name or a password) adds
nothing: the server starts and serves as usual, and the log has the warning *LIBREFOLIO_PUBLIC_URL cannot be used*.

Fix the value in **`.env`** ([Accounts and Sign-ups](../configuration_accounts/sign_ups.md#accounts)).
Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

## 📡 The Address Check of a Share Link {: #csp-address-check }

The **Server address** field in the invitation and password-reset dialogs of the
[Users](../users/share_link.md#server-address) tab does not ask the address for data: the policy would stop it.

It loads a tiny
transparent image from the address you typed, `/api/v1/auth/address-probe.png`, which the policy allows, and reads its
size: one size says that **this** instance answers there, another that something else does.
