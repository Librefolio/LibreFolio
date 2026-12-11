# 🗂️ Passaggio 2: Seleziona file

Il pannello di ciascun broker elenca i suoi report memorizzati, con i file appena caricati già selezionati. Seleziona i file da leggere e fai clic su **Analizza (N)**.

L'importatore di ciascun file viene rilevato automaticamente: cambialo nella colonna **Plugin** se è sbagliato, e per un CSV creato da te scegli **[CSV generico](../generic-csv.md)**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2" alt="Procedura guidata, passaggio 2: Configurazione del parser" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Ogni **set di report** è un'unica scheda, selezionata nel suo insieme. **Leggi come**, nella sua intestazione, cambia il modo in cui viene letto il set, e il menu **⋮** di ciascun file può rimuoverlo dal set (**Leggi da solo con ‹plugin›**, **Rimuovi dal set**) — [dettagli](../danske-bank/index.md#how-the-set-is-read).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Scheda del set di report in Seleziona file con l'elenco Leggi come aperto: Danske Bank (rilevato) e Leggi i file uno alla volta" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="Il menu ⋮ di un file di cassa in un set di report: Anteprima, Rimuovi dal set ed Elimina" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Analizza è disattivato?** Un file selezionato non ha un plugin, oppure un set selezionato è incompleto o solo parzialmente selezionato (un trattino nella sua casella di controllo): scegli il plugin, usa **Carica il file mancante**, oppure seleziona o deseleziona l'intero set.

<nav class="lf-step-nav" markdown>
[← Passaggio 1: Carica](upload.md){ .lf-step-nav__prev }
[Passaggio 3: Analizza →](parse.md){ .lf-step-nav__next }
</nav>
