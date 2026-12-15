# <img src="https://www.schwab.com/favicon.ico" alt=""> Charles Schwab

!!! info "Beta"

    Questo plugin è in **Beta** — testato con file di esempio, ma potrebbero esistere casi limite.

## 📥 Come esportare

Per esportare la cronologia delle transazioni da Charles Schwab:

1. Accedi al tuo [Charles Schwab Client Portal](https://www.schwab.com).
2. Vai alla scheda **Accounts** e seleziona **History**.
3. Seleziona il conto che vuoi esportare (se hai più conti).
4. Seleziona l'intervallo di date desiderato.
5. Clicca sul link **Export** (di solito situato nell'angolo in alto a destra della tabella delle transazioni) e seleziona **CSV**.
6. Salva il file sul tuo computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Screenshot Placeholder: Charles Schwab Portal - History tab and Export link] -->
</div>

## ⚠️ Insidie comuni

!!! warning "Non modificare le intestazioni"

    Il parser BRIM salta senza messaggio una riga con il campo **Action** vuoto e lascia fuori una riga con un **Action** sconosciuto o una data non valida, elencandola in un avviso con un link per aprire una issue su GitHub. Non modificare manualmente il file esportato.

## 📝 Note

- Supporta parametri CSV in formato statunitense (formati data MM/DD/YYYY e importi in valuta USD).
- Analizza le transazioni di acquisto/vendita, i pagamenti dei dividendi, i reinvestimenti (le righe relative alla liquidità e alle azioni di un dividendo reinvestito) e gli interessi attivi.
- **Wire Funds**, **MoneyLink Transfer** e **Internal Transfer** diventano un deposito o un prelievo a seconda del segno dell'**Amount**; **Wire Sent** è un prelievo.
- **Advisor Fee** e **ADR Mgmt Fee** diventano commissioni; **Foreign Tax Paid** diventa un'imposta.
- Una riga di dividendo senza ticker (ad esempio da un fondo monetario) viene importata come interesse, con un avviso.
- Le operazioni societarie (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) vengono importate come rettifiche contrassegnate con `corporate-action`; una riga con quantità 0 viene lasciata fuori ed elencata nello stesso tipo di avviso.
- Un valore **Fees & Comm** diverso da zero è una riga **Commissione** [collegata alla sua operazione](../form.md#linked-charges).
  L'importo dell'operazione è senza la commissione: insieme alla commissione dà l'**Amount** del file.

??? info "Dati da una versione precedente"

    Un acquisto o una vendita può includere la commissione nell'importo e avere anche una riga **Commissione** per la
    stessa commissione, che così viene contata due volte. Elimina quelle transazioni e importa di nuovo il file.

## 🔗 Riferimento per sviluppatori

→ [Provider Charles Schwab — Dettagli di implementazione](../../../developer/backend/brim/providers_list.md)
