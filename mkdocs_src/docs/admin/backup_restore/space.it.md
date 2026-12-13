# 📊 La barra dello spazio {: #space-used }

**In Files**, sopra le schede, gli amministratori vedono la barra **Spazio occupato**: quanto spazio occupa la tua istanza, parte per parte. Si aggiorna con **Aggiorna** e ogni volta che cambia l'elenco dei backup conservati. Di solito sono i backup a crescere: tienili d'occhio qui.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="storage-bar" alt="Pagina Files: la barra Spazio occupato suddivisa in database, file caricati, report dei broker e backup, con la relativa legenda" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧩 Cosa conta ogni parte {: #parts }

| Parte | Cosa conta |
| --- | --- |
| **Database** | Il database e i file che conserva accanto a sé |
| **File caricati** | I file caricati nell'app, come quelli della pagina **Files** |
| **Report dei broker** | I report caricati per importare le transazioni |
| **Backup** | Tutto ciò che sta in `backups/`: i [backup conservati sul server](kept.md#kept-backups), un backup in corso, uno non riuscito e il backup di un pannello di hosting non ancora eliminato |
| **Ripristino in attesa** | Un [ripristino](index.md#restore) non ancora terminato o interrotto: l'archivio caricato e la sua versione estratta |
| **Altri file di LibreFolio** | Il resto della directory dei dati: log, stato e simili |

Rispetto a cosa viene disegnata la barra:

| Situazione | La barra | La riga sotto di essa |
| --- | --- | --- |
| 💽 **Nessun limite** (predefinito per self-hosted) | L'intero disco dei dati: le parti di LibreFolio colorate, **Altro sul disco** in grigio, **Libero** vuoto | Quanto spazio del disco usa LibreFolio |
| 📏 **Con un limite** | Il limite, riempito fino a dove arrivano i dati | *usato rispetto al limite* |
| 📁 **Nessun limite e disco sconosciuto** (LibreFolio non riesce a interrogarlo) | Solo la cartella di LibreFolio, suddivisa nelle sue parti, senza spazio libero | — |

---

## 📏 Impostare un limite {: #storage-limit }

1. In **Files**, apri **Avanzate**, il pannello chiuso sotto la barra.
2. Digita **Spazio totale di LibreFolio (MB)**: un numero intero di megabyte, `0` per nessun limite.
3. Fai clic su **Salva**; un avviso verde conferma.

È lo spazio massimo che LibreFolio può occupare complessivamente. Lo stesso campo si trova in **Impostazioni › Amministrazione › [Impostazioni globali](../settings/index.md)**, categoria **Memoria**: modificarlo in uno dei due posti ha lo stesso effetto.

!!! info "🔒 Un limite impostato nella configurazione del server"

    Con `LIBREFOLIO_STORAGE_LIMIT_MB` nell'ambiente, il suo valore è il limite: il campo è in sola lettura, qui e nelle Impostazioni globali, e una nota indica che è impostato da chi ospita l'istanza ([Variabili d'ambiente](../configuration/index.md)). Un valore che non è un numero intero viene ignorato, e il campo funziona come sopra.

---

## 🚧 Oltre il limite {: #past-the-limit }

LibreFolio rifiuta le operazioni che aggiungerebbero dati: un file caricato, un report dei broker, un backup avviato manualmente (dopo aver provato la [pulizia automatica](kept.md#backup-cleanup)) e un [ripristino](index.md#restore) il cui risultato supererebbe il limite. Il limite di per sé non elimina nulla.

- ✅ **Mai bloccati**: transazioni, prezzi e database, i backup della riga di comando (la pulizia li segue) e di un pannello di hosting, e un ripristino già confermato.
- 💬 **Il rifiuto viene comunicato dove ti trovi**: nella finestra di caricamento o di importazione, oppure sulla scheda del backup. Indica a quanto aumentare lo spazio totale e, se al disco manca spazio, quanto spazio libero in più serve.
- ⚙️ Un amministratore trova **Apri le impostazioni**, che apre le **Impostazioni globali** con la riga **Spazio totale di LibreFolio (MB)** visibile ed evidenziata: sblocca la scheda per modificarla. Un utente legge quanto spazio liberare o a quale amministratore rivolgersi; con un limite impostato da chi ospita l'istanza, il messaggio dice di rivolgersi a loro.
- ⚠️ La barra avvisa che il limite è superato e passa a mostrare i tuoi dati, così che nessuna parte resti esclusa: una tacca *Limite 20 MB* mostra dove cade il limite, mentre le linee rosse successive indicano di quanto lo superi.
- 🧹 **Inizia dai backup.** Ogni backup eliminato in **Impostazioni › Amministrazione › Backup** o in **Files › Backup** riduce **Backup** nella barra; la [pulizia automatica](kept.md#backup-cleanup) li tiene sotto controllo da quel momento in poi.
