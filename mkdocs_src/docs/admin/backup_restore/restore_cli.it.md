# ⌨️ Ripristinare dalla riga di comando {: #restore-command }

`backup restore` esegue lo stesso controllo dell'app, mostra lo stesso report e ti chiede conferma; sei tu a scegliere quando riavviare. Tutte le opzioni e i messaggi: [Ripristinare un archivio](../cli_backup/restore.md#backup-restore) e [Seguire o annullare un ripristino](../cli_backup/pending.md#backup-pending) in Strumenti di amministrazione CLI: Backup.

---

## ♻️ Ripristinare un archivio {: #restore-cli-steps }

**Nel terminale del server**, dove gira LibreFolio: nel container con Docker.

```bash
# 1. Controlla l'archivio su una copia, leggi il report, poi digita "restore" per confermare
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# 2. Riavvia LibreFolio: il prossimo avvio applica il ripristino
docker compose restart librefolio

# 3. Verifica com'è andata
docker compose exec librefolio python dev.py backup pending
```

- 🧪 Per ora il passo 1 non cambia nulla: LibreFolio continua a funzionare sui propri dati e il ripristino attende l'avvio successivo ([L'avvio dopo un ripristino](next_start.md#next-start)).
- 🖥️ Installazione sull'host: `pipenv run ./dev.py backup restore <archive>`, poi ferma l'intero server e [avvialo](../cli_tools/server.md#start-the-server) di nuovo: mai un solo worker.
- ⚠️ Riavvia, non ricreare mai il container: la copia controllata attende nella [cartella di lavoro](../filesystem.md#work-folder), dentro il container. `docker compose down` o un `up -d` che lo ricrea perde la copia, e l'avvio registra allora il ripristino come annullato (`stage_missing`).
- ⏰ Riavvia entro 24 ore: una conferma più vecchia scade, e l'avvio lascia i dati come sono (`stage_expired`).
- ⏳ Con LibreFolio di nuovo attivo, `backup pending` dice `✅ The last restore was applied on …`. Prima del riavvio, `backup pending --cancel` annulla il ripristino in attesa, insieme alla sua copia verificata.

---

## 🤖 In uno script {: #restore-cli-script }

- ✅ `--yes` conferma senza chiedere.
- 🔐 Un backup sicuro (`.lfbk`): `backup restore` chiede la password prima del controllo, oppure la legge con `--password-file` o `--password-stdin`, come fa `inspect` ([Verificare un backup](check.md#check-secure)). In uno script, usa una delle due opzioni insieme a `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Verificare un backup](check.md){ .lf-step-nav__prev }
[Cosa segue →](index.md#what-follows){ .lf-step-nav__next }
</nav>
