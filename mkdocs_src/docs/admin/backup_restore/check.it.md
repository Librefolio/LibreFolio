# 🔎 Verificare un backup {: #check }

Due comandi verificano un archivio senza modificare nulla. **Nel terminale del server**, dentro il container con Docker: un archivio in `LibreFolio-data/backups/` si trova in `/app/backend/data/prod-docker/backups/`, e un backup [conservato](kept.md#kept-backups) è nella sua cartella, come `/app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/`.

```bash
# Is the archive whole, and what does it hold?
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Can this installation restore it? A restore tried on a copy
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run

# A secure backup: the same commands ask its password first
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk
```

Installazione host: `pipenv run ./dev.py backup …` con il percorso dell'archivio sull'host.

| | `backup inspect` | `backup restore --dry-run` |
| --- | --- | --- |
| Risponde | Se l'archivio è integro: dimensione e SHA-256 di ogni voce, confrontati con il manifest | Se questa installazione può ripristinarlo: archivio estratto in una copia, aggiornato e verificato |
| Mostra | Chi ha creato l'archivio e quando, revisione del database, righe e tabelle, file, se la chiave dell'istanza è inclusa | Lo stesso, più: le migrazioni che un ripristino applicherebbe, i totali del registro della copia confrontati con quelli dell'archivio, le chiavi dei provider ricifrate con la chiave di questa installazione o da inserire di nuovo, gli amministratori con cui accederesti |
| Richiede | Un LibreFolio qualsiasi, con server in esecuzione o arrestato; nessuna directory dei dati, tranne per un backup protetto, che decifra lì | L'installazione che riceverebbe l'archivio (il server può continuare a funzionare) e spazio libero nella sua directory dei dati: archivio estratto + due volte il suo database + 64 MB |
| Termina con | `✅ Every entry matches the manifest` | `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.` |

- 🔐 **Backup protetto** (`.lfbk`): entrambi chiedono prima la password, al terminale o con `--password-file FILE` / `--password-stdin`, come `backup create`. Lo decifrano in una cartella privata della directory dei dati, che solo l'utente del server può aprire, e rimuovono l'archivio decifrato alla fine: serve spazio anche per questo, circa la dimensione del `.lfbk`. Dopo un'interruzione brusca (blackout, `kill -9`), il successivo avvio di LibreFolio rimuove ciò che era rimasto in chiaro: l'archivio di `--dry-run` subito, la cartella di `inspect` dopo un'ora, che anche il successivo `inspect` rimuove. Il report aggiunge `Secure backup: decrypted with its password`. Password errata: `❌ The password does not open this backup (wrong_password)`. Un `.zip` ignora le due opzioni.
- 🗝️ `--dry-run` indica cosa accade alle chiavi salvate dei provider di dati, per qualsiasi archivio: `Saved provider keys: 2 re-encrypted with this instance's key` se il backup contiene la chiave che le ha cifrate, `⚠️ 1 saved provider key cannot be read with this instance's key: enter it again after the restore` per quelle che non può leggere ([Cosa comporta](index.md#what-follows)).
- 🔁 Esegui `inspect` ogni tanto sulle copie che conservi, e `--dry-run` prima di uno spostamento, sull'installazione che riceverà l'archivio.
- 🖱️ **Ripristinare un archivio**, in Impostazioni › Amministrazione › Backup, esegue la stessa verifica di `--dry-run` su un archivio dal tuo computer: leggi il report, poi **Abbandona questo archivio** e nulla cambia ([Ripristino da Impostazioni › Amministrazione › Backup](restore_app.md#restore-settings)).
- ❌ Un rifiuto termina con un codice tra parentesi: [Quando qualcosa va storto](../backup_moving.md#troubleshooting). Elenchi completi in «Verificare un archivio» e [Provare un ripristino su una copia](../cli_backup/dry_run.md#backup-restore-dry-run), in Strumenti di amministrazione CLI: Backup.
