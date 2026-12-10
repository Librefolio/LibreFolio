# ⌨️ Ripristino dalla riga di comando {: #restore-command }

**Nel terminale del server**, dove gira LibreFolio: nel container con Docker.

```bash
# 1. Check the archive on a copy, read the report, then type "restore" to confirm
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# 2. Restart LibreFolio: its next start applies the restore
docker compose restart librefolio

# 3. See how it went
docker compose exec librefolio python dev.py backup pending
```

- 🧪 Il passaggio 1 esegue la stessa verifica di `--dry-run`, mostra lo stesso report, poi ti chiede di digitare `restore`. Nulla cambia ancora: LibreFolio continua a funzionare sui suoi dati, il ripristino attende il prossimo avvio.
- 🖥️ Installazione host: `pipenv run ./dev.py backup restore <archive>`, poi arresta l'intero server e [avvialo](../cli_tools/server.md#start-the-server) di nuovo: mai un solo worker.
- ⏳ Con LibreFolio di nuovo attivo, `backup pending` dice `✅ The last restore was applied on …`. Prima del riavvio, `backup pending --cancel` abbandona il ripristino in attesa, con la sua copia verificata.
- 🤖 In uno script, `--yes` conferma senza chiedere.
- 🔐 Backup protetto (`.lfbk`): `backup restore` chiede la password prima della verifica, o la legge con `--password-file` o `--password-stdin`, come fa `inspect` ([Verificare un backup](check.md#check)): in uno script, una delle due insieme a `--yes`.
- 📖 Altro: [Ripristinare un archivio](../cli_backup/restore.md#backup-restore) e [Seguire o annullare un ripristino](../cli_backup/pending.md#backup-pending) in Strumenti di amministrazione CLI: Backup.
