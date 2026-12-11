# 👥 Configurazione: Account e ricerca degli asset

Chi può **registrarsi** sul tuo LibreFolio, quanti account può contenere, il limite sugli accessi falliti e
l'**amministratore iniziale**; poi due opzioni della ricerca degli asset: l'ordine dei provider di prezzi nei
risultati e la ricerca web opzionale.

- **Dove scriverlo**: nel file `.env` di LibreFolio ([Configurazione](configuration/index.md), la prima pagina della guida,
  spiega il file e le sue altre opzioni). Poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
- **Dall'interno dell'app**: le scelte corrispondenti sono in [Impostazioni globali](settings/index.md)
  (**Impostazioni › Amministrazione**). Una variabile impostata ha la precedenza: ogni riga sotto spiega come.

---

## 👥 Account e registrazioni {: #accounts }

**Dove**: nel `.env` di LibreFolio, sezione **Accounts** di `.env.example`: togli il commento a una riga per impostarla. Tutte
opzionali; un valore vuoto equivale a non impostato. Senza di esse, decidono le [Impostazioni globali](settings/index.md); tre
altre variabili, per installazioni realizzate con uno script e Docker Compose, creano
l'[amministratore iniziale](#initial-admin) di una nuova istanza.

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_REGISTRATION` | _non impostato_ | Chi può creare un account: `open` (chiunque), `invite` (solo con un link di invito) o `disabled` (nessuno). Non impostato: decide l'impostazione **Registrazione**. |
| `LIBREFOLIO_MAX_USERS` | _non impostato_ (nessun limite) | Il numero massimo di account che l'istanza può contenere: un numero intero, almeno `1`; qualsiasi altro valore (`0`, `abc`, `-3`, `1.5`) arresta il server all'avvio. Vedi [Quando l'istanza è piena](#user-limit). |
| `LIBREFOLIO_DEFAULT_LANGUAGE` | _non impostato_ | La lingua degli account che non ne hanno scelta una e delle email inviate a chi non ha ancora un account: `en`, `it`, `fr` o `es`. Non impostato: decide l'impostazione **Lingua predefinita**; su una nuova istanza, l'inglese. |
| `LIBREFOLIO_DEFAULT_CURRENCY` | _non impostato_ | La valuta con cui iniziano i nuovi account: un codice ISO 4217 che LibreFolio conosce, come `EUR`, `USD` o `CHF`. Non impostato: decide l'impostazione **Valuta predefinita**; su una nuova istanza, `EUR`. |
| `LIBREFOLIO_DEFAULT_TIMEZONE` | _non impostato_ | Il fuso orario dell'app, quello in cui vengono letti gli orari dello [scheduler dei dati di mercato](settings/scheduler.md#market-data-scheduler): un nome IANA come `Europe/Rome` o `America/New_York`. Non impostato: decide l'impostazione **Fuso orario**; su una nuova istanza, `UTC`. |
| `LIBREFOLIO_PUBLIC_URL` | _non impostato_ | L'indirizzo con cui i tuoi utenti aprono LibreFolio, con `http://` o `https://`, ad esempio `https://librefolio.example.com`: l'inizio dei link di invito e di reimpostazione della password e dei link nelle email. |
| `LIBREFOLIO_LOGIN_LIMIT` | `on` | Il limite sugli accessi falliti: `on` o `off`, senza distinzione tra maiuscole e minuscole, spazi attorno al valore inclusi. `off` solo per un'istanza di test. Qualsiasi altro valore, `true`, `1` e `yes` inclusi, arresta il server all'avvio. Vedi [Accessi falliti](#login-limit). |

- **`LIBREFOLIO_REGISTRATION`** — nell'app: **Registrazione**, nelle Impostazioni globali. Non impostata: su una nuova
  istanza è **Su invito**, a meno che un amministratore l'abbia cambiata. Impostata: questo valore ha la precedenza e l'impostazione globale non può essere cambiata dall'app.
  Maiuscole/minuscole e spazi attorno al valore non contano. Qualunque sia il valore, il primo account di una nuova istanza può essere
  creato dalla pagina di accesso, con **Registrati qui**, e diventa l'amministratore
  ([Chi può registrarsi](settings/index.md)); con `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio crea invece quell'amministratore
  direttamente ([L'amministratore iniziale](#initial-admin)). `open` mostra inoltre agli amministratori che aprono
  l'app da un indirizzo esterno alla rete locale un avviso che nomina questa variabile
  ([L'avviso sulla registrazione aperta](settings/index.md)).
- **`LIBREFOLIO_MAX_USERS`** — contano gli account attivi, e conta anche ogni invito finché non viene usato, revocato o
  scade, ogni account in attesa della verifica email finché il suo link è valido, e
  l'[amministratore iniziale](#initial-admin) finché attende la sua configurazione; gli account disattivati non contano.
- **`LIBREFOLIO_DEFAULT_LANGUAGE`, `LIBREFOLIO_DEFAULT_CURRENCY`, `LIBREFOLIO_DEFAULT_TIMEZONE`** — nell'app:
  **Lingua predefinita** e **Valuta predefinita** delle [Impostazioni globali](settings/index.md), **Fuso orario** della
  configurazione dello scheduler. La variabile vale finché un amministratore non salva quell'impostazione per la prima volta;
  da quel primo salvataggio ha la precedenza il valore dell'amministratore, anche quando torna al predefinito (inglese, `EUR`,
  `UTC`). Lingua e valuta in ogni caso. Il server stesso lavora sempre in UTC.
- **`LIBREFOLIO_PUBLIC_URL`** — chi la usa:
    - la scheda [Utenti](users/index.md) di Impostazioni › Amministrazione: le finestre di dialogo di invito e di reimpostazione della password compilano
      il loro campo **Indirizzo del server** con l'indirizzo indicato; senza, con l'indirizzo usato dal browser dell'amministratore.
      L'amministratore può cambiarlo, e il browser verifica poi che questo LibreFolio risponda lì;
    - la [riga di comando](users/command_line.md): lo antepone ai link di invito e di reimpostazione della password che
      stampa; senza, stampa solo il percorso (`/invite#token=…`) e aggiungi tu l'indirizzo;
    - le email con un link, senza fallback all'indirizzo del browser: senza, nessuna email di invito,
      nessuna email con il link di reimpostazione della password e nessuna email per password dimenticata
      ([Email](email.md)).

    Un indirizzo che contiene un nome utente o una password viene rifiutato: LibreFolio funziona come se non fosse impostato.

**Valore errato**, due comportamenti:

- **`LIBREFOLIO_REGISTRATION` e `LIBREFOLIO_PUBLIC_URL` non arrestano il server**, a differenza delle
  [opzioni principali](configuration/index.md): LibreFolio sceglie la via sicura e scrive un errore nel log la prima
  volta che ciascun processo del server ha bisogno del valore: `Invalid account configuration`, con la variabile e il suo valore
  in `problem` (un indirizzo che contiene una `@` non viene mostrato: potrebbe contenere un nome utente o una password) e in
  `consequence` ciò che costa finché non lo correggi:

    | Valore errato | Cosa fa LibreFolio | `consequence` nel log |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` diversa dalle tre modalità | La registrazione è chiusa e l'impostazione globale resta bloccata | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` senza `http://` o `https://`, oppure con un nome utente o una password | Ignorata, come se non fosse impostata: la [riga di comando](users/command_line.md) stampa solo il percorso e spiega perché sotto ciascun link; le finestre di dialogo della scheda [Utenti](users/index.md) partono dall'indirizzo del browser; nessuna email con un link e, mentre l'email funziona, anche il log di avvio ha un [avviso](configuration_security/startup_checks.md#startup-checks) ([Email](email.md)) | `links show the bare path until it is fixed` |

- **Le altre cinque arrestano il server all'avvio** con un valore diverso da quelli consentiti nella tabella sopra
  (come fa un valore inutilizzabile dell'[amministratore iniziale](#initial-admin)). L'errore è nell'output della console del server
  (`docker compose logs librefolio` con Docker) e nomina la variabile e il valore:
  `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`,
  `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Correggi il valore, poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

### 📏 Quando l'istanza è piena {: #user-limit }

Quando gli account attivi, gli inviti in sospeso, gli account in attesa della verifica email e un
[amministratore iniziale](#initial-admin) in attesa della sua configurazione raggiungono `LIBREFOLIO_MAX_USERS`:

- nessuno può registrarsi senza un invito, qualunque sia la modalità [Registrazione](settings/index.md);
- un link di invito già inviato funziona ancora: il suo posto è stato contato quando è stato creato;
- gli amministratori non possono creare inviti o riattivare account, tranne dalla
  [riga di comando](users/command_line.md): `user create`, `user invite` e `user activate` stampano un avviso,
  poi procedono. `user activate` non ne stampa nessuno per un account che ha già il suo posto: uno
  in attesa della verifica email finché il suo link è valido, o l'amministratore iniziale in attesa
  della sua configurazione.

Un posto si libera quando un account viene disattivato o eliminato, quando un invito viene revocato o
scade, oppure quando scade il link di un account in attesa della verifica email (vedi
*Verifica email* in [Email](email.md)). Il primo account di una nuova istanza può sempre essere
creato.

### 📉 Quando il piano si riduce {: #user-limit-over }

Se gli account **attivi** superano `LIBREFOLIO_MAX_USERS` — hai abbassato il limite e riavviato, oppure hai
ripristinato un backup con più utenti di quanti il limite consenta — l'istanza è *oltre il limite*. LibreFolio
non elimina nessuno: chiede a un amministratore di scegliere.

- **Chi è interessato**: solo `active > limit`. Con esattamente tanti account attivi quanti il limite, non succede
  nulla. Gli inviti e gli account in attesa della verifica occupano posti ma non avviano mai questo stato.
- **Ciò che vedono tutti gli altri** finché non viene fatta la scelta: un messaggio che un amministratore deve scegliere chi
  mantiene l'accesso. Nessuno tranne un amministratore entra, e gli amministratori non vedono altro che questa
  scelta.
- **Un limite che LibreFolio non riesce a leggere** (`LIBREFOLIO_MAX_USERS=abc`, `0`) non avvia mai questo stato: il server
  non parte finché non correggi il valore, quindi un refuso non può impedire a tutti l'accesso.

**Dove**: nell'app, come amministratore.

1. Accedi. Prima di qualsiasi altra pagina, compare l'elenco degli account attivi: il tuo è selezionato e non può essere
   deselezionato; ogni riga indica quanti broker l'account possiede **da solo** (quei broker restano, ma nessun altro
   può raggiungerli finché l'account non viene riattivato); un contatore mostra quanti account sono scelti rispetto
   a quanti ne consente il limite.
2. Prima di tutto, crea il backup completo: la stessa pagina lo offre, così i dati possono essere portati via prima che qualcuno
   venga disattivato.
3. Scegli chi mantiene l'accesso, poi **Disattiva gli altri e continua**. La pagina indica quanti
   inviti annullerà prima che tu confermi.

   Risultato: gli account non scelti vengono **disattivati**, non eliminati: vengono disconnessi, non possono accedere e
   conservano tutti i loro dati; puoi riattivarne uno quando si libera un posto
   ([Quando l'istanza è piena](#user-limit)). Gli inviti in sospeso vengono annullati, a partire dai più recenti, solo nella misura
   necessaria a liberare i posti per gli account scelti.

Nessun passaggio speciale è necessario dopo un ripristino: gli account ripristinati vengono contati allo stesso modo.

### 🚦 Accessi falliti {: #login-limit }

Quando gli accessi continuano a fallire, LibreFolio smette di controllare le password per un po': nessuno può provare password su
password finché una non funziona. Il limite è attivo a meno che tu non lo disattivi.

| Limite | Oltre il limite |
| --- | --- |
| 10 accessi falliti ogni 15 minuti con lo stesso nome utente o indirizzo email, indipendentemente dal fatto che un account lo possieda | Ogni accesso con quel nome utente o indirizzo email viene rifiutato, password corretta inclusa, finché non sono passati 15 minuti dal fallimento più vecchio. |
| 50 accessi falliti ogni 15 minuti dallo stesso indirizzo, a prescindere dal nome utente o indirizzo email usati; un indirizzo IPv6 viene contato per il suo /64, il blocco che un abbonato di solito possiede. Non vengono contati gli accessi che arrivano attraverso un proxy di cui LibreFolio non si fida, su un indirizzo locale: vedi *Dietro un reverse proxy* sotto | Ogni accesso da quell'indirizzo viene rifiutato, per qualsiasi account, finché non sono passati 15 minuti dal fallimento più vecchio. |

**Cosa vede l'utente**: la pagina di accesso dice *Troppi tentativi di accesso: attendi qualche minuto e riprova.*
L'attesa è al massimo di 15 minuti. La risposta è la stessa che l'account esista o no: il limite non
rivela quali account esistono.

**Cosa conta come fallimento**:

- una password errata, oppure un nome utente o indirizzo email che nessun account ha;
- **una password attuale errata** in **Cambia password**, o quando un utente cambia il proprio indirizzo email nella
  scheda Profilo ([Profilo](../user/settings/profile/index.md)): conta come un accesso fallito con il nome utente
  dell'account, dallo stesso indirizzo. Quindi 10 password attuali errate bloccano anche l'accesso con quel nome utente,
  e gli accessi falliti con il nome utente bloccano quei due controlli: **Cambia password** e la scheda Profilo dicono allora
  *Troppe password errate: attendi qualche minuto e riprova.* Eliminare il proprio account non richiede
  password: non c'è nulla da limitare lì;
- **una password errata in Invia di nuovo il link**: nella pagina di accesso, un account in attesa della verifica
  email riceve **Invia di nuovo il link**, che controlla il nome utente o indirizzo email e la password come fa un
  accesso ([Verifica email](email_flows/verification.md#verification)). Conta come un accesso fallito con ciò
  che è stato digitato, dallo stesso indirizzo; oltre il limite, viene rifiutato prima che la password sia controllata, e la
  pagina indica tra quanti minuti riprovare. La password corretta cancella i fallimenti di ciò che è stato digitato, come fa un
  accesso riuscito. Si applicano comunque i suoi limiti
  ([Limiti delle email di verifica](email_flows/verification_limits.md#verification-limits)).

**Cosa non conta**:

- la password corretta di un account disattivato, o di uno ancora in attesa della verifica email: né un
  fallimento né un successo;
- un accesso che il limite rifiuta: non viene contato e la sua password non viene nemmeno controllata, quindi riprovare non
  allunga l'attesa;
- i link di invito e di reimpostazione della password: i loro token sono lunghi valori casuali che nessuno può indovinare, e un limite
  per indirizzo potrebbe rifiutarli a ogni utente dietro lo stesso router.
  **Password dimenticata?** non chiede alcuna password e ha limiti propri: vedi
  [Password dimenticate](email_flows/forgot_password.md#forgot-password).

**Come vengono contati**:

- **un accesso riuscito** cancella i fallimenti del nome utente o dell'indirizzo email usato, non quelli dell'
  indirizzo da cui è arrivato;
- **il nome utente e l'indirizzo email contano separatamente**, anche per un solo account: chi tenta di indovinare la sua password
  ottiene 10 tentativi con il nome utente e 10 con l'indirizzo email ogni 15 minuti, sempre entro i 50 del
  proprio indirizzo. Le maiuscole da A a Z non contano: `Alice` e `alice` condividono un solo conteggio;
- **conservati in memoria**, da ciascun processo del server: un riavvio dimentica ogni conteggio, il che consente anche a un utente che
  non può aspettare di rientrare subito. Con più processi del server (`./dev.py server --workers N`), ciascuno mantiene i
  propri conteggi, quindi i limiti sono N volte questi; l'immagine Docker ne esegue uno.

**Dietro un reverse proxy**, l'indirizzo che conta è quello del visitatore, come lo legge LibreFolio. Informa LibreFolio
del tuo proxy, elencandolo in `FORWARDED_ALLOW_IPS` o indicando l'header che imposta in
`LIBREFOLIO_CLIENT_IP_HEADER`: dove e come, in [L'indirizzo del visitatore](connection_proxy.md#client-address).
Fino ad allora, LibreFolio vede ogni visitatore con l'indirizzo del proxy, e ciò che accade dipende da dove si trova il
proxy:

| Proxy di cui LibreFolio non si fida | Cosa accade |
| --- | --- |
| Su un **indirizzo locale** (una rete Docker, la tua rete o la tua VPN), come un container proxy davanti all'immagine Docker, la configurazione abituale | LibreFolio esclude gli accessi attraverso di esso dal limite per indirizzo, così che 50 accessi falliti da chiunque non possano causare il rifiuto di ogni accesso. Il limite per nome utente o indirizzo email li conta comunque. Il log contiene un avviso per processo del server, la prima volta che una richiesta attraverso un tale proxy incontra un limite per indirizzo: `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER` |
| Su un **indirizzo pubblico**, come una CDN | Ogni visitatore condivide l'indirizzo del proxy e il suo conteggio: 50 accessi falliti da chiunque rifiutano ogni accesso attraverso il proxy, password corrette incluse, per un massimo di 15 minuti |

**Disattivarlo**, solo per un'istanza di test, i cui test automatizzati accedono di proposito in modo errato:
chiunque può quindi provare password senza pause.

**Dove**: nel `.env` di LibreFolio.

1. Aggiungi la riga (senza distinzione tra maiuscole e minuscole):

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

    Non viene più contato nulla e non viene rifiutato nulla. Ogni avvio registra un
    [avviso](configuration_security/startup_checks.md#startup-checks), con `accounts.login_limit` in `check`:
    `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`.
    Lo stesso controllo, su richiesta, è nella scheda **Sicurezza** di **Impostazioni › Amministrazione**: un avviso,
    conteggiato nel numero sulla scheda, finché il limite non torna attivo («Sicurezza» in
    [Impostazioni globali](settings/index.md)).

3. Per riattivare il limite, rimuovi la variabile o impostala su `on`, poi riavvia: vale dal successivo avvio.
   Qualsiasi altro valore arresta il server all'avvio ([Account e registrazioni](#accounts)).

### 👑 L'amministratore iniziale {: #initial-admin }

LibreFolio può creare da solo l'amministratore di una nuova istanza, al suo primo avvio, per l'indirizzo che
gli fornisci: nessuno può registrarsi prima e prendere il suo posto. È pensato per installazioni realizzate con uno script o Docker
Compose. Senza queste variabili nulla cambia, e il primo account registrato diventa l'amministratore
([Chi può registrarsi](settings/index.md)).

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_ADMIN_EMAIL` | _non impostato_ | L'indirizzo email dell'amministratore. Impostarlo attiva l'amministratore iniziale. |
| `LIBREFOLIO_ADMIN_USERNAME` | `admin` | Il nome utente dell'amministratore: da 3 a 50 caratteri, senza `@`, come alla registrazione. |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | _non impostato_ | Opzionale: il token del link di configurazione, per uno script che consegna il link stesso. Da 32 a 200 caratteri, solo lettere, cifre e `-` `.` `_` `~`, poiché viaggia in un link: l'output di `openssl rand -hex 32`, per esempio. `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` lo legge invece da un file: vedi [Segreti](configuration_secrets/secrets.md#secrets). Non impostato: LibreFolio genera il token. |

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
    2. imposta l'[impostazione globale](settings/index.md) **Registrazione** su **Su invito**; `LIBREFOLIO_REGISTRATION`,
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
          ([Email](email.md)) e `LIBREFOLIO_PUBLIC_URL` impostato. L'email è nella lingua predefinita dell'istanza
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
| `The initial administrator's setup link was withdrawn (cancelled, or its address changed): run ./dev.py user setup-link…` | Il link è stato [annullato](users/waiting.md#cancel-setup) o l'indirizzo dell'amministratore è cambiato |

Quel comando stampa un nuovo link ([Un nuovo link di configurazione](users/command_line.md#setup-link)). Un nuovo valore di
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` fornisce anch'esso un nuovo link, all'avvio successivo.

**Valore inutilizzabile**: **arresta il server all'avvio**, su qualsiasi istanza, compresa quella che ha già account:

- `LIBREFOLIO_ADMIN_USERNAME` o `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` impostati senza `LIBREFOLIO_ADMIN_EMAIL`;
- un'email che non è un indirizzo;
- un nome utente più corto di 3 o più lungo di 50 caratteri, o che contiene una `@`: l'accesso interpreta un nome con
  `@` come indirizzo email, e l'amministratore accede comunque con l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`;
- un token più corto di 32 o più lungo di 200 caratteri, o con un carattere diverso da lettere, cifre e `-` `.` `_`
  `~`, spazio incluso;
- un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` che non può fornire il token
  ([Segreti nei file](configuration_secrets/secrets.md#secret-files)).

L'errore è nell'output della console del server (`docker compose logs librefolio` con Docker): nomina la
variabile, mai il token. Correggi il valore, poi avvia di nuovo.

---

## 🥇 L'ordine dei provider di prezzi nella ricerca {: #provider-order }

Quando crei un asset, la ricerca interroga tutti i provider di prezzi contemporaneamente ed elenca i risultati provider per
provider. Ogni provider dichiara il proprio livello, **premium** (una fonte per cui un'istanza si fa garante, come dati
con licenza) o **community** (il predefinito), e la propria priorità all'interno del livello. I risultati dei provider premium
vengono per primi. Nessuno dei provider forniti con LibreFolio è premium, quindi, senza un provider premium, la ricerca mantiene il suo ordine.

**Dove**: nel `.env` di LibreFolio. Riavvia LibreFolio dopo una modifica: il server riceve le variabili di `.env` quando
si avvia e le applica dalla ricerca successiva.

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` | _non impostato_ | I provider da considerare premium, per codice, separati da virgole, come `yfinance,justetf`: esattamente questi, qualunque cosa dichiarino. Non impostato: ciò che dichiara ciascun provider. |
| `LIBREFOLIO_ASSET_PROVIDERS_ORDER` | _non impostato_ | I provider da elencare per primi, in questo ordine, per codice, separati da virgole; gli altri seguono nell'ordine dichiarato. I provider premium vengono comunque prima degli altri. Non impostato: ciò che dichiara ciascun provider. |

- I codici dei provider forniti con LibreFolio sono `yfinance`, `justetf`, `borsa_italiana`, `coingecko`, `css_scraper`
  e `scheduled_investment`; un provider che aggiungi ha i propri codici. Maiuscole/minuscole e spazi attorno ai codici non
  contano.
- Un codice che nessun provider ha viene ignorato, e il server lo registra una volta.

---

## 🔌 I provider attivi {: #enabled-providers }

Per impostazione predefinita è attivo ogni provider di prezzi, ogni provider di tassi di cambio e ogni arricchitore (una fonte del profilo dell'asset)
fornito con LibreFolio, o aggiunto ad esso.
Un'istanza può mantenerne solo alcuni: gli altri allora non esistono per essa. Non vengono elencati, non vengono cercati, non
vengono offerti quando assegni un provider a un asset o a una rotta dei tassi di cambio, e le loro impostazioni non vengono mostrate. Un
provider che arriva con un aggiornamento resta disattivato finché non lo elenchi.

**Dove**: nel `.env` di LibreFolio. Riavvia LibreFolio dopo una modifica: il server riceve le variabili di `.env` quando
si avvia.

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` | _non impostato_ | I provider di prezzi da mantenere, per codice, separati da virgole, come `yfinance,justetf`. Non impostato: tutti. |
| `LIBREFOLIO_FX_PROVIDERS_ENABLED` | _non impostato_ | I provider di tassi di cambio da mantenere, per codice, separati da virgole, come `ecb,fed`. Non impostato: tutti. I tassi inseriti manualmente (`MANUAL`) restano sempre. |
| `LIBREFOLIO_ENRICHERS_ENABLED` | _non impostato_ | Gli arricchitori da mantenere, le fonti del profilo dell'asset, per codice, separati da virgole, come `justetf`. Non impostato: tutti. Un asset collegato a uno escluso mantiene il suo collegamento e il suo profilo, e non viene più letto da esso. |

- Maiuscole/minuscole e spazi attorno ai codici non contano. Un codice che nessun provider ha viene ignorato, e il server lo registra una volta.
  Un elenco composto solo da tali codici non lascia alcun provider attivo (tranne `MANUAL`): controlla il log dopo una modifica.
- Nulla viene eliminato. Un asset già assegnato a un provider che escludi mantiene la sua assegnazione e i suoi prezzi
  salvati, e non ne riceve di nuovi. A un provider escluso non vengono mai chiesti tassi di cambio: una coppia prende i suoi tassi dalla sua
  rotta successiva, e questi vengono salvati sotto il nome del provider che li ha forniti.
- Le impostazioni condivise da più provider o arricchitori (come una chiave API) scompaiono con l'ultimo che le legge.

---

## 🔎 Opzionale: ricerca web per nuovi asset {: #optional-web-search-for-new-assets }

Quando crei un asset, anche dalla procedura guidata di importazione del broker, e la ricerca propria di un provider non trova nulla,
LibreFolio può trovare la pagina dell'asset con una ricerca web tramite la
libreria [`ddgs`](https://pypi.org/project/ddgs/). È attiva per impostazione predefinita e non viene mai usata per
aggiornamenti dei prezzi.

**Dove**: nel `.env` di LibreFolio: togli il commento a una riga di `.env.example` per cambiarne una. Tutte opzionali. Poi riavvia
LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` | `1` | `0` disattiva la ricerca web; la ricerca propria dei provider continua a funzionare. |
| `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` | `ddgs` | `ddgs` non richiede configurazione. `apikey` è riservato a un servizio di ricerca a pagamento e non restituisce ancora risultati. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` | `wt-wt` | Regione di ricerca. `wt-wt` (mondiale) evita che siti nazionali come Borsa Italiana vengano penalizzati. Esempi: `it-it`, `us-en`. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` | `auto` | Motori che `ddgs` interroga: `auto` li ruota per la copertura più ampia; un elenco come `google,bing,duckduckgo` dà risultati più costanti. |
| `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` | `6` | Limite di tempo di una ricerca, in secondi: almeno `1`. Qualsiasi altro valore equivale al valore predefinito. |
| `LIBREFOLIO_WEB_LINK_FINDER_MAX` | `5` | Numero massimo di link restituiti da una ricerca: un numero intero, almeno `1`. Qualsiasi altro valore equivale al valore predefinito. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | _vuoto_ | Chiave per il motore `apikey`. `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la legge invece da un file: vedi [Segreti](configuration_secrets/secrets.md#secrets). |

??? tip "🔁 I risultati cambiano tra un tentativo e l'altro — quando un asset noto a volte non viene trovato"

    Con `auto`, ogni ricerca può raggiungere motori diversi, quindi la stessa query può andare meglio o peggio
    da un tentativo all'altro. Riprova una volta, oppure imposta
    `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.

---

## 🔗 Correlati

- 📄 **[Configurazione](configuration/index.md)** — Creazione del file `.env`, opzioni principali, parametri impostati dagli strumenti, …
- 📄 **[Configurazione: segreti e impostazioni dei plugin](configuration_secrets/index.md)** — Segreti, impostazioni dei plugin
- 📄 **[Configurazione: controlli e protezioni](configuration_security/index.md)** — Controlli all'avvio, protezioni del browser, arresto del server
