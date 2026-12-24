# ⌨️ Ripristinare dalla riga di comando {: #restore-command }

`backup restore` esegue lo stesso controllo dell'app, mostra lo stesso report e ti chiede conferma. Poi LibreFolio si riavvia per applicare il ripristino, e il comando dice com'è finito. Tutte le opzioni e i messaggi: [Ripristinare un archivio](../cli_backup/restore.md#backup-restore) e [Seguire o annullare un ripristino](../cli_backup/pending.md#backup-pending) in Strumenti di amministrazione CLI: Backup.

---

## ♻️ Ripristinare un archivio {: #restore-cli-steps }

**Nel terminale del server**, dove gira LibreFolio: nel container con Docker.

```bash
# Controlla l'archivio su una copia, leggi il report, poi digita "restore": LibreFolio si riavvia e lo applica
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🧪 Finché non digiti `restore`, non cambia nulla: LibreFolio continua a funzionare sui propri dati.
- 🧹 Se il backup di sicurezza può avere bisogno dello spazio dei backup conservati sul server, il comando li elenca e ti chiede di digitare prima `delete` ([`--allow-removing-backups`](../cli_backup/restore.md#restore-allow)).
- 🛑 Poi tutti restano fermi per il tempo del riavvio, e accedono di nuovo ([L'avvio dopo un ripristino](next_start.md#next-start)).
- 🏁 Il comando attende l'esito, al massimo cinque minuti: `✅ The restore was applied`, oppure il motivo per cui non è stato applicato ([Come va a finire](../cli_backup/restore.md#restore-outcomes)). `backup pending` lo ripete ogni volta che ti serve.
- 🖥️ Installazione sull'host: `pipenv run ./dev.py backup restore <archive>`.
- ⏹️ Con LibreFolio fermo, il ripristino attende il suo prossimo avvio, al massimo 24 ore: dopo, l'avvio lascia i dati come sono (`stage_expired`). Nel frattempo `backup pending --cancel` lo annulla.
- ⚠️ Non ricreare mai il container mentre un ripristino attende: la copia controllata è nella [cartella di lavoro](../filesystem.md#work-folder), al suo interno. `docker compose down` o un `up -d` che lo ricrea perde la copia, e l'avvio registra il ripristino come annullato (`stage_missing`).

---

## 🤖 In uno script {: #restore-cli-script }

- ✅ `--yes` conferma senza chiedere: LibreFolio si riavvia subito, per tutti. Il [codice di uscita](../cli_backup/restore.md#restore-outcomes) dice com'è finito.
- 🧹 `--yes` da solo non consente mai di eliminare backup: quando il backup di sicurezza ha di sicuro bisogno del loro spazio, non viene ripristinato nulla; quando potrebbe averne bisogno, il ripristino va avanti e, se lo spazio non basta, resta in attesa. Aggiungi [`--allow-removing-backups`](../cli_backup/restore.md#restore-allow) per consentirlo.
- 🔐 Un backup sicuro (`.lfbk`): `backup restore` chiede la password prima del controllo, oppure la legge con `--password-file` o `--password-stdin`, come fa `inspect` ([Verificare un backup](check.md#check-secure)). In uno script, usa una delle due opzioni insieme a `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Verificare un backup](check.md){ .lf-step-nav__prev }
[Cosa segue →](index.md#what-follows){ .lf-step-nav__next }
</nav>
