# 🔐 Un archivio sicuro {: #backup-secure }

**Dove: terminale del server, cartella di LibreFolio** (Docker, da cron: `-T` e un secret, [Eseguire il backup con Docker](docker.md#backup-docker)).

```bash
# The password is asked twice at the terminal
pipenv run ./dev.py backup create --encrypt

# The password read from a file that holds it alone (with Docker, a secret: /run/secrets/…)
pipenv run ./dev.py backup create --password-file ~/.librefolio-backup-password

# The password read from the standard input, such as from a password manager
pass show librefolio/backup | pipenv run ./dev.py backup create --password-stdin
```

Risultato: `librefolio-backup-20261015-121500.lfbk`, lo zip che `backup create` scrive senza password, cifrato con la tua.

```mermaid
flowchart LR
    Z["Lo zip di<br/>backup create"] --> E["Cifrato con<br/>la tua password"]
    E --> L[".lfbk"]
    L -- backup decrypt --> Z2["Lo zip di nuovo"]
    L -- backup restore --> R["Ripristinato così com'è"]
```

La password è l'unica via da un `.lfbk` al suo zip: una password perduta non si può recuperare.

Solo quella password lo apre, e LibreFolio non recupera una password perduta: il comando termina come un backup normale, con il promemoria `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.` Cosa protegge e cosa no: [Backup sicuri](../backup_restore/secure.md#secure).

---

## 🔑 Da dove viene la password {: #secure-password }

Mai dalla riga di comando, che ogni utente del server legge (`ps`) e che la shell conserva nella sua cronologia. Non esiste `--password`, e le opzioni della password non hanno forma abbreviata.

### `--encrypt` {: #secure-encrypt }

La password viene digitata al terminale, due volte.

**Predefinito**: disattivato: senza una di queste tre opzioni, `backup create` scrive uno zip.

### `--password-file FILE` {: #secure-password-file }

Il testo del file, senza il byte order mark iniziale e senza le interruzioni di riga finali, come per [Segreti nei file](../configuration_secrets/secrets.md#secret-files): un file con la sola password, ad esempio un Docker secret.

**Predefinito**: disattivato. Un percorso relativo parte dalla radice del progetto.

### `--password-stdin` {: #secure-password-stdin }

Una riga dello standard input, senza il carattere di fine riga, ad esempio da una pipe.

**Predefinito**: disattivato. Al terminale viene chiesta come senza l'opzione, nascosta, due volte per `create`: digitata lì come riga sarebbe visibile.

`--password-file` e `--password-stdin` si escludono a vicenda, e ciascuna rende l'archivio sicuro senza `--encrypt`.

---

## 💡 Da sapere {: #secure-good-to-know }

- 📄 **Un file di cui il comando può fidarsi.** Il file di `--password-file`, come quello di `--instance-key-file` ([La chiave dell'istanza di un'altra installazione](instance_key.md#backup-restore-instance-key)), deve essere un file regolare.
    - Una FIFO, una cartella o un dispositivo vengono rifiutati subito, senza essere letti: `❌ password file: <path> is not a regular file (password_unreadable)`.
    - Come root, ad esempio con `docker compose exec`, viene rifiutato anche un percorso che passa attraverso un collegamento dentro la directory dei dati (l'utente di LibreFolio potrebbe puntarlo a un file che solo root legge): `❌ password file: <path> goes through a link inside the data directory: give the file itself, from outside it (password_unreadable)`.
    - Un collegamento altrove viene seguito, come avviene per i secret di Kubernetes; i secret di Docker e Compose sono file normali.
    - Per `--instance-key-file`, le stesse righe iniziano con `instance key file:` e terminano con `(instance_key_unreadable)`.
- 📏 **Le regole**: come per la password di un account, almeno 12 caratteri con una lettera maiuscola, una minuscola, una cifra e un simbolo (classi contate in Unicode come per gli account), al massimo 1024. Verificate prima che il backup inizi: una password che ne infrange una non scrive nulla.
- 🗝️ **La chiave dell'istanza**: `secrets/instance.key` è nell'archivio quando LibreFolio ha generato la chiave e può usarla; mai una chiave da `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`.
- ⚠️ Una chiave generata che non può essere usata (danneggiata, irraggiungibile, oltre 4096 byte, più lunga di quanto un ripristino rilegga) viene esclusa con `⚠️ The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`; l'archivio viene comunque scritto.
- 💽 **Spazio**: la cifratura (`… encrypting`, dopo le fasi abituali) scrive il `.lfbk` accanto allo zip nella [cartella di lavoro](../filesystem.md#work-folder): serve di nuovo lì la dimensione dello zip, più 64 MB, altrimenti `❌ Backup failed (backup_no_space): not enough free space`.
- 🧹 Lo zip viene rimosso una volta cifrato, oppure se il backup fallisce. Dopo un'interruzione brusca (interruzione di corrente, `kill -9`), il successivo avvio di LibreFolio segna quel backup come interrotto e svuota la sua cartella di lavoro, zip e copia del database inclusi.

??? note "❌ Errori della password — cosa significano i messaggi"

    Nulla viene scritto, codice di uscita `1`.

    - `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`: `--encrypt` senza un terminale su cui chiedere, ad esempio in cron. Password vuota digitata al terminale: `❌ No password was typed (password_required)`; riga vuota attraverso una pipe con `--password-stdin`: `❌ The standard input carried no password (password_required)`.
    - `❌ The two passwords differ (password_mismatch)`.
    - `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: <rules>)`: i codici delle regole infrante, in questo ordine: `min_length`, `uppercase`, `lowercase`, `digit`, `special`.
    - `❌ The password is longer than 1024 characters (password_too_long)`.
    - `❌ password file: <path> does not exist (password_unreadable)`, oppure `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is larger than 65536 bytes, too large for a secret`, `is not a regular file`, `goes through a link inside the data directory: give the file itself, from outside it` («Un file di cui il comando può fidarsi» sopra).

    Entrambe le opzioni della password insieme, o un'opzione che non esiste come `--password`, fermano il comando prima che inizi, con la riga di utilizzo e il codice di uscita `2`.

## 🔓 Decifrare un archivio sicuro {: #backup-decrypt }

**Dove: qualsiasi installazione**, con il server in esecuzione o fermo; non serve una directory dei dati. Docker: [all'interno del container](docker.md#backup-docker), con `-o` dove l'utente del server può scrivere.

```bash
# The zip inside a secure archive, to use it by hand
pipenv run ./dev.py backup decrypt /mnt/nas/librefolio/librefolio-backup-20261015-121500.lfbk -o /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
```

Risultato: lo zip contenuto nell'[archivio sicuro](#backup-secure), quello che `backup create` scrive senza password, con `secrets/instance.key` se l'archivio sicuro contiene la chiave.

- ✅ Termina con `✅ Decrypted: <path> (<size>)` e `🔒 It holds every user's data in clear: keep it private, and remove it once used.`; con la chiave dell'istanza, un'ultima riga: `🔑 It also holds the instance key: with it, every saved provider key can be read.`
- ♻️ `inspect` e `restore` accettano quello zip come qualsiasi altro, e la sua chiave cifra comunque nuovamente i segreti salvati. Per ripristinare un archivio sicuro non è necessario: `backup restore` accetta il `.lfbk` così com'è.
- 🔒 Lo zip contiene in chiaro i dati di ogni utente, e solo il suo proprietario lo legge (`0600`): l'utente che ha eseguito il comando, o l'utente del server quando il comando è passato a quello.
- 👤 Dove esiste una directory dei dati e lo esegui come root, ad esempio con `docker compose exec`, legge prima `--password-file` come root (funziona un Docker secret di root), poi passa al proprietario della directory dei dati, come fanno gli altri comandi.
- 📂 Quindi lo zip appartiene all'utente del server, e `-o` deve essere scrivibile da quell'utente ([Eseguire il backup con Docker](docker.md#backup-docker)). Se non riesce a passare, si ferma prima di leggere l'archivio o chiedere la password: `❌ cannot switch to the owner of <path> (<uid>:<gid>): <reason>. Run the command as that user.`
- ❌ Esce con `1` quando:
    - non riesce a leggere il file, ad esempio uno che solo root legge dopo il passaggio all'utente del server: `❌ Cannot read <path>: <reason> (archive_unreadable)`, prima della password;
    - il file non è un archivio sicuro: `❌ <path> is not a secure backup: a plain .zip needs no decrypting (not_an_envelope)`;
    - la password non lo apre (`wrong_password`), è danneggiato (`envelope_damaged`: nulla resta in `-o`) o proviene da un LibreFolio più recente (`envelope_unsupported`);
    - non può scrivere in `-o`: `❌ Cannot write <path>: <reason>`, una volta fornita la password; nulla resta lì.

### `-o`, `--output FILE` {: #decrypt-output }

Il file dello zip, che non deve ancora esistere. Uno esistente viene rifiutato prima della password, `❌ <path> already exists: choose another name`, nulla scritto.

**Predefinito**: nessuno, l'opzione è obbligatoria. Un percorso relativo parte dalla radice del progetto, come con `create`.

### `--password-file FILE`, `--password-stdin` {: #decrypt-password }

La password, da un file o dallo standard input ([Da dove viene la password](#secure-password)).

**Predefinito**: chiesta una volta al terminale.

### `--identity-file FILE` {: #decrypt-identity }

La chiave privata di un [archivio sigillato](sealed.md#backup-sealed).

**Predefinito**: nessuno.
