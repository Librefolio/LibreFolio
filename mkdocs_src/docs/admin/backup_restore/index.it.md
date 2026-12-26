# 💾 Backup, ripristino e spostamento dell'istanza

Un backup è un unico archivio che contiene tutto il tuo LibreFolio: il database e i file di ogni utente. Lo crei e lo ripristini dall'app, in pochi clic; la riga di comando copre ciò che l'app non fa, come i backup pianificati.

!!! tip "🗓️ Creane uno prima di ogni aggiornamento"

    LibreFolio non riporta mai un database a una versione precedente. Un backup creato prima di un aggiornamento è il modo per tornare alla versione che avevi: vedi [Aggiornare LibreFolio](../../user/installation.md#updating).

---

## 🖱️ Guida rapida: eseguire il backup dall'app {: #quick-start }

Il backup è uno strumento da **amministratore**: contiene i dati di ogni utente, quindi solo gli amministratori vedono la scheda **Backup**.

1. Apri **Impostazioni** e nel gruppo **Amministrazione** della barra delle schede scegli **Backup**.
2. In **Backup dell'istanza** scegli **In chiaro** (un semplice `.zip`) o **Sicuro** (un `.lfbk` chiuso con una password a tua scelta, digitata due volte), quindi fai clic su **Crea backup**.
3. Quando appare **Backup pronto**, fai clic su **Scarica**: il file va sul tuo computer. LibreFolio tiene anche una copia sul server, in **Backup su questo server**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Impostazioni, Amministrazione, scheda Backup: la scheda Backup dell'istanza con i tipi In chiaro e Sicuro e il pulsante Crea backup" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Cosa ricordare ora:

- 💽 una copia che resta sul disco del server non è un vero backup: scaricala e conservala altrove ([Tenere le copie fuori dal server](off_server.md#keep-copies));
- 🔑 la password di un backup protetto non può essere recuperata: conservala separatamente dal file;
- 🗓️ creane uno prima di ogni aggiornamento.

---

## ⬇️ 1. Creare un backup {: #create }

Due modi producono lo stesso archivio. LibreFolio continua a funzionare durante il backup; viene eseguito un backup alla volta, chiunque lo abbia avviato.

| Dove | Cosa ottieni | Pagina |
| --- | --- | --- |
| **Impostazioni › Amministrazione › Backup**, nell'app (amministratori) | L'archivio scaricato sul tuo computer e una copia conservata sul server | [Backup dall'app](create_app.md#settings-backup) |
| **Terminale sul server**: `backup create` | L'archivio sul server, o dove indichi con `--output` | [Backup dalla riga di comando](create_cli.md#command-line) |

- 🔐 Da entrambi, il backup può essere [protetto](secure.md#secure): lo stesso zip, cifrato con una password a tua scelta.
- 🔏 Solo dalla riga di comando può essere [sigillato](../backup_sealed.md#sealed): solo una tua chiave privata lo apre, per backup creati senza nessuno alla tastiera.

---

## 🔎 2. Verificare un backup {: #check-step }

Due comandi verificano un archivio e non cambiano nulla: `backup inspect` dice se è integro, `backup restore --dry-run` se questa installazione può ripristinarlo. Verifica ogni tanto le copie che conservi, e un archivio prima di uno spostamento: [Verificare un backup](check.md#check).

---

## ♻️ 3. Ripristino su questa installazione {: #restore }

Un ripristino sostituisce i dati dell'installazione con quelli dell'archivio: database e file, per ogni utente. Entrambi i modi verificano prima l'archivio su una copia e non cambiano nulla finché non confermi; il successivo avvio di LibreFolio applica il ripristino.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-card" alt="La scheda Ripristina un archivio di Impostazioni › Amministrazione › Backup, prima di scegliere un archivio"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Dove | Chi | Dopo la conferma | Pagina |
| --- | --- | --- | --- |
| **Impostazioni › Amministrazione › Backup**, nell'app | Amministratori | LibreFolio si riavvia subito, e quell'avvio lo applica | [Ripristino dall'app](restore_app.md#restore-settings) |
| **Terminale sul server**: `backup restore` | Chi ha accesso al server | Lo riavvii quando preferisci | [Ripristino dalla riga di comando](restore_cli.md#restore-command) |

Su un'istanza che qualcuno ospita per te, la riga di comando è sul loro server: usa Impostazioni › Amministrazione › Backup, o chiedi a loro.

- 📏 Archivi più grandi di quanto l'installazione accetta: [Limiti di dimensione del ripristino](restore_limits.md#restore-upload-limit).
- 🔄 Cosa fa l'avvio dopo la conferma, e chi riavvia LibreFolio: [L'avvio dopo un ripristino](next_start.md#next-start).
- 🩺 Il database di questa installazione è danneggiato: [Un database danneggiato](damaged_database.md#damaged-database).
- 🏠 Spostarsi su un'altra installazione, e cosa significa ogni rifiuto: [Spostamento e risoluzione dei problemi](../backup_moving.md).

---

## 🗃️ Conservare i backup {: #keep }

I backup creati dall'app o dalla riga di comando restano sul server, elencati in **File › Backup**, finché non li elimini o la pulizia non li rimuove.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="File, scheda Backup: i backup conservati sul server con data, origine, tipo e dimensione, e i pulsanti Scarica ed Elimina" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🗃️ Le copie che il server conserva, e la pulizia che rimuove le vecchie: [Backup conservati sul server](kept.md#kept-backups).
- 📊 Quanto spazio occupano, e il limite che puoi impostare: [Spazio utilizzato](space.md#space-used).
- 🗄️ Copie su un altro disco, un NAS o fuori sede, anche con restic: [Tenere le copie fuori dal server](off_server.md#keep-copies).

---

## 📦 Cosa contiene un backup {: #contents }

L'archivio è uno zip con la struttura della [directory dei dati](../filesystem.md): estratto in una directory dei dati vuota, è di nuovo la tua istanza.

Un [backup protetto](secure.md#secure) è lo stesso zip, cifrato con una password, in un file `.lfbk`. Un [backup sigillato](../backup_sealed.md#sealed) è un backup protetto la cui password è decifrabile solo con una tua chiave privata, in un `.tar`.

| Nell'archivio | Che cos'è |
| --- | --- |
| `sqlite/app.db` | Il database: utenti, broker, transazioni, asset, prezzi, tassi di cambio e impostazioni. Una copia coerente, acquisita mentre LibreFolio continua a funzionare |
| `custom-uploads/` | I file caricati nell'app |
| `broker_reports/` | I report del broker |
| `scenario_catalog/` | I tuoi scenari di stress, se ne hai aggiunti |
| `secrets/instance.key` | Solo in un [backup protetto](secure.md#secure), e solo se LibreFolio ha generato la chiave dell'istanza ([La chiave dell'istanza](instance_key.md#instance-key)) |
| `manifest.json` | La descrizione dell'archivio: versione di LibreFolio e data di creazione, revisione delle migrazioni del database, righe per tabella, totali di controllo del registro (la liquidità di ogni broker per valuta e la quantità di ogni posizione), dimensione e checksum SHA-256 di ogni file, e se l'archivio contiene la chiave dell'istanza |

Mai nell'archivio:

- 🔑 `secrets/`, a parte la chiave generata di un backup protetto: mai una chiave impostata da te con `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`;
- 📝 `logs/` e `scheduler_state.json` (l'ultima esecuzione delle sincronizzazioni pianificate);
- 💾 `backups/`, dove LibreFolio [conserva i backup che crea](kept.md#kept-backups), `.restore/`, che conserva lo stato di un ripristino, e `.sqlite-tmp/`, i file temporanei di SQLite;
- ⚙️ la configurazione: `.env` e le variabili d'ambiente, incluse le impostazioni [email](../email/index.md).

### 🧭 Cosa comporta {: #what-follows }

- 🔒 **Conservalo in privato.** Un archivio in chiaro contiene i dati di ogni utente, non cifrati: conservalo, con ogni copia, con la stessa riservatezza del server. Uno [protetto](secure.md#secure) si apre solo con la sua password: conserva la password separatamente dall'archivio.
- ⚙️ **Porta con te la configurazione.** Conserva una copia del tuo `.env` insieme agli archivi: su un'altra installazione, imposta di nuovo le opzioni che ti servono, incluse quelle email ([Dove risiede la configurazione](../email/index.md#where-it-lives)).
- 🏠 **Qualsiasi installazione può accettarlo**, da Impostazioni o dalla riga di comando, se esegue la stessa versione di LibreFolio o una più recente, chiunque abbia creato l'archivio.
- 🗝️ **I segreti salvati richiedono la chiave dell'istanza.** Le chiavi API dei provider di dati salvate nell'app si aprono solo con la chiave che le ha cifrate: [La chiave dell'istanza](instance_key.md#instance-key).

---

## 🔗 Correlati

- 🛠️ **[Strumenti di amministrazione CLI: Backup](../cli_backup/index.md)** — ogni opzione e messaggio di `backup create`, `inspect`, `restore`, `decrypt` e `pending`
- 📂 **[Struttura del filesystem](../filesystem.md)** — La directory dei dati, `secrets/` e una copia fatta a mano
- 🐳 **[Installazione con Docker](../../user/installation.md)** — Installare LibreFolio e aggiornarlo
- 📝 **[Variabili d'ambiente](../configuration/index.md)** — «La chiave dell'istanza» e ogni opzione di `.env`
- 🧑‍💻 Per gli sviluppatori: **[Ripristinare un backup](../../developer/architecture/security/backup-restore.md#backup-restore)** — Il backup di sicurezza, il journal, il rollback e il riavvio
- 🧑‍💻 Per gli sviluppatori: **[Backup protetti (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups)** — L'involucro, la password e la chiave dell'istanza che un backup protetto contiene
- 🧑‍💻 Per gli sviluppatori: **[Backup sigillati (`.tar`)](../../developer/architecture/security/sealed-backups.md#sealed-backups)** — I tre membri, age tramite `pyrage` e il lettore rigoroso
