# 🖼️ Frame Protection {: #frame-protection }

It decides whether a page at **another address** may show LibreFolio in a frame. Another address is another host
name, or the same one on another port: a Home Assistant dashboard at `http://homeassistant.local:8123` that shows
LibreFolio from `http://homeassistant.local:6040`.

| `LIBREFOLIO_FRAME_PROTECTION` | Effect |
| --- | --- |
| `false`, the default on an install of your own | Any page may show LibreFolio in a frame. |
| `true` | Only LibreFolio's own pages may show it in a frame; anywhere else, the browser refuses to display it. |

**When to turn it on:**

- **A page of yours shows LibreFolio in a frame**, such as a Home Assistant dashboard: leave it off. With the switch on,
  the browser would refuse to show it there.
- **None of your pages does**: turn it on. No other site will be able to show LibreFolio inside its own pages.

1. **In the `.env` file**, add:

    ```env
    LIBREFOLIO_FRAME_PROTECTION=true
    ```

2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
   Every answer now carries `X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self'`, the
   same rule in the older header and in the newer one.

With the switch on:

- the same `Content-Security-Policy` also carries the three rules that [LibreFolio enforces on its pages](csp.md#csp) in
  every profile (`object-src 'none'`, `base-uri 'self'`, `form-action 'self'`): they do not depend on this switch.
  A PDF keeps `frame-ancestors 'self'` alone, so that the browser can still show it;
- a `304 Not Modified` answer gets only `X-Frame-Options`, so that the browser keeps the policy of the copy it
  already has.

It is the `platform.frame_protection` check of the [startup checks](startup_checks.md#startup-checks). It always passes, and the log says
nothing about it; **Settings › Administration › Security** lists it among the
[passed checks](../settings/security_tab.md#security-passed):

| Switch | The tab says |
| --- | --- |
| On | *Only LibreFolio's own pages can show it in a frame.* |
| Off, on an install of your own | *Pages at another address, such as your dashboards, can show LibreFolio in a frame: the default of an install of your own.* |
