# 👑 L'amministratore iniziale {: #initial-admin }

LibreFolio può creare da solo l'amministratore di una nuova istanza, al suo primo avvio, per l'indirizzo che
gli fornisci: nessuno può registrarsi prima e prendere il suo posto.

È pensato per installazioni realizzate con uno script o Docker
Compose. Senza queste variabili nulla cambia, e il primo account registrato diventa l'amministratore
([Chi può registrarsi](../settings/registration.md)).

## 🔧 Le variabili {: #variables }

### `LIBREFOLIO_ADMIN_EMAIL` {: #librefolio-admin-email }

L'indirizzo email dell'amministratore. Impostarlo attiva l'amministratore iniziale.

**Predefinito**: non impostato.

### `LIBREFOLIO_ADMIN_USERNAME` {: #librefolio-admin-username }

Il nome utente dell'amministratore: da 3 a 50 caratteri, senza `@`, come alla registrazione. Su un'istanza gestita è anche il nome utente di [un account creato per il proprietario](../cli_backup/pending.md#pending-new-owner) dopo un ripristino.

**Predefinito**: `admin`.

### `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` {: #librefolio-admin-bootstrap-token }

Opzionale: il token del link di configurazione, per uno script che consegna il link stesso. Vedi
[Segreti](../configuration_secrets/secrets.md#secrets).

**Predefinito**: non impostato: LibreFolio genera il token.

Da 32 a 200 caratteri, solo lettere, cifre e `-` `.` `_` `~`, come l'output di `openssl rand -hex 32`.
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` lo legge invece da un file.

Un valore vuoto equivale a non impostato. Gli spazi attorno all'email e al nome utente non contano; il token viene usato
esattamente come scritto, quindi uno spazio al suo interno, anche alla fine, lo rende inutilizzabile.

## ▶️ Configuralo {: #set-up }

**Dove**: nel `.env` di LibreFolio, prima del primo avvio dell'istanza.

1. Imposta l'indirizzo dell'amministratore; il nome utente e il token solo se non vuoi quelli generati:

    ```env
    LIBREFOLIO_ADMIN_EMAIL=admin@example.com
    # LIBREFOLIO_ADMIN_USERNAME=admin
    # LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN=
    ```

2. Avvia LibreFolio. Al primo avvio di un'istanza **senza alcun account**, LibreFolio:

    1. crea l'amministratore, non ancora attivo, con una password casuale che nessuno conosce: nessuno può ancora accedere
       con essa;
    2. imposta l'[impostazione globale](../settings/registration.md) **Registrazione** su **Su invito**; `LIBREFOLIO_REGISTRATION`,
       quando impostata, decide comunque;
    3. emette un **link di configurazione**, `/setup#token=…`, che funziona una sola volta, per 72 ore.

3. Consegna il link all'amministratore. Chi lo consegna dipende dal token:

    ```mermaid
    flowchart LR
        T{Token impostato<br>nel .env?} -- sì --> S[Il tuo script<br>consegna il link]
        T -- no --> L[LibreFolio lo scrive<br>una volta nel log]
        L --> M{L'email funziona?}
        M -- sì --> E[...e lo invia via email a<br>LIBREFOLIO_ADMIN_EMAIL]
    ```

    Un token scelto da te resta tuo: LibreFolio non lo registra né lo invia via email, quindi solo il tuo script conosce il link.

    - **Con `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`**: il link è l'indirizzo dell'istanza seguito
      da `/setup#token=` e dal token.
    - **Senza di esso**, il log contiene l'avviso
      `Setup link of the initial administrator, single use: open it to choose the password`, con il link in `link`
      (con Docker: `docker compose logs librefolio`).

        Il link è l'indirizzo completo quando `LIBREFOLIO_PUBLIC_URL` è impostato; altrimenti è il percorso, e `note` ti chiede
        di anteporre l'indirizzo del tuo server.

    - **L'email funziona** quando è configurato un server SMTP ([Email](../email/index.md)) e `LIBREFOLIO_PUBLIC_URL` è impostato. L'email
      è nella lingua predefinita dell'istanza e viene inviata una volta che il server è avviato, così un server di posta lento non ritarda mai
      l'avvio.

        Se non può essere inviata, il log contiene `Setup link of the initial administrator not emailed`, con il motivo,
        e il link nel log funziona comunque.

4. L'amministratore apre il link: la pagina di configurazione dell'istanza, dove sceglie la password e accede.
   Da quel momento le variabili non creano più nulla: ogni avvio registra
   `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts`, come su un'istanza che ha già account
   e nessun amministratore in attesa.

**Mentre l'amministratore attende**: nessuno può registrarsi come primo account, e l'amministratore occupa uno dei
posti di `LIBREFOLIO_MAX_USERS`. Un riavvio non emette nulla di nuovo e non scrive di nuovo il link nel log.

**Con `LIBREFOLIO_PASSWORD_LOGIN=off`**, l'amministratore collega l'account al provider di accesso prima che finisca la
prima sessione ([perché](password_login.md#with-initial-admin)).

**Quando nessun link funziona più**, ogni avvio registra un avviso:

| Avviso nel log | Quando |
| --- | --- |
| `The initial administrator's setup link has expired: run ./dev.py user setup-link…` | Il link è scaduto |
| `The initial administrator's setup link was withdrawn (cancelled, or its address changed): run ./dev.py user setup-link…` | Il link è stato [annullato](../users/waiting.md#cancel-setup) o l'indirizzo dell'amministratore è cambiato |

Quel comando stampa un nuovo link ([Un nuovo link di configurazione](../users/command_line/setup_link.md#setup-link)). Un nuovo valore di
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` fornisce anch'esso un nuovo link, all'avvio successivo.

**Valore inutilizzabile**: **arresta il server all'avvio**, su qualsiasi istanza, compresa quella che ha già account:

- `LIBREFOLIO_ADMIN_USERNAME` o `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` impostati senza `LIBREFOLIO_ADMIN_EMAIL`;
- un'email che non è un indirizzo;
- un nome utente più corto di 3 o più lungo di 50 caratteri, o che contiene una `@`: l'accesso interpreta un nome con
  `@` come indirizzo email, e l'amministratore accede comunque con l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`;
- un token più corto di 32 o più lungo di 200 caratteri, o con un carattere diverso da lettere, cifre e `-` `.` `_`
  `~`, spazio incluso;
- un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` che non può fornire il token
  ([Segreti nei file](../configuration_secrets/secrets.md#secret-files)).

L'errore è nell'output della console del server (`docker compose logs librefolio` con Docker): nomina la
variabile, mai il token. Correggi il valore, poi avvia di nuovo.
