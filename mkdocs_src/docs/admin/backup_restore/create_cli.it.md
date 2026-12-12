# ⌨️ Fare un backup dalla riga di comando {: #command-line }

`backup create` scrive lo stesso archivio dell'app, da un terminale sul server: la via per script e backup pianificati. Ogni opzione, avviso ed errore: [Eseguire il backup dell'istanza](../cli_backup/index.md#backup) e [Eseguire il backup con Docker](../cli_backup/docker.md#backup-docker) in Strumenti di amministrazione CLI: Backup.

---

## ⬇️ Eseguirlo {: #make-it }

**Nel terminale del server**, dalla cartella con `docker-compose.yml` (Docker) o dalla cartella di LibreFolio (installazione host):

```bash
# Docker: the archive appears in its own folder of ./LibreFolio-data/backups/ on the host
docker compose exec librefolio python dev.py backup create

# Host installation: the archive goes into its own folder of backups/ in the data directory
pipenv run ./dev.py backup create
```

Il comando stampa il percorso dell'archivio e il suo `SHA-256:`.

- 🗃️ Senza `--output`, l'archivio resta sul server, in una cartella propria dentro `backups/` ([Backup conservati sul server](kept.md#kept-backups)).
- 📁 `--output` (`-o`) copia l'archivio in un'altra cartella già esistente, o con un nome a tua scelta; nulla resta in `backups/`. Con Docker il percorso è dentro il container: usa una cartella montata dall'host.
- 🔒 Solo il proprietario dell'archivio può leggerlo (`0600`): con Docker, l'utente del container.

---

## 🔐 Un backup protetto {: #secure-cli }

`--encrypt` crea un [backup protetto](secure.md#secure), `librefolio-backup-<date>-<time>.lfbk`, e chiede la password due volte al terminale:

```bash
docker compose exec librefolio python dev.py backup create --encrypt
```

Senza un terminale, dai la password in uno di due modi; ciascuno rende il backup protetto da solo, con o senza `--encrypt`:

| Opzione | Da dove viene la password |
| --- | --- |
| `--password-file FILE` | Un file con la sola password, come un secret Docker; le interruzioni di riga alla sua fine non contano |
| `--password-stdin` | Una riga dello standard input, da una pipe; al terminale, il comando la chiede senza mostrarla |

- 🙈 Non esiste `--password`: ogni utente del server legge i comandi in esecuzione (`ps`) e la shell li conserva nella cronologia.
- 📏 La password segue le regole di Impostazioni › Amministrazione › Backup: almeno 12 caratteri, una lettera maiuscola, una lettera minuscola, una cifra e un simbolo. Altrimenti il comando si arresta prima di scrivere qualsiasi cosa: `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Senza un terminale (cron, script), `--encrypt` da solo si arresta: `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.

---

## 🐳 La password come secret Docker {: #docker-secret }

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

---

<nav class="lf-step-nav" markdown>
[← Panoramica](index.md){ .lf-step-nav__prev }
[2. Verificare un backup →](check.md){ .lf-step-nav__next }
</nav>
