# 🛡️ Configurazione: controlli e protezioni

Questa pagina riguarda:

- i **controlli all'avvio**: cosa dice ogni riscontro, dove si risolve e con quale valore;
- le **protezioni del browser**: la Content-Security-Policy e la protezione dei frame;
- l'**arresto del server**.

Le opzioni che questi controlli esaminano sono spiegate in [Configurazione](../configuration/index.md); i secret in
[Configurazione: secret e impostazioni dei plugin](../configuration_secrets/index.md).

---

## 🛡️ Protezioni del browser {: #browser-protections }

Ogni risposta di LibreFolio porta header che dicono al browser come proteggere le sue pagine.

| Header | Da impostare? | Cosa fa |
| --- | --- | --- |
| `X-Content-Type-Options: nosniff` | No, sempre presente | Il browser usa il tipo che LibreFolio invia: un file caricato non viene mai eseguito come script né mostrato come pagina. |
| `Referrer-Policy: strict-origin-when-cross-origin` | No, sempre presente | Un altro sito apprende al massimo l'indirizzo di LibreFolio (`https://librefolio.example.com`), mai la pagina di partenza. |
| `Content-Security-Policy` | No, su ogni pagina in ogni profilo, senza interruttore | [La Content-Security-Policy](csp.md#csp). |
| `X-Frame-Options` + `frame-ancestors` | `LIBREFOLIO_FRAME_PROTECTION` in `.env`, spento su un'installazione tua | [Protezione dei frame](frame_protection.md#frame-protection). |
| `Content-Security-Policy-Report-Only` | `LIBREFOLIO_CSP_REPORT_ONLY` in `.env`, spento su un'installazione tua | [La policy di sola segnalazione](report_only.md#csp-report-only). |

I due interruttori sono letti all'avvio: dopo una modifica riavvia LibreFolio. Con Docker Compose, esegui
`docker compose up -d`. Per gli sviluppatori: [Header delle risposte](../../developer/architecture/security/response-headers.md#response-headers).

---

## 🔗 Correlati {: #related }

- 📄 **[Configurazione](../configuration/index.md)** — Crea il file `.env`, Opzioni principali, Parametri impostati dagli strumenti, …
- 📄 **[Configurazione: secret e impostazioni dei plugin](../configuration_secrets/index.md)** — Secret, Impostazioni dei plugin
- 📄 **[Configurazione: account e ricerca di asset](../configuration_accounts/index.md)** — Account e registrazioni, L'ordine dei provider dei prezzi nella ricerca, Opzionale: ricerca web per nuovi asset
- 📄 **[Impostazioni globali](../settings/security_tab.md#security-tab)** — La scheda Sicurezza
