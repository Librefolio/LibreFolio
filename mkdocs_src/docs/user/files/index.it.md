# 📁 File e caricamenti

La pagina **File** raccoglie tutto ciò che è stato caricato su LibreFolio, in due schede:

- **Risorse statiche** — avatar, icone dei broker e altre immagini o documenti, ciascuno **condiviso** con tutti gli utenti o **personale** per chi lo ha caricato;
- **Report dei broker** — i file di estratto conto da cui importi le transazioni, visibili solo alle persone con accesso al relativo broker.

Gli amministratori vedono anche una terza scheda, [Backup](#backups-tab), e una barra con lo [spazio occupato dall'istanza](#space-used).

---

## 🖼️ Risorse statiche

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="static-tab" alt="Scheda Risorse statiche" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Qui trovi gli **avatar** degli utenti, le **icone** dei broker e le **immagini e i documenti** caricati dagli utenti: quelli condivisi, che tutti coloro che hanno un account LibreFolio possono vedere, e i tuoi personali, che solo tu e gli amministratori potete vedere (vedi [Condivisi o personali](#visibility)).

- Passa dalla vista **elenco** alla vista **griglia**: la griglia mostra le anteprime delle immagini.
- Nell'elenco, fai clic con il tasto destro su un file (su un telefono, tieni premuto) per **Anteprima**, **Copia link**, **Scarica** o **Elimina**. Puoi eliminare solo i file che hai caricato, quindi **Elimina** compare solo su quelli; un amministratore può eliminare qualsiasi file. Seleziona diversi file per scaricarli o eliminarli insieme: **Scarica** ed **Elimina** compaiono sopra l'elenco con il numero di file su cui agisce ciascuno (**Elimina** conta solo quelli che puoi eliminare). Entrambi ti chiedono prima di confermare, elencando i file, perché un file eliminato è perso per sempre: nulla inizia finché non dici di sì, e **Annulla** lascia tutto com'era. Quando scorri l'elenco verso il basso, si spostano nella barra in fondo. All'eliminazione, i file degli altri utenti restano al loro posto, e un avviso te lo segnala.
- **Anteprima** mostra un PDF in un visualizzatore di sola lettura: puoi leggerlo, cercarlo e copiarne il testo, ma non modificarlo, annotarlo o stamparlo; per conservare il file, usa **Scarica**. Un PDF protetto da password ne richiede la password, che resta nel tuo browser: non viene mai inviata al server né salvata, e scompare alla chiusura dell'anteprima.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="static-grid" alt="Vista a griglia delle risorse statiche" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⬆️ Carica un file

1. Fai clic su **Carica**, poi trascina i file nell'area o fai clic su di essa per sfogliare i file.
2. Prima di caricare, puoi fare clic su ✏️ **Modifica** su un'immagine per ritagliarla con lo [strumento di ritaglio immagini](../misc/image-crop.md), poi confermare con **Ritaglia**; su qualsiasi altro file, ✏️ **Rinomina** ne cambia il nome. **Ripristina originale** riporta un file allo stato in cui l'hai selezionato.
3. Fai clic su **Carica**. I file sono **personali**: solo tu e gli amministratori li vedete, finché non li [condividi](#visibility).

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="media" data-name="file-uploader-empty" alt="Area di caricamento dei file" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 👥 Condivisi o personali {: #visibility }

Ogni risorsa statica è **Condivisa** o **Personale**, come mostra il relativo badge nella colonna **Visibilità** dell'elenco:

- **Condivisa** — ogni utente autenticato può vederla;
- **Personale** — solo chi l'ha caricata e gli amministratori possono vederla. Gli altri utenti non la trovano nel proprio elenco e non possono aprirla, visualizzarne l'anteprima o scaricarla.

Un file che carichi è:

- **personale** quando lo carichi da questa pagina;
- **condiviso** quando lo carichi da un selettore di immagini (la tua immagine del profilo, in **Profilo** o nella pagina di benvenuto; l'icona di un broker; l'icona di un asset), perché gli altri utenti vedono l'immagine dove la usi.

Puoi cambiare la visibilità dei file che hai caricato; un amministratore può farlo per qualsiasi file:

- nell'elenco, fai clic con il tasto destro sul file (su un telefono, tieni premuto): un file personale offre **Condividi con tutti**, uno condiviso **Rendi personale**;
- nella griglia, usa lo stesso interruttore sulla scheda del file: 👥 lo condivide, 🔒 lo rende personale.

La condivisione è immediata. **Rendi personale** ti chiede prima di confermare: gli altri utenti perdono il file, anche dove compare come icona o foto.

Il filtro **Visibilità**, nell'intestazione della colonna, mantiene solo i file condivisi o solo quelli personali. Come il filtro [Caricato da](#uploaded-by), si applica anche alla vista a griglia ed è salvato nell'indirizzo della pagina.

La scheda **Esistenti** di un selettore di immagini elenca le immagini condivise e le tue immagini personali, anche nel caso di un amministratore. Selezionarne una delle tue immagini personali la rende condivisa, e un avviso te lo segnala: gli altri utenti possono quindi vederla dove l'hai usata.

??? info "Dati da una versione precedente"

    Un file caricato con una versione precedente di LibreFolio è condiviso se è un'immagine, personale altrimenti.

---

## 📊 Report dei broker {: #broker-reports }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="brim-tab" alt="Scheda Report dei broker" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Questi sono gli estratti conto esportati dai tuoi broker, in attesa di essere importati o già importati. Vedi i report di ogni broker a cui puoi accedere, come Proprietario, Editor o Visualizzatore.

La colonna **Stato** indica la situazione di ciascun file:

- **Caricato** — memorizzato, non ancora analizzato;
- **Analizzato** — la Procedura guidata di importazione lo ha letto correttamente;
- **Fallito** — l'analisi non è riuscita; il file resta qui così puoi controllarlo o segnalarlo.

??? info "Dati da una versione precedente"

    Un report che una versione precedente di LibreFolio ha archiviato senza un broker è visibile solo in questa scheda, e solo agli amministratori e alla persona che lo ha caricato, se LibreFolio ha registrato chi lo ha caricato.

### 📤 Carica un report del broker

1. In **Report dei broker**, fai clic su **Carica** e scegli file CSV o Excel.
2. In **Assegna broker**, scegli il broker di ciascun file, oppure uno per tutti con **Assegna tutti a**. **Crea nuovo** aggiunge un broker sul posto; se puoi modificare un solo broker, è già selezionato.
3. Fai clic su **Carica**. I file vengono memorizzati, ma **non viene ancora importato nulla**.

Per importarli, apri la [Procedura guidata di importazione](../transactions/import/index.md) (**Transazioni** → **Importa**): il suo passaggio **Seleziona file** elenca i report che hai caricato.

Il broker che scegli decide solo quale conto riceve le transazioni. L'importatore riconosce da solo il formato del file, e un singolo plugin di importazione può leggere gli export di più broker.

### ⚙️ Gestisci i report

Fai clic con il tasto destro su un report per **Anteprima**, **Scarica** o **Elimina**, oppure selezionane diversi per scaricarli o eliminarli insieme, dalla barra sopra l'elenco. **Elimina** compare solo sui report che puoi eliminare, ed eliminare più report lascia gli altri al loro posto, con un avviso. Eliminare un report non elimina mai le transazioni già importate da esso.

### 🧩 Set di report {: #report-sets }

Alcune banche ripartiscono un conto su più export: [Danske Bank](../transactions/import/danske-bank/index.md), per esempio, richiede un export dei titoli e un estratto del conto. Gli export di una banca di questo tipo che carichi **insieme** formano un **set di report**, e LibreFolio li importa come un unico elemento, tramite un **file combinato** che costruisce a partire da essi. La colonna **Set di report** indica la situazione di ciascun file (la stessa colonna compare nei **Report caricati** di un broker):

| Badge | Significato |
|:--|:--|
| **Set del ‹data›** | Il file appartiene al set caricato in quella data, insieme agli altri export del set. |
| **Incompleto** | Al set manca ancora un export richiesto: passa il mouse sul badge per vedere quale. Aggiungilo dalla scheda del set nella Procedura guidata di importazione, con **Carica il file mancante**. |
| **Combinato** | Il file che LibreFolio ha costruito dagli export di un set — quello che l'importazione legge effettivamente. Passa il mouse sul badge per vedere i file da cui è stato costruito e quali di essi sono stati eliminati nel frattempo. |
| **Usato in un file combinato** | Questo export è stato incluso in un file combinato del suo set. |
| **Da ricombinare** | L'importatore è cambiato dopo la creazione del file combinato: analizzare di nuovo il set lo ricostruisce. |

Puoi visualizzare l'anteprima, scaricare ed eliminare questi file come qualsiasi altro report. Eliminare un export di un set lascia al suo posto il file combinato, ma per importare di nuovo il set devi prima caricare nuovamente quell'export nel set.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="brim-report-sets" alt="Scheda Report dei broker con i file di Danske Bank, i relativi badge Set di report e il filtro Caricato da aperto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 👤 Chi ha caricato ciascun file {: #uploaded-by }

Entrambe le schede mostrano chi ha caricato ciascun file nella colonna **Caricato da**, con l'avatar e il nome della persona:

- fai clic sull'intestazione della colonna per ordinare per caricatore;
- apri il relativo filtro per mantenere solo i file di una o più persone: selezionale nell'elenco o cercale per nome;
- un file il cui caricatore non è stato registrato mostra *Caricatore non registrato*.

Il filtro si applica anche alla vista a griglia di **Risorse statiche**. È salvato nell'indirizzo della pagina, quindi un segnalibro o un link condiviso si apre con lo stesso filtro.

---

## 🛠️ Per gli amministratori {: #admin-files }

Solo gli amministratori vedono quanto segue; gli altri utenti non trovano né l'una né l'altra nella pagina.

### 📊 Lo spazio occupato {: #space-used }

Sopra le schede, una barra mostra quanto spazio occupa l'istanza, suddiviso tra il **database**, i **file caricati**, i **report dei broker**, i **backup** e gli **altri file di LibreFolio**. Se non è impostato alcun limite, viene rappresentata rispetto al disco, con gli altri file del disco in grigio; con un limite, rispetto a quel limite. Sotto la barra, nel pannello **Avanzate** chiuso, imposti **Spazio totale di LibreFolio (MB)**, `0` per nessun limite; lo stesso campo si trova nelle [Impostazioni globali](../../admin/settings/index.md) di un amministratore. Superato il limite, la barra ti avvisa e LibreFolio rifiuta un nuovo file o report che aumenterebbe lo spazio occupato, indicando a quanto portare lo spazio totale; nulla viene eliminato. La barra si aggiorna con il pulsante **Ricarica** (l'icona con le frecce circolari) nell'intestazione della pagina. Come leggerla e che cosa imposta il limite: [La barra dello spazio](../../admin/backup_restore/space.md#space-used).

### 🗃️ La scheda Backup {: #backups-tab }

La scheda **Backup** elenca i backup che LibreFolio conserva sul server, con data, origine, tipo e dimensione. Per ciascuno puoi scegliere **Scarica** o **Elimina**. Lo stesso elenco si trova in **Impostazioni › Amministrazione › Backup**, dove imposti anche la pulizia automatica: vedi [Backup conservati sul server](../../admin/backup_restore/kept.md#kept-backups).

---

## 🔒 Accesso e limiti

- 🌐 **Risorse statiche** — ogni utente autenticato può vedere quelle condivise; un file personale può essere visto solo da chi l'ha caricato e dagli amministratori (vedi [Condivisi o personali](#visibility)). Eliminare un file e cambiarne la visibilità spetta a chi l'ha caricato e a un amministratore.
- 🔐 **Report dei broker** — solo gli utenti con accesso al broker possono vederli; il caricamento e l'eliminazione richiedono l'accesso come Proprietario o Editor. Un amministratore può vedere ed eliminare ogni report.
- 📏 **Dimensione** — fino al limite impostato dall'amministratore nelle [Impostazioni globali](../../admin/settings/index.md): 10 MB se non modificato.
- 🚫 **Tipi di file** — programmi e script (come i file `.exe`, `.sh` o `.py`) vengono rifiutati come risorse statiche; i report dei broker devono essere file CSV o Excel.

Dove si trovano i file sul server è descritto in [Struttura del filesystem](../../admin/filesystem.md).
