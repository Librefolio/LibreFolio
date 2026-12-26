# 🐳 Eseguire il backup con Docker {: #backup-docker }

**Dove: terminale del server, cartella di `docker-compose.yml`.** Il comando viene eseguito all'interno del container, dove la directory dei dati è `/app/backend/data/prod-docker`.

```bash
# Scrivi un archivio: sull'host compare nella sua cartella di ./LibreFolio-data/backups/
docker compose exec librefolio python dev.py backup create

# Controllalo, con il suo percorso dentro il container
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Prova a ripristinarlo su una copia: l'istanza resta com'è
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run

# Ripristinalo: lo stesso controllo, poi digita "restore" per confermare. LibreFolio si riavvia e lo applica
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Guarda com'è andato l'ultimo ripristino, ogni volta che ti serve
docker compose exec librefolio python dev.py backup pending
```

Risultato: come sull'host; l'archivio di `backup create` si trova in una cartella dedicata, ad esempio `/app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/`, che sull'host è `./LibreFolio-data/backups/`.

- 👤 `docker compose exec` viene eseguito come root: il comando passa al proprietario della directory dei dati, incluso `backup decrypt`, e ciò che scrive appartiene all'utente del server.
- 🛑 Se non riesce a passare, si ferma e chiede di eseguirlo come quell'utente: `docker compose exec --user <uid>:<gid> librefolio python dev.py backup create`, con i numeri dal messaggio.
- 📂 `-o` e gli archivi di `inspect` e `restore` sono percorsi all'interno del container. Un archivio che si trova sull'host: copialo prima in `LibreFolio-data/`, ad esempio in `LibreFolio-data/backups/`.
- 💾 Un archivio da scrivere fuori da `LibreFolio-data/backups/`: una cartella montata dall'host, scrivibile dall'utente del server; altrove resta dentro il container e va perso quando il container viene ricreato.
- 🔑 `restore` e `decrypt` leggono l'archivio come l'utente del server: uno scritto da `backup create` va bene, uno che hai copiato deve essere leggibile da quell'utente, altrimenti `archive_unreadable`. Con l'immagine ufficiale, `sudo chown 1000:1000 <archive>` sull'host.
- ⌨️ `docker compose exec` fornisce al comando un terminale su cui chiedere. Senza, ad esempio `docker compose exec -T` in uno script, aggiungi `--yes`.
- 🔐 [Archivio sicuro](secure.md#backup-secure): `--encrypt` chiede la password su quel terminale. Con `-T`, ad esempio da cron, usa `--password-file` e un Docker secret, come `/run/secrets/backup_password`: [l'esempio](../backup_restore/create_cli.md#command-line) in Backup, ripristino e spostamento dell'istanza mostra le righe da aggiungere a `docker-compose.yml`.
- 🔓 Lo zip di `backup decrypt` appartiene all'utente del server: forniscigli un `-o` scrivibile da quell'utente, in `LibreFolio-data/backups/` o in una cartella montata dall'host. Ad esempio:

    ```bash
    docker compose exec librefolio python dev.py backup decrypt /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk -o /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.zip
    ```

- 🔏 [Archivio sigillato](sealed.md#backup-sealed), senza terminale: `docker compose exec -T librefolio python dev.py backup create --sealed` legge `LIBREFOLIO_BACKUP_RECIPIENTS` dall'ambiente del container, che `env_file: .env` popola; dopo una modifica di `.env`, `docker compose up -d` ricrea il container.
- 🗝️ Per aprirne uno nel container, fornisci a `--identity-file` un percorso al suo interno; meglio, aprilo sul tuo computer, dove si trova la chiave privata ([Aprire un backup sigillato](../backup_sealed.md#sealed-open)).
- 🔁 Dopo un primo avvio che fallisce sui dati ripristinati, il container si riavvia da solo (`restart: unless-stopped`, in entrambi i file compose forniti da LibreFolio), e quell'avvio riporta i dati com'erano, dal backup di sicurezza.
- ♻️ Un ripristino in attesa del prossimo avvio conserva la sua copia controllata dentro il container: applicalo con `docker compose restart librefolio`, mai con `docker compose down` o un `up -d` che ricrea il container.
- 🔒 Sull'host, gli archivi appartengono all'utente del container, e solo quell'utente li legge: con un altro utente host, copiali con `sudo cp -a`.
- 💻 Da un checkout dei sorgenti, `./dev.py docker exec backup create` fa lo stesso.
