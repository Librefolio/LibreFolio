# 📦 Creare un archivio {: #create-an-archive }

**Dove: terminale del server, cartella di LibreFolio** (Docker: [all'interno del container](docker.md#backup-docker)).

```bash
# Keep an archive in its own folder of <data dir>/backups/, and print its SHA-256
pipenv run ./dev.py backup create

# Copy it into another folder instead, which must already exist
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/

# Or give the archive a name of your own
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/before-update.zip

# A secure archive (.lfbk): the password is asked twice
pipenv run ./dev.py backup create --encrypt -o /mnt/nas/librefolio/
```

Risultato: l'archivio zip, nel posto scelto con le opzioni seguenti, e il suo checksum stampato.

---

## ⚙️ Opzioni {: #create-options }

### `-o`, `--output PATH` {: #create-output }

**L'archivio viene copiato lì**, e nulla resta in `backups/`. Una cartella esistente riceve l'archivio con il suo nome predefinito; qualsiasi altro percorso, anche con una `/` finale, è il file dell'archivio, che non deve esistere e non viene mai rinominato.

**Predefinito**: **l'archivio resta sul server**, in una cartella dedicata dentro `backups/`: `backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip` (momento, origine `cli`, codice breve), spostato lì dalla [cartella di lavoro](../filesystem.md#work-folder) una volta costruito. Compare in **Impostazioni › Amministrazione › Backup** e nella pulizia automatica: [Backup conservati sul server](../backup_restore/kept.md#kept-backups).

Il percorso viene verificato prima che il backup inizi: il comando deve poter scrivere lì.

```mermaid
flowchart LR
    B["Costruito in<br/>cartella di lavoro"] --> O{"-o indicato?"}
    O -- no --> K["Conservato nella sua cartella<br/>di backups/"]
    O -- sì --> M{"-o lo riceve?"}
    M -- sì --> X["Spostato lì"]
    M -- no --> L["File sciolto<br/>in backups/, exit 1"]
    L -. backups/ refuses too .-> J["Resta nella cartella di lavoro:<br/>spostalo subito"]
```

Ogni archivio viene costruito prima nella [cartella di lavoro](../filesystem.md#work-folder), fuori dalla directory dei dati, qualunque cosa dica `-o`; il suo stato viene scritto in `backups/.jobs/`, quindi `backups/` deve essere una cartella reale anche con `-o`.

### `--encrypt` {: #create-encrypt }

Un [archivio sicuro](secure.md#backup-secure) `.lfbk`, con la password richiesta due volte al terminale.

**Predefinito**: disattivato, un archivio zip.

### `--password-file FILE`, `--password-stdin` {: #create-password }

Un archivio sicuro con la password da un file o dallo standard input, senza `--encrypt`.

**Predefinito**: disattivato. Da dove può arrivare la password: [Un archivio sicuro](secure.md#secure-password).

### `--recipient age1…`, `--sealed` {: #create-sealed }

Un [archivio sigillato](sealed.md#backup-sealed) `.tar`, senza password da fornire.

**Predefinito**: disattivato.

---

## 💡 Da sapere {: #create-good-to-know }

- ✅ Termina con `✅ Backup written: <path>`, la dimensione, il tempo impiegato e `SHA-256: <checksum>`: confronta quel checksum con quello del file una volta che è su un altro disco. Codice di uscita `0` quando l'archivio si trova dove richiesto, avvisi inclusi; `1` altrimenti, e per un [database danneggiato](#create-damaged) senza `-o`.
- 🟢 Il server continua a funzionare e a scrivere: il database viene copiato con `VACUUM INTO` di SQLite, un'istantanea coerente, poi la copia passa il controllo di integrità e il controllo delle chiavi esterne. Una copia che non supera il controllo di integrità viene rifatta, fino a tre copie.
- 🏷️ Il nome è il momento in cui il backup inizia, in UTC: `librefolio-backup-20261015-121500.zip` (`.lfbk` per un archivio sicuro). Un nome già presente in una cartella `--output` diventa `…-2.zip`, poi `-3`: un archivio non sostituisce mai un file.
- 🚦 Un backup alla volta: se ne è in esecuzione un altro, il comando si ferma e chiede di riprovare più tardi.
- 🔒 Senza una password l'archivio non è cifrato: viene scritto con `0600`, solo per il suo proprietario. Conservalo, insieme a ogni copia, riservato quanto la directory dei dati. Il comando te lo ricorda: `🔒 The archive holds every user's data: keep it private.`

??? info "💽 Spazio, e un `-o` che fallisce"

    - **Spazio**: verificato prima della scrittura, nella cartella di lavoro, e di nuovo prima che un archivio conservato passi in `backups/`: [Lo spazio che richiede un backup](../backup_restore/space.md#backup-space). Per un backup conservato la [pulizia automatica](../backup_restore/kept.md#backup-cleanup) può prima fare spazio. Spazio insufficiente, oppure un disco o una quota che si riempie durante il backup → `❌ Backup failed (backup_no_space): not enough free space`.
    - Con `-o` su un disco diverso dalla cartella di lavoro, lo spazio lì viene verificato dopo aver costruito l'archivio e averne conosciuto la dimensione. Le cartelle mancanti di `-o` vengono create solo al momento dello spostamento, quindi un backup non riuscito non lascia dietro di sé una cartella vuota.
    - **Un `-o` che non può ricevere l'archivio finito**: è comparso nel frattempo un file con quel nome, cartelle che non possono essere create, l'altro disco pieno, un errore di scrittura. L'archivio resta in `backups/` come file sciolto, fuori dall'elenco dei backup conservati e mai rimosso dalla pulizia automatica. Codice di uscita `1`.
    - Uno spostamento che fallisce a metà non lascia dietro di sé file parziali.
    - **`backups/` deve essere una cartella reale**, mai un collegamento a un NAS o a un altro disco: ogni backup registra lì il proprio stato, anche con `-o`. Un collegamento, o un file, al suo posto → `❌ <data dir>/backups is not a plain folder (a link, or a file): …`.
    - Un archivio sicuro termina con `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.`

### 🩺 Un database danneggiato {: #create-damaged }

Quando tre copie su tre non superano il controllo di integrità, qualcosa nel database è danneggiato:

- **Senza `-o`** il backup non resta in `backups/`, così non prende mai il posto di uno integro. Il comando stampa `❌ Backup not kept: the database failed its integrity check, three copies out of three`, poi il percorso dell'archivio nella [cartella di lavoro](../filesystem.md#work-folder), e termina con codice di uscita `1`. Sposta ora l'archivio se lo vuoi: il prossimo avvio del server lo rimuove, e così fa anche il prossimo backup dopo un'ora.
- **Con `-o`** l'archivio va dove hai chiesto, con un avviso e codice di uscita `0`.

Come tornare a un database integro: [Un database danneggiato](../backup_restore/damaged_database.md#damaged-database).

??? note "⚠️ Avvisi ed errori — cosa significano i messaggi"

    **Avvisi**: l'archivio viene comunque scritto.

    - `The database failed its integrity check` (con `-o`; senza, vedi [Un database danneggiato](#create-damaged)) o `The database has foreign-key violations`: il database è nell'archivio così com'è; `backup inspect` mostra il risultato del controllo.
    - `Left out (<n>): links, special files, files or folders that could not be read, or files removed during the backup`, poi le voci, al massimo 50: non sono nell'archivio. I collegamenti non vengono mai seguiti, anche quando un'intera cartella come `custom-uploads/` è un collegamento a un altro disco.
    - `The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`: un [archivio sicuro](secure.md#backup-secure) senza la chiave.

    **Non dove richiesto**: l'archivio viene scritto, codice di uscita `1`.

    - `⚠️ <reason>: the archive was written to <path> instead`, poi le righe abituali: `-o` non ha potuto ricevere l'archivio, che si trova in `backups/` come file separato, fuori dall'elenco dei backup conservati. Spostalo dove vuoi.
    - `❌ The archive could not be moved to --output`: nemmeno `backups/` ha potuto riceverlo. Si trova nella [cartella di lavoro](../filesystem.md#work-folder): spostalo fuori ora, perché il prossimo avvio del server lo rimuove, e così fa anche il prossimo backup dopo un'ora.

    **Errori**: nessun archivio scritto, codice di uscita `1`.

    - `❌ No data directory at <path>` o `❌ No database at <path>: nothing to back up`: il comando usa la [directory dei dati](../filesystem.md) con cui LibreFolio è configurato; controlla `LIBREFOLIO_DATA_DIR`.
    - `❌ <path> already exists: choose another name or folder`, `❌ <path> is not a folder: choose another path` (un file occupa il posto dove il percorso richiede una cartella) o `❌ cannot write into <folder>: choose another folder, or run the command as a user who can`: `-o` non può ricevere l'archivio. Il backup non è iniziato.
    - `❌ <data dir>/backups is not a plain folder (a link, or a file): …`: rendi di nuovo `backups/` una cartella reale. `❌ The backup could not run in <data dir>/backups: <reason>`: la cartella del backup non può essere creata lì, ad esempio perché la directory dei dati non è scrivibile.
    - Una riga `❌` che nomina una cartella della cartella di lavoro: infrange una delle regole di [`LIBREFOLIO_WORK_DIR`](../configuration/server.md#librefolio-work-dir) (un link, un file, di un altro utente, leggibile da altri).
    - `❌ Backup failed (backup_no_space): not enough free space`: spazio insufficiente all'inizio, oppure un disco o una quota che si è riempita durante il backup, anche a metà di un file. Libera spazio sul disco della cartella di lavoro oppure, per un backup conservato, sul disco della directory dei dati.
    - `❌ Backup failed: the database is damaged (backup_database_damaged)`: una parte del file del database non si può leggere, quindi non se ne può fare una copia. Segui [Un database danneggiato](../backup_restore/damaged_database.md#damaged-database).
    - `❌ Backup failed (backup_failed): the cause is in the log above`: qualsiasi altro errore, ad esempio un errore di lettura a metà di un file che viene copiato nell'archivio.
    - Una parte di un file non può essere estratta da uno zip, quindi l'intero backup si ferma; un file che fallisce prima della copia viene invece escluso con l'avviso sopra.

## 🗃️ Dove restano i backup {: #backup-kept }

Il comando e l'app lasciano i backup finiti in `backups/`, una cartella ciascuno: `librefolio-backup-<date>-<time>-<origin>-<id>`, origine `cli` per il comando e `ui` per l'app.

`backups/.jobs/` contiene lo stato di un backup in corso, di uno non riuscito e del backup di un pannello di hosting finché il pannello non lo elimina, al massimo circa un'ora dopo la sua fine. I loro file sono nella [cartella di lavoro](../filesystem.md#work-folder).

| Cosa farne | Dove |
| --- | --- |
| Elencarli, scaricarli, eliminarli | **Impostazioni › Amministrazione › Backup**, oppure **File › Backup** (solo amministratori): [Backup conservati sul server](../backup_restore/kept.md#kept-backups) |
| La pulizia automatica elimina da sola i più vecchi, mai il più recente né l'ultimo integro: dimensione totale ed età massima, entrambe facoltative | [Pulizia automatica](../backup_restore/kept.md#backup-cleanup). Il comando le applica dopo ogni backup, come fa l'app |
| Verificare o ripristinare un archivio conservato dalla riga di comando | `backup inspect` o `backup restore`, con il percorso stampato da `backup create` |

💽 Una copia sul disco dei tuoi dati non è un vero backup: copia l'archivio su un altro disco, oppure usa `--output`.

??? info "Dati di una versione precedente"

    Una cartella con origine `panel` contiene il backup di un pannello di hosting conservato da una versione precedente: l'elenco lo mostra come **Pannello di hosting** ([Sul disco](../backup_restore/kept.md#on-disk)).
