# 🌐 Email con un link {: #public-url }

Un link di invito o di reimpostazione della password inviato per email è costruito **solo** da `LIBREFOLIO_PUBLIC_URL`.
Mai dall'indirizzo usato dal browser, né da qualsiasi altra cosa in una richiesta.

```mermaid
flowchart TD
    REQ["Email con un link da inviare"] --> CHK{"LIBREFOLIO_PUBLIC_URL<br>impostato e valido?"}
    CHK -->|"no"| REF["Rifiutato:<br>EMAIL_LINKS_UNAVAILABLE"]
    CHK -->|"sì"| BUILD["Link = LIBREFOLIO_PUBLIC_URL<br>+ pagina + parte segreta"]
    BROWSER["Indirizzo del browser,<br>dati della richiesta"] -. "mai usati" .-> BUILD
    BUILD --> MAIL["Email inviata,<br>il link funziona una volta"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class REF no
    class MAIL ok
```

L'email nomina l'istanza, tramite l'host di `LIBREFOLIO_PUBLIC_URL`, e dice per quanto tempo il link è valido.

```text
https://librefolio.example.com/reset-password#token=…
```

!!! info "🛡️ Perché"

    Chiunque può inviare a LibreFolio una richiesta che nomina un altro indirizzo.
    Se il link fosse costruito dalla richiesta, un estraneo potrebbe far sì che LibreFolio invii a uno dei tuoi utenti un link reale
    a un sito suo, e intercettarne la parte segreta quando l'utente lo apre.

**Dove impostarlo: il file `.env` di LibreFolio.** L'indirizzo a cui i tuoi utenti aprono LibreFolio:

```bash
LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
```

| Regola | Valore |
| --- | --- |
| Schema | `http://` o `https://`, poi un nome host |
| Vietati | nome utente o password, `?` o `#`, spazi |

È la stessa variabile che la riga di comando mette davanti ai link che stampa: [Account e registrazioni](../configuration_accounts/sign_ups.md#accounts).

**Il ramo «no»** del diagramma (variabile mancante, o un indirizzo che infrange queste regole), oltre al rifiuto `EMAIL_LINKS_UNAVAILABLE`:

- l'email di prova funziona comunque;
- **Richiedi verifica email** non può essere attivato ([Verifica email](verification.md#verification));
- i link che copi, ad esempio dalla [riga di comando](../cli_tools/index.md), restano come sono.

**Per quanto tempo i link sono validi**, scritto nell'email:

| Link | Valido per |
| --- | --- |
| Nuovo invito | 7 giorni |
| Reimpostazione password | 30 minuti |
| Verifica | 24 ore |
| Configurazione dell'amministratore iniziale | 72 ore |

**La parte segreta** del link viene dopo `#`: i browser non la inviano mai al server, quindi resta fuori dai log del server e del proxy.

**Per verificarlo:**

- Con l'email **Pronta**, Impostazioni › Amministrazione › Email mostra un avviso quando `LIBREFOLIO_PUBLIC_URL` non è impostato o non può essere usato, e il log di avvio ha una riga ([Cosa dice il log](../email_troubleshooting/logs.md#logs)).
- Una volta che può essere usato, la scheda mostra l'indirizzo e verifica, dal tuo browser, che questa istanza risponda lì: [L'indirizzo nei link delle email](../email/email_tab.md#links-check).
- Da qualsiasi luogo, `/api/v1/system/instance` mostra `"links": true` quando sia l'email che l'indirizzo sono a posto.
