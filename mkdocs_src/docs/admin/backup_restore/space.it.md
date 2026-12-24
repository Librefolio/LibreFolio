# 📊 La barra dello spazio {: #space-used }

**In File**, sopra le schede, gli amministratori vedono la barra **Spazio occupato**: quanto spazio occupa la tua istanza, parte per parte. Si aggiorna con **Aggiorna** e ogni volta che cambia l'elenco dei backup conservati. Di solito sono i backup a crescere: tienili d'occhio qui.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="storage-bar" alt="Pagina File: la barra Spazio occupato suddivisa in database, file caricati, report dei broker e backup, con la relativa legenda" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧩 Cosa conta ogni parte {: #parts }

| Parte | Cosa conta |
| --- | --- |
| **Database** | Il database e i file che conserva accanto a sé |
| **File caricati** | I file caricati nell'app, come quelli della pagina **File** |
| **Report dei broker** | I report caricati per importare le transazioni |
| **Backup** | Tutto ciò che sta in `backups/`: i [backup conservati sul server](kept.md#kept-backups) e lo stato degli ultimi backup |
| **Ripristino in attesa** | Un [ripristino](index.md#restore) non ancora terminato o interrotto: il rapporto della sua verifica e, mentre l'avvio lo applica, una cartella copiata da un altro disco |
| **Altri file di LibreFolio** | Il resto della directory dei dati: log, stato e simili |

Un backup in costruzione, il backup di un pannello di hosting, un archivio caricato per un ripristino e la sua copia estratta stanno nella [cartella di lavoro](../filesystem.md#work-folder), fuori dalla directory dei dati: la barra non li conta. Il backup di sicurezza che un ripristino fa al suo avvio sta in **Backup** finché il ripristino non è concluso.

Rispetto a cosa viene disegnata la barra:

| Situazione | La barra | La riga sotto di essa |
| --- | --- | --- |
| 💽 **Nessun limite** (predefinito per self-hosted) | L'intero disco dei dati: le parti di LibreFolio colorate, **Altro sul disco** in grigio, **Libero** vuoto | Quanto spazio del disco usa LibreFolio |
| 📏 **Con un limite** | Il limite, riempito fino a dove arrivano i dati | *usati su limite* |
| 📁 **Nessun limite e disco sconosciuto** (LibreFolio non riesce a interrogarlo) | Solo la cartella di LibreFolio, suddivisa nelle sue parti, senza spazio libero | — |

---

## 📏 Impostare un limite {: #storage-limit }

1. In **File**, apri **Avanzate**, il pannello chiuso sotto la barra.
2. Digita **Spazio totale di LibreFolio (MB)**: un numero intero di megabyte, `0` per nessun limite.
3. Fai clic su **Salva**; un avviso verde conferma.

È lo spazio massimo che LibreFolio può occupare complessivamente. Lo stesso campo si trova in **Impostazioni › Amministrazione › [Impostazioni Globali](../settings/index.md)**, categoria **Memoria**: modificarlo in uno dei due posti ha lo stesso effetto.

!!! info "🔒 Un limite impostato nella configurazione del server"

    Con `LIBREFOLIO_STORAGE_LIMIT_MB` nell'ambiente, il suo valore è il limite: il campo è in sola lettura, qui e nelle Impostazioni Globali, e una nota indica che è impostato da chi ospita l'istanza ([Variabili d'ambiente](../configuration/index.md)). Un valore che non è un numero intero viene ignorato, e il campo funziona come sopra.

---

## 🚧 Oltre il limite {: #past-the-limit }

LibreFolio rifiuta le operazioni che aggiungerebbero dati: un file caricato, un report dei broker, un backup avviato manualmente (dopo aver provato la [pulizia automatica](kept.md#backup-cleanup)) e un [ripristino](index.md#restore) il cui risultato supererebbe il limite. Il limite di per sé non elimina nulla.

- ✅ **Mai bloccati**: transazioni, prezzi e database, i backup della riga di comando (la pulizia li segue) e di un pannello di hosting, e un ripristino già confermato.
- 💬 **Il rifiuto viene comunicato dove ti trovi**: nella finestra di caricamento o di importazione, oppure sulla scheda del backup. Indica a quanto aumentare lo spazio totale e, se al disco manca spazio, quanto spazio libero in più serve.
- ⚙️ Un amministratore trova **Apri le impostazioni**, che apre le **Impostazioni Globali** con la riga **Spazio totale di LibreFolio (MB)** visibile ed evidenziata: sblocca la scheda per modificarla. Un utente legge quanto spazio liberare o a quale amministratore rivolgersi; con un limite impostato da chi ospita l'istanza, il messaggio dice di rivolgersi a loro.
- ⚠️ La barra avvisa che il limite è superato e passa a mostrare i tuoi dati, così che nessuna parte resti esclusa: una tacca *Limite 20 MB* mostra dove cade il limite, mentre le linee rosse successive indicano di quanto lo superi.
- 🧹 **Inizia dai backup.** Ogni backup eliminato in **Impostazioni › Amministrazione › Backup** o in **File › Backup** riduce **Backup** nella barra; la [pulizia automatica](kept.md#backup-cleanup) li tiene sotto controllo da quel momento in poi.

## 💽 La riserva del disco {: #disk-reserve }

LibreFolio tiene sempre liberi 64 MB sul disco dei suoi dati, con un limite o senza. Rifiuta le stesse aggiunte di sopra, tranne un backup, quando ne lascerebbero meno, anche sotto il limite. Un backup si giudica sulla sua dimensione reale, una volta costruito: [Lo spazio che richiede un backup](#backup-space).

- 💬 Il messaggio dice quanto liberare sul disco. Non ha **Apri le impostazioni**: un limite più alto non aiuterebbe.
- 🧹 Libera spazio eliminando backup o file in LibreFolio, oppure altri file sullo stesso disco.
- ✅ Ciò che il limite non blocca mai, non lo blocca nemmeno la riserva.

!!! example "Un disco quasi pieno"

    Il disco ha 100 MB liberi e carichi un file da 50 MB. Dopo, ne resterebbero 50 MB, sotto la riserva di 64 MB: il caricamento viene rifiutato, e il messaggio chiede di liberare almeno 14 MB.

---

## 🛠️ Lo spazio che richiede un backup {: #backup-space }

Un backup viene costruito nella [cartella di lavoro](../filesystem.md#work-folder), fuori dalla directory dei dati. Solo un backup conservato sul server occupa quindi spazio sul disco dei tuoi dati.

1. **Sul disco della cartella di lavoro**: una copia del database, poi lo zip accanto; la copia sparisce una volta che è nello zip. Il backup inizia quando la copia ci sta lasciando 64 MB liberi, e si ferma se ne restano meno di 64 MB mentre scrive lo zip. Un backup protetto richiede di nuovo la dimensione dello zip per il suo `.lfbk`; uno sigillato, di nuovo la dimensione del `.lfbk` per il suo `.tar`.
2. **Sul disco dei dati**, per un backup conservato su un altro disco: la dimensione dell'archivio, e la riserva di 64 MB ancora libera dopo. Se non ci sta, LibreFolio guarda la [pulizia automatica](kept.md#backup-cleanup): quando eliminare ciò che i suoi limiti eliminerebbero comunque libera spazio a sufficienza, lo fa e conserva il nuovo backup.

Altrimenti il backup fallisce con *not enough free space*, e il passo 2 non elimina nulla.

Con un [limite](#past-the-limit) allo spazio totale, un backup avviato dall'app deve anche restarci dentro: il controllo avviene prima che inizi, sulla dimensione dei tuoi dati così come sono, non compressi.

Un backup che non viene conservato, come `backup create -o` o quello di un pannello di hosting, non occupa spazio sul disco dei dati; solo un `-o` che non può ricevere l'archivio lo lascia in `backups/` ([Creare un archivio](../cli_backup/create.md#create-output)).

!!! example "Un database da 300 MB"

    Con 300 MB di database e 100 MB di file, il backup inizia con 364 MB liberi nella cartella di lavoro: 300 + 64. Va avanti finché restano liberi 64 MB. Lo zip finito, diciamo 250 MB, passa poi in `backups/`: il disco dei dati richiede 314 MB liberi, lo zip più la riserva.

    Con 200 MB liberi sul disco dei dati, il limite **Conserva i backup per (giorni)** eliminerebbe due vecchi backup da 80 MB ciascuno. Senza di essi sono liberi 360 MB: vengono eliminati e il nuovo viene conservato.

Quando la cartella di lavoro è sullo stesso disco dei dati, l'archivio viene spostato senza copia: il passo 2 non richiede altro spazio e non elimina nulla. Se il passo 1 non trova spazio lì, elimina tu stesso un backup.
