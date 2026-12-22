# 🖼️ Frame Protection {: #frame-protection }

Another site could show LibreFolio inside a hidden frame and have you click in it without knowing. So only
LibreFolio's own pages may show it in a frame. Every other page is refused by the browser, unless you list its address.

| Setting | What it does | Default |
| --- | --- | --- |
| `LIBREFOLIO_FRAME_PROTECTION` | Only allowed pages may show LibreFolio in a frame. | `true` |
| `LIBREFOLIO_FRAME_ANCESTORS` | The addresses of the other pages that are allowed. | none |

## 🏠 Show LibreFolio in Home Assistant {: #frame-home-assistant }

1. **In LibreFolio's `.env` file**, add the address of **Home Assistant**, not of LibreFolio:

    ```env
    LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123
    ```

2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

3. **In Home Assistant**, open **Settings › Dashboards › Add dashboard**, choose the webpage dashboard and give it
   **LibreFolio's** address, such as `https://ha.example.org:6040`. Home Assistant explains it in
   [Dashboards](https://www.home-assistant.io/dashboards/dashboards/).

If you open Home Assistant at a public address and LibreFolio's address leads into your home network, Chrome may
block the frame: if it asks for permission to reach devices on your local network, allow it.

!!! warning "Signing in works only when both addresses are of the same site"

    - **Same scheme**: both `https` or both `http`. A Home Assistant in `https` cannot show a LibreFolio in `http` at
      all.
    - **Same name, or same domain**: one name with two ports (`ha.example.org:8123` and `ha.example.org:6040`), or two
      names of one domain of yours (`ha.example.org` and `folio.example.org`).

    Otherwise the frame shows the sign-in page and signing in does not work: the browser keeps the sign-in of one site
    out of another's frame. Two names under a shared domain, such as `duckdns.org`, are two different sites.

## ✍️ Write the list {: #frame-ancestors }

One or more addresses, separated by commas, each as `http://name`, `https://name`, with `:port` when it is not the
usual one:

```env
LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123,http://dashboard.lan:3000
```

Nothing goes after the name and port, not even a `/`, and there are no `*` wildcards. A name holds letters, digits, `-`
and `.`; write an IP address as `192.168.1.10`, never as an IPv6 one. A value that is not valid stops the server at
startup and says which address it is.

With a list, LibreFolio sends `Content-Security-Policy: frame-ancestors 'self' …` with your addresses, and no
`X-Frame-Options`, an older header that cannot name them. Without a list it sends both headers.

## 🔓 Turn the protection off {: #frame-protection-off }

`LIBREFOLIO_FRAME_PROTECTION=false` lets **any** page show LibreFolio in a frame, and the list then has no effect.
Prefer the list: it opens the door only to your own pages.

## 🩺 What the checks say {: #frame-protection-check }

It is the `platform.frame_protection` check of the [startup checks](startup_checks.md#startup-checks), also listed in
**Settings › Administration › Security**:

| Protection | List | The check |
| --- | --- | --- |
| On | with or without | Passed, among the [passed checks](../settings/security_tab.md#security-passed). |
| Off | none | An information finding: any site can show LibreFolio in a frame. |
| Off | with addresses | A warning: the list has no effect. |

The rules that [LibreFolio enforces on its pages](csp.md#csp) (`object-src`, `base-uri`, `form-action`) do not depend
on these settings.
