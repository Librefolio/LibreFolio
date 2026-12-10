# 📋 La policy di sola segnalazione {: #csp-report-only }

`LIBREFOLIO_CSP_REPORT_ONLY` aggiunge alle pagine della web app una seconda policy, **più ampia** della
[Content-Security-Policy](csp.md#csp) applicata: dice anche da dove una pagina può caricare immagini, stili, font e frame.
È di sola segnalazione: il browser non blocca nulla ed elenca ciò che ne resta fuori nella sua console per
sviluppatori, e da nessun'altra parte. La policy applicata resta attiva qualunque sia il valore.

| `LIBREFOLIO_CSP_REPORT_ONLY` | Effetto |
| --- | --- |
| `false`, il predefinito su un'installazione tua | Nessuna policy di sola segnalazione. |
| `true` | Le pagine della web app portano `Content-Security-Policy-Report-Only`. |

**Quando attivarla:** su un'installazione tua non serve: i tuoi utenti non vedono alcuna differenza. Attivala per
vedere, nella console per sviluppatori del browser, cosa bloccherebbe una policy di questo tipo sulla tua istanza.

1. **Nel file `.env`**, aggiungi:

    ```env
    LIBREFOLIO_CSP_REPORT_ONLY=true
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
   Le pagine della web app portano ora l'header `Content-Security-Policy-Report-Only`.

Con l'interruttore attivo:

- non lo portano la documentazione (`/mkdocs`), tutto sotto `/api/` comprese le pagine di documentazione dell'API, i
  file caricati dalle pagine, né una risposta `304 Not Modified`;
- la policy consente ciò che proviene dall'indirizzo di LibreFolio stesso e alcune eccezioni di cui l'app ha bisogno:
  immagini da qualsiasi indirizzo `https://` (le icone di asset e broker sono un link), stili inline e il WebAssembly
  del visualizzatore PDF. Per gli sviluppatori, direttiva per direttiva:
  [La Content-Security-Policy e la protezione dei frame](../../developer/architecture/security/response-headers.md#managed-headers);
- gli script inline della web app sono consentiti dai loro hash, come nella policy applicata: dopo aver ricostruito la
  web app dai sorgenti, non devi riavviare LibreFolio;
- ogni riga che questa policy aggiunge alla console dice cosa **avrebbe** bloccato: nulla è stato bloccato. Uno script
  che la policy applicata blocca ha una sua riga: [Uno script che non hai inviato](csp.md#csp-blocked-script).

È il controllo `platform.csp_report_only` dei [controlli all'avvio](startup_checks.md#startup-checks). Passa sempre, e il log non ne
dice nulla; **Impostazioni › Amministrazione › Sicurezza** lo elenca tra i
[controlli superati](../settings/security_tab.md#security-passed):

| Interruttore | La scheda dice |
| --- | --- |
| Attivo | Una riga che dice che le pagine della web app portano una policy di sola segnalazione. |
| Spento, su un'installazione propria | *Nessuna Content-Security-Policy di sola segnalazione: il valore predefinito di un'installazione propria.* |
