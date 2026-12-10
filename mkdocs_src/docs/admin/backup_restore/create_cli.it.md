# ⌨️ Dalla riga di comando {: #command-line }

**Nel terminale del server**, dalla cartella con `docker-compose.yml` (Docker) o dalla cartella di LibreFolio (installazione host):

```bash
# Docker: the archive appears in its own folder of ./LibreFolio-data/backups/ on the host
docker compose exec librefolio python dev.py backup create

# Host installation: the archive goes into its own folder of backups/ in the data directory
pipenv run ./dev.py backup create

# A secure backup (.lfbk): the password is asked twice
docker compose exec librefolio python dev.py backup create --encrypt
```

Il comando stampa il percorso dell'archivio e il suo `SHA-256:`.

- 🗃️ Senza `--output`, l'archivio resta sul server, in una cartella propria dentro `backups/` ([Backup conservati sul server](kept.md#kept-backups)).
- 📁 `--output` (`-o`) copia l'archivio in un'altra cartella già esistente, o con un nome a tua scelta; nulla resta in `backups/`. Con Docker il percorso è dentro il container: usa una cartella montata dall'host.
- 🔒 Solo il proprietario dell'archivio può leggerlo (`0600`): con Docker, l'utente del container.
- 🔐 `--encrypt` crea un [backup protetto](secure.md#secure), `librefolio-backup-<date>-<time>.lfbk`, e chiede la password due volte al terminale. In alternativa: `--password-file FILE`, un file con la sola password (le interruzioni di riga alla sua fine non contano), come un secret Docker; oppure `--password-stdin`, una riga dello standard input da una pipe (al terminale, il comando la chiede senza mostrarla). Ciascuna opzione rende il backup protetto da sola, con o senza `--encrypt`; non si usano insieme.
- 🙈 Non esiste `--password`: ogni utente del server legge i comandi in esecuzione (`ps`) e la shell li conserva nella cronologia.
- 📏 Regole della password, come in Impostazioni › Amministrazione › Backup: almeno 12 caratteri, una lettera maiuscola, una lettera minuscola, una cifra e un simbolo. Altrimenti il comando si arresta prima di scrivere qualsiasi cosa: `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Senza un terminale (cron, script), `--encrypt` da solo si arresta: `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.
- 📖 Ogni opzione, avviso ed errore: [Eseguire il backup dell'istanza](../cli_backup/index.md#backup) e [Eseguire il backup con Docker](../cli_backup/docker.md#backup-docker) in Strumenti di amministrazione CLI: Backup.

??? example "🐳 La password dei backup come secret Docker"

    1. **Accanto a `docker-compose.yml`**, scrivi la sola password in un file, come `backup_password.txt`, mai in `LibreFolio-data/` (chi avesse i dati avrebbe anche la password). Poi `chmod 600 backup_password.txt` e conserva una copia della password altrove: se perduta, non può essere recuperata.
    2. **In `docker-compose.yml`**, aggiungi le righe contrassegnate e lascia il resto del servizio com'è. Se il file ha già elenchi `secrets:`, come per `JWT_SECRET_FILE` («Segreti nei file» in [Variabili d'ambiente](../configuration/index.md)), aggiungi lì le righe.

        ```yaml
        services:
          librefolio:
            secrets:                              # added
              - backup_password                   # added
        secrets:                                  # added
          backup_password:                        # added
            file: ./backup_password.txt           # added
        ```

        Esegui `docker compose up -d`: il container viene ricreato con il secret.

    3. **Nel terminale del server**, crea il backup con il percorso del secret nel container:

        ```bash
        docker compose exec librefolio python dev.py backup create --password-file /run/secrets/backup_password
        ```
