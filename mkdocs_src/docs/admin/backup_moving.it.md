# 🏠 Backup: spostamento e risoluzione dei problemi

Questa pagina della guida ai backup copre lo **spostamento** di LibreFolio da un'installazione a un'altra (da un hosting a un server tuo, o il contrario) e cosa fare **quando qualcosa va storto** con un backup o un ripristino.

Il resto della guida inizia da [Backup, ripristino e spostamento dell'istanza](backup_restore/index.md).

---

## 🏠 Porta LibreFolio a casa {: #bring-home }

Un archivio sposta il tuo LibreFolio da un'installazione a un'altra. Due vie:

| Via | Quando | Dove |
| --- | --- | --- |
| <span class="lf-recommended"></span>**Ripristino** (consigliato) | Il ripristino controlla l'archivio su una copia prima che qualcosa cambi; con Docker prende un backup protetto (`.lfbk`) così com'è | Impostazioni › Amministrazione › Backup, o `backup restore` ([Ripristino su questa installazione](backup_restore/index.md#restore)) |
| **A mano** | La cartella dati della destinazione è vuota, o non esiste ancora: decomprimi lo zip lì prima del primo avvio | Terminale del server di destinazione, [qui sotto](#by-hand) |

In entrambi i casi la destinazione esegue la stessa versione di LibreFolio o una più recente ([Mai all'indietro](#never-backwards)).

### ✋ A mano: decomprimi prima del primo avvio {: #by-hand }

Da sapere prima di iniziare:

- 🔎 **Nulla controlla prima l'archivio.** Un archivio danneggiato, o di un LibreFolio più recente, si manifesta quando l'avvio fallisce, e alcuni danni solo più tardi, quando una pagina legge i dati che tocca. Un ripristino lo controlla su una copia prima che qualcosa cambi.
- 🧪 Per controllarlo prima di decomprimerlo, usa un'installazione di LibreFolio **già in esecuzione**: [`backup inspect <archive>`](cli_backup/inspect.md#check-an-archive) confronta ogni file con il manifest e, per uno zip, non scrive nulla.
- 🧪 [`backup restore <archive> --dry-run`](cli_backup/dry_run.md#backup-restore-dry-run) esegue l'intero controllo di un ripristino, su una copia, nella cartella dati di quell'installazione: non puntarlo mai alla cartella vuota che stai per riempire.
- 📖 I passaggi per qualsiasi installazione, inclusa quella host: [Usare un archivio su un'altra installazione](cli_backup/other_installation.md#use-an-archive-on-another-installation).

I passi, con Docker Compose:

1. **Server di origine — Impostazioni › Amministrazione › Backup, o terminale.** Crea un backup e portalo sul server di destinazione ([Creare un backup](backup_restore/index.md#create)). Se è un backup in chiaro, porta anche la cartella `secrets/` della sua cartella dati: l'archivio non la contiene.

    Risultato: l'archivio (`.zip` o `.lfbk`) è sul server di destinazione.

2. **Server di destinazione — terminale, cartella di `docker-compose.yml`.** La cartella dati `LibreFolio-data` deve essere vuota, o non esistere ancora. Se LibreFolio è già stato avviato su di essa, fermalo (`docker compose down`) e sposta prima `LibreFolio-data` da parte.

    Risultato: nessun altro dato si mescola con quello dell'archivio.

3. **Solo per un backup protetto (`.lfbk`) — terminale di un'installazione in cui è disponibile la riga di comando di LibreFolio.** Un `.lfbk` non è uno zip: trasformalo nel suo zip con `backup decrypt`.

    ```bash
    # Host installation
    pipenv run ./dev.py backup decrypt librefolio-backup-20261015-121500.lfbk -o librefolio-backup-20261015-121500.zip

    # Docker, in a running LibreFolio container: the paths inside it, and the zip where the container's user can write
    docker compose exec librefolio python dev.py backup decrypt /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.lfbk -o /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.zip
    ```

    Risultato: lo zip da decomprimere al passo 4. Da sapere:

    - 🔓 La password è chiesta al terminale, oppure letta con `--password-file` o `--password-stdin`.
    - 🚫 Un `-o` che esiste già viene rifiutato e non viene scritto nulla: il comando non sostituisce mai un file.
    - 🔒 Solo il proprietario legge lo zip (`0600`): l'utente che ha eseguito il comando, o con Docker l'utente del container.
    - 🗑️ Lo zip contiene i dati di ogni utente in chiaro: eliminalo una volta decompresso.
    - 🔑 Se il backup contiene la chiave dell'istanza, il comando aggiunge `🔑 It also holds the instance key: with it, every saved provider key can be read.`: chiunque abbia quello zip legge anche le chiavi salvate dei provider di dati.

4. **Server di destinazione — terminale, cartella di `docker-compose.yml`.** Decomprimi lo zip nella cartella dati.

    ```bash
    # In the folder of docker-compose.yml, before the first start
    unzip librefolio-backup-20261015-121500.zip -d LibreFolio-data
    ```

    Risultato: `LibreFolio-data/` contiene i dati dell'archivio. Il `manifest.json` lasciato lì è innocuo: puoi eliminarlo.

5. **Server di destinazione — cartella `LibreFolio-data/secrets/`.** Prima del primo avvio:

    - 🗝️ **Backup in chiaro**: rimetti il `secrets/` del server di origine in `LibreFolio-data/`, e i segreti salvati restano leggibili. Senza, LibreFolio crea una nuova chiave dell'istanza la prima volta che ne ha bisogno.
    - 🔐 **Backup protetto che porta la chiave**: lo zip contiene già `secrets/instance.key`, e le chiavi salvate dei provider di dati restano leggibili. Rendi privati la cartella e il file, altrimenti il log di avvio contiene un avviso («Controlli all'avvio» in [Variabili d'ambiente](configuration_security/startup_checks.md#startup-checks)):

    ```bash
    chmod 700 LibreFolio-data/secrets
    chmod 600 LibreFolio-data/secrets/instance.key
    ```

    Risultato: la chiave dell'istanza è al suo posto, e nulla nel log di avvio la riguarda.

    !!! warning "⛔ La chiave di un backup, solo su una cartella dati vuota"

        Usa la chiave di un backup solo in questo modo: su una cartella dati vuota, su un'installazione che non imposta né `LIBREFOLIO_INSTANCE_KEY` né `LIBREFOLIO_INSTANCE_KEY_FILE`. Una chiave impostata lì ha la precedenza su `secrets/instance.key`, e le chiavi salvate dei provider di dati resterebbero illeggibili.

        Non metterla mai al posto di una chiave già in uso: ciò che è stato salvato con quella chiave diventerebbe illeggibile. Per portare un backup protetto su un'installazione che ha una propria chiave, ripristinalo: il ripristino cifra di nuovo le chiavi salvate con la chiave di quell'installazione.

6. **Server di destinazione — terminale, cartella di `docker-compose.yml`.** Primo avvio, con la stessa immagine dell'origine o una più recente.

    ```bash
    docker compose up -d
    ```

    Risultato: l'avvio applica da solo le migrazioni in sospeso.

### ⛔ Mai all'indietro {: #never-backwards }

LibreFolio non riporta mai un database a una versione precedente: usa la versione che ha creato l'archivio, o una più recente. Un LibreFolio più vecchio rifiuta un archivio il cui database contiene una migrazione che non conosce.

- 🏷️ `backup inspect` mostra quale versione ha creato l'archivio (`Made by LibreFolio <version>`); **Impostazioni › Informazioni** mostra la versione di un'istanza.
- ❌ `backup restore` rifiuta un tale archivio con `revision_unknown`, prima che qualcosa cambi.
- 🛑 A mano, un LibreFolio più vecchio non si avvia su tali dati: il log contiene `Failed to apply database migrations`, e Docker continua a riavviare il container. Fermalo con `docker compose down`.

Aggiorna prima il LibreFolio che riceve ([Aggiornare LibreFolio](../user/installation.md#updating)), poi ripristina. Con Docker, l'immagine `latest` è la release più recente.

---

## 🧯 Quando qualcosa va storto {: #troubleshooting }

### 🔐 Creare un backup protetto {: #secure-problems }

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)` | `backup create --encrypt` senza un terminale su cui chiedere, come in cron | Fornisci la password con `--password-file` o `--password-stdin` ([Dalla riga di comando](backup_restore/create_cli.md#command-line)) |
| `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: …)`, o in Impostazioni › Amministrazione › Backup *La password non rispetta le regole della password di un backup.* | Le regole sono elencate dopo `password_too_weak:`. In Impostazioni, **Crea backup** resta disabilitato finché ogni regola non è rispettata | Scegli una password più lunga che rispetti ogni regola. Non è stato scritto nulla |
| `❌ The two passwords differ (password_mismatch)` | La seconda password digitata al terminale non è la prima | Esegui di nuovo il comando |
| `❌ password file: <path> does not exist (password_unreadable)`, o `cannot be read`, `is empty or blank`, `is not UTF-8 text` | `--password-file` non riesce a fornire la password | Correggi il file: solo la password, in UTF-8. Con Docker, il percorso all'interno del container, come `/run/secrets/backup_password` |
| `⚠️ The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`, o in Impostazioni › Amministrazione › Backup *La chiave dell'istanza non è utilizzabile: il backup è stato fatto senza, quindi dopo un ripristino le chiavi dei fornitori di dati vanno reinserite.* | `secrets/instance.key` c'è, ma è danneggiata o irraggiungibile. Il backup è completo, senza la chiave | Correggi la chiave come dice il log di avvio («Controlli all'avvio» in [Variabili d'ambiente](configuration_security/startup_checks.md#startup-checks)), poi crea un nuovo backup protetto |
| Lo stesso avviso, e il log di avvio non dice nulla sulla chiave | La chiave supera i 4096 byte che un ripristino riesce a rileggere (la chiave generata da LibreFolio ha 43 caratteri) | La chiave è troppo lunga per essere trasportata: conserva una copia di `secrets/` insieme al backup, come per un backup in chiaro |

Se Impostazioni non è riuscito a leggere dal server le regole della password di un backup (`GET /api/v1/backup/instance/options`), il suo indicatore applica quelle della password di un account (8 caratteri); il server rifiuta comunque meno di 12.

### 🧾 Il controllo rifiuta l'archivio {: #check-refused }

`backup restore`, con o senza `--dry-run`, termina con un rifiuto e il suo codice tra parentesi, senza cambiare nulla. Impostazioni › Amministrazione › Backup rifiuta gli stessi archivi e indica il motivo sulla scheda, senza il codice: *L'archivio è danneggiato.* per `archive_damaged`, per esempio.

| Codice | Perché | Cosa fare |
| --- | --- | --- |
| `revision_unknown` | L'archivio proviene da un LibreFolio più recente | Aggiorna questa installazione ([Mai all'indietro](#never-backwards)), poi esegui di nuovo il comando |
| `manifest_newer_format` | Il formato dell'archivio è più recente di quello che questo LibreFolio legge | Aggiorna prima LibreFolio |
| `checksum_mismatch`, `archive_damaged`, `missing_entry` | L'archivio è danneggiato, troncato o modificato | `backup inspect` indica le voci che differiscono. Copia di nuovo l'archivio da dove lo conservi, o usane un altro |
| `database_damaged` | Il database non supera il controllo di integrità di SQLite, SQLite non ne legge lo schema, oppure contiene testo non UTF-8 | Copia di nuovo l'archivio, o usane un altro. Testo non UTF-8 significa che un altro programma ha scritto nel database (LibreFolio non lo scrive mai), oppure che l'archivio è stato modificato |
| `database_foreign_objects` | Il database contiene un trigger, una vista o una tabella virtuale, che LibreFolio non crea mai | L'archivio non è stato creato da LibreFolio, o è stato modificato dopo: usa un altro backup |
| `not_a_backup` | Non è un archivio scritto da LibreFolio, come una cartella dati compressa a mano | Rimetti una tale copia [a mano](#by-hand), in una cartella dati vuota |
| `sealed_backup_needs_key` | Un backup notturno sigillato (`.tar`): la sua password è all'interno, cifrata per una chiave che il controllo non ha | Ripristinalo dove si trova la sua chiave privata: `backup restore <archive>.tar --identity-file <key file>` ([Backup sigillati](backup_sealed.md#sealed)), oppure [aprilo a mano](backup_sealed.md#sealed-by-hand) |
| `sealed_no_identity`, `sealed_identity_invalid`, `sealed_tar_invalid`, `sealed_manifest_invalid`, `sealed_password_invalid` | Un [backup sigillato](backup_sealed.md#sealed) fornito con `--identity-file` che non si apre | Vedi [Creare o aprire un backup sigillato](#sealed-problems) |
| `no_space` | La copia richiede più spazio libero di quanto ne abbia il disco della cartella dati, oppure un backup protetto più di quanto ne abbia il disco della [cartella di lavoro](filesystem.md#work-folder) per decifrarlo | Libera spazio: sul disco della cartella dati l'archivio decompresso, più il doppio del suo database, più 64 MB; per un backup protetto, sul disco della cartella di lavoro, la dimensione del suo `.lfbk` più 64 MB |
| `archive_unreadable` | L'archivio non può essere aperto, molto spesso perché l'utente del server non può leggerlo | Con Docker e l'immagine ufficiale, `sudo chown 1000:1000 <archive>` sull'host lo assegna a quell'utente |
| `restore_already_pending` | Un altro ripristino attende il prossimo avvio | Riavvia LibreFolio per applicarlo, oppure annullalo con `backup pending --cancel` o **Annulla il ripristino** in Impostazioni › Amministrazione › Backup |
| `wrong_password` | La password non apre il backup protetto: non è quella con cui è stato creato, oppure l'inizio del file è stato modificato. Impostazioni la chiede di nuovo ([la sua riga](#restore-settings-problems)) | Digitala di nuovo così com'è stata scelta, maiuscole e minuscole incluse. Se è corretta, copia di nuovo il file da dove lo conservi |
| `password_required` | Un backup protetto, e nessuna password: il comando non aveva un terminale su cui chiedere, né `--password-file` né `--password-stdin` | Esegui il comando in un terminale, o fornisci la password con una delle due opzioni |
| `envelope_damaged` | Il backup protetto è danneggiato, troncato, o modificato dopo essere stato creato | Copialo di nuovo da dove lo conservi, o usane un altro: LibreFolio non legge alcuna parte di un `.lfbk` danneggiato |
| `envelope_unsupported` | Il backup protetto proviene da un LibreFolio più recente, o richiede impostazioni che questo non accetta | Aggiorna prima questa installazione ([Mai all'indietro](#never-backwards)), poi esegui di nuovo il comando |

Tre di questi codici hanno un messaggio proprio sulla scheda di Impostazioni › Amministrazione › Backup:

| Codice | La scheda dice |
| --- | --- |
| `database_damaged` | *Il database del backup è danneggiato: non può essere ripristinato.* |
| `database_foreign_objects` | *Il database del backup contiene trigger, viste o altri oggetti che LibreFolio non crea mai: non viene da LibreFolio, oppure è stato modificato, e non può essere ripristinato.* |
| `sealed_backup_needs_key` | *Questo è un backup sigillato di un pannello di hosting: la sua password è cifrata per la chiave del fornitore. Estrai backup.lfbk, apri password.age con age, poi ripristina backup.lfbk con quella password.* |

Altri due messaggi:

- `❌ No file at <path>`: con Docker, fornisci il percorso all'interno del container, `/app/backend/data/prod-docker/…`.
- `❌ The backup has no active administrator: after a restore nobody could manage the instance`, o lo stesso nel report di Impostazioni › Amministrazione › Backup, la cui conferma resta disabilitata: sull'installazione da cui proviene il backup, rendi amministratore un account attivo, poi crea un nuovo backup.

Ogni codice: [Rifiuti: cosa significano i codici](cli_backup/dry_run.md#dry-run-refusals).

Due avvisi lasciano proseguire il ripristino, ma leggili prima di confermare:

- 🔑 *Il tuo account non è tra gli amministratori di questo backup: dopo il riavvio non potrai accedere con questo account.*, in rosso, solo in Impostazioni › Amministrazione › Backup. Dopo il ripristino accedi con un amministratore del backup, con la password che aveva allora: assicurati di conoscerne una, oppure usa un altro backup.
- ⚖️ `⚠️ Ledger totals differ from the backup's (<n> lines):`, o *I totali del registro differiscono da quelli del backup su 2 righe:* in Impostazioni. La liquidità di un broker o la quantità di una posizione nella copia aggiornata non è quella registrata dal backup: delle transazioni sono state perse, aggiunte o modificate tra i due, per esempio da una migrazione che corregge i dati.

    L'avviso non blocca mai il ripristino: sta a te decidere se confermare. Confronta le righe che seguono con l'istanza da cui proviene il backup ([come leggerle](cli_backup/dry_run.md#dry-run-ledger)).

### 🔏 Creare o aprire un backup sigillato {: #sealed-problems }

Per crearne uno, con `backup create --sealed` o `--recipient`: non viene scritto nulla e il comando termina con `1`.

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS is not set: give the recipients there, or with --recipient age1…` | `--sealed` non ha trovato la variabile: non è in `.env`, o il container non è stato ricreato dopo che è stata aggiunta | Impostala ([Sigilla ogni backup](backup_sealed.md#sealed-recipients)), poi `docker compose up -d`, oppure esegui il comando dalla cartella del progetto con `pipenv run`, che legge `.env` |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: item 2 is not an age recipient: expected age1… as age-keygen prints it (BACKUP_RECIPIENTS_INVALID)` | La variabile contiene qualcosa di diverso da una chiave `age1…`: una chiave privata, una chiave SSH, una virgola di troppo | Scrivi solo le chiavi pubbliche, come le stampano `keygen` o `age-keygen -y`. La scheda **Sicurezza** dice lo stesso (`backup.recipients`) |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: expected at most 2 recipients, comma-separated (BACKUP_RECIPIENTS_TOO_MANY)` | Più di due chiavi | Tieni una o due chiavi pubbliche |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: item 2 repeats an earlier recipient (BACKUP_RECIPIENTS_DUPLICATE)` | La stessa chiave due volte | Tieni ogni chiave una volta sola |
| `❌ A --recipient is not an age recipient: expected age1…, as keygen or age-keygen prints it`, `❌ The same recipient is given twice`, `❌ At most 2 recipients: --recipient twice, while a key is being changed` | Le stesse regole, per `--recipient` | Fornisci una o due chiavi pubbliche diverse |
| `❌ A sealed backup draws a password of its own: --sealed and --recipient go without --encrypt, --password-file or --password-stdin` | Un backup sigillato non ha una password da fornire | Ometti le opzioni della password |
| `❌ --sealed reads the recipients from LIBREFOLIO_BACKUP_RECIPIENTS: give them there or with --recipient, not both` | `--sealed` e `--recipient` insieme | Tieni uno dei due |
| `❌ <path> already exists: a key file is never written over` | `backup keygen` non sostituisce mai una chiave: la vecchia potrebbe ancora aprire backup | Scegli un altro nome di file, oppure sposta prima il vecchio file se sei sicuro che nessun backup ne abbia bisogno |

Per aprirne uno, con `--identity-file`: il comando non cambia nulla e termina con `1`. Legge prima il file della chiave, poi il `.tar`.

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| `(sealed_backup_needs_key)` | Un `.tar` fornito senza `--identity-file`, sulla riga di comando o in Impostazioni › Amministrazione › Backup | Fornisci il file della chiave, oppure [aprilo a mano](backup_sealed.md#sealed-by-hand) e ripristina `backup.lfbk` con la sua password |
| `❌ --identity-file opens a sealed backup (.tar) only: <path> is not one` | Un `.zip` o un `.lfbk` fornito con `--identity-file` | Ometti `--identity-file`: quegli archivi si aprono come al solito |
| `❌ The key file cannot be read (sealed_identity_invalid)`, `Line 3 of the key file is not an age key`, `The key file holds no age key` | Non è una chiave privata: solo la chiave pubblica, una chiave copiata con un carattere mancante, o un file che il comando non può leggere | Fornisci il file scritto da `keygen` o `age-keygen`, con la sua riga `AGE-SECRET-KEY-1…`. I commenti (`#`) e le righe vuote possono restare |
| `❌ None of the keys given opens the password of this backup (sealed_no_identity)` | Il backup è stato sigillato per un'altra chiave: una più vecchia, prima di un [cambio di chiave](backup_sealed.md#sealed-rotation) | Confronta i suoi `recipients` (`tar xOf <archive>.tar manifest.json`) con la riga `# public key:` dei tuoi file di chiave, e fornisci quella corrispondente |
| `(sealed_tar_invalid)`, come `The archive is cut short` o `The archive does not hold manifest.json, password.age and backup.lfbk, in this order` | Non è il `.tar` che LibreFolio ha scritto: troncato da una copia, ricostruito a mano con `tar cf`, o non è un backup sigillato | Copia di nuovo l'originale da dove lo conservi, o usa il backup di un'altra notte |
| `(sealed_manifest_invalid)`, come `The manifest does not describe backup.lfbk: its size or SHA-256 differs` | `manifest.json` o `backup.lfbk` è stato modificato | La copia è danneggiata: usane un'altra |
| `(sealed_password_invalid)` | La chiave ha aperto `password.age`, ma ciò che contiene non è una password scritta da LibreFolio | Non è un backup di LibreFolio, o è stato modificato: usa un'altra copia |
| `❌ The password does not open this backup (wrong_password)` | La chiave ha aperto la password, ma quella password non apre `backup.lfbk`: i due file provengono da backup diversi, o uno è stato modificato | Usa un'altra copia, conservata integra come LibreFolio l'ha scritta |
| `(envelope_damaged)`, durante il controllo o il ripristino | Un byte di `backup.lfbk` è stato modificato dopo la creazione del backup: la password era corretta | Usa un'altra copia: LibreFolio non legge alcuna parte di un `.lfbk` danneggiato |

### 🔁 Il ripristino non va a buon fine {: #restart-problems }

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| `backup pending` dice `The state of the restore cannot be read`, `(restore_state_unreadable: io)` | Il file system rifiuta `.restore/restore.json`: permessi | Esegui il comando che `backup pending` stampa, che restituisce `.restore/` all'utente che esegue LibreFolio, poi controlla di nuovo |
| Lo stesso, con `not_a_file` o `invalid` | Un link o una cartella al posto di `.restore/restore.json`, oppure contiene qualcosa che LibreFolio non ha scritto. Un ripristino potrebbe essersi fermato a metà | Ferma LibreFolio ed esegui `backup pending --recover previous`: mette da parte lo stato e non sposta alcun dato. Se il ripristino era iniziato, i dati precedenti sono nel backup **Prima di un ripristino** dell'elenco: ripristinalo. Poi avvia LibreFolio ([Uno stato del ripristino illeggibile](cli_backup/pending.md#backup-pending-unreadable)) |
| LibreFolio non si avvia dopo un aggiornamento, stato di uscita `78` | L'aggiornamento è arrivato mentre un ripristino veniva applicato | Avvia una volta la versione che usavi prima, poi aggiorna di nuovo ([Stato di uscita](configuration_security/shutdown.md#exit-78)) |
| `backup pending` termina con `(server_running)` | All'ultimo avvio, un altro processo server serviva la cartella dati: un worker riavviato da solo, o un secondo server | Riavvia l'intero server, mai un singolo worker, ed esegui un solo server per cartella dati |
| `backup pending` termina con `(other_data_directory)` | Il server ha trovato la propria cartella dati sotto un percorso diverso da quello per cui il ripristino è stato confermato, come una copia della cartella dati | `backup pending --cancel`, o **Annulla il ripristino** in Impostazioni › Amministrazione › Backup, poi ripristina di nuovo l'archivio: con `backup restore`, dove è in esecuzione il server |
| `backup pending` termina con `(backup_running)` | Un backup era in esecuzione all'ultimo avvio | Nulla: il prossimo avvio applica il ripristino |
| Il ripristino attende, `"waiting":"no_space"` in `backup pending --json` | Il disco dei dati non aveva spazio per il backup di sicurezza all'ultimo avvio | `backup pending` dice quanto liberare, o quali backup conservati consentire di eliminare: [Nessuno spazio per il backup di sicurezza](cli_backup/pending.md#pending-no-space). Lo dice anche la [scheda del ripristino](backup_restore/restore_app.md#restore-waiting-room) |
| `backup pending` dice che il ripristino è stato riportato allo stato precedente, `(first_start_failed)` | Il primo avvio sui dati ripristinati non è stato completato | I dati sono come prima. Il log di quell'avvio contiene la causa: correggila, poi ripristina di nuovo l'archivio |
| … riportato allo stato precedente, `(swap_interrupted)` | L'avvio che aveva applicato il ripristino è stato interrotto, e quello successivo ha rimesso i dati dal backup di sicurezza | Ripristina di nuovo l'archivio |
| … riportato allo stato precedente, `(swap_failed)` | Non è stato possibile creare il backup di sicurezza, oppure una cartella non ha potuto essere messa al suo posto: il log di quell'avvio dice quale | Rendi `sqlite/`, `custom-uploads/`, `broker_reports/` e `scenario_catalog/` cartelle reali della cartella dati, né link né mount separati, che contengano solo file di LibreFolio, poi ripristina di nuovo l'archivio. Se il database non può essere copiato: [Un database danneggiato](backup_restore/damaged_database.md#damaged-aside) |
| … riportato allo stato precedente, `(stage_missing)` | La copia controllata era sparita o modificata: un container ricreato, o un riavvio che ha svuotato la [cartella di lavoro](filesystem.md#work-folder) | Ripristina di nuovo l'archivio, e riavvia senza ricreare il container |
| … riportato allo stato precedente, `(stage_expired)` | Nessun avvio l'ha applicato entro 24 ore dalla conferma: LibreFolio non è stato riavviato, oppure ogni avvio l'ha lasciato in attesa. I dati non sono stati toccati | Ripristina di nuovo l'archivio |
| `backup pending` dice che il ripristino si è annullato da solo, `(allowed_backups_not_enough)` | I backup che hai consentito di eliminare non bastavano per il backup di sicurezza, o uno non si è potuto eliminare. I dati non sono stati toccati | Elimina i backup che il comando elenca, o libera lo spazio che indica, poi ripristina di nuovo l'archivio ([Quando il backup di sicurezza non ha spazio](backup_restore/next_start.md#safety-room)) |
| Un avvio si ferma e il suo log dice che un altro server ha applicato il ripristino o serve la cartella dati | Due server LibreFolio usano la stessa cartella dati | Ferma l'altro, poi avvia di nuovo LibreFolio: `backup pending` dirà se il ripristino è stato mantenuto |
| LibreFolio non si avvia e il suo log contiene `The data could not be put back from the safety backup` | Anche il ripristino dei dati precedenti è fallito, per esempio per un errore del disco o dei permessi, oppure un backup di sicurezza è cambiato sul disco | Correggi la causa indicata dal log: ogni avvio riprova |
| `Failed to apply database migrations` dopo una decompressione a mano | Un archivio da un LibreFolio più recente, o una migrazione che fallisce: il log contiene l'errore | Per un archivio più recente, `docker compose down`, poi usa la versione che l'ha creato o una più recente ([Mai all'indietro](#never-backwards)) |

Su un'istanza gestita, un ripristino riportato allo stato precedente può lasciare l'istanza chiusa, se nei dati di adesso il titolare non ha un account. [`backup pending`](cli_backup/pending.md#backup-pending) dice cosa fare.

Finché lo stato del ripristino non si può leggere, nessuna copia controllata viene rimossa.

### 🖱️ Cosa dice Impostazioni › Amministrazione › Backup {: #restore-settings-problems }

La finestra del riavvio dà a parole il motivo che `backup pending` dà come codice: la [tabella delle parole](#settings-after-restart) dice quale, e la riga di quel codice in [Il ripristino non va a buon fine](#restart-problems) dice cosa fare.

Sulla scheda, **Riprova** rilegge lo stato del ripristino; per inviare di nuovo un archivio, sceglilo di nuovo. I messaggi arrivano in tre momenti: dopo **Ripristina e riavvia**, mentre [si invia un archivio](#settings-sending), e mentre [si conferma, si annulla o si riavvia](#settings-confirm).

Molti messaggi terminano con *la causa è nel log del server*. La riga del log indica l'errore e il motivo di sistema, più spesso il proprietario o i permessi di `.restore/`, un disco in sola lettura o un errore del disco: restituisci `.restore/` all'utente che esegue LibreFolio, oppure correggi ciò che la riga indica.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-rolled-back" alt="La finestra che copre la pagina dopo un ripristino riportato allo stato precedente, con il motivo e il pulsante Torna al backup"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔄 Impostazioni: dopo Ripristina e riavvia {: #settings-after-restart }

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| La pagina di accesso, senza alcun messaggio | Il ripristino ha funzionato e ha terminato ogni sessione (ma vedi la riga successiva) | Accedi con un amministratore del backup, con la password che l'account aveva allora. Se nessuno la ricorda: [Dopo un ripristino](#after-restore) |
| La pagina di accesso, ma dopo l'accesso i dati sono come prima | LibreFolio gira senza `JWT_SECRET` ([Mantenere gli utenti connessi dopo un riavvio](index.md#session-persistence)): ogni avvio disconnette tutti, anche se il ripristino non è andato a buon fine. La pagina non ha potuto leggere l'esito | Gli account e le password di prima consentono ancora l'accesso. Apri **Impostazioni › Amministrazione › Backup**: la scheda dice il motivo; vedi la sua riga qui sotto |
| *LibreFolio non è ancora tornato. Se niente lo riavvia da solo, avvialo tu: il ripristino si applica a quell'avvio.* | Nessuna risposta per un minuto: un server avviato direttamente con uvicorn si è fermato, oppure il primo avvio è fallito, e nulla ha riavviato LibreFolio ([Chi riavvia LibreFolio](backup_restore/next_start.md#supervisors)); oppure il suo avvio è lento, come per un grande backup di sicurezza | Se è fermo, avvialo: `docker compose up -d`, oppure [avvia il server](cli_tools/server.md#start-the-server) su un'installazione host. La pagina prosegue da sola una volta che LibreFolio risponde |
| *LibreFolio non si è fermato. Se non si riavvia da solo, riavvialo tu: il ripristino si applica a quell'avvio.*, con **Torna al backup** | Un minuto dopo, la richiesta non ha fermato il server: il ripristino attende ancora il prossimo avvio, e `backup pending` lo mostra in attesa | Riavvia LibreFolio: `docker compose restart librefolio`, oppure ferma l'intero server e [avvialo](cli_tools/server.md#start-the-server); la pagina prosegue da sola. Oppure **Torna al backup**, che mostra il ripristino in attesa |
| **Il ripristino non è riuscito**, con *I dati sono come prima: …*, oppure *… rimessi dal backup di sicurezza fatto prima del ripristino* | Il ripristino è stato riportato allo stato precedente: `first_start_failed`, `swap_interrupted`, `swap_failed`, `stage_missing`, `stage_expired` o `allowed_backups_not_enough`, a parole | Quanto dice la riga di quel codice. **Torna al backup** mostra quando l'ultimo ripristino è stato riportato allo stato precedente e perché |
| **Il ripristino aspetta ancora**, con *LibreFolio si è riavviato, ma il ripristino non è stato applicato.* e il motivo | Un avvio ha lasciato il ripristino in attesa: `backup_running`, `other_data_directory`, `server_running` o `no_space`, a parole | Quanto dice la riga di quel codice. **Torna al backup** mostra il ripristino in attesa |

La pagina non ha potuto leggere l'esito quando è stata ricaricata, dopo più di un'ora di attesa, o quando LibreFolio è stato riavviato dalla riga di comando invece che dalla pagina. La scheda dice allora *L'ultimo ripristino è stato annullato il …*, oppure mostra il ripristino in attesa, con il motivo.

Un ripristino in attesa mostra **Riavvia ora e ripristina** e **Annulla il ripristino** sulla scheda. Le parole di ogni codice:

| Codice | Nella finestra |
| --- | --- |
| `first_start_failed` | *il primo avvio successivo non è andato a buon fine* |
| `swap_interrupted` | *l'avvio che lo applicava è stato interrotto* |
| `swap_failed` | *il backup di sicurezza non è stato possibile, oppure le sue cartelle non hanno potuto essere messe al loro posto* |
| `stage_missing` | *il suo archivio caricato non c'era più* |
| `stage_expired` | *è scaduto 24 ore dopo la conferma, prima che un avvio lo applicasse, e i dati non sono stati toccati* |
| `allowed_backups_not_enough` | *i backup che hai approvato non bastavano a fare posto al backup di sicurezza…* |
| `allowed_backups_not_enough`, quando un backup non si è potuto eliminare | *uno dei backup che hai approvato non si è potuto cancellare, quindi non c'era posto per il backup di sicurezza…* |
| `backup_running` | *All'ultimo avvio era in corso un backup…* |
| `other_data_directory` | *È stato confermato per un'altra cartella dei dati…* |
| `server_running` | *All'ultimo avvio un altro processo di LibreFolio serviva i dati…* |
| `no_space` | Che cosa serve adesso al ripristino, come [nella scheda](backup_restore/restore_app.md#restore-waiting-room): spazio da liberare, un riavvio, o il tuo permesso |

### 📤 Impostazioni: invio di un archivio {: #settings-sending }

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| *L'archivio è più grande di quanto accetta questo LibreFolio (500 MB).* | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` limita gli archivi caricati per un ripristino (`backup_too_large`) | Aumentalo, oppure impostalo a `0`, poi riavvia ([Limiti di dimensione del ripristino](backup_restore/restore_limits.md#restore-upload-limit)). Oppure ripristina dalla riga di comando, che non ha limiti di caricamento |
| *Scompattato, l'archivio è più grande di quanto questo LibreFolio accetta per un ripristino.* | Le dimensioni dichiarate dal manifest, sommate, superano `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` (`unpacked_too_large`). Nulla è stato decompresso | Aumentalo, impostalo a `0` o rimuovilo, poi riavvia ([stessa pagina](backup_restore/restore_limits.md#restore-upload-limit)). Oppure ripristina dalla riga di comando con `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` davanti a `backup restore` |
| *LibreFolio ora non riesce a leggere il suo limite di ripristino: riprova più tardi.* | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` non è un numero intero di megabyte (`backup_restore_unavailable`): non parte alcun controllo, e l'archivio resta sul server. Il log contiene un errore, già dall'avvio | Scrivi un numero intero, `0` per nessun limite, oppure rimuovi la variabile, poi riavvia; la scheda **Sicurezza** di Impostazioni › Amministrazione la nomina (`backup.restore_limit`). Poi scegli di nuovo l'archivio |
| *Un proxy davanti a LibreFolio ha rifiutato un archivio così grande: chiedi a chi lo gestisce di accettare caricamenti più grandi, oppure ripristina dalla riga di comando.* | Il proxy ha risposto *troppo grande* (HTTP 413). Nginx accetta solo 1 MB per impostazione predefinita | Consenti al proxy di accettare archivi grandi quanto i tuoi, con `client_max_body_size` in Nginx ([Limiti di dimensione del ripristino](backup_restore/restore_limits.md#restore-upload-limit)), oppure ripristina dalla riga di comando |
| *Il server non risponde: controlla la connessione e riprova.* o *Il server ha risposto con un errore: la causa è nel log del server.*, e il log di LibreFolio non ne riporta nulla | Un proxy davanti a LibreFolio ha interrotto la connessione o ha risposto in altro modo | Come la riga precedente |
| *Sul server non c'è abbastanza spazio libero per questo archivio.*, durante l'invio | Il disco della [cartella di lavoro](filesystem.md#work-folder), dove l'archivio viene ricevuto, o una quota, è pieno (`backup_no_space`). Dell'archivio non resta nulla; un file system di rete o una quota può segnalarlo solo alla fine del file | Libera spazio su quel disco, oppure punta `LIBREFOLIO_WORK_DIR` a uno più grande, poi scegli di nuovo l'archivio |
| *Sul server non c'è abbastanza spazio libero per controllare l'archivio.* | Il disco o una quota è pieno quando inizia il controllo (l'archivio resta sul server), oppure mentre il controllo crea la sua copia (`no_space`) | Libera spazio, quanto dice la riga `no_space` di [Il controllo rifiuta l'archivio](#check-refused), poi scegli di nuovo l'archivio |
| *La copia non è stata scritta: la causa è nel log del server.* | Il controllo non è partito, o non ha scritto la sua copia, per un motivo diverso dallo spazio (`stage_failed`), come i permessi di una cartella di `.restore/`. Log: `A check of a backup archive could not start` | Correggi la causa indicata dal log, poi scegli di nuovo l'archivio |
| La scheda rifiuta l'archivio, per esempio *Questo file non è un backup di LibreFolio.*, *L'archivio è danneggiato.* o *Il backup sicuro è danneggiato o è stato modificato: non si può aprire.* | Il controllo lo ha rifiutato, come fa `backup restore` | Vedi il suo codice in [Il controllo rifiuta l'archivio](#check-refused) |
| La scheda chiede di nuovo la password di un backup protetto: *Password sbagliata, oppure il file è stato modificato: riscrivi la password.* | La password non apre il backup (`wrong_password`) | Digitala di nuovo: l'archivio resta sul server e non viene inviato di nuovo. Se la password è corretta, il file è stato modificato: **Annulla**, poi scegli una buona copia con **Scegli un archivio…** |

Non c'è alcun limite di caricamento o di dimensione decompressa a meno che qualcuno non ne abbia impostato uno.

### ✅ Impostazioni: conferma, annullamento, riavvio {: #settings-confirm }

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| *Sul server non c'è abbastanza spazio libero per questo archivio.*, dopo **Ripristina e riavvia** | Il disco o una quota è pieno (`backup_no_space`): nulla è confermato e la copia controllata resta. Log: `A restore could not be confirmed: not enough free space` | Libera spazio, poi **Riprova**: il report torna, e **Ripristina e riavvia** conferma di nuovo |
| *L'elenco dei backup è cambiato mentre lo leggevi, quindi non è stato confermato nulla.…*, dopo **Ripristina e riavvia** | Uno dei backup che hai consentito di eliminare non c'è più o non può più essere eliminato, oppure il disco si è riempito nel frattempo e non bastano più (`backups_not_removable`) | **Riprova**: il report torna con l'elenco di adesso |
| *L'elenco dei backup è cambiato mentre lo leggevi, quindi LibreFolio non è stato riavviato.…*, dopo **Riavvia ora e ripristina** | Come sopra, per un ripristino in attesa (`backups_not_removable`): attende ancora | Rileggi l'elenco, spunta la casella, poi riavvia |
| *Il ripristino non è stato confermato: la causa è nel log del server. Non è cambiato nulla.*, dopo **Ripristina e riavvia** | La conferma non è stata scritta, per un motivo diverso dallo spazio (`restore_confirm_failed`). Log: `A restore could not be confirmed`. La copia controllata resta | Correggi la causa, poi **Riprova** e **Ripristina e riavvia** |
| *Il ripristino non è stato annullato: la causa è nel log del server. Attende ancora il prossimo avvio.*, dopo **Annulla il ripristino** | Il suo stato in `.restore/` non si è potuto bloccare o rimuovere (`restore_cancel_failed`). Log: `A pending restore could not be cancelled` | Correggi la causa, poi **Annulla il ripristino** di nuovo, sulla stessa scheda, che mostra ancora il ripristino in attesa: finché non è annullato, il prossimo avvio applica il ripristino |
| Il ripristino è annullato, ma il log contiene l'avviso `The copy of a cancelled restore could not be removed: it goes when its check expires` | La copia non si è potuta rimuovere. Non è un errore: il ripristino è annullato | Nulla: il primo avvio dopo che il suo controllo ha 24 ore la rimuove |
| *LibreFolio non è stato riavviato: la causa è nel log del server. Il ripristino attende ancora il prossimo avvio.*, dopo **Ripristina e riavvia** o **Riavvia ora e ripristina** | Il ticket con cui la pagina legge l'esito non è stato scritto (`restore_restart_failed`): un disco pieno, o il proprietario o i permessi di `.restore/`. LibreFolio non è stato fermato. Log: `The ticket of the restore's outcome could not be written: no restart`. Il ripristino è confermato | Correggi la causa, poi **Riavvia ora e ripristina**, oppure `docker compose restart librefolio`: il suo avvio applica il ripristino |
| *Lo stato del ripristino non si può leggere: la causa è nel log del server. Un ripristino potrebbe ancora attendere il prossimo avvio.* | Lo stato in `.restore/` non si può leggere (`restore_state_unreadable`): proprietario o permessi, come file scritti da `root`, o un errore del disco | Restituisci `.restore/` e i suoi file all'utente che esegue LibreFolio, leggibili da esso, poi **Riprova** |

??? info "Uno stato del ripristino illeggibile"

    Non si sa se un ripristino sia in attesa: confermare un altro ripristino viene rifiutato, e un avvio che non legge lo stato lo lascia com'è e non applica nulla. `backup pending` dice lo stesso, con il motivo di sistema.

    Con Docker, ogni avvio del container restituisce la cartella dati all'utente che esegue LibreFolio prima che legga lo stato, quindi un ripristino in attesa viene applicato a quell'avvio. I permessi modificati con `chmod` restano come sono.

Durante la creazione di un backup, sulla scheda **Backup dell'istanza**:

| Cosa vedi | Perché | Cosa fare |
| --- | --- | --- |
| *Non c'è abbastanza spazio libero sul server per il backup.*, sulla scheda **Backup dell'istanza** | Il disco o una quota è pieno (`backup_no_space`) all'avvio del backup o durante: viene creato nella [cartella di lavoro](filesystem.md#work-folder), poi spostato in `backups/` | Libera spazio sul disco che ne ha bisogno, poi **Riprova**. Quanto spazio richiede un backup, e dove: [Lo spazio di un backup](backup_restore/space.md#backup-space) |
| *Il backup non è riuscito: il database è danneggiato…*, sulla scheda **Backup dell'istanza** | Una parte del file del database non si può leggere (`backup_database_damaged`): non se ne può fare una copia | Prima di fare altro, segui [Un database danneggiato](backup_restore/damaged_database.md#damaged-database) |

### 🔑 Dopo un ripristino {: #after-restore }

| Cosa succede | Cosa fare |
| --- | --- |
| Nessuno ricorda la password che un amministratore aveva nel backup | Chi gestisce il server ne imposta una nuova con `user reset`, o crea un link di reimpostazione con `user reset-link` ([Reimpostare una password o bloccare un account](users/command_line/reset_lock.md#reset-a-password-or-lock-an-account)) |
| La pagina di accesso risponde che un account è disabilitato: era in attesa della verifica dell'email | Un amministratore fa clic su **Riattiva** sulla sua riga ([Cosa fa ogni azione](users/accounts.md#actions)), oppure lo elimina così che il suo proprietario si registri di nuovo ([Eliminare un account](users/delete.md#delete)) |
| Un link inviato prima del ripristino non funziona più | Invia un nuovo invito o un nuovo link di reimpostazione della password ([Utenti e inviti](users/index.md)) |
| Un'impostazione segreta di un plugin è segnalata come impostata ma illeggibile, come annunciato dal report del controllo (*… non sono leggibili con la chiave di questa istanza: reinseriscile dopo il ripristino.*) | Se hai ancora la vecchia chiave, rimettila al suo posto prima che qualcuno inserisca di nuovo un segreto. Altrimenti ogni utente inserisce di nuovo l'impostazione in **Impostazioni › Plugin** ([Cosa comporta](backup_restore/index.md#what-follows)) |
| Dopo uno spostamento, non viene inviata alcuna email | Imposta le variabili email su questa installazione, poi riavvia ([Email](email/index.md)) |

Un'impostazione segreta è illeggibile quando il backup non aveva una chiave in grado di leggerla: un backup in chiaro, o uno protetto la cui istanza aveva una chiave impostata nel proprio ambiente, o non riusciva a usare la propria.

Se il log di avvio dice che la chiave di questa installazione non può essere usata, correggi prima quello («Controlli all'avvio» in [Variabili d'ambiente](configuration_security/startup_checks.md#startup-checks)).

---

## 🔗 Correlati

- 📄 **[Backup, ripristino e spostamento dell'istanza](backup_restore/index.md)** — Cosa contiene un backup, Creare un backup, Backup protetti, …
- 📄 **[Backup: backup sigillati](backup_sealed.md)** — Backup sigillati: una chiave invece di una password
