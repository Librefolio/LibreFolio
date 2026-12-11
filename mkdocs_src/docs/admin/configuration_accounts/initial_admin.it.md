# 👑 L'amministratore iniziale {: #initial-admin }

LibreFolio può creare da solo l'amministratore di una nuova istanza, al suo primo avvio, per l'indirizzo che
gli fornisci: nessuno può registrarsi prima e prendere il suo posto. È pensato per installazioni realizzate con uno script o Docker
Compose. Senza queste variabili nulla cambia, e il primo account registrato diventa l'amministratore
([Chi può registrarsi](../settings/registration.md)).

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_ADMIN_EMAIL` | _non impostato_ | L'indirizzo email dell'amministratore. Impostarlo attiva l'amministratore iniziale. |
| `LIBREFOLIO_ADMIN_USERNAME` | `admin` | Il nome utente dell'amministratore: da 3 a 50 caratteri, senza `@`, come alla registrazione. |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | _non impostato_ | Opzionale: il token del link di configurazione, per uno script che consegna il link stesso. Da 32 a 200 caratteri, solo lettere, cifre e `-` `.` `_` `~`, poiché viaggia in un link: l'output di `openssl rand -hex 32`, per esempio. `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` lo legge invece da un file: vedi [Segreti](../configuration_secrets/secrets.md#secrets). Non impostato: LibreFolio genera il token. |

Un valore vuoto equivale a non impostato. Gli spazi attorno all'email e al nome utente non contano; il token viene usato
esattamente come scritto, quindi uno spazio al suo interno, anche alla fine, lo rende inutilizzabile.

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

    - **Con `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`**, chi lo ha scelto: il link è l'indirizzo dell'istanza seguito
      da `/setup#token=` e dal token. LibreFolio non lo registra né lo invia via email.
    - **Senza di esso**, LibreFolio genera il token e consegna il link da solo:
        - scrive il link **una volta** nel suo log, come avviso:
          `Setup link of the initial administrator, single use: open it to choose the password`, con il link in
          `link` (con Docker: `docker compose logs librefolio`). Il link è l'indirizzo completo quando
          `LIBREFOLIO_PUBLIC_URL` è impostato; altrimenti è il percorso, e `note` ti chiede di anteporre l'indirizzo del
          tuo server;
        - invia il link via email a `LIBREFOLIO_ADMIN_EMAIL` quando l'email funziona, cioè con un server SMTP configurato
          ([Email](../email/index.md)) e `LIBREFOLIO_PUBLIC_URL` impostato. L'email è nella lingua predefinita dell'istanza
          e viene inviata una volta che il server è avviato, così un server di posta lento non ritarda mai l'avvio. Se non può essere
          inviata, il log contiene
          `Setup link of the initial administrator not emailed`, con il motivo, e il link nel log funziona comunque.

4. L'amministratore apre il link: la pagina di configurazione dell'istanza, dove sceglie la password e accede.
   Da quel momento le variabili non creano più nulla: ogni avvio registra
   `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts`, come su un'istanza che ha già account
   e nessun amministratore in attesa.

**Mentre l'amministratore attende**: nessuno può registrarsi come primo account, e l'amministratore occupa uno dei
posti di `LIBREFOLIO_MAX_USERS`. Un riavvio non emette nulla di nuovo e non scrive di nuovo il link nel log.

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
