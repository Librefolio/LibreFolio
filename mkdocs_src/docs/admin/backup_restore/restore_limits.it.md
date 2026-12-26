# 📤 Limiti di dimensione del ripristino {: #restore-upload-limit }

Un amministratore carica l'archivio da [Impostazioni › Amministrazione › Backup](restore_app.md#restore-settings), tramite `PUT /api/v1/backup/restore/upload`, e l'istanza lo verifica su una copia, come fa `backup restore --dry-run` sulla [riga di comando](../cli_backup/dry_run.md#backup-restore-dry-run). Due variabili limitano la dimensione massima di un archivio; entrambe sono disattivate per impostazione predefinita.

| Variabile | Cosa limita | Disattivata |
| --- | --- | --- |
| `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` | L'archivio così come viene inviato, compresso | Non impostata, vuota o `0` |
| `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` | L'archivio una volta estratto, in base alle dimensioni dichiarate dal suo manifest | Non impostata, vuota o `0` |

Un numero intero, come `2048`, indica quel numero di megabyte, da 1024 × 1024 byte ciascuno.

---

## 📤 Limitare il caricamento {: #upload-limit }

1. **In `.env`**, o nell'ambiente del container:

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
3. **Nella configurazione del proxy** davanti a LibreFolio, lascia passare almeno altrettanto: Nginx con `client_max_body_size`, predefinito solo 1 MB (`client_max_body_size 2048m;` corrisponde all'esempio), e il tuo CDN, se limita la dimensione di una richiesta.

Impostazioni › Amministrazione › Backup mostra il limite sulla scheda del ripristino (*Archivi fino a 500 MB.*) e rifiuta un file più grande prima di inviarlo. L'API lo legge in `upload_limit_mb` di `GET /api/v1/backup/restore/status`: `0` nessun limite, `null` valore illeggibile.

??? info "📡 Cosa risponde il caricamento"

    | Il caricamento risponde | Codice | Quando |
    | --- | --- | --- |
    | `413` | `backup_too_large`, con il limite in `limit_mb` | Archivio oltre il limite: prima di scrivere qualsiasi cosa se la richiesta ne annuncia la dimensione, altrimenti non appena il caricamento supera il limite. Nulla viene conservato |
    | `413` senza `backup_too_large` | — | Proviene dal proxy, non da LibreFolio |
    | `503` | `backup_upload_unavailable` | Valore che non è un numero intero (`500MB`, `-1`): il server non si arresta, ma il log di avvio contiene già `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` è `backup.upload_limit`), e ogni caricamento scrive nel log `The upload limit of a restore cannot be read` |
    | `507` | `backup_no_space` | Il disco della [cartella di lavoro](../filesystem.md#work-folder) non ha spazio per l'archivio, oppure, durante la verifica, per la sua copia estratta (quanto: [Verificare un backup](check.md#compare)); anche quando il disco si dichiara pieno solo alla fine del file, come può fare un file system di rete o una quota. La verifica ha un codice proprio, `no_space`: `507` se non può nemmeno iniziare, rifiuto dell'archivio una volta avviata |
    | `500` | `backup_upload_failed` | Il caricamento non può essere scritto per un altro motivo; il log contiene la causa |

---

## 📦 Limitare la dimensione estratta {: #restore-size-limit }

Uno zip può estrarre molto più della sua dimensione, sul disco della cartella di lavoro. `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` fissa il massimo a cui può estrarsi, controllato in base alle dimensioni dichiarate dal manifest prima che qualsiasi cosa venga estratta:

```bash
LIBREFOLIO_BACKUP_MAX_RESTORE_MB=16384
```

- 🚫 Un archivio oltre il limite viene rifiutato prima che qualsiasi cosa sia estratta: la verifica fallisce con il codice `unpacked_too_large`, e nulla della copia resta. Un archivio protetto viene prima decifrato (circa la sua dimensione), poi misurato allo stesso modo.
- ⌨️ `backup restore` sulla riga di comando segue lo stesso limite. Un valore impostato da te vince sempre, `0` incluso: chi esegue il server alza il limite per un singolo comando con `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` davanti a esso ([Provare un ripristino su una copia](../cli_backup/dry_run.md#backup-restore-dry-run)).

??? info "⚠️ Un valore che non è un numero intero"

    Non arresta il server: il log di avvio contiene già `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` è `backup.restore_limit`). Poi ogni verifica, `POST /api/v1/backup/restore/stage`, risponde `503` con il codice `backup_restore_unavailable`; l'archivio viene conservato e il log contiene un errore.

---

<nav class="lf-step-nav" markdown>
[← 2. Verificare un backup](check.md){ .lf-step-nav__prev }
[Cosa comporta →](index.md#what-follows){ .lf-step-nav__next }
</nav>
