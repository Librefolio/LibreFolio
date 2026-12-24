# 💾 Strumenti di amministrazione CLI: Backup

`dev.py backup` crea, verifica e ripristina gli archivi dell'istanza da un terminale: una pagina per ogni comando qui sotto. Il resto della guida ai comandi inizia da [Strumenti da riga di comando](../cli_tools/index.md).

!!! tip "🖱️ Preferisci i pulsanti ai comandi?"

    Un backup, e il suo ripristino, si possono eseguire dall'app: **Impostazioni › Amministrazione › Backup**. Vedi la [guida rapida](../backup_restore/index.md#quick-start). La riga di comando serve per ciò che l'app non fa, ad esempio i backup eseguiti con una pianificazione.

---

## 💾 Eseguire il backup dell'istanza {: #backup }

`backup create` inserisce l'intera istanza in un unico zip, con il server in esecuzione: database, file caricati, report dei broker, scenari di stress. Per copiare la directory dei dati a mano, vedi [Backup](../filesystem.md#backup).

| Attività | Comando | Pagina |
| --- | --- | --- |
| Creare un archivio | `backup create` | [Creare un archivio](create.md#create-an-archive) |
| Cifrarlo con una password, o riportarlo al suo zip | `backup create --encrypt`, `backup decrypt` | [Un archivio sicuro](secure.md#backup-secure) |
| Sigillarlo per una tua chiave, per i backup eseguiti autonomamente | `backup keygen`, `backup create --sealed` | [Un archivio sigillato](sealed.md#backup-sealed) |
| Verificare un archivio e vedere cosa contiene | `backup inspect` | [Verificare un archivio](inspect.md#check-an-archive) |
| Provare un ripristino su una copia, senza toccare l'istanza | `backup restore --dry-run` | [Provare un ripristino su una copia](dry_run.md#backup-restore-dry-run) |
| Ripristinare: LibreFolio si riavvia per applicarlo | `backup restore` | [Ripristinare un archivio](restore.md#backup-restore) |
| Ripristinare con la chiave dell'istanza di un'altra installazione | `backup restore --instance-key-file` | [La chiave di un'altra installazione](instance_key.md#backup-restore-instance-key) |
| Seguire o annullare un ripristino | `backup pending` | [Seguire o annullare un ripristino](pending.md#backup-pending) |
| Leggere lo stato di un ripristino da uno script | `backup pending --json`, `--recover` | [Lo stato del ripristino per gli script](pending_scripts.md#backup-pending-json) |
| Avviare a mano un'altra installazione su un archivio | — | [Usare un archivio altrove](other_installation.md#use-an-archive-on-another-installation) |

---

## 📍 Dove vengono eseguiti i comandi {: #where }

| Installazione | Dove | Comando |
| --- | --- | --- |
| Host | Terminale del server, cartella di LibreFolio | `pipenv run ./dev.py backup …` |
| Docker | Terminale del server, cartella di `docker-compose.yml`: il comando viene eseguito all'interno del container | `docker compose exec librefolio python dev.py backup …`, con i percorsi del container: [Eseguire il backup con Docker](docker.md#backup-docker) |
| Un tuo computer | `backup keygen`, e apertura di un archivio sigillato dove si trova la chiave privata | [Un archivio sigillato](sealed.md#backup-sealed) |

- 📁 Un percorso relativo (`-o`, archivi, file delle password) parte dalla radice del progetto, da qualunque posizione si esegua il comando: preferisci i percorsi assoluti.
- 🧪 `backup --test-db create` esegue il backup della directory dei dati di test: un'opzione di sviluppo.

---

## 🔗 Correlati

- 📄 **[Strumenti da riga di comando](../cli_tools/index.md)** — Avviare il server, gestire gli utenti, mantenere il database, …
- 💾 **[Backup, ripristino e spostamento dell'istanza](../backup_restore/index.md)** — Gli stessi backup dall'app, e cosa farne
