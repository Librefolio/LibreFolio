# 🛠️ Strumenti da riga di comando

`dev.py` esegue le attività amministrative: avvia il server, gestisce utenti e inviti, mantiene il database, esegue il backup dell'istanza. Ogni sezione indica **dove** eseguire il comando e quando è necessario che il server sia fermo.

!!! tip "Dove eseguire i comandi"

    | Installazione | Dove | Forma del comando |
    | --- | --- | --- |
    | **Sull'host** | Terminale sul server, nella cartella di LibreFolio (la radice del progetto), ambiente Pipenv | `pipenv run ./dev.py <command>` — oppure `./dev.py <command>` dopo `pipenv shell` |
    | **Docker, server in esecuzione** | Terminale sull'host, nella cartella di `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, server fermo** | Stesso terminale | `docker compose stop librefolio`, poi `docker compose run --rm librefolio python dev.py <command>` (contenitore usa e getta), poi `docker compose start librefolio` |

    - Nel contenitore `pipenv run` non esiste: l'immagine installa le dipendenze a livello globale.
    - `docker compose exec` esegue il comando come root. Da un checkout dei sorgenti, `./dev.py docker exec <command>` lo esegue invece come l'utente del server ([dettagli](docker_advanced.md#docker-exec)).
    - I comandi `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` e `backup pending` funzionano nell'immagine ([Backup con Docker](cli_backup/docker.md#backup-docker)). `db upgrade` e `db downgrade` richiedono che il server sia fermo, quindi serve la terza forma ([Applicare le migrazioni](#apply-migrations)). I comandi di sviluppo come `test` non fanno parte dell'immagine.

!!! info "📚 Questa guida è su più pagine"

    Oltre a questa pagina: [Strumenti di amministrazione CLI: backup](cli_backup/index.md).

---

## 🖥️ Avviare il server {: #start-the-server }

**Sull'host**, nel terminale del server, cartella di LibreFolio. In Docker il server è il processo principale del contenitore: `docker compose up -d` lo avvia.

```bash
# Avvio standard, un worker
pipenv run ./dev.py server

# Dimensiona i worker in base alle CPU (`auto` e `0` fanno lo stesso)
pipenv run ./dev.py server --workers auto

# Oppure imposta il numero di worker
pipenv run ./dev.py server --workers 4

# Ascolta su un'altra porta (predefinita: PORT da .env, altrimenti 6040)
pipenv run ./dev.py server --port 8080

# Termina qualunque processo che occupi già la porta, poi avvia
pipenv run ./dev.py server --force
```

Il server risponde sulla porta scelta (`PORT` da `.env`, altrimenti 6040).

