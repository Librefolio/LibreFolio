# 📊 La barra dello spazio {: #space-used }

**In File**, sopra le schede, gli amministratori vedono la barra **Spazio utilizzato**: quanto spazio occupa la tua istanza. Si aggiorna con **Aggiorna** e ogni volta che cambia l'elenco dei backup conservati. La legenda indica la dimensione di ogni parte:

| Parte | Cosa conta |
| --- | --- |
| **Database** | Il database e i file che conserva accanto a sé |
| **File caricati** | I file caricati nell'app, come quelli della pagina **File** |
| **Report del broker** | Gli estratti caricati per importare le transazioni |
| **Backup** | Tutto ciò che è in `backups/`: i [backup conservati sul server](kept.md#kept-backups), un backup in corso e uno non riuscito |
| **Ripristino in sospeso** | Un [ripristino](index.md#restore) non ancora terminato o annullato: l'archivio caricato e la sua versione estratta |
| **Altri file di LibreFolio** | Il resto della directory dei dati: log, stato e simili |

Tre aspetti della barra:

| Situazione | La barra | La riga sotto |
| --- | --- | --- |
| 💽 **Nessun limite** (predefinito self-hosted) | L'intero disco dei dati: le parti di LibreFolio colorate, **Altro sul disco** in grigio, **Libero** vuoto | Quanto LibreFolio usa del disco |
| 📏 **Con un limite** | Il limite, riempito fino a dove arrivano i dati | *usato del limite* |
| 📁 **Nessun limite e disco sconosciuto** (LibreFolio non può interrogarlo) | Solo la cartella di LibreFolio, suddivisa nelle sue parti, senza spazio libero | — |

**Imposta il limite** in **File › Avanzate** (pannello chiuso sotto la barra), campo **Spazio totale di LibreFolio (MB)**: un numero intero di megabyte, `0` per nessun limite, poi **Salva**; un avviso verde conferma. È lo spazio massimo che LibreFolio può occupare in tutto. Lo stesso campo è in **Impostazioni › Amministrazione › [Impostazioni globali](../settings/index.md)**, categoria **Memoria**: entrambi i punti lo modificano.

- 🚧 **Oltre il limite**, LibreFolio rifiuta ciò che aggiungerebbe dati: un file caricato, un report del broker, un backup avviato manualmente (dopo aver tentato la [pulizia automatica](kept.md#backup-cleanup)) e un [ripristino](index.md#restore) il cui risultato lo supererebbe. Il messaggio indica a quanto aumentare lo spazio totale e, se al disco manca spazio, quanto altro ne serve libero. Non vengono mai bloccati: transazioni, prezzi e database, i backup di un pannello di hosting e della riga di comando (la pulizia li segue) e un ripristino già confermato. Il limite non elimina nulla da solo.
- ⚠️ La barra avverte che il limite è superato e suggerisce di eliminare backup o file, o di aumentare il limite. Diventa poi la visualizzazione dei tuoi dati, così che nessuna parte resti esclusa: un segno *Limite 20 MB* mostra dove cade il limite, le linee rosse dopo di esso indicano di quanto lo superi.
- 💬 **Un rifiuto viene comunicato dove ti trovi**: nella finestra di caricamento o importazione, o sulla scheda del backup. Un amministratore trova **Apri le impostazioni**, che apre **Impostazioni › Amministrazione › Impostazioni globali** con la riga **Spazio totale di LibreFolio (MB)** in vista ed evidenziata: sblocca la scheda per modificarla; un utente legge quanto spazio liberare, oppure di rivolgersi a un amministratore. Con un limite impostato da chi ospita l'istanza, il messaggio dice di chiedere a loro.
- 🔒 **Impostato nella configurazione del server**: con `LIBREFOLIO_STORAGE_LIMIT_MB` nell'ambiente, il suo valore è il limite, il campo è di sola lettura, qui e in Impostazioni globali, e una nota dice che è impostato da chi ospita l'istanza ([Variabili d'ambiente](../configuration/index.md)). Un valore che non è un numero intero viene ignorato e il campo funziona come sopra.
- 🧹 **Pulizia e barra lavorano insieme.** Di solito i backup crescono: la [pulizia automatica](kept.md#backup-cleanup) li tiene sotto controllo e ogni backup eliminato in **Impostazioni › Amministrazione › Backup** o in **File › Backup** accorcia **Backup** nella barra. Vicino al limite, inizia da lì.
