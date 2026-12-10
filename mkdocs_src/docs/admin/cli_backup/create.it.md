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

| Opzione | Effetto |
| --- | --- |
| nessuna | **L'archivio resta sul server**, in una cartella dedicata dentro `backups/`: `backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip` (momento, origine `cli`, codice breve). Nulla viene copiato o spostato. Compare in **Impostazioni › Amministrazione › Backup** e nella pulizia automatica: [Backup conservati sul server](../backup_restore/kept.md#kept-backups) |
| `-o`, `--output PATH` | **L'archivio viene copiato lì**, nulla resta in `backups/`. Una cartella esistente: l'archivio con il suo nome predefinito al suo interno. Qualsiasi altro percorso, anche con una `/` finale: il file dell'archivio, che non deve esistere e non viene mai rinominato; le cartelle mancanti vengono create solo al momento dello spostamento, quindi un backup non riuscito non lascia dietro di sé una cartella vuota. Verificato prima che il backup inizi: il comando deve poter scrivere lì |
| `--encrypt` | [Archivio sicuro](secure.md#backup-secure) `.lfbk`, password richiesta due volte |
| `--password-file FILE`, `--password-stdin` | Archivio sicuro con la password da un file o dallo standard input, senza `--encrypt` |
| `--recipient age1…`, `--sealed` | [Archivio sigillato](sealed.md#backup-sealed) `.tar`, nessuna password |

Da sapere:

- ✅ Termina con `✅ Backup written: <path>`, la dimensione e il tempo impiegato, `SHA-256: <checksum>`, eventuali avvisi e il promemoria `🔒 The archive holds every user's data: keep it private.` (archivio sicuro: `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.`). Esce con `0` quando l'archivio si trova dove richiesto, avvisi inclusi; `1` altrimenti.
- 🟢 Il server continua a funzionare e a scrivere: il database viene copiato con `VACUUM INTO` di SQLite, un'istantanea coerente, poi la copia supera il controllo di integrità e il controllo delle chiavi esterne.
- 🏷️ Il nome deriva dal momento in cui il backup inizia, in UTC: `librefolio-backup-20261015-121500.zip`, `.lfbk` per un archivio sicuro. In una cartella `--output` che contiene già quel nome, ad esempio dopo due backup nello stesso secondo: `librefolio-backup-20261015-121500-2.zip`, poi `-3`, e così via. Un archivio non sostituisce mai un file.
- 🧾 Dopo il percorso, il comando stampa `SHA-256: <64 hexadecimal digits>`, il checksum dell'archivio: confrontalo con quello del file una volta che è su un altro disco.
- 💽 **Spazio**: verificato prima della scrittura, nella `backups/` della directory dei dati, anche con `-o`: circa il doppio del database, più i file, più un piccolo margine. Spazio insufficiente, oppure un disco o una quota che si riempie durante il backup → `❌ Backup failed (backup_no_space): not enough free space`. Con `-o` su un altro disco, lo spazio lì viene verificato dopo aver costruito l'archivio e averne conosciuto la dimensione.
- 🛟 Se l'archivio finito non può andare in `-o` (è comparso nel frattempo un file con quel nome, cartelle che non possono essere create, l'altro disco pieno, un errore di scrittura) → resta in `backups/` come file separato: fuori dall'elenco dei backup conservati, mai rimosso dalla pulizia automatica. Il comando esce con `1`. Uno spostamento che fallisce a metà non lascia dietro di sé file parziali.
- 🚦 Un backup alla volta: se ne è in esecuzione un altro, il comando si ferma e chiede di riprovare quando l'altro è terminato.
- 🔒 Senza una password l'archivio non è cifrato: viene scritto con `0600`, leggibile e scrivibile solo dal suo proprietario. Conservalo, insieme a ogni copia, riservato quanto la directory dei dati.
- 🗑️ I backup in `backups/` restano finché non li elimini da **Impostazioni › Amministrazione › Backup** o dalla cartella, oppure finché la [pulizia automatica](../backup_restore/kept.md#backup-cleanup) non li rimuove, tranne il più recente. File sciolti di una versione precedente: [Backup conservati sul server](../backup_restore/kept.md#kept-backups). `backups/` si trova sul disco dei dati: copia gli archivi su un altro disco, un NAS o fuori sede, oppure scrivili lì direttamente con `-o`.
- 🔗 Mantieni `backups/` come una cartella reale, mai un collegamento a un NAS o a un altro disco: ogni archivio viene costruito lì, anche con `-o`. Un collegamento, o un file, al suo posto → `❌ <data dir>/backups is not a plain folder (a link, or a file): …`.

??? note "⚠️ Avvisi ed errori — cosa significano i messaggi"

    **Avvisi**: l'archivio viene comunque scritto.

    - `The database failed its integrity check` o `The database has foreign-key violations`: il database è nell'archivio così com'è; `backup inspect` mostra il risultato del controllo.
    - `Left out (<n>): links, special files, files or folders that could not be read, or files removed during the backup`, poi le voci, al massimo 50: non sono nell'archivio. I collegamenti non vengono mai seguiti, anche quando un'intera cartella come `custom-uploads/` è un collegamento a un altro disco.
    - `The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`: un [archivio sicuro](secure.md#backup-secure) senza la chiave.

    **Non dove richiesto**: l'archivio viene scritto, codice di uscita `1`.

    - `⚠️ <reason>: the archive was written to <path> instead`, poi le righe abituali: `-o` non ha potuto ricevere l'archivio, che si trova in `backups/` come file separato, fuori dall'elenco dei backup conservati. Spostalo dove vuoi.
    - `❌ <reason>: the archive stays in <path>. Move it within the hour: the next backup after that removes it.`: nemmeno `backups/` ha potuto riceverlo. Si trova nella cartella di lavoro, dentro `backups/.jobs/`, che il primo backup o il primo avvio di LibreFolio dopo quell'ora rimuove: spostalo fuori prima di allora.

    **Errori**: nessun archivio scritto, codice di uscita `1`.

    - `❌ No data directory at <path>` o `❌ No database at <path>: nothing to back up`: il comando usa la [directory dei dati](../filesystem.md) con cui LibreFolio è configurato; controlla `LIBREFOLIO_DATA_DIR`.
    - `❌ <path> already exists: choose another name or folder`, `❌ <path> is not a folder: choose another path` (un file occupa il posto dove il percorso richiede una cartella) o `❌ cannot write into <folder>: choose another folder, or run the command as a user who can`: `-o` non può ricevere l'archivio. Il backup non è iniziato.
    - `❌ <data dir>/backups is not a plain folder (a link, or a file): …`: rendi di nuovo `backups/` una cartella reale. `❌ The backup could not run in <data dir>/backups: <reason>`: la cartella di lavoro non può essere preparata lì, ad esempio perché la directory dei dati non è scrivibile.
    - `❌ Backup failed (backup_no_space): not enough free space`: spazio insufficiente all'inizio, oppure un disco o una quota che si è riempita durante il backup, anche a metà di un file. Libera spazio sul disco della directory dei dati.
    - `❌ Backup failed (backup_failed): the cause is in the log above`: qualsiasi altro errore, ad esempio un file che fallisce mentre viene copiato nell'archivio (un errore di lettura a metà): una parte di un file non può essere estratta da uno zip, quindi l'intero backup si ferma. Un file che fallisce prima della copia viene invece escluso con l'avviso sopra.

## 🗃️ Dove restano i backup {: #backup-kept }

Il comando, l'app e il pannello di hosting lasciano i backup finiti in `backups/`, una cartella ciascuno: `librefolio-backup-<date>-<time>-<origin>-<id>`, origine `cli` per il comando, `ui` per l'app e `panel` per il pannello di hosting. `backups/.jobs/` contiene solo un backup in corso o uno non riuscito.

| Cosa farne | Dove |
| --- | --- |
| Elencarli, scaricarli, eliminarli | **Impostazioni › Amministrazione › Backup**, oppure **File › Backup** (solo amministratori): [Backup conservati sul server](../backup_restore/kept.md#kept-backups) |
| La pulizia automatica elimina da sola i più vecchi, mai il più recente: dimensione totale ed età massima, entrambe facoltative | [Pulizia automatica](../backup_restore/kept.md#backup-cleanup). Il comando le applica dopo ogni backup, come fa l'app |
| Verificare o ripristinare un archivio conservato dalla riga di comando | `backup inspect` o `backup restore`, con il percorso stampato da `backup create` |

💽 Una copia sul disco dei tuoi dati non è un vero backup: copia l'archivio su un altro disco, oppure usa `--output`.
