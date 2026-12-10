# 💾 Backup, ripristino e spostamento dell'istanza

Un backup è un unico archivio che contiene tutto il tuo LibreFolio: il database e i file di ogni utente. È un semplice zip o, per un [backup protetto](#secure), un `.lfbk` cifrato con una password a tua scelta.

**Lo crei dall'app, in pochi clic, e lo ripristini sempre dall'app**: non serve un terminale. La riga di comando c'è per i casi che l'app non copre, come i backup eseguiti con una pianificazione.

Qui trovi:

- la [guida rapida dall'app](#quick-start), con i pulsanti da premere;
- [cosa contiene l'archivio](#contents) e [cosa comporta](#what-follows);
- come [crearne uno](#create), dall'app o dalla riga di comando, e come [tenere copie fuori dal server](#keep-copies);
- come [verificarlo](#check) e come [ripristinarlo](#restore), dall'app o dalla riga di comando.

Ogni opzione e messaggio dei comandi: [Strumenti di amministrazione CLI: Backup](cli_backup.md#backup).

!!! tip "🗓️ Creane uno prima di ogni aggiornamento"

    LibreFolio non riporta mai un database a una versione precedente. Un backup creato prima di un aggiornamento è il modo per tornare alla versione che avevi: vedi [Aggiornare LibreFolio](../user/installation.md#updating).

!!! info "📚 Questa guida è su più pagine"

    Oltre a questa pagina: [Backup: backup sigillati](backup_sealed.md), [Backup: spostamento e risoluzione dei problemi](backup_moving.md).

---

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

Segue ogni dettaglio: [quale tipo scegliere](#secure), [dove restano le copie](#kept-backups) e [come ripristinare](#restore), tutto dalla stessa scheda. Cosa ricordare ora:

- 💽 una copia che resta sul disco del server non è un vero backup: scaricala e conservala altrove ([Tenere le copie fuori dal server](#keep-copies));
- 🔑 la password di un backup protetto non può essere recuperata: conservala separatamente dal file;
- 🗓️ creane uno prima di ogni aggiornamento.

---

## 📦 Cosa contiene un backup {: #contents }

L'archivio è uno zip con la struttura della [directory dei dati](filesystem.md): estratto in una directory dei dati vuota, è di nuovo la tua istanza. Un [backup protetto](#secure) è lo stesso zip, cifrato con una password, in un file `.lfbk`. Un [backup sigillato](backup_sealed.md#sealed) è un backup protetto la cui password è decifrabile solo con una tua chiave privata, in un `.tar`.

| Nell'archivio | Che cos'è |
| --- | --- |
| `sqlite/app.db` | Il database: utenti, broker, transazioni, asset, prezzi, tassi di cambio e impostazioni. Una copia coerente, acquisita mentre LibreFolio continua a funzionare |
| `custom-uploads/` | I file caricati nell'app |
| `broker_reports/` | I report del broker |
| `scenario_catalog/` | I tuoi scenari di stress, se ne hai aggiunti |
| `secrets/instance.key` | Solo in un [backup protetto](#secure), e solo se LibreFolio ha generato la chiave dell'istanza: la chiave che cifra le chiavi salvate dei provider di dati. Un ripristino la legge soltanto: l'installazione che riceve il backup mantiene la propria |
| `manifest.json` | La descrizione dell'archivio: versione di LibreFolio e data di creazione, revisione delle migrazioni del database, righe per tabella, totali di controllo del registro (la liquidità di ogni broker per valuta e la quantità di ogni posizione), dimensione e checksum SHA-256 di ogni file, e se l'archivio contiene la chiave dell'istanza |

Mai nell'archivio:

- 🔑 `secrets/`: un [backup protetto](#secure) contiene solo la chiave generata da LibreFolio, `secrets/instance.key`, mai una chiave impostata da te con `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE` («La chiave dell'istanza» in [Variabili d'ambiente](configuration/index.md));
- 📝 `logs/` e `scheduler_state.json` (l'ultima esecuzione delle sincronizzazioni pianificate);
- 💾 `backups/`, dove LibreFolio [conserva i backup che crea](#kept-backups), e `.restore/`, la cartella di lavoro di un ripristino;
- ⚙️ la configurazione: `.env` e le variabili d'ambiente, incluse le impostazioni [email](email.md), che risiedono solo nell'ambiente.

### 🧭 Cosa comporta {: #what-follows }

- 🔒 **Conservalo in privato.** Un archivio in chiaro contiene i dati di ogni utente, non cifrati: conservalo, con ogni copia, con la stessa riservatezza del server. Uno [protetto](#secure) si apre solo con la sua password: conserva la password separatamente dall'archivio.
- ⚙️ **Porta con te la configurazione.** Conserva una copia del tuo `.env` insieme agli archivi: su un'altra installazione, imposta di nuovo le opzioni che ti servono, incluse quelle email ([Dove risiede la configurazione](email.md#where-it-lives)).
- 🏠 **Qualsiasi installazione può accettarlo**, da Impostazioni o dalla riga di comando, se esegue la stessa versione di LibreFolio o una più recente, chiunque abbia creato l'archivio.
- 🗝️ **Segreti salvati e chiave dell'istanza.** Ciò che LibreFolio ha cifrato con la chiave dell'istanza, come la chiave API di un'origine dati salvata nell'app, può essere letto solo con quella chiave:

| Backup | La chiave dell'istanza | Ripristinato su un'installazione con un'altra chiave |
| --- | --- | --- |
| [Protetto](#secure), chiave generata da LibreFolio | Viaggia con i dati | I segreti vengono ricifrati con la chiave dell'installazione che lo riceve: nulla da fare |
| In chiaro; [sigillato](backup_sealed.md#sealed); protetto con una chiave proveniente dall'ambiente (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) o non utilizzabile | Resta fuori | I segreti restano salvati ma illeggibili; LibreFolio non usa mai un valore errato. **Impostazioni › Plugin** indica sotto ciascuno *Salvato, ma la chiave di questa istanza non riesce a leggerlo. Se un amministratore può rimettere la vecchia chiave, va fatto prima; altrimenti inseriscilo di nuovo.* |

Se hai ancora la vecchia chiave, rimettila **prima** che qualcuno inserisca di nuovo un segreto: un segreto inserito con la nuova chiave diventerebbe illeggibile una volta ripristinata la vecchia. Inserisci di nuovo i segreti solo se la vecchia chiave è andata perduta.

1. Arresta LibreFolio.
2. **Sul server, in `secrets/` della directory dei dati**: metti la tua copia di `secrets/instance.key` al posto di quella generata. Oppure, **in `.env`**, imposta di nuovo il vecchio valore della variabile («La chiave dell'istanza» in [Variabili d'ambiente](configuration/index.md)).
3. Avvia di nuovo LibreFolio.

Se l'installazione mantiene la propria chiave, o i suoi segreti sono già cifrati con la sua chiave, accetta la vecchia chiave al ripristino: **dalla riga di comando**, ripristina con `--instance-key-file` e la tua copia della vecchia chiave; la verifica ricifra quei segreti con la chiave di questa installazione ([La chiave dell'istanza di un'altra installazione](cli_backup.md#backup-restore-instance-key)).

Per le impostazioni dell'intera istanza, a ogni avvio viene registrato l'errore *Segreti dei plugin memorizzati che la chiave dell'istanza non può leggere: …*, con il loro numero, finché non vengono inseriti di nuovo o non torna la vecchia chiave. Nessun plugin fornito con LibreFolio ne conserva uno oggi.

---

## ⬇️ Creare un backup {: #create }

Due modi producono lo stesso archivio:

| Dove | Cosa ottieni |
| --- | --- |
| **Impostazioni › Amministrazione › Backup**, nell'app (amministratori) | L'archivio scaricato sul tuo computer e una copia [conservata sul server](#kept-backups) |
| **Terminale sul server**: `backup create` | L'archivio sul server, o dove indichi con `--output` |

Da entrambi, il backup può essere [protetto](#secure): lo stesso zip, cifrato con una password a tua scelta. Solo dalla riga di comando può essere [sigillato](backup_sealed.md#sealed): cifrato con una password casuale che solo una tua chiave privata apre, per backup creati senza nessuno alla tastiera.

LibreFolio continua a funzionare durante il backup. Viene eseguito un backup alla volta, chiunque lo abbia avviato.

### 🖱️ Da Impostazioni › Amministrazione › Backup {: #settings-backup }

1. Apri **Impostazioni › Amministrazione › Backup** (solo gli amministratori hanno la scheda), sezione **Esegui il backup dell'istanza**.
2. Scegli il tipo:
    - **In chiaro** (predefinito): *Un semplice .zip: chiunque abbia il file vede tutti i dati e, su un'altra istanza, le chiavi dei provider di dati devono essere inserite di nuovo.*
    - **Protetto**: *Un .lfbk cifrato con una password a tua scelta: solo quella password lo apre e una password perduta non può essere recuperata. Contiene anche le chiavi dei provider di dati.* Vedi [Backup protetti](#secure).
3. Per un backup protetto, digita la password in **Password del backup** e di nuovo in **La stessa password di nuovo**. Si applicano le regole previste per le password degli account, fornite dal server: l'indicatore sotto il primo campo le elenca mentre digiti (*Almeno 12 caratteri*, *Una lettera maiuscola*, *Una lettera minuscola*, *Un numero*, *Un carattere speciale*) e mostra quanto è robusta. Finché i due campi sono diversi, appare *Le due password sono diverse.* e **Crea backup** resta disabilitato.
4. Fai clic su **Crea backup**. I campi della password si svuotano subito; la scheda segue il backup fase per fase (un backup protetto termina con *Cifratura con la tua password*).
5. Quando appare **Backup pronto**, fai clic su **Scarica**. Il browser salva `librefolio-backup-20261015-121500.zip` (data e ora di avvio, in UTC), oppure `.lfbk` per un backup protetto, che la scheda contrassegna con *Cifrato con la tua password: conservalo al sicuro, LibreFolio non può recuperarlo.*

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="La scheda Backup in Backup pronto: nome, dimensione e data dell'archivio, con i pulsanti Scarica ed Elimina dal server" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Buono a sapersi:

- 🔑 **Conserva la password di un backup protetto** in un gestore di password, separatamente dall'archivio: LibreFolio non ne conserva copia e, senza di essa, nessuno apre l'archivio, te compreso.
- 💾 Una copia resta sul server, nell'elenco dei [backup conservati sul server](#kept-backups), finché non la elimini o la [pulizia automatica](#backup-cleanup) non la rimuove: scaricala da lì anche più tardi. Una copia sullo stesso disco dei dati non è un vero backup: conservala altrove ([Tenere le copie fuori dal server](#keep-copies)). **Elimina dal server** la rimuove subito; **Crea un nuovo backup** ne avvia un altro.
- ⚠️ **Il backup è completo, con avvisi**: il database non ha superato il controllo di integrità o ha riferimenti interrotti ed è stato archiviato così com'è; oppure alcuni file sono stati esclusi; oppure, per un backup protetto, non è stato possibile usare la chiave dell'istanza ed è stata esclusa ([Creare un backup protetto](backup_moving.md#secure-problems)). L'archivio viene comunque scritto: leggi gli avvisi prima di affidarti a esso.
- 🚦 **È in corso un altro backup** (dall'app o dalla riga di comando): la scheda lo indica, riprova quando termina.

Cosa fa la scheda con un backup già in corso:

| Backup in corso | La scheda |
| --- | --- |
| In chiaro, avviato da questa o da un'altra scheda dell'app, la cui risposta non è mai arrivata (connessione caduta all'avvio) | Non perso: il successivo **Crea backup** lo trova, lo segue e ne offre il download |
| Protetto, non avviato da questa scheda | Mai seguito: solo la sua password apre l'archivio. La scheda indica che è in corso un altro backup |
| Qualsiasi, mentre la scheda offre già un archivio | Continua a offrire il proprio e si limita a indicare che è in corso un altro backup |
| Avviato dalla riga di comando | Non seguito: il suo archivio va altrove |

La scheda non dice mai quale backup è in corso: lo fa la console del browser (id e origine).

### ⌨️ Dalla riga di comando {: #command-line }

**Nel terminale del server**, dalla cartella con `docker-compose.yml` (Docker) o dalla cartella di LibreFolio (installazione host):

```bash
# Docker: the archive appears in its own folder of ./LibreFolio-data/backups/ on the host
docker compose exec librefolio python dev.py backup create

# Host installation: the archive goes into its own folder of backups/ in the data directory
pipenv run ./dev.py backup create

# A secure backup (.lfbk): the password is asked twice
docker compose exec librefolio python dev.py backup create --encrypt
```

Il comando stampa il percorso dell'archivio e il suo `SHA-256:`.

- 🗃️ Senza `--output`, l'archivio resta sul server, in una cartella propria dentro `backups/` ([Backup conservati sul server](#kept-backups)).
- 📁 `--output` (`-o`) copia l'archivio in un'altra cartella già esistente, o con un nome a tua scelta; nulla resta in `backups/`. Con Docker il percorso è dentro il container: usa una cartella montata dall'host.
- 🔒 Solo il proprietario dell'archivio può leggerlo (`0600`): con Docker, l'utente del container.
- 🔐 `--encrypt` crea un [backup protetto](#secure), `librefolio-backup-<date>-<time>.lfbk`, e chiede la password due volte al terminale. In alternativa: `--password-file FILE`, un file con la sola password (le interruzioni di riga alla sua fine non contano), come un secret Docker; oppure `--password-stdin`, una riga dello standard input da una pipe (al terminale, il comando la chiede senza mostrarla). Ciascuna opzione rende il backup protetto da sola, con o senza `--encrypt`; non si usano insieme.
- 🙈 Non esiste `--password`: ogni utente del server legge i comandi in esecuzione (`ps`) e la shell li conserva nella cronologia.
- 📏 Regole della password, come in Impostazioni › Amministrazione › Backup: almeno 12 caratteri, una lettera maiuscola, una lettera minuscola, una cifra e un simbolo. Altrimenti il comando si arresta prima di scrivere qualsiasi cosa: `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Senza un terminale (cron, script), `--encrypt` da solo si arresta: `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.
- 📖 Ogni opzione, avviso ed errore: [Eseguire il backup dell'istanza](cli_backup.md#backup) e [Eseguire il backup con Docker](cli_backup.md#backup-docker) in Strumenti di amministrazione CLI: Backup.

??? example "🐳 La password dei backup come secret Docker"

    1. **Accanto a `docker-compose.yml`**, scrivi la sola password in un file, come `backup_password.txt`, mai in `LibreFolio-data/` (chi avesse i dati avrebbe anche la password). Poi `chmod 600 backup_password.txt` e conserva una copia della password altrove: se perduta, non può essere recuperata.
    2. **In `docker-compose.yml`**, aggiungi le righe contrassegnate e lascia il resto del servizio com'è. Se il file ha già elenchi `secrets:`, come per `JWT_SECRET_FILE` («Segreti nei file» in [Variabili d'ambiente](configuration/index.md)), aggiungi lì le righe.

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

### 🗃️ Backup conservati sul server {: #kept-backups }

Un backup creato dall'app o dalla riga di comando resta sul server finché non lo elimini tu, o finché non lo rimuove la [pulizia automatica](#backup-cleanup). Ognuno ha una cartella propria in `backups/` della directory dei dati: momento di creazione (UTC), origine (`ui` app, `cli` riga di comando, `panel` pannello di hosting) e un codice breve che distingue due backup dello stesso secondo. L'archivio all'interno mantiene il suo nome abituale, `.zip`, `.lfbk` o `.tar`:

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` contiene solo un backup in corso o uno non riuscito, rimosso dopo un'ora.

**Dove li vedi**: **Impostazioni › Amministrazione › Backup**, sotto *Backup su questo server*, oppure **File › Backup**, lo stesso elenco; solo amministratori. **Aggiorna**, in cima all'elenco, lo rilegge: un backup creato dalla riga di comando appare solo allora. Per ciascun backup:

- 📅 data e ora di creazione, e origine (**Fatto da**): **App**, **Riga di comando** o, su un'istanza gestita da un provider di hosting, **Pannello di hosting**;
- 🔐 tipo: semplice, con password ([protetto](#secure)) o [sigillato](backup_sealed.md#sealed);
- 📏 dimensione e SHA-256: fai clic per copiare l'intero checksum e confrontarlo con quello del file scaricato;
- 📦 **Una volta ripristinato**: lo spazio occupato dai suoi contenuti una volta ripristinati, non compressi, cioè quello che occuperà un ripristino; passa il puntatore sopra per vederne le parti: il database, i file caricati, i report del broker e gli altri file. Un backup senza questo dato mostra «—»;
- ⬇️ **Scarica** e 🗑️ **Elimina**, che rimuove subito il backup dal server.

!!! warning "💽 Scaricalo e conservalo altrove"

    Un backup che resta sullo stesso disco dei tuoi dati non è un vero backup: quando il disco si perde, i dati e i suoi backup se ne vanno insieme. Scarica l'archivio e conservalo su un altro disco, un NAS o fuori sede ([Tenere le copie fuori dal server](#keep-copies)).

??? info "Dati da una versione precedente"

    I file sciolti `librefolio-backup-*.zip` in `backups/`, lasciati da una versione precedente, non sono nell'elenco e LibreFolio non li rimuove mai: eliminali tu quando non ti servono più.

### 🧹 Pulizia automatica {: #backup-cleanup }

**Nel pannello chiuso Pulizia automatica**, nella sezione **Backup su questo server** di **Impostazioni › Amministrazione › Backup** o di **File › Backup**, imposti due limiti, entrambi facoltativi:

| Limite | Cosa fa | Disattivato |
| --- | --- | --- |
| **Limite di spazio totale (MB)** | Quando i backup conservati pesano di più, i più vecchi vengono eliminati finché il resto non rientra | `0` |
| **Conserva i backup per (giorni)** | Un backup più vecchio viene eliminato | `0` |

- 🛡️ **Il backup più recente viene sempre conservato**, qualunque cosa dicano i limiti.
- ⏰ La pulizia viene eseguita dopo ogni backup e all'avvio di LibreFolio, al massimo una volta all'ora: una modifica salvata si applica entro un'ora.
- 🏠 **Self-hosted:** entrambi i limiti sono disattivati finché non li imposti.
- 🔍 Vengono puliti solo i backup dell'elenco: mai gli archivi sciolti più vecchi in `backups/`, un backup in corso o uno non riuscito.
- ⌨️ I backup da riga di comando restano nello stesso posto e seguono gli stessi limiti: [Dove restano i backup](cli_backup.md#backup-kept).

### 📊 La barra dello spazio {: #space-used }

**In File**, sopra le schede, gli amministratori vedono la barra **Spazio utilizzato**: quanto spazio occupa la tua istanza. Si aggiorna con **Aggiorna** e ogni volta che cambia l'elenco dei backup conservati. La legenda indica la dimensione di ogni parte:

| Parte | Cosa conta |
| --- | --- |
| **Database** | Il database e i file che conserva accanto a sé |
| **File caricati** | I file caricati nell'app, come quelli della pagina **File** |
| **Report del broker** | Gli estratti caricati per importare le transazioni |
| **Backup** | Tutto ciò che è in `backups/`: i [backup conservati sul server](#kept-backups), un backup in corso e uno non riuscito |
| **Ripristino in sospeso** | Un [ripristino](#restore) non ancora terminato o annullato: l'archivio caricato e la sua versione estratta |
| **Altri file di LibreFolio** | Il resto della directory dei dati: log, stato e simili |

Tre aspetti della barra:

| Situazione | La barra | La riga sotto |
| --- | --- | --- |
| 💽 **Nessun limite** (predefinito self-hosted) | L'intero disco dei dati: le parti di LibreFolio colorate, **Altro sul disco** in grigio, **Libero** vuoto | Quanto LibreFolio usa del disco |
| 📏 **Con un limite** | Il limite, riempito fino a dove arrivano i dati | *usato del limite* |
| 📁 **Nessun limite e disco sconosciuto** (LibreFolio non può interrogarlo) | Solo la cartella di LibreFolio, suddivisa nelle sue parti, senza spazio libero | — |

**Imposta il limite** in **File › Avanzate** (pannello chiuso sotto la barra), campo **Spazio totale di LibreFolio (MB)**: un numero intero di megabyte, `0` per nessun limite, poi **Salva**; un avviso verde conferma. È lo spazio massimo che LibreFolio può occupare in tutto. Lo stesso campo è in **Impostazioni › Amministrazione › [Impostazioni globali](settings.md)**, categoria **Memoria**: entrambi i punti lo modificano.

- 🚧 **Oltre il limite**, LibreFolio rifiuta ciò che aggiungerebbe dati: un file caricato, un report del broker, un backup avviato manualmente (dopo aver tentato la [pulizia automatica](#backup-cleanup)) e un [ripristino](#restore) il cui risultato lo supererebbe. Il messaggio indica a quanto aumentare lo spazio totale e, se al disco manca spazio, quanto altro ne serve libero. Non vengono mai bloccati: transazioni, prezzi e database, i backup di un pannello di hosting e della riga di comando (la pulizia li segue) e un ripristino già confermato. Il limite non elimina nulla da solo.
- ⚠️ La barra avverte che il limite è superato e suggerisce di eliminare backup o file, o di aumentare il limite. Diventa poi la visualizzazione dei tuoi dati, così che nessuna parte resti esclusa: un segno *Limite 20 MB* mostra dove cade il limite, le linee rosse dopo di esso indicano di quanto lo superi.
- 💬 **Un rifiuto viene comunicato dove ti trovi**: nella finestra di caricamento o importazione, o sulla scheda del backup. Un amministratore trova **Apri le impostazioni**, che apre **Impostazioni › Amministrazione › Impostazioni globali** con la riga **Spazio totale di LibreFolio (MB)** in vista ed evidenziata: sblocca la scheda per modificarla; un utente legge quanto spazio liberare, oppure di rivolgersi a un amministratore. Con un limite impostato da chi ospita l'istanza, il messaggio dice di chiedere a loro.
- 🔒 **Impostato nella configurazione del server**: con `LIBREFOLIO_STORAGE_LIMIT_MB` nell'ambiente, il suo valore è il limite, il campo è di sola lettura, qui e in Impostazioni globali, e una nota dice che è impostato da chi ospita l'istanza ([Variabili d'ambiente](configuration/index.md)). Un valore che non è un numero intero viene ignorato e il campo funziona come sopra.
- 🧹 **Pulizia e barra lavorano insieme.** Di solito i backup crescono: la [pulizia automatica](#backup-cleanup) li tiene sotto controllo e ogni backup eliminato in **Impostazioni › Amministrazione › Backup** o in **File › Backup** accorcia **Backup** nella barra. Vicino al limite, inizia da lì.

### 🗄️ Tenere le copie fuori dal server {: #keep-copies }

`backups/` è nella directory dei dati, sullo stesso disco: un backup lì non sopravvive alla perdita del disco. Un archivio scaricato da Impostazioni è già fuori dal server. Dalla riga di comando, scrivi gli archivi su un altro disco, un NAS o fuori sede con `--output`, secondo una pianificazione.

**Nel `crontab` dell'utente che esegue LibreFolio** (`crontab -e`), installazione host, ogni notte alle 03:30:

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /mnt/nas/librefolio/
```

**Con Docker**, aggiungi `-T` (cron non fornisce un terminale al comando). L'archivio finisce in una cartella propria in `LibreFolio-data/backups/`, dove la [pulizia automatica](#backup-cleanup), una volta impostata, impedisce al disco di riempirsi: copialo altrove con il tuo strumento abituale.

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create
```

**[Archivi protetti](#secure)**: aggiungi `--password-file` con un file che contiene la password (cron non ha un terminale su cui chiedere). Con Docker, il secret dell'esempio sopra:

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create --password-file /run/secrets/backup_password
```

- 📁 La cartella di `--output` deve esistere quando il comando viene eseguito: monta prima il NAS. Un percorso che non è una cartella esistente diventa il nome dell'archivio.
- 🔢 Il comando stampa ciò che ha fatto ed esce con `1` quando l'archivio non è dove hai chiesto: conserva l'output, o fai in modo che cron te lo invii per email.
- 🧭 cron ha un `PATH` breve: se non trova `pipenv` o `docker`, scrivi il percorso completo (`command -v pipenv` lo stampa).
- 🗑️ LibreFolio non elimina nessuno di questi archivi: rimuovi tu quelli vecchi. Conservane diversi, e l'ultimo creato prima di ogni aggiornamento.
- 🔑 Conserva anche una copia di `.env`, riservata quanto gli archivi: nessun archivio la contiene. E una copia di `secrets/`, a meno che i tuoi archivi non siano protetti: uno in chiaro o [sigillato](backup_sealed.md#sealed) lascia fuori la chiave dell'istanza ([Cosa comporta](#what-follows)).
- 🔏 Archivi notturni che il server stesso non può aprire, senza un file di password sul suo disco: [Ogni notte con cron](backup_sealed.md#sealed-cron), in Backup sigillati.

### 🧰 Backup con restic o Backrest {: #restic }

LibreFolio scrive l'archivio; uno strumento di backup lo porta fuori sede e ne conserva una cronologia. [restic](https://restic.net/) copia una cartella, cifrata, su S3, Backblaze B2, SFTP e altro, e dimentica le copie vecchie secondo una tua regola. [Backrest](https://github.com/garethgeorge/backrest) è un'interfaccia web per restic, con il proprio scheduler. LibreFolio non ha bisogno di nessuno dei due: leggono soltanto la cartella dei suoi archivi.

Ricetta notturna, installazione host. **In un file privato** (`chmod 600`), le variabili di restic:

```bash
# /etc/librefolio-restic.env: where the copies go, and the file with restic's password
RESTIC_REPOSITORY=sftp:backup@nas.example:/srv/restic/librefolio
RESTIC_PASSWORD_FILE=/root/.restic-librefolio-password
```

**Nel `crontab`**:

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /var/backups/librefolio/ && . /etc/librefolio-restic.env && restic backup /var/backups/librefolio/ && restic forget --keep-daily 7 --keep-weekly 4 --prune && find /var/backups/librefolio/ -name 'librefolio-backup-*' -mtime +2 -delete
```

La riga crea l'archivio, invia la cartella, conserva sette copie giornaliere e quattro settimanali nel repository e rimuove gli archivi locali più vecchi di due giorni. Con Docker, crea l'archivio con il comando di [Tenere le copie fuori dal server](#keep-copies) e fornisci a restic la cartella host `LibreFolio-data/backups/`. Con Backrest, aggiungi un piano su quella cartella, con la sua pianificazione e conservazione, e lascia `backup create` in cron.

- 🔐 **La password di restic è una chiave per tutti i tuoi dati**: chi la possiede legge ogni copia. Riservata quanto la password di un [backup protetto](#secure), con una copia altrove: se perduta, il repository non può più essere letto.
- 🔑 **Nessuna chiave pubblica.** restic usa la sua password sia per scrivere sia per leggere: il server che invia le copie può anche leggerle. Se è un problema, invia [backup sigillati](backup_sealed.md#sealed-cron) (`--sealed`): solo la tua chiave privata li apre; non li aprono né il server né la password di restic. Anche i [backup protetti](#secure) (`--password-file`) funzionano, ma la loro password risiede in un file sullo stesso server.
- 📦 **Poco da deduplicare.** Ogni archivio è compresso, uno protetto è cifrato: restic memorizza quasi per intero ciascun archivio. Pianifica lo spazio del repository per le copie che conservi.
- 🧪 **Prova un ripristino prima di averne bisogno.** `restic restore latest --target /tmp/librefolio-check`, poi verifica l'archivio con [`backup restore --dry-run`](#check).

---

## 🔐 Backup protetti {: #secure }

Un backup protetto è l'archivio di un backup in chiaro, cifrato con una password a tua scelta, in un file proprietario di LibreFolio: `.lfbk`. Lo crei da [Impostazioni › Amministrazione › Backup](#settings-backup) o con `backup create --encrypt` dalla [riga di comando](#command-line); ogni verifica e ripristino di questa pagina lo accetta, data la sua password.

- 🛡️ **Protegge il file a riposo.** Disco perduto, portatile rubato, copia su un cloud o un NAS: senza la password non si può leggere nulla, né i dati né i nomi dei file. Un file modificato o troncato viene rilevato all'apertura e rifiutato.
- 👁️ **Non protegge da chi conosce la password**: costui legge tutto, i dati di ogni utente e le chiavi dei provider di dati. Consegnalo solo a chi può ripristinare il backup, mai insieme al file.
- 🗝️ **Contiene la chiave dell'istanza**, se LibreFolio l'ha generata (`secrets/instance.key`): le chiavi salvate dei provider di dati viaggiano con il backup e il ripristino le ricifra con la chiave dell'installazione che lo riceve, la quale mantiene la propria. Una chiave impostata da te (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) non esce mai.
- 🆘 **Una password perduta non può essere recuperata.** LibreFolio non ne conserva copia e nient'altro apre il file.
- ⏳ **Lento da indovinare.** La chiave del file deriva dalla password tramite scrypt: 32 MiB di memoria e circa un decimo di secondo per tentativo, nulla per un backup, lento per chi prova password una dopo l'altra. Da qui le regole: almeno 12 caratteri, una lettera maiuscola, una lettera minuscola, una cifra e un simbolo.
- 💽 **Sul server, durante la creazione,** viene scritto prima l'archivio in chiaro, nella cartella di lavoro del backup dentro `backups/`, che solo l'utente del server può aprire; viene rimosso non appena il `.lfbk` è scritto, e quando il backup non riesce. Dopo un'interruzione brusca (blackout, `kill -9`), il successivo avvio di LibreFolio rimuove ciò che era rimasto in chiaro e il backup deve essere creato di nuovo. Una verifica decifra il backup allo stesso modo: [Verificare un backup](#check).

La progettazione, per gli sviluppatori: [Backup protetti (`.lfbk`)](../developer/architecture/security/secure-backups.md#secure-backups).

---

## 🔎 Verificare un backup {: #check }

Due comandi verificano un archivio senza modificare nulla. **Nel terminale del server**, dentro il container con Docker: un archivio in `LibreFolio-data/backups/` si trova in `/app/backend/data/prod-docker/backups/`, e un backup [conservato](#kept-backups) è nella sua cartella, come `/app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/`.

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
- 🗝️ `--dry-run` indica cosa accade alle chiavi salvate dei provider di dati, per qualsiasi archivio: `Saved provider keys: 2 re-encrypted with this instance's key` se il backup contiene la chiave che le ha cifrate, `⚠️ 1 saved provider key cannot be read with this instance's key: enter it again after the restore` per quelle che non può leggere ([Cosa comporta](#what-follows)).
- 🔁 Esegui `inspect` ogni tanto sulle copie che conservi, e `--dry-run` prima di uno spostamento, sull'installazione che riceverà l'archivio.
- 🖱️ **Ripristinare un archivio**, in Impostazioni › Amministrazione › Backup, esegue la stessa verifica di `--dry-run` su un archivio dal tuo computer: leggi il report, poi **Abbandona questo archivio** e nulla cambia ([Ripristino da Impostazioni › Amministrazione › Backup](#restore-settings)).
- ❌ Un rifiuto termina con un codice tra parentesi: [Quando qualcosa va storto](backup_moving.md#troubleshooting). Elenchi completi in «Verificare un archivio» e [Provare un ripristino su una copia](cli_backup.md#backup-restore-dry-run), in Strumenti di amministrazione CLI: Backup.

---

## ♻️ Ripristino su questa installazione {: #restore }

Un ripristino sostituisce i dati dell'installazione con quelli dell'archivio: database e file, per ogni utente. Due modi, che verificano prima l'archivio su una copia e non cambiano nulla finché non confermi; il successivo avvio di LibreFolio applica il ripristino:

| Dove | Chi | Dopo la conferma |
| --- | --- | --- |
| **Impostazioni › Amministrazione › Backup**, nell'app | Amministratori | LibreFolio si arresta subito, per quell'avvio |
| **Terminale sul server**: `backup restore` | Chi ha accesso al server | Lo riavvii quando preferisci |

Su un'istanza che qualcuno ospita per te, la riga di comando è sul loro server: usa Impostazioni › Amministrazione › Backup, o chiedi a loro.

### 🖱️ Ripristino da Impostazioni › Amministrazione › Backup {: #restore-settings }

1. **Scegli l'archivio.** In **Impostazioni › Amministrazione › Backup**, sotto **Esegui il backup dell'istanza**, la scheda **Ripristina un archivio** ti ricorda che un ripristino sostituisce i dati di ogni utente: se potresti volerli indietro, [crea prima un backup](#settings-backup). **Scegli un archivio…** → un `.zip` o un `.lfbk` protetto creato da LibreFolio, qui o altrove. Si apre la finestra **Ripristina un archivio** e i passaggi successivi proseguono lì: un `.zip` va subito sul server, con una barra di avanzamento: **Interrompi invio** lo ferma, nulla viene conservato.

    **Oppure prendi un backup conservato dal server**: **Ripristina** sulla sua riga nell'elenco dei [backup conservati sul server](#kept-backups), qui o in **File › Backup**, apre la finestra **Ripristina un backup**, senza ulteriore conferma: il server prende quel backup come archivio, senza download né caricamento, e i passaggi successivi, report incluso, avvengono in quella finestra. Chiudila, o scegli **Deciderò più tardi** nel report: la verifica resta in attesa sulla scheda **Ripristina un archivio**, con **Riprendi** e **Abbandona**. Un backup sigillato di un pannello di hosting si apre solo con la chiave privata dei suoi destinatari: non viene ripristinato qui.

2. **Digita la password**, per un backup protetto: la finestra la chiede prima di inviare qualsiasi cosa (*Un backup protetto: digita la password con cui è stato creato.*). Compila **Password del backup** e fai clic su **Verifica il backup**: l'archivio viene inviato e la password accompagna la richiesta che avvia la verifica, che la prova subito. Password errata → *Password errata, o il file è stato modificato: digita di nuovo la password.*; l'archivio resta sul server e il tentativo successivo non lo invia di nuovo. **Annulla** dimentica il file.
3. **Lascia che venga verificato.** Il server verifica l'archivio su una copia, come fa `backup restore --dry-run` ([Verificare un backup](#check)): *Decifratura del backup* (solo protetto), *Verifica dell'archivio*, *Estrazione su una copia*, *Aggiornamento del database della copia*, *Verifica della copia*. Nulla cambia finché non confermi. **Interrompi la verifica** la abbandona (una verifica ancora in corso viene abbandonata non appena termina).
4. **Leggi il report**, nella finestra **Cosa farebbe questo ripristino**: chiuderla conserva la verifica per dopo, come fa **Deciderò più tardi**. Chiudere la finestra durante la verifica la conserva ugualmente: la verifica prosegue e **Riprendi** la segue di nuovo. Cosa dice: qui sotto.
5. **Digita la parola.** La finestra mostra una parola reale, scelta a caso, di 6-10 lettere nella lingua dell'interfaccia. Digitala a mano nel campo sottostante: il campo rifiuta testo incollato e trascinato. La parola protegge da un clic affrettato, non da un amministratore: l'API e la riga di comando ne fanno a meno. Per un archivio che non può essere ripristinato, non appaiono né la parola né **Ripristina e riavvia**: solo il pulsante che lo abbandona.
6. **Ripristina e riavvia.** Conferma il ripristino e arresta subito LibreFolio, per tutti. Una finestra copre la pagina, **LibreFolio si sta riavviando**: *Il suo avvio applica il ripristino. Questa pagina attende che torni.* LibreFolio non si riavvia da solo: lo fa ciò che lo supervisiona ([Chi riavvia LibreFolio](#supervisors)), e quell'avvio applica il ripristino ([Cosa fa l'avvio successivo](#next-start)).

#### 📋 Cosa dice il report

- chi ha creato l'archivio, con quale versione di LibreFolio e quando;
- il database: alla versione di questo LibreFolio, o portato a essa sulla copia, con le migrazioni elencate e le correzioni applicate alla copia;
- i file e la loro dimensione, la dimensione del database e le tabelle le cui righe sono state modificate dall'aggiornamento; e una barra di ciò che contiene il backup: il database, i file caricati, i report del broker e gli altri file;
- se il backup contiene la chiave dell'istanza da cui proviene: in ogni caso, questo LibreFolio mantiene la propria;
- le chiavi salvate dei provider di dati: quante ricifrate con la chiave di questo LibreFolio (*2 chiavi salvate di provider di dati sono ricifrate con la chiave di questa istanza.*) e quante illeggibili, da inserire di nuovo dopo il ripristino (*1 chiave salvata di un provider di dati non può essere letta con la chiave di questa istanza: inseriscila di nuovo dopo il ripristino.*) ([Cosa comporta](#what-follows));
- i totali del registro: uguali a quelli di quando è stato creato il backup, diversi sulle righe elencate ([come leggerli](backup_moving.md#check-refused)), non registrati, registrati da un'altra versione del metodo o illeggibili;
- gli amministratori del backup, con *Dopo il ripristino accedi con uno di loro, con la password di allora; ogni sessione aperta ora termina.*
- *Gli inviti e i link inviati prima del ripristino saranno scaduti: inviali di nuovo se necessario.*
- ogni amministratore con l'immagine del suo account nel backup, e **Verifica una password prima di ripristinare**: scegline uno in **Amministratore del backup**, digita **La sua password** e fai clic su **Verifica**. Risposta: *Con questa password accederai dopo il ripristino.*, oppure *Non è la sua password.* La password viene confrontata solo con il backup: mai memorizzata, scritta nel log o restituita;
- gli avvisi, che consentono di proseguire, e i blocchi, che vietano il ripristino: un backup senza un amministratore attivo e un ripristino che supererebbe il [limite di spazio](#space-used), con la dimensione a cui aumentarlo; una verifica di questo tipo restituisce subito il suo spazio e il report resta sullo schermo finché non lo chiudi;
- fino a quando viene conservato l'archivio caricato: 24 ore dopo la verifica.

Sotto il report: **Abbandona questo archivio** abbandona la verifica e la sua copia, nulla viene ripristinato. **Deciderò più tardi** chiude la finestra e conserva la verifica: la scheda **Ripristina un archivio** mostra *Un ripristino attende la tua decisione fino a …*, con **Riprendi**, che riapre lo stesso report, e **Abbandona**, da qualsiasi scheda o dispositivo di un amministratore.

#### 🏁 Com'è andata

Quando LibreFolio risponde di nuovo, la pagina mostra l'esito:

| Esito | Cosa vedi | Cosa fare |
| --- | --- | --- |
| ✅ **Ha funzionato** | La pagina di accesso, senza messaggi: ogni sessione è terminata. Un ripristino riuscito non lascia righe sulla scheda | Accedi con un amministratore del backup, con la password che aveva quando il backup è stato creato: la prima pagina mostra i dati ripristinati |
| ↩️ **Non è andato a buon fine** | **Il ripristino non è andato a buon fine**, con il motivo. *I dati sono come prima: …* = ripristinato lo stato precedente, la scheda dice quando e perché. *LibreFolio è stato riavviato, ma il ripristino non è stato applicato.* = un avvio lo ha lasciato in attesa, per il motivo che segue | **Torna a Backup** torna alla scheda (dopo la pagina di accesso se il riavvio ha terminato la tua sessione, o alla pagina di blocco su un'istanza bloccata nel frattempo). Poi [Cosa dice Impostazioni › Amministrazione › Backup](backup_moving.md#restore-settings-problems) |
| ⏳ **Sta richiedendo molto tempo** | Dopo un minuto senza il server: *LibreFolio non è ancora tornato. Se nulla lo riavvia da solo, avvialo tu: il ripristino viene applicato a quell'avvio.* Se LibreFolio non si arresta affatto, dopo un minuto: *LibreFolio non si è arrestato. Se non si riavvia da solo, riavvialo tu: il ripristino viene applicato a quell'avvio.*, con **Torna a Backup** | [Cosa dice Impostazioni › Amministrazione › Backup](backup_moving.md#restore-settings-problems) |

La pagina legge l'esito con un ticket monouso ricevuto dalla richiesta di riavvio, valido un'ora e conservato solo nella memoria della scheda: non serve alcuna sessione. Senza il ticket (pagina ricaricata, più di un'ora di attesa, riavvio dalla riga di comando invece che da qui) la pagina si basa sulla sua sessione: senza `JWT_SECRET`, che disconnette tutti a ogni avvio ([Mantenere gli utenti connessi dopo un riavvio](index.md#session-persistence)), va alla pagina di accesso qualunque sia l'esito, e **Impostazioni › Amministrazione › Backup** dice, una volta entrato, se il ripristino è andato a buon fine.

#### ⏳ Un ripristino in attesa

Un ripristino confermato e non ancora applicato prende il posto di **Scegli un archivio…**: uno confermato dalla riga di comando, o qui quando LibreFolio non si è arrestato o un avvio lo ha lasciato in attesa. La scheda dice **Un ripristino attende il prossimo avvio di LibreFolio**, con il backup, chi lo ha confermato (`cli` dalla riga di comando) e quando, il motivo se un avvio lo ha lasciato in attesa, e *Riavviare arresta LibreFolio per tutti; il suo avvio successivo applica il ripristino e termina ogni sessione.*

| Pulsante | Cosa fa |
| --- | --- |
| **Riavvia ora e ripristina** | Arresta LibreFolio, come fa **Ripristina e riavvia**; la pagina lo attende allo stesso modo |
| **Annulla il ripristino** | Lo abbandona con la sua copia verificata, come fa `backup pending --cancel`: i dati restano come sono |

Mentre un avvio applica il ripristino, la scheda dice *Un avvio di LibreFolio sta applicando il ripristino.*

Buono a sapersi:

- 👑 Solo gli amministratori hanno la scheda. Un ripristino alla volta: viene verificato un archivio alla volta, ovunque sia iniziata la verifica, qui, in un'altra scheda o sulla riga di comando (*Un altro archivio è in fase di verifica: riprova quando termina.*).
- 📏 Se l'installazione limita la dimensione degli archivi (`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`, nessuno per impostazione predefinita), la scheda lo indica (*Archivi fino a 500 MB.*) e rifiuta un file più grande prima di inviare qualsiasi cosa: [Il limite di caricamento di un ripristino](#restore-upload-limit).
- 💽 Il disco della directory dei dati ha bisogno di spazio per l'archivio, per la sua copia durante la verifica e, per un backup protetto, per l'archivio decifrato: quanto, in [Verificare un backup](#check).
- 📦 Durante la verifica, l'archivio occupa sul server la sua dimensione, che la scheda indica durante il caricamento, più la sua versione estratta; entrambe contano ai fini del limite di spazio finché il ripristino non termina o viene abbandonato.
- 🔑 La password di un backup protetto va al server solo con la richiesta che avvia la verifica, che la prova subito: mai memorizzata, scritta nel log o restituita. Il campo si svuota non appena la invii.
- 🔄 Un ricaricamento della pagina continua a seguire la verifica e il report, e qualsiasi altra scheda o dispositivo di un amministratore la riprende dalla scheda Backup. L'archivio caricato viene conservato 24 ore: dopo, la conferma risponde *La verifica è troppo vecchia: verifica di nuovo l'archivio.*
- 🚪 Il ripristino termina ogni sessione, tutti accedono di nuovo con un account del backup e i link inviati prima smettono di funzionare: [Cosa fa l'avvio successivo](#next-start).
- ❌ Un caricamento, una verifica o una conferma rifiutati, o un server che non risponde, vengono mostrati sulla scheda con il motivo. **Riprova** rilegge lo stato del ripristino; per inviare di nuovo un archivio, **Scegli un archivio…**. La verifica rifiuta gli stessi archivi della riga di comando: [La verifica rifiuta l'archivio](backup_moving.md#check-refused).
- 🖥️ Se nulla riavvia LibreFolio, come un'installazione host avviata a mano, [avvia il server](cli_tools.md#start-the-server) tu stesso una volta che si è arrestato: la pagina lo attende.

### 📤 Il limite di caricamento di un ripristino {: #restore-upload-limit }

Un amministratore carica l'archivio da Impostazioni › Amministrazione › Backup ([Ripristino da Impostazioni › Amministrazione › Backup](backup_restore.md#restore-settings)), tramite `PUT /api/v1/backup/restore/upload`, e l'istanza lo verifica su una copia, come fa `backup restore --dry-run` sulla [riga di comando](cli_backup.md#backup-restore-dry-run). Due variabili ne limitano la dimensione massima.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** limita l'archivio così come viene inviato, compresso:

| Valore | Archivio più grande accettato |
| --- | --- |
| Non impostato, o vuoto | Nessun limite |
| `0` | Nessun limite |
| Un numero intero, come `2048` | Quel numero di megabyte, da 1024 × 1024 byte ciascuno |

1. **In `.env`**, o nell'ambiente del container:

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
3. **Nella configurazione del proxy** davanti a LibreFolio, lascia passare almeno altrettanto: Nginx con `client_max_body_size`, predefinito solo 1 MB (`client_max_body_size 2048m;` corrisponde all'esempio), e il tuo CDN, se limita la dimensione di una richiesta.

Il limite in vigore si legge in `upload_limit_mb` di `GET /api/v1/backup/restore/status`: `0` nessun limite, `null` valore illeggibile. Impostazioni › Amministrazione › Backup lo mostra sulla scheda del ripristino (*Archivi fino a 500 MB.*) e rifiuta un file più grande prima di inviarlo.

| Il caricamento risponde | Codice | Quando |
| --- | --- | --- |
| `413` | `backup_too_large`, con il limite in `limit_mb` | Archivio oltre il limite: prima di scrivere qualsiasi cosa se la richiesta ne annuncia la dimensione, altrimenti non appena il caricamento supera il limite. Nulla viene conservato |
| `413` senza `backup_too_large` | — | Proviene dal proxy, non da LibreFolio |
| `503` | `backup_upload_unavailable` | Valore che non è un numero intero (`500MB`, `-1`): il server non si arresta, ma il log di avvio contiene già `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` è `backup.upload_limit`) e ogni caricamento aggiunge al log un errore che nomina la variabile: `The upload limit of a restore cannot be read` |
| `507` | `backup_no_space` | Il disco della directory dei dati non ha spazio per l'archivio e, durante la verifica, per la sua copia estratta (quanto: [Provare un ripristino su una copia](cli_backup.md#backup-restore-dry-run)); anche quando il disco si dichiara pieno solo alla fine del file, come può fare un file system di rete o una quota. La verifica ha un codice proprio, `no_space`: `507` se non può nemmeno iniziare, rifiuto dell'archivio una volta avviata |
| `500` | `backup_upload_failed` | Il caricamento non può essere scritto per un altro motivo; il log contiene la causa |

**`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`** limita la dimensione estratta, in base alle dimensioni dichiarate dal manifest, prima che la verifica estragga qualsiasi cosa: uno zip può estrarre molto più della sua dimensione, sul disco della directory dei dati.

| Valore | Dimensione estratta massima di un archivio |
| --- | --- |
| Non impostato, o vuoto | Nessun limite |
| `0` | Nessun limite |
| Un numero intero, come `16384` | Quel numero di megabyte, da 1024 × 1024 byte ciascuno |

- Un archivio oltre il limite viene rifiutato prima che qualsiasi cosa sia estratta: la verifica fallisce con il codice `unpacked_too_large`, nulla della copia resta. Un archivio protetto viene prima decifrato (circa la sua dimensione), poi misurato allo stesso modo.
- Un valore impostato da te vince sempre, `0` incluso. `backup restore` sulla riga di comando segue lo stesso limite; chi esegue il server lo alza per un singolo comando con `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` davanti a esso ([Provare un ripristino su una copia](cli_backup.md#backup-restore-dry-run)).
- Un valore che non è un numero intero non arresta il server: il log di avvio contiene già `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` è `backup.restore_limit`), poi ogni verifica, `POST /api/v1/backup/restore/stage`, risponde `503` con il codice `backup_restore_unavailable`, l'archivio viene conservato e il log contiene un errore.

### ⌨️ Ripristino dalla riga di comando {: #restore-command }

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
- 🖥️ Installazione host: `pipenv run ./dev.py backup restore <archive>`, poi arresta l'intero server e [avvialo](cli_tools.md#start-the-server) di nuovo: mai un solo worker.
- ⏳ Con LibreFolio di nuovo attivo, `backup pending` dice `✅ The last restore was applied on …`. Prima del riavvio, `backup pending --cancel` abbandona il ripristino in attesa, con la sua copia verificata.
- 🤖 In uno script, `--yes` conferma senza chiedere.
- 🔐 Backup protetto (`.lfbk`): `backup restore` chiede la password prima della verifica, o la legge con `--password-file` o `--password-stdin`, come fa `inspect` ([Verificare un backup](#check)): in uno script, una delle due insieme a `--yes`.
- 📖 Altro: [Ripristinare un archivio](cli_backup.md#backup-restore) e [Seguire o annullare un ripristino](cli_backup.md#backup-pending) in Strumenti di amministrazione CLI: Backup.

### 🔄 Cosa fa l'avvio successivo {: #next-start }

- 🔀 **Lo scambio.** Il database e le tre cartelle di file cambiano posto con la copia verificata, in un istante qualunque sia la dimensione. `secrets/`, `logs/`, `scheduler_state.json` e `backups/` restano come sono: l'installazione mantiene la propria chiave dell'istanza. La chiave che un backup protetto contiene non viene mai messa al suo posto: la verifica ha già ricifrato le chiavi dei provider di dati sulla copia, con la chiave di questa installazione.
- 🚪 **Ogni sessione termina.** Tutti accedono di nuovo, su ogni dispositivo, con un account del backup e la password che aveva allora.
- 🔗 **I link monouso vengono revocati.** Nessun link di invito, reimpostazione password o verifica email inviato prima funziona più, nemmeno quelli nel backup: inviane di nuovi. Un account ancora in attesa della verifica email smette di attendere: quando il suo proprietario chiede alla pagina di accesso un nuovo link, la pagina risponde che l'account è disabilitato. Un amministratore lo riattiva con **Riattiva** ([Cosa fa ogni azione](users/accounts.md#actions)) o lo elimina ([Eliminare un account](users/delete.md#delete)) così che il suo proprietario si registri di nuovo.
- ✅ **Il primo avvio deve completarsi.** Solo allora il ripristino viene conservato e i dati precedenti rimossi. Se fallisce (migrazione fallita, file danneggiato), l'avvio successivo rimette da solo i dati precedenti, e `backup pending`, come la scheda in Impostazioni › Amministrazione › Backup, dice che il rollback è stato eseguito, con il motivo.

### 🔌 Chi riavvia LibreFolio {: #supervisors }

Avvii tu il ripristino: con il riavvio della riga di comando, o con **Ripristina e riavvia** in Impostazioni › Amministrazione › Backup, che arresta LibreFolio. Nulla in LibreFolio riavvia il server: lo fa ciò che lo supervisiona, dopo quell'arresto e dopo un primo avvio fallito, così che l'avvio successivo riporti i dati indietro.

| Supervisore | Riavvia LibreFolio da solo |
| --- | --- |
| Docker Compose | Con `restart: unless-stopped`, in entrambi i file compose forniti con LibreFolio |
| systemd | Con `Restart=always` |
| Nessuno | No: avvia LibreFolio tu stesso, e il ripristino, o il ritorno allo stato precedente, avviene a quell'avvio |

**Ripristina e riavvia** arresta LibreFolio in modo pulito: una policy che riavvia solo dopo un errore, come `on-failure`, non lo avvia dopo quell'arresto.

---

## 🔗 Correlati

- 📄 **[Backup: backup sigillati](backup_sealed.md)** — Backup sigillati: una chiave invece di una password
- 📄 **[Backup: spostamento e risoluzione dei problemi](backup_moving.md)** — Porta LibreFolio a casa tua, quando qualcosa va storto
- 🛠️ **[Strumenti di amministrazione CLI: Backup](cli_backup.md)** — «Esegui il backup dell'istanza»: ogni opzione e messaggio di `backup create`, `inspect`, `restore`, `decrypt` e `pending`, e «Esegui il backup con Docker»
- 📂 **[Struttura del filesystem](filesystem.md)** — La directory dei dati, `secrets/` e una copia fatta a mano
- 🐳 **[Installazione con Docker](../user/installation.md)** — Installare LibreFolio e aggiornarlo
- 👥 **[Utenti e inviti](users/index.md)** — Riattiva o elimina account e invia nuovi link
- 📧 **[Email](email.md)** — Le variabili email, che nessun archivio contiene
- 📝 **[Variabili d'ambiente](configuration/index.md)** — «La chiave dell'istanza» e ogni opzione di `.env`
- 🧑‍💻 Per gli sviluppatori: **[Ripristinare un backup](../developer/architecture/security/backup-restore.md#backup-restore)** — Lo scambio, il journal, il rollback e il riavvio
- 🧑‍💻 Per gli sviluppatori: **[Backup protetti (`.lfbk`)](../developer/architecture/security/secure-backups.md#secure-backups)** — L'involucro, la password e la chiave dell'istanza che un backup protetto contiene
- 🧑‍💻 Per gli sviluppatori: **[Backup sigillati (`.tar`)](../developer/architecture/security/sealed-backups.md#sealed-backups)** — I tre membri, age tramite `pyrage` e il lettore rigoroso
