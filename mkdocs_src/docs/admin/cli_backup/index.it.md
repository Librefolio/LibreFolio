# 💾 Strumenti di amministrazione CLI: Backup

Questa pagina della guida ai comandi tratta `dev.py backup`: creazione, verifica e ripristino di un archivio, come seguire un ripristino e come lavorare con Docker.

Il resto della guida inizia da [Strumenti da riga di comando](../cli_tools/index.md).

!!! tip "🖱️ Preferisci i pulsanti ai comandi?"

    Un backup, e il suo ripristino, si possono eseguire dall'app: **Impostazioni › Amministrazione › Backup**. Vedi la [guida rapida](../backup_restore/index.md#quick-start). La riga di comando serve per ciò che l'app non fa, ad esempio i backup eseguiti con una pianificazione.

---

## 💾 Eseguire il backup dell'istanza {: #backup }

`backup create` inserisce l'intera istanza in un unico zip, con il server in esecuzione: database, file caricati, report dei broker, scenari di stress. Per copiare la directory dei dati a mano, vedi [Backup](../filesystem.md#backup).

| Attività | Comando |
| --- | --- |
| Creare un archivio | `backup create`; con `--encrypt` un [archivio sicuro](secure.md#backup-secure), con `--sealed` o `--recipient` un [archivio sigillato](sealed.md#backup-sealed) per i backup eseguiti autonomamente |
| Verificare un archivio e vedere cosa contiene | `backup inspect` |
| Provare un ripristino su una copia, senza toccare l'istanza | `backup restore --dry-run` |
| Ripristinare al successivo avvio del server | `backup restore` |
| Seguire o annullare un ripristino | `backup pending` |
| Riportare un archivio sicuro al suo zip | `backup decrypt` |
| Generare la chiave di un archivio sigillato | `backup keygen` |

**Dove vengono eseguiti i comandi:**

| Installazione | Dove | Comando |
| --- | --- | --- |
| Host | Terminale del server, cartella di LibreFolio | `pipenv run ./dev.py backup …` |
| Docker | Terminale del server, cartella di `docker-compose.yml`: il comando viene eseguito all'interno del container | `docker compose exec librefolio python dev.py backup …`, con i percorsi del container: [Eseguire il backup con Docker](docker.md#backup-docker) |
| Un tuo computer | `backup keygen`, e apertura di un archivio sigillato dove si trova la chiave privata | [Un archivio sigillato](sealed.md#backup-sealed) |

Un percorso relativo (`-o`, archivi, file delle password) parte dalla radice del progetto, da qualunque posizione si esegua il comando: preferisci i percorsi assoluti. `backup --test-db create` esegue il backup della directory dei dati di test: un'opzione di sviluppo.

---

## 🔗 Correlati

- 📄 **[Strumenti da riga di comando](../cli_tools/index.md)** — Avviare il server, gestire gli utenti, mantenere il database, …
