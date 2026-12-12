# 🗄️ Tenere le copie fuori dal server {: #keep-copies }

`backups/` è nella directory dei dati, sullo stesso disco: un backup lì non sopravvive alla perdita del disco. Un archivio scaricato da Impostazioni è già fuori dal server; dalla riga di comando, scrivi gli archivi su un altro disco, un NAS o fuori sede, secondo una pianificazione.

---

## 🌙 Ogni notte con cron {: #cron }

**Nel `crontab` dell'utente che esegue LibreFolio** (`crontab -e`), ogni notte alle 03:30:

=== "Installazione host"

    `--output` scrive l'archivio direttamente sul NAS:

    ```text
    30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /mnt/nas/librefolio/
    ```

=== "Docker"

    Aggiungi `-T`: cron non fornisce un terminale al comando. L'archivio finisce in una cartella propria in `LibreFolio-data/backups/`, dove la [pulizia automatica](kept.md#backup-cleanup), una volta impostata, impedisce al disco di riempirsi: copialo altrove con il tuo strumento abituale.

    ```text
    30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create
    ```

**Archivi [protetti](secure.md#secure)**: aggiungi `--password-file` con un file che contiene la password, dato che cron non ha un terminale su cui chiederla. Con Docker, il secret di [La password come secret Docker](create_cli.md#docker-secret):

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create --password-file /run/secrets/backup_password
```

- 📁 La cartella di `--output` deve esistere quando il comando viene eseguito: monta prima il NAS. Un percorso che non è una cartella esistente diventa il nome dell'archivio.
- 🔢 Il comando stampa ciò che ha fatto ed esce con `1` quando l'archivio non è dove hai chiesto: conserva l'output, o fai in modo che cron te lo invii per email.
- 🧭 cron ha un `PATH` breve: se non trova `pipenv` o `docker`, scrivi il percorso completo (`command -v pipenv` lo stampa).
- 🗑️ LibreFolio non elimina nessuno di questi archivi: rimuovi tu quelli vecchi. Conservane diversi, e l'ultimo creato prima di ogni aggiornamento.
- 🔑 Conserva anche una copia di `.env`, riservata quanto gli archivi: nessun archivio la contiene. E una copia di `secrets/`, a meno che i tuoi archivi non siano protetti: uno in chiaro o [sigillato](../backup_sealed.md#sealed) lascia fuori la chiave dell'istanza ([La chiave dell'istanza](instance_key.md#instance-key)).
- 🔏 Archivi notturni che il server stesso non può aprire, senza un file di password sul suo disco: [Ogni notte con cron](../backup_sealed.md#sealed-cron), in Backup sigillati.

---

## 🧰 Backup con restic o Backrest {: #restic }

LibreFolio scrive l'archivio; uno strumento di backup lo porta fuori sede e ne conserva una cronologia. [restic](https://restic.net/) copia una cartella, cifrata, su S3, Backblaze B2, SFTP e altro, e dimentica le copie vecchie secondo una tua regola. [Backrest](https://github.com/garethgeorge/backrest) è un'interfaccia web per restic, con il proprio scheduler; entrambi leggono soltanto la cartella degli archivi.

Ricetta notturna, installazione host. **In un file privato** (`chmod 600`), le variabili di restic:

```bash
# /etc/librefolio-restic.env: where the copies go, and the file with restic's password
RESTIC_REPOSITORY=sftp:backup@nas.example:/srv/restic/librefolio
RESTIC_PASSWORD_FILE=/root/.restic-librefolio-password
```

**Nel `crontab`**:

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /var/backups/librefolio/ && . /etc/librefolio-restic.env && restic backup /var/backups/librefolio/ && restic forget --keep-daily 7 --keep-weekly 4 --prune && find /var/backups/librefolio/ -name 'librefolio-backup-*' -mtime +2 -delete
```

La riga crea l'archivio, invia la cartella, conserva sette copie giornaliere e quattro settimanali nel repository e rimuove gli archivi locali più vecchi di due giorni.

- 🐳 **Con Docker**, crea l'archivio con la riga Docker di [Ogni notte con cron](#cron) e fornisci a restic la cartella host `LibreFolio-data/backups/`.
- 🖥️ **Con Backrest**, aggiungi un piano su quella cartella, con la sua pianificazione e conservazione, e lascia `backup create` in cron.
- 🔐 **La password di restic è una chiave per tutti i tuoi dati**: chi la possiede legge ogni copia. Riservata quanto la password di un [backup protetto](secure.md#secure), con una copia altrove: se perduta, il repository non può più essere letto.
- 🔑 **Nessuna chiave pubblica.** restic usa la sua password sia per scrivere sia per leggere: il server che invia le copie può anche leggerle. Se è un problema, invia [backup sigillati](../backup_sealed.md#sealed-cron) (`--sealed`), che solo la tua chiave privata apre. Anche i [backup protetti](secure.md#secure) (`--password-file`) funzionano, ma la loro password risiede in un file sullo stesso server.
- 📦 **Poco da deduplicare.** Ogni archivio è compresso, uno protetto è cifrato: restic memorizza quasi per intero ciascun archivio. Pianifica lo spazio del repository per le copie che conservi.
- 🧪 **Prova un ripristino prima di averne bisogno.** `restic restore latest --target /tmp/librefolio-check`, poi verifica l'archivio con [`backup restore --dry-run`](check.md#check).
