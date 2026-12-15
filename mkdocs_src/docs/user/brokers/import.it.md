# 📥 Transazioni del broker

La scheda **Transazioni** di un broker elenca le sue transazioni, a partire dalla più recente, per l'intervallo di date scelto nella barra degli strumenti. Per vedere l'intera cronologia, scegli **Tutte** in quella barra.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="transactions-tab" alt="Scheda Transazioni del broker">
</div>

Sopra l'elenco trovi **Report caricati**, **Visualizza in Transazioni** e il selettore delle colonne. I proprietari e gli editor hanno anche **Importa**, **Aggiungi transazione** e, una volta selezionate le righe, la barra sopra la tabella per modificarle, clonarle o eliminarle. Un visualizzatore vede la tabella senza caselle di controllo, i report caricati e **Visualizza in Transazioni**.

---

## ➕ Aggiungi una transazione

1. Fai clic su **Aggiungi transazione**. Il workspace delle transazioni si apre su un modulo **Nuova transazione**, con questo broker già selezionato.
2. Scegli il **Tipo** e compila i campi obbligatori — vedi [Modulo transazione](../transactions/form.md).
3. Fai clic su **Applica** per inserire la riga nel workspace, poi su **Salva tutto** per salvarla.

Nulla viene salvato prima di **Salva tutto**: fino ad allora puoi aggiungere altre righe, modificarle o annullare (vedi [workspace bulk](../transactions/bulk-workspace.md)).

---

## 🔎 Aprire, modificare o eliminare le transazioni

- **Fai doppio clic** su una riga per aprirla in sola lettura (su un telefono, tieni premuta la riga e scegli **Visualizza**).
- I proprietari e gli editor possono modificare, clonare o eliminare le righe qui: usa le azioni di una riga oppure seleziona le righe e usa la barra sopra la tabella.
- **Visualizza in Transazioni** apre la pagina [Transazioni](../transactions/index.md), filtrata su questo broker, sul periodo della barra degli strumenti e sui filtri di colonna impostati qui.

---

## 🧙 Importa un estratto del conto

**Importa** apre il workspace insieme alla **Procedura guidata di importazione** (BRIM, il modulo di importazione dei report del broker). La procedura guidata legge i file esportati dal tuo broker, ti consente di controllare ogni riga e passa il risultato al workspace: non viene scritto nulla fino a **Salva tutto**.

- 📥 **[Importa dal broker](../transactions/import/index.md)** — broker e formati supportati.
- 🧙 **[Come importare le transazioni](../transactions/import/how-to/index.md)** — la procedura guidata, passo dopo passo.

La stessa procedura guidata si apre da **Importa** nella pagina [Transazioni](../transactions/index.md).

??? tip "🧩 Il tuo broker non è ancora supportato — cosa puoi fare"

    - **Richiedi un plugin**: apri una [richiesta di plugin](https://github.com/Librefolio/LibreFolio/issues/new?template=plugin_request.yml) su GitHub e invia per email un campione mascherato dell'esportazione del broker, come spiega il modulo (mai allegarlo in pubblico).
    - **Scrivi un plugin**: la [Guida ai plugin BRIM](../../developer/architecture/patterns/brim_plugin_guide/index.md) spiega il contratto del plugin, e [Contribuisci](../../community/contribute.md) descrive il flusso di lavoro.
    - Se le righe importate continuano a sembrare errate, il passaggio **Correzioni** della procedura guidata rimanda a GitHub così puoi segnalare un possibile bug dell'importatore.

---

## 🗂️ Report caricati

**Report caricati** apre i file dei report archiviati per questo broker:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-modal" alt="La finestra File di Importazione di un broker: un report caricato con chi lo ha caricato, stato, dimensione e data di caricamento, e i pulsanti Ricarica e Carica" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Carica** file CSV o Excel: vengono assegnati a questo broker ed elencati nel passaggio **Seleziona file** della procedura guidata. I file caricati insieme formano un unico set — è così che vengono importate le banche che suddividono un conto su più esportazioni, come Danske Bank.
- **Anteprima** o **Elimina** un file. L'eliminazione di un report non elimina mai le transazioni importate da esso.
- Seleziona più file per **Scarica** o **Elimina** insieme: la barra sopra la tabella mostra ciascuna azione con il
  numero di file che richiede. **Elimina** conta solo i file che puoi eliminare e non viene mostrata quando non puoi eliminarne nessuno.
- Controlla i badge **Stato** e **Set di report** di ciascun file — vedi [Set di report](../files/index.md#report-sets).
- **Gestisci tutti i file** apre la pagina [File e caricamenti](../files/index.md#broker-reports), filtrata su questo broker.

Per caricare ed eliminare i report serve l'accesso come proprietario o editor al broker.

??? info "Dati da una versione precedente"

    Un report che una versione precedente di LibreFolio archiviava senza un broker non è in questo elenco: chi lo ha caricato e gli amministratori lo trovano nella pagina [File e caricamenti](../files/index.md#broker-reports).
