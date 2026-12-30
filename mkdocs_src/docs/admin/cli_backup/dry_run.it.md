# 🧪 Provare un ripristino su una copia {: #backup-restore-dry-run }

**Dove: terminale del server, cartella di LibreFolio** (Docker: [all'interno del container](docker.md#backup-docker)). Funziona su qualsiasi installazione con una directory dei dati, compresa una nuova: non usa mai il database dell'istanza, e il server può continuare a funzionare.

```bash
# Check an archive for a restore, on a copy: the instance stays as it is
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --dry-run
```

Risultato: l'archivio viene estratto in una copia, `jobs/stage-<id>/` nella [cartella di lavoro](../filesystem.md#work-folder), aggiornata e verificata. Poi il report dice cosa farebbe un ripristino e la copia viene rimossa.

```mermaid
flowchart LR
    A["Archivio"] --> D{"Sicuro?"}
    D -- sì --> P["Decifra<br/>con la password"]
    D -- no --> C
    P --> C["Controlla voci<br/>e spazio"]
    C --> U["Estrai<br/>nella copia"]
    U --> R{"Revisione"}
    R -- uguale --> V
    R -- più vecchia --> M["Aggiorna<br/>la copia"]
    M --> V["Verifica database,<br/>amministratori,<br/>segreti, spazio"]
    V --> O["Report"]
    O --> X["Copia rimossa"]
    R -- sconosciuta --> F["Rifiutato<br/>con un codice"]
    C -. refused .-> F
    U -. refused .-> F
    V -. blocked .-> F
```

Le frecce tratteggiate del diagramma sono il motivo per cui una prova è sicura: qualunque cosa fermi il controllo, lo ferma sulla copia, e l'istanza non viene mai toccata.

- ✅ Termina con `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.`, codice di uscita `0`.
- ❌ Codice di uscita `1` quando l'archivio viene rifiutato o il ripristino bloccato: una riga con un codice tra parentesi, come `❌ The file is not a LibreFolio backup (not_a_backup)`. Della copia non resta nulla ([i codici](#dry-run-refusals)).
- ♻️ Senza `--dry-run`, lo stesso controllo è la prima metà di un ripristino: [Ripristinare un archivio](restore.md#backup-restore).
- 🔐 Un [archivio sicuro](secure.md#backup-secure) chiede prima la password, come fa `inspect`, e viene decifrato nella cartella di lavoro come `jobs/check-<id>/archive.zip`, rimosso una volta estratto.
- 🧹 Un controllo interrotto bruscamente lascia quell'archivio, o la sua parte `archive.zip.part`: il successivo avvio di LibreFolio lo rimuove.

---

## 🔎 Cosa verifica {: #dry-run-checks }

Sette passaggi, che si fermano al primo che rifiuta l'archivio. Il terminale mostra la fase: `… decrypting` per un archivio sicuro, `… checking`, `… unpacking`, `… upgrading`, `… verifying`.

1. **Un archivio LibreFolio**, con il suo `manifest.json`: una directory dei dati zippata a mano non lo è. Prima che venga scritto un byte, ogni voce è elencata dal manifest (o annunciata, per la chiave dell'istanza) e ha la dimensione indicata dal manifest.
    - Ogni voce è un file semplice: non una cartella, un collegamento o una voce cifrata.
    - Ogni nome è univoco, anche ignorando maiuscole e minuscole.
    - L'insieme entra nello spazio libero.
2. **Estratto**: ogni voce va in un nuovo file della copia, mai attraverso un collegamento né sopra un altro file, e il suo SHA-256 viene confrontato con il manifest. Lo schema del database viene letto senza eseguirne alcuna parte: un trigger, una vista o una tabella virtuale, che LibreFolio non crea mai, rifiuta l'archivio (`database_foreign_objects`).
3. **La revisione decide**: la revisione della migrazione (Alembic), dal manifest e confermata dal database.
    - la stessa di questo LibreFolio: ripristinato così com'è;
    - più vecchia: la copia viene aggiornata alla revisione di questo LibreFolio, in un processo separato, interrotto dopo un'ora;
    - sconosciuta, molto probabilmente più recente: `revision_unknown`. Aggiorna prima LibreFolio: un database non viene mai retrocesso.

    Poi le [correzioni post-migrazione](../cli_tools/post_migration_fixes.md#post-migration-fixes) vengono eseguite sulla copia, come a ogni avvio.

4. **Verificato prima e dopo**: prima dell'aggiornamento la copia supera il controllo di integrità di SQLite, contiene esattamente le righe contate dal manifest e nessun testo che non sia UTF-8 (LibreFolio non ne scrive, e il server non potrebbe leggerlo). Dopo l'aggiornamento supera di nuovo il controllo di integrità.
    - Le righe cambiate da una migrazione e i riferimenti interrotti (chiavi esterne), mantenuti così come sono, sono avvisi, non rifiuti.
5. **Amministratori**: senza un amministratore attivo nel backup, il ripristino viene bloccato: nessuno potrebbe gestire l'istanza in seguito.
6. **Segreti salvati**: l'istanza mantiene la propria [chiave dell'istanza](../configuration_secrets/instance_key.md#instance-key). I segreti salvati dei plugin, come la chiave API di un'origine dati, vengono cifrati nuovamente sulla copia con essa quando la loro chiave è nota:
    - l'archivio contiene la chiave che li ha cifrati, oppure
    - la fornisci con `--instance-key-file` ([La chiave dell'istanza di un'altra installazione](instance_key.md#backup-restore-instance-key)).

    Gli altri vengono contati, per essere inseriti di nuovo dopo il ripristino. Una copia senza segreti non legge nemmeno la chiave di questa istanza.

7. **Limite di spazio**: quando l'istanza ha un limite di spazio e i dati dopo il ripristino (database e file della copia, più ciò che resta) lo supererebbero, il ripristino è bloccato. Alza il limite per il comando con `LIBREFOLIO_STORAGE_LIMIT_MB` (`0` per nessun limite), oppure in **File › Avanzate**. Con un limite o senza, il ripristino è bloccato anche quando il suo avvio lascerebbe meno di 64 MB liberi sul disco dei dati: quell'avvio scrive il backup di sicurezza dei dati di ora e, con la cartella di lavoro su un altro disco, i dati ripristinati copiati ([La riserva del disco](../backup_restore/space.md#disk-reserve)).

---

## 📋 Il report: cosa significa ogni riga {: #dry-run-report }

- 📦 Chi ha creato l'archivio e quando (`Made by LibreFolio <version> (<how>) on <date> UTC`), e cosa fa un ripristino con il database: `this LibreFolio's own: restored as it is`, oppure `upgraded on the copy to <revision> (<n> migrations)`, poi ogni migrazione con la prima riga della sua descrizione.
- 🩹 Le correzioni post-migrazione che hanno cambiato qualcosa sulla copia, se presenti.
- 🔢 Righe, tabelle e dimensione del database, poi le tabelle le cui righe sono cambiate con l'aggiornamento, come `<table> (<before> → <after>)`, con `—` per una tabella che non esisteva.
- 📁 Numero e dimensione dei file, e `Secure backup: decrypted with its password` per un archivio sicuro.
- 🗝️ La chiave dell'istanza: `Instance key: included` o `Instance key: not included`, oppure `Instance key: not included; given with --instance-key-file` con quell'opzione.
- 🔑 Le chiavi salvate dei provider di dati: `Saved provider keys: <n> re-encrypted with this instance's key`. Quelle che la chiave dell'archivio, o la chiave fornita, non ha letto, o tutte quando non c'è alcuna chiave: `⚠️ <n> saved provider keys cannot be read with this instance's key: enter them again after the restore`.
- 👑 Gli amministratori, e cosa significherà un ripristino per tutti: `After a restore you sign in with one of them, with the password of then; every session open now ends.` e `Invitations and links sent before the restore will have expired: send them again if needed.`

### ⚖️ I totali di controllo del registro {: #dry-run-ledger }

La liquidità di ogni broker in ciascuna valuta e la quantità di ogni posizione, dalle sole transazioni, senza prezzo, tasso di cambio, costo o data. Sono registrati nel manifest alla creazione, e riletti sulla copia una volta aggiornata. Una differenza è un avviso, mai un rifiuto: una migrazione può correggere i dati.

| Riga | Significato |
| --- | --- |
| `Ledger totals: the same as when the backup was made` | Nulla è cambiato |
| `⚠️ Ledger totals differ from the backup's (<n> lines):` | Seguono le righe che differiscono, prima la liquidità, al massimo 20; `… and <n> more` conta quelle escluse |
| `Ledger totals: not recorded in this archive` | Un archivio creato senza di essi, o i cui totali non potevano essere letti alla creazione |
| `Ledger totals: recorded by another version of the method, not compared` | I due metodi non possono essere confrontati |
| `⚠️ Ledger totals: could not be read on the copy` | I totali della copia non hanno potuto essere calcolati |

Ogni riga che differisce si legge `broker <id>, <currency> cash: <before> → <after>` oppure `broker <id>, asset <id> quantity: <before> → <after>`: l'importo del backup prima della freccia, quello della copia dopo, `—` per zero. I numeri sono quelli degli indirizzi `/brokers/<id>` e `/assets/<id>` nell'app: confronta le righe con l'istanza da cui proviene il backup.

!!! example "Una riga che differisce"

    `broker 3, EUR cash: 1000.00 → 950.00`: sul backup, il broker 3 deteneva 1.000,00 EUR di liquidità; sulla copia aggiornata ne ha 950,00 EUR. Una transazione di 50,00 EUR manca o è stata modificata tra i due.

### ⚠️ Avvisi e blocchi {: #dry-run-warnings }

Gli avvisi lasciano proseguire il ripristino:

- `The upgrade changed the rows of some tables (listed above)`
- `The backup's database has broken references: they are kept as they are`
- `The upgrade added broken references to the copy`
- `The ledger's totals differ from those the backup recorded (listed above)`
- `The ledger's totals could not be read on the copy`
- `Some currency codes in the backup are not ISO 4217 codes, names or numbers an earlier version saved: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them after the restore)`, come spiega [Codici valuta che non sono codici ISO](../cli_tools/currency_codes.md#currency-codes).

👥 Un backup con più account attivi di quanti ne consenta `LIBREFOLIO_MAX_USERS` aggiunge una riga, una volta, senza nomi né indirizzi: `⚠️ The backup holds <n> active accounts; this instance accepts <m> (LIBREFOLIO_MAX_USERS): at the first sign-in the administrator chooses who keeps access, the others are deactivated (not deleted)`.

Questa riga informa soltanto: `backup restore --yes` conferma e `--dry-run` esce con `0`, come per qualsiasi backup.

I blocchi fermano il ripristino:

- `❌ The backup has no active administrator: after a restore nobody could manage the instance`;
- `❌ The data after the restore would take <size>, past the space limit of <n> MB: set LIBREFOLIO_STORAGE_LIMIT_MB to at least <m> for this command (0 for no limit), or raise the limit in Files › Advanced, and check again`, con `; the disk also needs at least <size> more free` quando manca spazio anche sul disco;
- `❌ The restore would leave the disk with less free than the 64.0 MB LibreFolio always keeps: free at least <size> on it, and check again`, quando manca solo il disco.

---

## 💡 Da sapere {: #dry-run-good-to-know }

- 💽 La copia richiede spazio libero sul disco della cartella di lavoro: il contenuto estratto dell'archivio, più il doppio del suo database per l'aggiornamento, più 64 MB (`backup inspect` mostra quelle dimensioni). L'archivio viene letto dove si trova, mai copiato.
- 🔐 Un archivio sicuro richiede anche spazio per l'archivio decifrato, circa la sua dimensione, nella stessa cartella di lavoro, finché non viene estratto.
- ⛔ Spazio insufficiente → il controllo si ferma prima dell'estrazione, con i byte necessari (`no_space`); anche un disco che si riempie durante il controllo lo ferma.
- 📦 Un archivio che una volta estratto supera `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` viene rifiutato con `unpacked_too_large`, prima di estrarre qualsiasi cosa: [Limitare la dimensione estratta](../backup_restore/restore_limits.md#restore-size-limit). Per togliere il limite per un singolo comando, anteponi `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0`:

    ```bash
    # Host
    LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 pipenv run ./dev.py backup restore <archive>
    
    # Docker
    docker compose exec -e LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 librefolio python dev.py backup restore <archive>
    ```

    Un limite illeggibile ferma il comando prima di `🔎 Checking … on a copy`, codice di uscita `1`: `❌ LIBREFOLIO_BACKUP_MAX_RESTORE_MB: expected a whole number of megabytes, 0 for no limit (backup_restore_unavailable)`.

- 🚦 Un archivio alla volta: se è in corso un altro controllo, `❌ Another archive is being checked (from the web interface or another command): try again when it ends`.
- 🆕 È necessaria solo la directory dei dati, altrimenti `❌ No data directory at <path>`. Come con `-o`, un percorso relativo parte dalla radice del progetto.
- 🔗 Mantieni come cartelle reali `.restore/` e `.restore/stage/` nella directory dei dati, e `jobs/` nella [cartella di lavoro](../filesystem.md#work-folder): un collegamento, o un file, al loro posto → `❌ <path> is not a plain folder (a link, or a file): the check needs plain folders in the data and work folders`.

---

## ❌ Rifiuti: cosa significano i codici {: #dry-run-refusals }

| Codice | Perché l'archivio viene rifiutato |
| --- | --- |
| `not_a_backup` | Non è uno zip, o è uno zip senza il manifest che LibreFolio scrive, come una directory dei dati zippata a mano |
| `password_required` | Un archivio sicuro, e nessuna password: nessun terminale su cui chiedere e nessuna delle opzioni `--password-file` e `--password-stdin` |
| `wrong_password` | La password non apre l'archivio sicuro: non è quella con cui è stato creato, oppure l'inizio del file è stato modificato |
| `envelope_damaged` | L'archivio sicuro è danneggiato, troncato, o è stato modificato dopo la sua creazione |
| `envelope_unsupported` | L'archivio sicuro proviene da un LibreFolio più recente, o richiede impostazioni che questo non accetta: aggiorna prima LibreFolio |
| `instance_key_unreadable`, `instance_key_invalid` | Il file fornito con `--instance-key-file` non può fornire la chiave, oppure la chiave è più corta di 32 caratteri: [La chiave dell'istanza di un'altra installazione](instance_key.md#backup-restore-instance-key) |
| `archive_unreadable`, `archive_damaged` | Il file non può essere letto, oppure lo zip è danneggiato |
| `manifest_newer_format` | Il formato dell'archivio è più recente di quello che questo LibreFolio legge: aggiorna prima LibreFolio |
| `manifest_invalid`, `manifest_unreadable`, `manifest_too_large` | Il manifest è danneggiato o non valido |
| `unexpected_entry`, `missing_entry` | L'archivio contiene una voce che il manifest non elenca, oppure manca di voci che elenca; per la chiave dell'istanza, una voce che il manifest non annuncia, o una che annuncia e che l'archivio non ha |
| `duplicate_entry` | Una voce compare due volte, anche quando cambia solo maiuscole/minuscole del nome, oppure si trova dove deve stare la cartella di un'altra voce |
| `not_a_file`, `encrypted_entry`, `unsupported_entry` | Una voce è una cartella o un collegamento, è cifrata, oppure usa una compressione che LibreFolio non scrive |
| `too_many_entries` | L'archivio contiene più di 500.000 voci |
| `checksum_mismatch` | La dimensione o lo SHA-256 di una voce differisce dal manifest: l'archivio è danneggiato o è stato modificato |
| `unpacked_too_large` | Estratto, l'archivio supererebbe ciò che questa installazione accetta per un ripristino, in base alle dimensioni del manifest: `LIBREFOLIO_BACKUP_MAX_RESTORE_MB`. Nulla viene estratto |
| `no_space` | Spazio libero insufficiente per la copia |
| `stage_failed` | La copia non può essere scritta: l'errore stampato appena sopra ne indica la causa |
| `database_damaged` | Il database del backup non supera il controllo di integrità di SQLite, prima o dopo l'aggiornamento, SQLite non riesce a leggerne lo schema, oppure contiene testo che non è UTF-8 (un altro programma vi ha scritto, o è stato modificato) |
| `database_foreign_objects` | Il database del backup contiene un trigger, una vista o una tabella virtuale, che LibreFolio non crea mai: non è stato creato da LibreFolio, o è stato modificato. Usa un altro backup |
| `manifest_mismatch` | Il database del backup non è quello descritto dal suo manifest |
| `revision_missing` | Il database del backup non registra alcuna revisione della migrazione |
| `revision_unknown` | Il backup proviene da un LibreFolio più recente, o non da questo: aggiorna LibreFolio, poi verificalo di nuovo |
| `upgrade_failed` | L'aggiornamento della copia è fallito o è durato più di un'ora (l'errore stampato appena sopra ne indica la causa), oppure non ha raggiunto la revisione di questo LibreFolio |
| `post_migration_failed` | Una correzione post-migrazione è fallita sulla copia: l'errore stampato appena sopra ne indica la causa |
| `head_unknown` | Questo LibreFolio non riesce a leggere i propri script di migrazione |