- 🧮 Più worker servono più richieste contemporaneamente: usali su qualsiasi macchina con più di una CPU. `auto` avvia $\max(1,\ 2\,(n-1))$ worker su $n$ CPU.
- ⏳ Al primo avvio, o quando non sono aggiornati, il server compila l'interfaccia web e questa documentazione: servono alcuni minuti. Se l'interfaccia non viene compilata, il server non si avvia.
- 🔑 Un riavvio disconnette tutti, a meno che `JWT_SECRET` non sia impostato in `.env` ([Configurazione](configuration.md)).
- ⏹️ Ctrl+C ferma il server in modo pulito: `dev.py` gli concede il [tempo di arresto](configuration_security.md#shutdown) più 2 secondi (10 secondi per impostazione predefinita), poi lo termina; un secondo Ctrl+C lo termina subito. Un SIGTERM inviato al solo `dev.py`, per esempio da un supervisore di processi, fa scattare la stessa attesa: `dev.py` lo inoltra al server.

??? note "⚙️ Altre opzioni del server — raramente necessarie"

    | Opzione | Cosa fa |
    | --- | --- |
    | `--host HOST` | Indirizzo su cui ascoltare (predefinito: `HOST` dall'ambiente o da `.env`, altrimenti `0.0.0.0`) |
    | `--data-dir PATH` | Un'altra directory dati per questa esecuzione, al posto di `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Avvia senza le sincronizzazioni pianificate di prezzi e tassi di cambio |
    | `--rebuild`, `-r` | Ricompila l'interfaccia web anche quando sembra aggiornata |
    | `--debug`, `-d` | Log `DEBUG`, una build di debug dell'interfaccia web e le pagine di documentazione dell'API (`/api/v1/docs`, `/api/v1/redoc`), altrimenti disattivati |

    Forme brevi: `-w` per `--workers`, `-p` per `--port`, `-f` per `--force`. `--test`, `--coverage` e `--no-reload` sono opzioni di sviluppo: `pipenv run ./dev.py server --help` le elenca tutte.

---

## 👤 Gestire gli utenti

**Sull'host** o **in Docker con il server in esecuzione** (prima o seconda forma della tabella sopra): questi comandi scrivono direttamente nel database, quindi funzionano anche mentre il server è in esecuzione.

Nell'app, gli amministratori gestiscono account e inviti in **Impostazioni › Amministrazione › Utenti** ([Utenti e inviti](users.md)). La riga di comando serve per un server senza browser, o per superare il [limite utenti](configuration_accounts.md#user-limit).

### ➕ Creare ed elencare utenti

```bash
# Crea un account amministratore
pipenv run ./dev.py user create <username> <email> <password>

# Crea un account normale
pipenv run ./dev.py user create <username> <email> <password> --role user

# Elenca tutti gli utenti: ID, nome utente, email, attivo, amministratore
pipenv run ./dev.py user list
```

`user list` stampa, per ogni account: ID, nome utente, email, attivo, amministratore.

- 👑 `user create` crea un **amministratore**; con `--role user`, un account normale. Le persone possono anche registrarsi da sole: **Registrati qui** nella pagina di accesso mentre la **Registrazione** è **Aperta** (su una nuova istanza, anche finché non esiste il primo account), oppure con un [link di invito](#invite) ([Chi può registrarsi](settings.md#registration)).
- 🔒 Password: stesse regole dell'app e dell'API. Almeno 8 caratteri, con una lettera maiuscola, una minuscola, una cifra e un simbolo. Contano lettere e cifre di qualsiasi alfabeto (`É`, `é`); un simbolo è qualsiasi carattere che non sia una lettera, un numero o uno spazio (`!`, `_`, `€`). Una password non valida non cambia nulla: il comando stampa `Password does not meet security requirements:` e una riga per ogni regola non rispettata, a partire dal codice della regola (`digit: the password must contain a digit`), poi esce con `1`.
- 🔤 Nome utente: da 3 a 50 caratteri, senza `@` (all'accesso, qualsiasi cosa contenga `@` viene letta come indirizzo email). Spazi, lettere accentate, `.`, `_`, `-`, `+` vanno bene. Errori, ciascuno con uscita `1` e senza cambiare nulla: `A username cannot contain @: the sign-in reads it as an email address`; `A username must be 3 to 50 characters long`; `Username already taken`; `Email already registered` se un altro account ha quell'indirizzo, o l'indirizzo è il nome utente di un altro account ([`user set-email`](#set-email)), indipendentemente dalle maiuscole.
- 📏 Al [limite utenti](configuration_accounts.md#user-limit), `user create` avvisa `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, poi crea l'account: la riga di comando è il modo per superare il limite.

### ✉️ Invitare qualcuno {: #invite }

```bash
# Un link di invito per un account normale
pipenv run ./dev.py user invite

# Un invito per un amministratore, con una nota su a chi è destinato
pipenv run ./dev.py user invite --admin --email anna@example.com
```

Il comando stampa un link che funziona una sola volta, per 7 giorni: invialo alla persona, che lo apre e crea il proprio account con il nome utente, l'email e la password che sceglie ([cosa vede](../user/getting-started.md#invitation-link)).

- 👑 `--admin`: il nuovo account è un amministratore; senza, è un account normale.
- ✉️ `--email`: solo una nota su a chi è destinato l'invito; la persona può registrarsi con un altro indirizzo.
- 🌐 Con [`LIBREFOLIO_PUBLIC_URL`](configuration_accounts.md#accounts) impostata, il link è completo (`https://librefolio.example.com/invite#token=…`). Senza, il comando stampa solo il percorso, `/invite#token=…`, e ricorda di anteporvi l'indirizzo del server (`http://192.168.1.10:6040`). Se la variabile è impostata ma non è un indirizzo `http://` o `https://`, il promemoria dice `LIBREFOLIO_PUBLIC_URL is not valid (…)`, con il motivo. Questo vale per ogni link di questa pagina.
- 🔒 La parte segreta viene dopo `#`: i browser non la inviano mai al server, quindi non finisce nei log del server o del proxy. Invia il link per intero.
- 🚪 Gli inviti funzionano con la **Registrazione** **Aperta** o **Su invito**. Con **Chiusa**, il comando si ferma con `Registration is disabled: invitations cannot be created` ed esce con `1`; anche i link già inviati non funzionano.
- 📏 Un invito occupa un posto del [limite utenti](configuration_accounts.md#user-limit) finché non viene usato o revocato, o finché non scade. Al limite, il comando avvisa, poi crea comunque l'invito.
- ⏳ Nessun comando annulla un invito: un link che nessuno ha usato scade dopo 7 giorni. Prima, **Revoca** nella scheda [Utenti](users.md#account-links), oppure tramite l'API: `GET /api/v1/users/account-links` elenca ogni link di account con il suo stato, `DELETE /api/v1/users/account-links/<id>` ne revoca uno aperto.

### 🔑 Reimpostare una password o bloccare un account {: #reset-a-password-or-lock-an-account }

```bash
# Imposta una nuova password (stesse regole di sopra)
pipenv run ./dev.py user reset <username> <new_password>

# Blocca un account, poi fallo rientrare
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` cambia subito la password; `deactivate` rifiuta l'account dalla sua richiesta successiva.

- ⏱️ `reset` chiude le sessioni aperte: ogni dispositivo viene disconnesso alla sua richiesta successiva. Per escludere qualcuno in modo definitivo, `deactivate`: riattivare l'account non riporta in vita le sue vecchie sessioni.
- 🔗 `reset` annulla anche qualsiasi [link di reimpostazione](#reset-link) ancora aperto per l'account, chiunque lo abbia creato.
- 👑 `deactivate` rifiuta l'ultimo amministratore attivo: `User '<username>' is the last active administrator: promote or activate another administrator first`, uscita `1`.
- 📏 Al [limite utenti](configuration_accounts.md#user-limit), `activate` di un account disattivato avvisa `… the command line reactivates the account anyway`, poi lo riattiva. Nessun avviso per un account che occupa già il suo posto: uno in attesa della sua email con un link attivo, o l'amministratore iniziale in attesa del suo link di configurazione.
- 📬 Con la verifica email attiva, `activate` fa entrare subito un account in attesa della sua email e `deactivate` termina l'attesa: in entrambi i casi i suoi link di verifica smettono di funzionare (*Verifica email* in [Email](email.md)).
- 🏁 Sull'[amministratore iniziale](configuration_accounts.md#initial-admin) ancora in attesa del suo link di configurazione, `reset` e `activate` lo configurano senza il link e terminano l'attesa in modo definitivo: i suoi link di configurazione vengono invalidati, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, e né [`user setup-link`](#setup-link) né un nuovo `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` gliene danno un altro. `activate` da solo lascia un account attivo di cui nessuno conosce la password, finché `reset` o un [link di reimpostazione](#reset-link) non gliene dà una; `reset` da solo lo lascia inattivo, finché non intervieni con `activate`.
- 🚫 Su quello stesso amministratore in attesa, `deactivate` non configura nulla: annulla il link di configurazione, come fa **Annulla link di configurazione** in [Utenti e inviti](users.md#cancel-setup). Stampa `✅ User '<username>' deactivated`; ogni link di configurazione dell'account viene invalidato, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, e l'account resta in attesa: [`user setup-link`](#setup-link) gliene dà uno nuovo, e così fa un **nuovo** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` al successivo avvio. Lo stesso token, a un riavvio, non lo fa: l'istanza lo ha già visto.
- 💬 La schermata **Password dimenticata?** dell'app mostra questo comando per entrambe le installazioni: per Docker la riga `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (quella di [`docker exec`](docker_advanced.md#docker-exec), eseguita come l'utente del server, non come root); per l'host `./dev.py user reset …`, dopo `pipenv shell` o con `pipenv run` davanti. Quando l'istanza può inviare per email un link di reimpostazione, la schermata mostra solo il modulo email, senza i comandi ([Password dimenticate](email_flows.md#forgot-password)).

### 🔗 Inviare un link di reimpostazione password {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

Il comando stampa un link: la persona lo apre e sceglie da sola la nuova password, invece di ricevere quella scelta da te con `user reset` ([cosa vede](../user/getting-started.md#password-reset-link)).

- ⏱️ Il link funziona una sola volta, per 30 minuti. Un nuovo link per lo stesso account annulla quelli precedenti; un cambio della password o dell'email dell'account — nel Profilo dell'utente, oppure con `user reset` o `user set-email` — li annulla tutti.
- 🚪 Una volta impostata la nuova password, ogni dispositivo connesso viene disconnesso, come con `user reset`. Creare il link non disconnette nessuno.
- 🌐 Con `LIBREFOLIO_PUBLIC_URL` il link è completo; senza, si ottiene solo il percorso (`/reset-password#token=…`), come per gli [inviti](#invite).

### 🔁 Un nuovo link di configurazione per l'amministratore iniziale {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

Il comando stampa un nuovo link di configurazione per l'amministratore creato da `LIBREFOLIO_ADMIN_EMAIL` al primo avvio ([L'amministratore iniziale](configuration_accounts.md#initial-admin)), purché nessuno abbia usato il proprio: la persona lo apre, sceglie la password e viene connessa. Usalo quando il link è scaduto, è andato perso o è stato annullato.

- ⏱️ Il link funziona una sola volta, per 72 ore. I link di configurazione precedenti vengono invalidati, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Dopo un annullamento — **Annulla link di configurazione** in [Utenti e inviti](users.md#cancel-setup), o `user deactivate` sull'amministratore in attesa — l'amministratore è ancora in attesa: questo comando gliene dà uno nuovo.
- 📮 Dopo un nuovo indirizzo per l'amministratore in attesa — `LIBREFOLIO_ADMIN_EMAIL` cambiata prima di un riavvio, oppure [`user set-email`](#set-email) — i suoi link, inviati al vecchio indirizzo, vengono invalidati: questo comando gliene dà uno per quello nuovo. Lo stesso indirizzo scritto con maiuscole diverse per le lettere A-Z non cambia nulla: il link continua a funzionare.
- 🔚 Configurato in un altro modo — `user activate`, o una password da `user reset` o da un [link di reimpostazione](#reset-link) — l'amministratore non è più in attesa: i suoi link vengono invalidati per sempre e il comando si ferma con l'errore qui sotto.
- 🌐 Con `LIBREFOLIO_PUBLIC_URL` il link è completo; senza, si ottiene solo il percorso (`/setup#token=…`), come per gli [inviti](#invite).
- 📧 Il comando stampa solo il link: non invia nessuna email.
- ❌ Senza un amministratore in attesa, il comando si ferma con `No administrator account is waiting for its setup link` ed esce con `1`. Lo stesso se l'amministratore completa la configurazione mentre il comando è in esecuzione: il comando controlla di nuovo poco prima di emettere il link e non ne dà nessuno a un account già configurato.

### 📧 Cambiare l'indirizzo email di un account {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

Lo stesso cambiamento di una nuova email nel [Profilo](../user/settings/profile.md#email-change) dell'utente, senza la sua password: per chi non può cambiare da solo il proprio indirizzo, o per separare due account che ne condividono uno ([sotto](#email-case-conflict)).

- 🔤 Un indirizzo appartiene a un solo account, indipendentemente dalle maiuscole: `Anna@example.com` e `anna@example.com` sono lo stesso indirizzo. Solo le lettere A-Z vengono confrontate così, non quelle accentate: `Émile@example.com` e `émile@example.com` sono due indirizzi diversi.
- 🚪 Un nuovo indirizzo disconnette l'account da ogni dispositivo, annulla ogni link di reimpostazione password e ogni link di cambio email in sospeso, e viene registrato come non verificato; l'account può comunque accedere. Non tocca la password. Lo stesso indirizzo scritto con maiuscole diverse cambia solo il modo in cui è scritto: nessuno viene disconnesso e resta verificato.
- 👑 Sull'amministratore iniziale ancora in attesa del suo link di configurazione, il nuovo indirizzo invalida anche quel link: l'account resta in attesa, e [`user setup-link`](#setup-link) gliene dà uno nuovo. Finché `LIBREFOLIO_ADMIN_EMAIL` è impostata, ogni avvio del server ridà all'account in attesa quell'indirizzo: cambia anche la variabile, altrimenti il prossimo avvio riporta il vecchio indirizzo e invalida anche il nuovo link.
- ❌ Il comando viene rifiutato, con uscita `1` e senza cambiare nulla: un indirizzo che un altro account ha già, indipendentemente dalle maiuscole (`Email already registered`); un indirizzo che è il nome utente di un altro account, indipendentemente dalle maiuscole (stesso errore: un account creato da una versione precedente può avere una `@` nel nome utente, [Nomi utente con una @](users.md#usernames-with-at), e se quel nome è diventato l'indirizzo di qualcuno, l'accesso, che legge prima un indirizzo, non troverebbe più quell'account); un indirizzo non valido (`Not an email address`); un nome utente sconosciuto (`User '<username>' not found`). Il nome utente dell'account stesso non è un ostacolo: può diventare il suo indirizzo.

### 🗝️ Restituire un'istanza gestita al suo proprietario {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Per un'istanza `managed` il cui indirizzo del proprietario è stato confermato per errore, o di cui qualcuno si è impossessato: l'account `<username>` diventa il proprietario, con l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`. È lo stesso trattamento che un ripristino riserva all'account del proprietario.

- 👑 L'account assume l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`, diventa un amministratore attivo e l'unico proprietario: il contrassegno di proprietario di qualsiasi altro account viene rimosso.
- 🔑 La sua password smette di funzionare e le sue sessioni terminano; ogni link dell'account viene annullato, compresi i [link di reimpostazione](#reset-link).
- 📧 Un link di reimpostazione password viene inviato per email a quell'indirizzo: il proprietario lo apre e sceglie una password. Il comando non stampa mai il link. Se l'email non può partire, il link si trova solo nell'avviso *Password-reset link for the instance owner* che il comando scrive nel suo terminale; passalo al proprietario, oppure stampane un altro con [`user reset-link`](#reset-link).
- ❌ Il comando viene rifiutato, con uscita `1` e senza cambiare nulla: un'istanza che non è `managed` (`This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`); `LIBREFOLIO_ADMIN_EMAIL` non impostata (`LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`); un nome utente sconosciuto (`User '<username>' not found`); un altro account che ha già quell'indirizzo, o lo ha come nome utente (`Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`): liberalo prima con [`user set-email`](#set-email).

### 👑 Concedere o revocare i diritti di amministratore

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Una retrocessione disconnette l'account da ogni dispositivo.

- 👑 `demote` rifiuta l'ultimo amministratore attivo: `User '<username>' is the last active administrator: promote another user first`, uscita `1`.
- 🏁 `demote` rifiuta anche l'[amministratore iniziale](configuration_accounts.md#initial-admin) ancora in attesa del suo link di configurazione, che fino a quel momento mantiene il suo ruolo: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, uscita `1`, senza cambiare nulla. Per annullare il suo link: `user deactivate` ([sopra](#reset-a-password-or-lock-an-account)). Per rimuovere l'account: eliminalo in [Utenti e inviti](users.md#delete), senza prima revocare il ruolo. La riga di comando non elimina nessun account.

### 🧭 Riavviare le guide di un utente {: #reset-onboarding }

```bash
# Ogni guida, compresa la configurazione iniziale
pipenv run ./dev.py user reset-onboarding <username>

# Una sola guida
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La prossima volta che l'utente apre LibreFolio, la configurazione iniziale e le guide ricominciano, come alla sua prima visita; i dati e le preferenze dell'utente restano. `--flow` riavvia una sola guida: `pipenv run ./dev.py user reset-onboarding --help` elenca i nomi (`welcome`, `intro_tour`, `import_guide`…).

---

## 🗄️ Mantenere il database

### ⬆️ Applicare le migrazioni {: #apply-migrations }

Ogni avvio del server applica da solo le migrazioni in sospeso: raramente è necessario farlo a mano.

**Sull'host**, nel terminale del server, cartella di LibreFolio, **con il server fermo**: `db upgrade` rifiuta di essere eseguito mentre il server risponde sulla porta configurata. `db current`, `db check` e `db currencies` non cambiano nulla e funzionano anche con il server attivo.

```bash
# Applica le migrazioni in sospeso
pipenv run ./dev.py db upgrade

# Mostra la migrazione a cui si trova il database
pipenv run ./dev.py db current

# Cerca i vincoli CHECK mancanti: non cambia nulla, esce con 1 se ce ne sono
pipenv run ./dev.py db check

# Controlla il file alla ricerca di danni, come un ripristino controlla un archivio (integrità, chiavi esterne,
# testo non UTF-8, migrazione): sola lettura, esce con 1 se trova qualcosa
pipenv run ./dev.py db check --integrity

# Elenca i codici valuta che non sono codici ISO: non cambia nulla, esce con 1 se ce ne sono
pipenv run ./dev.py db currencies

# Aggiorna e controlla un altro file di database, ad esempio una copia
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` porta il database all'ultima migrazione; `db current` stampa quella a cui si trova.

- 📄 Senza un percorso, i comandi usano il database configurato. Un percorso indica un altro file SQLite: uno relativo parte dalla radice del progetto, qualunque sia la cartella da cui esegui il comando. Il file deve esistere, tranne per `db upgrade`, che lo crea (cartella compresa) e lo porta aggiornato.
- 🐳 **In Docker**, il percorso è all'interno del contenitore: `LibreFolio-data/` è `/app/backend/data/prod-docker`, il database è `sqlite/app.db` al suo interno. `db current`, `db check` e `db currencies`: server in esecuzione, `docker compose exec librefolio python dev.py db current <path>`. `db upgrade` e `db downgrade`: server fermo (`docker compose stop librefolio`), poi un contenitore usa e getta, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([dettagli](docker_advanced.md#docker-exec)).

### 🔤 Due account con lo stesso indirizzo email {: #email-case-conflict }

Un indirizzo email appartiene a un solo account, indipendentemente dalle maiuscole. Se il database di una versione precedente ha due account con indirizzi che differiscono solo per le maiuscole (`Anna@example.com` e `anna@example.com`), l'aggiornamento si ferma alla migrazione che controlla questo e il server non si avvia. Le migrazioni precedenti restano applicate, nessun account viene modificato, il prossimo avvio riparte da lì. Il log (o l'output di `db upgrade`) indica gli account per id e nome utente, mai per indirizzo; un `;` separa un gruppo dal successivo:

```text
Email addresses must be unique regardless of case (release 1.3), and these accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'. Give all but one account of each group another address with …
```

LibreFolio non unisce mai due account: assegna un altro indirizzo a tutti gli account di ogni gruppo tranne uno, poi avvia di nuovo LibreFolio.

=== "Sull'host"

    Nel terminale del server, cartella di LibreFolio:

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    Nella cartella di `docker-compose.yml`. Il server è il processo principale del contenitore, quindi il contenitore non resta attivo e `docker compose exec` non serve: usa un contenitore usa e getta.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```

### 🩹 Correzioni post-migrazione {: #post-migration-fixes }

Subito dopo le migrazioni, ogni avvio esegue le **correzioni post-migrazione**: riparazioni che una migrazione non può fare. Di solito non c'è nulla da fare. Nel log (l'output del server, salvato anche in `logs/`) potresti leggere:

| Riga di log | Significato |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | È stata eseguita una riparazione. Su un database grande quell'avvio è più lento, una volta sola. |
| ⚠️ `Post-migration fix failed` | Database lasciato com'era, server avviato normalmente. L'avviso riporta l'errore e la copia del database conservata accanto all'originale finché non la elimini (`app.db.pre-autoincrement-20261008T101500Z.bak`). La correzione viene ritentata al prossimo avvio. |
| 🩺 `Post-migration fixes skipped` | Non è stato possibile creare la copia, oppure il database non supera il controllo di integrità di SQLite. Nulla è cambiato. |
| 🔗 `Foreign key violations already in the database, left as they are` | Il database contiene riferimenti a righe che non esistono più, elencati nell'avviso. Le correzioni li lasciano come sono e vengono comunque eseguite: una correzione fallisce solo su un riferimento rotto che aggiungerebbe essa stessa. |

Il file vuoto `app.db.post-migration.lock`, accanto al database, fa alternare le esecuzioni quando più worker si avviano insieme: lascialo al suo posto.

Le correzioni:

- **`autoincrement`**: l'id di un utente, broker, asset, transazione, percorso di conversione FX o evento di asset eliminato non viene mai più riassegnato. Durante la conversione, elimina le cartelle dei report dei broker che non esistono più, così che un nuovo broker non le erediti.
- **`orphan_pair_halves`**, una volta: ripara i trasferimenti che l'eliminazione di un broker ha lasciato senza la loro altra metà sui broker rimanenti.
    - 📈 Titoli ricevuti dal broker eliminato → posizione di apertura al costo del trasferimento, dalla data del trasferimento. Il capitale di quel broker li conta a quel costo, non al loro valore di mercato all'arrivo, quindi la sua plusvalenza include anche quella maturata prima del trasferimento. Senza un costo registrato restano senza, e l'app segnala un'acquisizione senza valore di acquisto: inserisci il costo nella transazione.
    - 💶 Giroconti con il broker eliminato → depositi o prelievi: capitale e plusvalenza non cambiano.
    - 📤 Titoli inviati **al** broker eliminato: subito dopo le correzioni, allo stesso avvio, ogni trasferimento diventa una rettifica che toglie i titoli dal broker mittente, senza un valore: scende solo la quantità, e il costo di carico viene conteggiato come minusvalenza realizzata su quel broker. Una riga di log per ciascuno (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Se il database non supera il controllo rapido di SQLite, restano com'erano (`Lone transfer legs left as they are: the database failed its quick check`). Se l'intero passaggio fallisce (`Lone transfer legs could not be converted; starting normally`), nulla viene modificato e il server si avvia comunque.
- **`event_types`**, una volta: ripara gli eventi degli asset con un tipo che LibreFolio non conosce, come `dividend` o `dividendo` scritti a mano in un CSV. Finora un evento di questo tipo faceva fallire il caricamento dell'intero elenco degli eventi dell'asset, quindi non ne veniva mostrato nessuno.
    - ✅ Un tipo che differisce solo per maiuscole/minuscole o spazi (`dividend`, ` Split `) viene corretto.
    - 🗑️ Un evento il cui tipo è ancora sconosciuto viene eliminato. Una transazione collegata resta, senza il suo evento: ricollegala all'evento giusto se ti serve.

??? tip "⌨️ Eseguire le correzioni a mano — per visualizzarle in anteprima o ritentare una fallita"

    **Sull'host**, nel terminale del server, cartella di LibreFolio, **con il server fermo** (lo script non lo controlla). In Docker: [Correzioni post-migrazione con il server fermo](docker_advanced.md#post-migration-fixes).

    ```bash
    # Anteprima: segnala cosa verrebbe corretto, non cambia nulla
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Applica le correzioni
    pipenv run python -m backend.app.db.post_migration
    ```

    Lo script stampa ogni correzione come `clean` (nulla da fare), `would_apply` (dry run), `applied` o `failed`, con le cartelle dei broker orfani, una copia conservata e qualsiasi errore, poi una riga per ogni trasferimento di titoli inviati a un broker eliminato (`Lone transfer leg …`); esce con `1` quando qualcosa è fallito. `--db PATH` e `--data-dir PATH` lo indirizzano a un altro database o a un'altra directory dati.

    Per vedere cosa farà `orphan_pair_halves` sul tuo database, esegui `--dry-run` prima del primo avvio della nuova versione: stampa `Fix orphan_pair_halves: would_apply` quando c'è qualcosa da riparare, e un avviso elenca le transazioni per id, raggruppate per conversione (`TRANSFER->ADJUSTMENT`), con quelle che resteranno senza un costo e i trasferimenti di titoli inviati a un broker eliminato; questi ricevono una riga per ciascuno dopo le correzioni (`would become an ADJUSTMENT-out without a value`). Lo script stampa sulla console ciò che il server scriverebbe nel log: l'avviso e, in un'esecuzione reale, una riga per ogni transazione modificata (con `LOG_LEVEL` a `INFO`, il valore predefinito). Non scrive nessun file di log: conserva il suo output se vuoi una traccia della riparazione.

🔗 Come funzionano le correzioni all'interno: [Schema del database — Correzioni post-migrazione](../developer/architecture/database/post_migration.md#post-migration-fixes).

### 💱 Codici valuta che non sono codici ISO {: #currency-codes }

LibreFolio salva una valuta solo come codice alfabetico ISO 4217 (`EUR`, `USD`). Un database di una versione precedente può contenere anche un nome o un codice numerico, salvato così come scritto: `Euro`, `978`. Un valore del genere si legge ancora, ma una modifica che risalva la sua riga viene rifiutata finché il codice non è corretto, e i suoi importi non vengono sommati con quelli del codice ISO: `978` e `EUR` formano due saldi. Un backup ripristinato può riportare indietro tali valori.

Poco dopo ogni avvio, il log avvisa quando il database ne contiene alcuni; LibreFolio non li cambia da solo:

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**Sull'host** o **in Docker con il server in esecuzione** (`docker compose exec librefolio python dev.py db currencies`):

```bash
# Dove è memorizzato ogni valore, quante righe lo contengono e il codice ISO che rappresenta
pipenv run ./dev.py db currencies

# Un altro file di database, ad esempio una copia
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

Il comando elenca i valori senza cambiare nulla.

- 🔎 Ogni riga indica il punto (`transactions.currency`, `assets.currency`, i passaggi di un percorso FX, le impostazioni di un provider, la valuta di base di un utente…), il valore, quante righe lo contengono e il codice ISO che rappresenta: `978` è `EUR`, `US DOLLAR` è `USD`.
- ➖ Un trattino: nessun codice univoco. Un nome condiviso da due valute (`Bolívar Soberano`: `VED` o `VES`), un valore che non è una valuta, o un codice che conta centesimi anziché unità (`GBX`, `ZAC`, `ILA`), che non va mai semplicemente rinominato.
- 🔤 Viene elencato anche un codice in minuscolo o con spazi (`eur`): la valuta giusta, in una forma che i confronti esatti non trovano.
- 🧱 Un valore salvato come byte grezzi o come testo non UTF-8 valido, che solo un database danneggiato o fatto a mano contiene, appare nella notazione di SQLite (`X'455552'`) con un trattino: non è mai un codice.
- 🚦 Uscita `0` quando ogni codice è ISO, `1` quando ne elenca alcuni, `2` quando non riesce a leggere il database.

### 🔧 Aggiungere le impostazioni globali mancanti

**Sull'host** o **in Docker con il server in esecuzione**:

```bash
pipenv run ./dev.py user init-settings
```

Aggiunge le [Impostazioni globali](settings.md) mancanti con i loro valori predefiniti, come fa ogni avvio, ma senza avviare il server; non cambia mai un valore già impostato.

### 🧹 Reimpostare il database

**Sull'host**, nel terminale del server, cartella di LibreFolio, **con il server fermo**:

```bash
pipenv run ./dev.py db create-clean
```

!!! warning "Tutti i dati andranno persi"

    `db create-clean` elimina il database e ne crea uno vuoto. Come `db upgrade`, rifiuta di essere eseguito mentre il server è attivo. I file caricati e i report dei broker restano sul disco: [Inizializzazione e reimpostazione del database](host_installation.md#database-reset).

---

## 📋 Albero completo dei comandi

```bash
# Ogni comando, per categoria
pipenv run ./dev.py --help

# Le opzioni di un comando
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Comandi per sviluppatori e documentazione"

    - **Frontend**: `pipenv run ./dev.py front build`, `front dev`, `front check` — [Sviluppo frontend](../developer/frontend/index.md)
    - **Test**: `pipenv run ./dev.py test all` — [Guida ai test](../developer/test-walkthrough/index.md)
    - **Client API**: `pipenv run ./dev.py api sync` — [Panoramica API](../developer/api/overview.md)
    - **i18n**: `pipenv run ./dev.py i18n audit` — [Internazionalizzazione](../developer/frontend/i18n/index.md)
    - **Documentazione**: `pipenv run ./dev.py mkdocs deploy` pubblica questa documentazione su GitHub Pages; `pipenv run ./dev.py mkdocs gallery` rigenera gli screenshot con Playwright su un server di test (`--no-populate` mantiene i dati di test attuali).

    Il kit completo per sviluppatori: [Guida al flusso di lavoro per sviluppatori](../developer/dev_workflow.md).

---

## 🔗 Correlati

- 📄 **[Strumenti di amministrazione CLI: backup](cli_backup/index.md)** — Eseguire il backup dell'istanza
