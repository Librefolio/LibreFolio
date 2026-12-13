# 📋 The Report-Only Policy {: #csp-report-only }

`LIBREFOLIO_CSP_REPORT_ONLY` adds to the pages of the web app a second policy, **wider** than the enforced
[Content-Security-Policy](csp.md#csp): it also says where a page may load images, styles, fonts and frames from.
It is report-only: the browser blocks nothing and lists what falls outside it in its developer console, and nowhere
else. The enforced policy stays on whatever the value.

| `LIBREFOLIO_CSP_REPORT_ONLY` | Effect |
| --- | --- |
| `false`, the default on an install of your own | No report-only policy. |
| `true` | The pages of the web app carry `Content-Security-Policy-Report-Only`. |

**When to turn it on:** on an install of your own there is no need: your users see no difference. Turn it on to
see, in the browser's developer console, what a policy of this kind would block on your instance.

1. **In the `.env` file**, add:

    ```env
    LIBREFOLIO_CSP_REPORT_ONLY=true
    ```

2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
   The pages of the web app now carry the `Content-Security-Policy-Report-Only` header.

With the switch on:

- the documentation (`/mkdocs`), everything under `/api/` including the API's documentation pages, the files the
  pages load, and a `304 Not Modified` answer do not carry it;
- the policy allows what comes from LibreFolio's own address and a few exceptions the app needs:
  images from any `https://` address (the icons of assets and brokers are a link), inline styles and the WebAssembly
  of the PDF viewer. For developers, directive by directive:
  [The Content-Security-Policy and Frame Protection](../../developer/architecture/security/response-headers.md#managed-headers);
- the web app's inline scripts are allowed by their hashes, as in the enforced policy: after you rebuild the web app
  from the sources, you do not need to restart LibreFolio;
- each line this policy adds to the console says what it **would have** blocked: nothing was blocked. A script that
  the enforced policy blocks has a line of its own: [A Script You Did Not Send](csp.md#csp-blocked-script).

It is the `platform.csp_report_only` check of the [startup checks](startup_checks.md#startup-checks). It always passes, and the log says
nothing about it; **Settings › Administration › Security** lists it among the
[passed checks](../settings/security_tab.md#security-passed):

| Switch | The tab says |
| --- | --- |
| On | A line saying that the pages of the web app carry a report-only policy. |
| Off, on an install of your own | *No report-only Content-Security-Policy: the default of an install of your own.* |
