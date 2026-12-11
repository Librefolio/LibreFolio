# 🏦 4. Importa il tuo primo estratto conto (crea broker e asset al volo)

La tua dashboard è ancora vuota, che tu ci arrivi direttamente o dopo le schermate di benvenuto.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="empty-state" alt="La Dashboard di un nuovo account, ancora senza transazioni" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il modo più rapido per popolarla è importare la cronologia delle transazioni. Non devi configurare broker o asset prima: la Procedura guidata di importazione li crea man mano.

---

## 📋 Passaggi

1. **Apri la Procedura guidata di importazione**: nella pagina **[Transazioni](../transactions/index.md)**, fai clic su **Importa** (:material-file-upload:). La pagina di dettaglio di un broker ha lo stesso pulsante, con quel broker già selezionato.

2. **Carica il tuo estratto conto**: trascina il report del tuo broker (`.csv`, `.xlsx` o `.xls`) nella procedura guidata e assegnalo al suo broker; **Crea nuovo** se il broker non esiste ancora. Ogni report che carichi viene conservato, in **[File e caricamenti](../files/index.md#broker-reports)**: la prossima volta, salta questo passaggio e seleziona il report nel passaggio successivo.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1" alt="Passaggio di caricamento della procedura guidata" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

3. **Seleziona i file e analizza**: seleziona i report da importare. Ognuno riceve il parser del proprio broker; cambialo per file se necessario, **CSV generico** per un formato sconosciuto. LibreFolio legge ogni riga e riepiloga ciò che ha trovato: transazioni, titoli, problemi e probabili duplicati.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Passaggio di analisi della procedura guidata" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

4. **Rivedi e importa**: abbina ogni titolo alla tua libreria di asset, oppure crealo **al volo** con i dettagli letti dall'estratto conto. I probabili duplicati arrivano non selezionati; le righe con data precedente alla data di apertura del broker vengono escluse. Maggiori dettagli in **[Mappatura degli asset](../transactions/import/index.md#asset-mapping)**.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Passaggio di revisione della procedura guidata: risoluzione degli asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

5. **Salva dall'editor bulk**: **Importa N transazioni** sposta le righe selezionate nell'editor bulk, non ancora salvate. Dagli un'ultima occhiata, poi fai clic su **Salva tutto**.

??? note "🧩 Passaggi extra — solo quando i tuoi file li richiedono"

    La procedura guidata aggiunge un passaggio solo quando i tuoi file lo richiedono; un report pulito da un solo file li salta
    tutti:

    - **Unifica asset** — lo stesso titolo compare con nomi o codici diversi.
    - **Correzioni** — alcune righe non sono state lette completamente.
    - **Duplicati** — lo stesso movimento è in due file che importi insieme.
    - **[Allinea con la banca](../transactions/import/how-to/align-with-the-bank.md)** — dopo **Rivedi**, per una banca i cui file riportano i suoi saldi, come Danske Bank o Crédit Agricole, quando differiscono da quelli di LibreFolio.

    Vedi **[Passaggi che compaiono solo quando necessario](../transactions/import/how-to/extra-steps.md)**.

La prima volta che apri la procedura guidata, una guida ti accompagna attraverso i passaggi necessari per i tuoi file; non fa mai clic né salva al posto tuo (vedi **[Prima importazione guidata](../transactions/import/how-to/index.md#guided-first-import)**).

Per la procedura completa vedi **[Come importare le transazioni](../transactions/import/how-to/index.md)**; per i broker e i formati di file supportati vedi **[Importa da broker](../transactions/import/index.md)**.

---

## 📈 Torna alla dashboard {: #5-back-to-the-dashboard }

Torna alla **Dashboard**: il valore del tuo portafoglio, la tua allocazione (per tipo, settore e area geografica) e la cronologia delle tue performance ora sono compilati.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="La Dashboard con un portafoglio al suo interno: le schede del periodo in alto, i Saldi di cassa, il grafico Crescita del portafoglio e la ciambella dell'Allocazione degli asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Correlati

- 🧙 **[Come importare le transazioni](../transactions/import/how-to/index.md)** — Ogni passaggio della procedura guidata

<nav class="lf-step-nav" markdown>
[← 3. Configurazione iniziale e tour rapido](welcome.md){ .lf-step-nav__prev }
[Cosa c'è dopo? →](index.md#6-whats-next){ .lf-step-nav__next }
</nav>
