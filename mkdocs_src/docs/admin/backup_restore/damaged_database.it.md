# 🩺 Un database danneggiato {: #damaged-database }

Un disco che si guasta può rovinare una parte del file del database. LibreFolio non lo ripara mai: una riparazione eliminerebbe ciò che non riesce a leggere, e i tuoi conti sarebbero sbagliati senza che nessuno te lo dica. La via d'uscita è il tuo ultimo backup integro. È un caso raro: questa pagina è qui per il giorno in cui ti serve.

---

## 🔎 Come si presenta {: #damaged-signs }

- ⛔ Un backup non riesce e dice *Il backup non è riuscito: il database è danneggiato*, `(backup_database_damaged)` dalla riga di comando: il database non si può nemmeno copiare.
- 💾 Un backup termina con *Il database non ha superato il controllo d'integrità*.
- 📝 Il log di un avvio dice `Post-migration fixes skipped`, oppure LibreFolio non si avvia e il log dice `Failed to apply database migrations` (anche un aggiornamento può causare questo).

Per esserne sicuro, **nel terminale del server**: `./dev.py db check --integrity` legge l'intero file, non cambia nulla e termina con codice di uscita `1` se trova danni ([Applicare le migrazioni](../cli_tools/database.md#apply-migrations)).

---

## 🛟 Prima di toccare qualsiasi cosa {: #damaged-before }

1. **Copia il tuo ultimo backup integro su un altro disco**: quello su cui si trova potrebbe essere proprio quello che si sta guastando. LibreFolio non conserva un backup di un database danneggiato, e la sua pulizia non elimina mai l'ultimo integro ([Backup sul server](kept.md#backup-cleanup)).
2. **Scarica anche un backup di oggi**, se si può ancora fare: può contenere ciò che hai inserito dopo quello integro.
3. **Controlla il disco**: su un disco che si guasta, il danno ritorna.

---

## ♻️ 1. Ripristina il backup integro {: #damaged-restore }

Ripristinalo come qualsiasi altro, [dall'app](restore_app.md#restore-settings) o [dalla riga di comando](restore_cli.md#restore-command). Un danno leggero non ferma un ripristino: il backup di sicurezza viene fatto lo stesso.

Se il ripristino viene annullato con `(swap_failed)`, oppure LibreFolio non si avvia, il database non si può nemmeno copiare: continua con il passo 2.

---

## 🧰 2. Metti da parte il database danneggiato {: #damaged-aside }

LibreFolio si avvia su un database vuoto, poi ci ripristina sopra il backup. I file, i backup sul server e `secrets/` restano dove sono.

!!! warning "Tieni LibreFolio fuori da internet fino al ripristino"

    Su un database vuoto, chi si registra per primo è l'amministratore, e può scaricare i backup sul server.

**Sull'host, nella cartella di `docker-compose.yml`** (il nome dell'archivio è un esempio: elenca i tuoi con `ls LibreFolio-data/backups/`):

```bash
# 1. Ferma LibreFolio
docker compose stop librefolio

# 2. Sposta il database fuori dalla cartella dati, con i file che ha accanto
mkdir damaged-database
mv LibreFolio-data/sqlite/app.db* damaged-database/

# 3. Avvia su un database vuoto, poi ripristina il backup: LibreFolio si riavvia per applicarlo
docker compose start librefolio
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🖥️ Installazione sull'host: gli stessi passi nella [directory dei dati](../filesystem.md), con `pipenv run ./dev.py backup restore <archive>`.
- 🔐 Se `mv` risponde *Permission denied*, i file appartengono all'utente del container: metti `sudo` davanti.
- 📁 Sposta i file **fuori** da `sqlite/`: il ripristino sostituisce quella cartella, e si ferma se ci trova file che non sono di LibreFolio.
- 🗃️ Conserva `damaged-database/` finché non hai controllato cosa manca.

---

## 🏠 Oppure una nuova installazione {: #damaged-new }

Se il problema è il disco, installa LibreFolio su un altro e ripristina il backup lì: [Porta LibreFolio a casa](../backup_moving.md#bring-home). Porta anche `secrets/`, a meno che il backup sia protetto: contiene la chiave dei segreti salvati ([La chiave dell'istanza](instance_key.md#instance-key)).

---

## 🧾 Cosa manca {: #damaged-missing }

Ciò che è stato inserito dopo il backup non c'è: inseriscilo di nuovo, oppure importa i report dei tuoi broker a partire dalla data del backup.

!!! example "Un backup di domenica"

    Il danno si manifesta mercoledì, e l'ultimo backup integro è di domenica. Dopo il ripristino, mancano le transazioni di lunedì e martedì: le importi di nuovo dal report del tuo broker.
