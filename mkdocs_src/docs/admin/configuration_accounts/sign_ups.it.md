# 👥 Account e registrazioni {: #accounts }

**Dove**: nel `.env` di LibreFolio, sezione **Accounts** di `.env.example`: togli il commento a una riga per impostarla. Tutte
opzionali; un valore vuoto equivale a non impostato, e decidono le [Impostazioni globali](../settings/index.md).

Tre altre variabili creano l'[amministratore iniziale](initial_admin.md#initial-admin) di una nuova istanza, per installazioni
realizzate con uno script e Docker Compose.

## `LIBREFOLIO_REGISTRATION` {: #librefolio-registration }

Chi può creare un account: `open` (chiunque), `invite` (solo con un link di invito) o `disabled` (nessuno). Nell'app:
**Registrazione**, nelle Impostazioni globali. Vedi [Chi può registrarsi](../settings/registration.md#registration).

**Predefinito**: non impostata: decide l'impostazione **Registrazione**.

- Non impostata: su una nuova istanza è **Su invito**, a meno che un amministratore l'abbia cambiata. Impostata: questo valore ha la precedenza,
  e l'impostazione globale non può essere cambiata dall'app. Maiuscole/minuscole e spazi attorno al valore non contano.
- Qualunque sia il valore, il primo account di una nuova istanza può essere creato dalla pagina di accesso, con
  **Registrati qui**, e diventa l'amministratore ([Chi può registrarsi](../settings/registration.md)); con
  `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio crea invece quell'amministratore direttamente
  ([L'amministratore iniziale](initial_admin.md#initial-admin)).
- `open` mostra inoltre agli amministratori che aprono l'app da un indirizzo esterno alla rete locale un avviso
  che nomina questa variabile ([L'avviso sulla registrazione aperta](../settings/registration.md#open-registration-warning)).
- Con un [provider di accesso](sso.md#sso), la stessa modalità decide chi riceve un account da lì
  ([Il primo accesso di una persona](sso_people.md#first-sign-in)).

## `LIBREFOLIO_MAX_USERS` {: #librefolio-max-users }

Il numero massimo di account che l'istanza può contenere. Vedi [Quando l'istanza è piena](user_limit.md#user-limit).

**Predefinito**: non impostata: nessun limite.

Un numero intero, almeno `1`; qualsiasi altro valore (`0`, `abc`, `-3`, `1.5`) arresta il server all'avvio.

Contano gli account attivi, e conta anche ogni invito finché non viene usato, revocato o scade, ogni account in attesa
della verifica email finché il suo link è valido, e l'[amministratore iniziale](initial_admin.md#initial-admin) finché
attende la sua configurazione; gli account disattivati non contano.

## `LIBREFOLIO_DEFAULT_LANGUAGE` {: #librefolio-default-language }

La lingua degli account che non ne hanno scelta una e delle email inviate a chi non ha ancora un account: `en`,
`it`, `fr` o `es`, senza distinzione tra maiuscole e minuscole. Nell'app: **Lingua predefinita**, nelle
[Impostazioni globali](../settings/what_each_setting.md#setting-default-language).

**Predefinito**: non impostata: decide l'impostazione **Lingua predefinita**; su una nuova istanza, l'inglese.

La variabile vale finché un amministratore non salva quell'impostazione per la prima volta; da quel primo salvataggio ha la precedenza
il valore dell'amministratore, anche quando torna al predefinito.

## `LIBREFOLIO_DEFAULT_CURRENCY` {: #librefolio-default-currency }

La valuta con cui iniziano i nuovi account: un codice ISO 4217 che LibreFolio conosce, come `EUR`, `USD` o `CHF`, senza distinzione
tra maiuscole e minuscole. Nell'app: **Valuta predefinita**, nelle [Impostazioni globali](../settings/what_each_setting.md#setting-default-currency).

**Predefinito**: non impostata: decide l'impostazione **Valuta predefinita**; su una nuova istanza, `EUR`.

Stessa regola di `LIBREFOLIO_DEFAULT_LANGUAGE`: vale finché l'impostazione non viene salvata per la prima volta.

## `LIBREFOLIO_DEFAULT_TIMEZONE` {: #librefolio-default-timezone }

Il fuso orario dell'app, quello in cui vengono letti gli orari dello [scheduler dei dati di mercato](../settings/scheduler.md#market-data-scheduler):
un nome IANA come `Europe/Rome` o `America/New_York`. Nell'app: **Fuso orario**, nella
configurazione dello scheduler.

**Predefinito**: non impostata: decide l'impostazione **Fuso orario**; su una nuova istanza, `UTC`.

Stessa regola di `LIBREFOLIO_DEFAULT_LANGUAGE`: vale finché l'impostazione non viene salvata per la prima volta. Il server stesso
lavora sempre in UTC.

## `LIBREFOLIO_PUBLIC_URL` {: #librefolio-public-url }

L'indirizzo con cui i tuoi utenti aprono LibreFolio, con `http://` o `https://`, ad esempio `https://librefolio.example.com`:
l'inizio dei link di invito e di reimpostazione della password e dei link nelle email. Vedi
[Email con un link](../email_flows/public_url.md#public-url).

**Predefinito**: non impostata.

Chi la usa:

- la scheda [Utenti](../users/index.md) di Impostazioni › Amministrazione: le finestre di dialogo di invito e di reimpostazione della password compilano
  il loro campo **Indirizzo del server** con l'indirizzo indicato; senza, con l'indirizzo usato dal browser dell'amministratore.
  L'amministratore può cambiarlo, e il browser verifica poi che questo LibreFolio risponda lì;
- la [riga di comando](../users/command_line/index.md): lo antepone ai link di invito e di reimpostazione della password che
  stampa; senza, stampa solo il percorso (`/invite#token=…`) e aggiungi tu l'indirizzo;
- il [provider di accesso](sso.md#sso): l'indirizzo a cui rimanda le persone;
- le email con un link, senza fallback all'indirizzo del browser: senza, nessuna email di invito,
  nessuna email con il link di reimpostazione della password e nessuna email per password dimenticata
  ([Email](../email/index.md)).

Un indirizzo che contiene un nome utente o una password viene rifiutato: LibreFolio funziona come se non fosse impostato.

## `LIBREFOLIO_LOGIN_LIMIT` {: #librefolio-login-limit }

Il limite sugli accessi falliti. `off` solo per un'istanza di test. Vedi [Accessi falliti](login_limit.md#login-limit).

**Predefinito**: `on`.

`on` o `off`, senza distinzione tra maiuscole e minuscole, spazi attorno al valore inclusi. Qualsiasi altro valore, `true`, `1` e `yes` inclusi, arresta
il server all'avvio.

## ❌ Un valore errato {: #wrong-value }

Due comportamenti:

- **`LIBREFOLIO_REGISTRATION` e `LIBREFOLIO_PUBLIC_URL` non arrestano il server**, a differenza delle
  [opzioni principali](../configuration/index.md). LibreFolio sceglie la via sicura e scrive nel log l'errore
  `Invalid account configuration` la prima volta che ciascun processo del server ha bisogno del valore.

    **Con un [provider di accesso](sso.md#variables) impostato**, un `LIBREFOLIO_PUBLIC_URL` mancante o errato arresta invece il server.

    In `problem`, la variabile e il suo valore; un indirizzo che contiene una `@` non viene mostrato, perché potrebbe contenere un nome utente
    o una password. In `consequence`, ciò che costa finché non lo correggi:

    | Valore errato | Cosa fa LibreFolio | `consequence` nel log |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` diversa dalle tre modalità | La registrazione è chiusa e l'impostazione globale resta bloccata | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` senza `http://` o `https://`, oppure con un nome utente o una password | Ignorata, come se non fosse impostata (vedi [chi la usa](#librefolio-public-url)). La [riga di comando](../users/command_line/index.md) spiega perché sotto ciascun link; mentre l'email funziona, anche il log di avvio ha un [avviso](../configuration_security/startup_checks.md#startup-checks) | `links show the bare path until it is fixed` |

- **Le altre cinque arrestano il server all'avvio** con un valore che la loro sezione non consente, come fa un valore inutilizzabile
  dell'[amministratore iniziale](initial_admin.md#initial-admin).

    L'errore è nell'output della console del server (`docker compose logs librefolio` con Docker) e nomina la variabile
    e il valore: `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`,
    `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Correggi il valore, poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
