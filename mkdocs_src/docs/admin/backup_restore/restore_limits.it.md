# 📤 Il limite di caricamento di un ripristino {: #restore-upload-limit }

Un amministratore carica l'archivio da Impostazioni › Amministrazione › Backup ([Ripristino da Impostazioni › Amministrazione › Backup](restore_app.md#restore-settings)), tramite `PUT /api/v1/backup/restore/upload`, e l'istanza lo verifica su una copia, come fa `backup restore --dry-run` sulla [riga di comando](../cli_backup/dry_run.md#backup-restore-dry-run). Due variabili ne limitano la dimensione massima.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** limita l'archivio così come viene inviato, compresso:

| Valore | Archivio più grande accettato |
| --- | --- |
| Non impostato, o vuoto | Nessun limite |
| `0` | Nessun limite |
| Un numero intero, come `2048` | Quel numero di megabyte, da 1024 × 1024 byte ciascuno |

1. **In `.env`**, o nell'ambiente del container:

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
3. **Nella configurazione del proxy** davanti a LibreFolio, lascia passare almeno altrettanto: Nginx con `client_max_body_size`, predefinito solo 1 MB (`client_max_body_size 2048m;` corrisponde all'esempio), e il tuo CDN, se limita la dimensione di una richiesta.

Il limite in vigore si legge in `upload_limit_mb` di `GET /api/v1/backup/restore/status`: `0` nessun limite, `null` valore illeggibile. Impostazioni › Amministrazione › Backup lo mostra sulla scheda del ripristino (*Archivi fino a 500 MB.*) e rifiuta un file più grande prima di inviarlo.

| Il caricamento risponde | Codice | Quando |
| --- | --- | --- |
| `413` | `backup_too_large`, con il limite in `limit_mb` | Archivio oltre il limite: prima di scrivere qualsiasi cosa se la richiesta ne annuncia la dimensione, altrimenti non appena il caricamento supera il limite. Nulla viene conservato |
| `413` senza `backup_too_large` | — | Proviene dal proxy, non da LibreFolio |
| `503` | `backup_upload_unavailable` | Valore che non è un numero intero (`500MB`, `-1`): il server non si arresta, ma il log di avvio contiene già `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` è `backup.upload_limit`) e ogni caricamento aggiunge al log un errore che nomina la variabile: `The upload limit of a restore cannot be read` |
| `507` | `backup_no_space` | Il disco della directory dei dati non ha spazio per l'archivio e, durante la verifica, per la sua copia estratta (quanto: [Provare un ripristino su una copia](../cli_backup/dry_run.md#backup-restore-dry-run)); anche quando il disco si dichiara pieno solo alla fine del file, come può fare un file system di rete o una quota. La verifica ha un codice proprio, `no_space`: `507` se non può nemmeno iniziare, rifiuto dell'archivio una volta avviata |
| `500` | `backup_upload_failed` | Il caricamento non può essere scritto per un altro motivo; il log contiene la causa |

**`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`** limita la dimensione estratta, in base alle dimensioni dichiarate dal manifest, prima che la verifica estragga qualsiasi cosa: uno zip può estrarre molto più della sua dimensione, sul disco della directory dei dati.
{: #restore-size-limit }

| Valore | Dimensione estratta massima di un archivio |
| --- | --- |
| Non impostato, o vuoto | Nessun limite |
| `0` | Nessun limite |
| Un numero intero, come `16384` | Quel numero di megabyte, da 1024 × 1024 byte ciascuno |

- Un archivio oltre il limite viene rifiutato prima che qualsiasi cosa sia estratta: la verifica fallisce con il codice `unpacked_too_large`, nulla della copia resta. Un archivio protetto viene prima decifrato (circa la sua dimensione), poi misurato allo stesso modo.
- Un valore impostato da te vince sempre, `0` incluso. `backup restore` sulla riga di comando segue lo stesso limite; chi esegue il server lo alza per un singolo comando con `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` davanti a esso ([Provare un ripristino su una copia](../cli_backup/dry_run.md#backup-restore-dry-run)).
- Un valore che non è un numero intero non arresta il server: il log di avvio contiene già `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` è `backup.restore_limit`), poi ogni verifica, `POST /api/v1/backup/restore/stage`, risponde `503` con il codice `backup_restore_unavailable`, l'archivio viene conservato e il log contiene un errore.
