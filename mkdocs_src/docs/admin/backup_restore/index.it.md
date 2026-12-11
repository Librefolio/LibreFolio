# 💾 Backup, ripristino e spostamento dell'istanza

Un backup è un unico archivio che contiene tutto il tuo LibreFolio: il database e i file di ogni utente. È un semplice zip o, per un [backup protetto](secure.md#secure), un `.lfbk` cifrato con una password a tua scelta.

**Lo crei dall'app, in pochi clic, e lo ripristini sempre dall'app**: non serve un terminale. La riga di comando c'è per i casi che l'app non copre, come i backup eseguiti con una pianificazione.

Qui trovi:

- la [guida rapida dall'app](#quick-start), con i pulsanti da premere;
- [cosa contiene l'archivio](#contents) e [cosa comporta](#what-follows);
- come [crearne uno](#create), dall'app o dalla riga di comando, e come [tenere copie fuori dal server](off_server.md#keep-copies);
- come [verificarlo](check.md#check) e come [ripristinarlo](#restore), dall'app o dalla riga di comando.

Ogni opzione e messaggio dei comandi: [Strumenti di amministrazione CLI: Backup](../cli_backup/index.md#backup).

!!! tip "🗓️ Creane uno prima di ogni aggiornamento"

    LibreFolio non riporta mai un database a una versione precedente. Un backup creato prima di un aggiornamento è il modo per tornare alla versione che avevi: vedi [Aggiornare LibreFolio](../../user/installation.md#updating).

!!! info "📚 Questa guida è su più pagine"

    Oltre a questa pagina: [Backup: backup sigillati](../backup_sealed.md), [Backup: spostamento e risoluzione dei problemi](../backup_moving.md).

## 🖱️ Guida rapida: eseguire il backup dall'app {: #quick-start }

Il backup è uno strumento da **amministratore**: contiene i dati di ogni utente, quindi solo gli amministratori vedono la scheda **Backup**. In tre passaggi:

1. Apri **Impostazioni** e nel gruppo **Amministrazione** della barra delle schede scegli **Backup**.
2. In **Esegui il backup dell'istanza** scegli **In chiaro** (un semplice `.zip`) o **Protetto** (un `.lfbk` chiuso con una password a tua scelta, digitata due volte), quindi fai clic su **Crea backup**.
3. Quando appare **Backup pronto**, fai clic su **Scarica**: il file va sul tuo computer. LibreFolio tiene anche una copia sul server, in **Backup su questo server**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Impostazioni, Amministrazione, scheda Backup: la scheda Esegui il backup dell'istanza con i tipi In chiaro e Protetto e il pulsante Crea backup" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Lo stesso elenco di copie conservate sul server è in **File › Backup**, dove puoi **Scaricare** o **Eliminare** ciascuna:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="File, scheda Backup: i backup conservati sul server con data, origine, tipo e dimensione, e i pulsanti Scarica ed Elimina" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Segue ogni dettaglio: [quale tipo scegliere](secure.md#secure), [dove restano le copie](kept.md#kept-backups) e [come ripristinare](#restore), tutto dalla stessa scheda. Cosa ricordare ora:

- 💽 una copia che resta sul disco del server non è un vero backup: scaricala e conservala altrove ([Tenere le copie fuori dal server](off_server.md#keep-copies));
- 🔑 la password di un backup protetto non può essere recuperata: conservala separatamente dal file;
- 🗓️ creane uno prima di ogni aggiornamento.

---

## 📦 Cosa contiene un backup {: #contents }

L'archivio è uno zip con la struttura della [directory dei dati](../filesystem.md): estratto in una directory dei dati vuota, è di nuovo la tua istanza. Un [backup protetto](secure.md#secure) è lo stesso zip, cifrato con una password, in un file `.lfbk`. Un [backup sigillato](../backup_sealed.md#sealed) è un backup protetto la cui password è decifrabile solo con una tua chiave privata, in un `.tar`.

| Nell'archivio | Che cos'è |
| --- | --- |
| `sqlite/app.db` | Il database: utenti, broker, transazioni, asset, prezzi, tassi di cambio e impostazioni. Una copia coerente, acquisita mentre LibreFolio continua a funzionare |
| `custom-uploads/` | I file caricati nell'app |
| `broker_reports/` | I report del broker |
| `scenario_catalog/` | I tuoi scenari di stress, se ne hai aggiunti |
| `secrets/instance.key` | Solo in un [backup protetto](secure.md#secure), e solo se LibreFolio ha generato la chiave dell'istanza: la chiave che cifra le chiavi salvate dei provider di dati. Un ripristino la legge soltanto: l'installazione che riceve il backup mantiene la propria |
| `manifest.json` | La descrizione dell'archivio: versione di LibreFolio e data di creazione, revisione delle migrazioni del database, righe per tabella, totali di controllo del registro (la liquidità di ogni broker per valuta e la quantità di ogni posizione), dimensione e checksum SHA-256 di ogni file, e se l'archivio contiene la chiave dell'istanza |

Mai nell'archivio:

- 🔑 `secrets/`: un [backup protetto](secure.md#secure) contiene solo la chiave generata da LibreFolio, `secrets/instance.key`, mai una chiave impostata da te con `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE` («La chiave dell'istanza» in [Variabili d'ambiente](../configuration/index.md));
- 📝 `logs/` e `scheduler_state.json` (l'ultima esecuzione delle sincronizzazioni pianificate);
- 💾 `backups/`, dove LibreFolio [conserva i backup che crea](kept.md#kept-backups), e `.restore/`, la cartella di lavoro di un ripristino;
- ⚙️ la configurazione: `.env` e le variabili d'ambiente, incluse le impostazioni [email](../email/index.md), che risiedono solo nell'ambiente.

### 🧭 Cosa comporta {: #what-follows }

- 🔒 **Conservalo in privato.** Un archivio in chiaro contiene i dati di ogni utente, non cifrati: conservalo, con ogni copia, con la stessa riservatezza del server. Uno [protetto](secure.md#secure) si apre solo con la sua password: conserva la password separatamente dall'archivio.
- ⚙️ **Porta con te la configurazione.** Conserva una copia del tuo `.env` insieme agli archivi: su un'altra installazione, imposta di nuovo le opzioni che ti servono, incluse quelle email ([Dove risiede la configurazione](../email/index.md#where-it-lives)).
- 🏠 **Qualsiasi installazione può accettarlo**, da Impostazioni o dalla riga di comando, se esegue la stessa versione di LibreFolio o una più recente, chiunque abbia creato l'archivio.

---

## ⬇️ Creare un backup {: #create }

Due modi producono lo stesso archivio:

| Dove | Cosa ottieni |
| --- | --- |
| **Impostazioni › Amministrazione › Backup**, nell'app (amministratori) | L'archivio scaricato sul tuo computer e una copia [conservata sul server](kept.md#kept-backups) |
| **Terminale sul server**: `backup create` | L'archivio sul server, o dove indichi con `--output` |

Da entrambi, il backup può essere [protetto](secure.md#secure): lo stesso zip, cifrato con una password a tua scelta. Solo dalla riga di comando può essere [sigillato](../backup_sealed.md#sealed): cifrato con una password casuale che solo una tua chiave privata apre, per backup creati senza nessuno alla tastiera.

LibreFolio continua a funzionare durante il backup. Viene eseguito un backup alla volta, chiunque lo abbia avviato.

---

## ♻️ Ripristino su questa installazione {: #restore }

Un ripristino sostituisce i dati dell'installazione con quelli dell'archivio: database e file, per ogni utente. Due modi, che verificano prima l'archivio su una copia e non cambiano nulla finché non confermi; il successivo avvio di LibreFolio applica il ripristino:

| Dove | Chi | Dopo la conferma |
| --- | --- | --- |
| **Impostazioni › Amministrazione › Backup**, nell'app | Amministratori | LibreFolio si arresta subito, per quell'avvio |
| **Terminale sul server**: `backup restore` | Chi ha accesso al server | Lo riavvii quando preferisci |

Su un'istanza che qualcuno ospita per te, la riga di comando è sul loro server: usa Impostazioni › Amministrazione › Backup, o chiedi a loro.

---

## 🔗 Correlati

- 📄 **[Backup: backup sigillati](../backup_sealed.md)** — Backup sigillati: una chiave invece di una password
- 📄 **[Backup: spostamento e risoluzione dei problemi](../backup_moving.md)** — Porta LibreFolio a casa tua, quando qualcosa va storto
- 🛠️ **[Strumenti di amministrazione CLI: Backup](../cli_backup/index.md)** — «Esegui il backup dell'istanza»: ogni opzione e messaggio di `backup create`, `inspect`, `restore`, `decrypt` e `pending`, e «Esegui il backup con Docker»
- 📂 **[Struttura del filesystem](../filesystem.md)** — La directory dei dati, `secrets/` e una copia fatta a mano
- 🐳 **[Installazione con Docker](../../user/installation.md)** — Installare LibreFolio e aggiornarlo
- 👥 **[Utenti e inviti](../users/index.md)** — Riattiva o elimina account e invia nuovi link
- 📧 **[Email](../email/index.md)** — Le variabili email, che nessun archivio contiene
- 📝 **[Variabili d'ambiente](../configuration/index.md)** — «La chiave dell'istanza» e ogni opzione di `.env`
- 🧑‍💻 Per gli sviluppatori: **[Ripristinare un backup](../../developer/architecture/security/backup-restore.md#backup-restore)** — Lo scambio, il journal, il rollback e il riavvio
- 🧑‍💻 Per gli sviluppatori: **[Backup protetti (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups)** — L'involucro, la password e la chiave dell'istanza che un backup protetto contiene
- 🧑‍💻 Per gli sviluppatori: **[Backup sigillati (`.tar`)](../../developer/architecture/security/sealed-backups.md#sealed-backups)** — I tre membri, age tramite `pyrage` e il lettore rigoroso
