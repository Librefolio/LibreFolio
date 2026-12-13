# 🛡️ Protezioni del browser e documentazione dell'API {: #protections-and-api-docs }

## `LIBREFOLIO_FRAME_PROTECTION` {: #librefolio-frame-protection }

Lascialo non impostato su un'installazione propria. `true` consente solo alle pagine di LibreFolio di mostrarlo in un frame. Vedi [Protezione dei frame](../configuration_security/frame_protection.md#frame-protection).

**Predefinito**: `false`.

**`LIBREFOLIO_FRAME_PROTECTION`** non impostata: le dashboard a un altro indirizzo, come i pannelli di Home Assistant, possono mostrare LibreFolio in un frame. `true` aggiunge a ogni risposta `X-Frame-Options: SAMEORIGIN` e `Content-Security-Policy: frame-ancestors 'self'`.

Le tre regole `object-src 'none'; base-uri 'self'; form-action 'self'` non dipendono da questa opzione: le pagine di LibreFolio le includono sempre ([La Content-Security-Policy](../configuration_security/csp.md#csp)).

Valori validi: `true` o `false`; anche `1`/`0`, `yes`/`no` e `on`/`off`, senza distinzione tra maiuscole e minuscole; qualsiasi altro valore arresta il server all'avvio.

## `LIBREFOLIO_CSP_REPORT_ONLY` {: #librefolio-csp-report-only }

Lascialo non impostato su un'installazione propria. `true` aggiunge alle pagine dell'app web una seconda Content-Security-Policy più ampia, in modalità report-only. Vedi [La policy report-only](../configuration_security/report_only.md#csp-report-only).

**Predefinito**: `false`.

Solo le pagine dell'app web, non la documentazione o l'API. Non blocca nulla: il browser elenca nella console per sviluppatori ciò che quella policy bloccherebbe, senza inviare segnalazioni da nessuna parte. La [Content-Security-Policy](../configuration_security/csp.md#csp) applicata resta sempre attiva. Stessi valori di `LIBREFOLIO_FRAME_PROTECTION`.

## `LIBREFOLIO_API_DOCS` {: #librefolio-api-docs }

Lascialo non impostato. `true` fornisce le pagine di documentazione dell'API: Swagger UI su `/api/v1/docs`, ReDoc su `/api/v1/redoc`, schema su `/api/v1/openapi.json`.

**Predefinito**: `false`.

**`LIBREFOLIO_API_DOCS`** disattivata: le pagine rispondono `404`, in ogni profilo e anche con Docker (un'istanza in uso non pubblica la mappa della propria API).

- **Un browser** che apre uno di questi indirizzi, un altro indirizzo sotto `/api/` o una pagina di documentazione inesistente sotto `/mkdocs/` viene portato all'app (`/`).
- **Un programma** riceve comunque `404` con `{"detail": "Not Found"}`.
- **Nell'app web**, una pagina inesistente ti riporta alla pagina da cui provenivi o alla Dashboard.

`./dev.py server --debug` la attiva; le esecuzioni di test di LibreFolio la tengono attiva. Valori validi: `true` o `false`; anche `1` e `0`. La policy delle pagine stesse: [La Content-Security-Policy](../configuration_security/csp.md#csp).
