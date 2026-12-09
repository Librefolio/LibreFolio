# <img src="https://www.schwab.com/favicon.ico" alt=""> Charles Schwab

!!! info "Beta"

    Questo plugin è in **Beta** — testato con file di esempio, ma potrebbero esserci casi limite.

## 📥 Come Esportare

Per esportare la cronologia delle transazioni da Charles Schwab:

1. Accedi al [Portale Clienti di Charles Schwab](https://www.schwab.com).
2. Vai alla scheda **Accounts** e seleziona **History**.
3. Seleziona l'account che desideri esportare (se ne possiedi più di uno).
4. Seleziona l'intervallo di date desiderato.
5. Clicca sul link **Export** (solitamente situato nell'angolo in alto a destra della tabella delle transazioni) e seleziona **CSV**.
6. Salva il file sul tuo computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Charles Schwab Portal - History tab and Export link] -->
</div>

## ⚠️ Errori Comuni

!!! warning "Non Modificare le Intestazioni"

    Il parser BRIM salta senza messaggio una riga con **Action** vuota, e salta con un avviso una riga con **Action** sconosciuta o con una data non valida. Non modificare manualmente l'export.

## 📝 Note

- Supporta i parametri CSV in formato USA (strutture data MM/GG/AAAA e valuta USD).
- Analizza transazioni di acquisto/vendita, pagamenti di dividendi, reinvestimenti (le righe di cassa e di azioni di un dividendo reinvestito) e interessi attivi.
- **Wire Funds**, **MoneyLink Transfer** e **Internal Transfer** diventano un deposito o un prelievo a seconda del segno di **Amount**; **Wire Sent** è un prelievo.
- **Advisor Fee** e **ADR Mgmt Fee** diventano commissioni; **Foreign Tax Paid** diventa un'imposta.
- Una riga di dividendo senza ticker (ad esempio da un fondo monetario) viene importata come interesse, con un avviso.
- Le operazioni societarie (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) vengono importate come rettifiche con il tag `corporate-action`; una riga con quantità 0 viene saltata con un avviso.
- Un valore **Fees & Comm** diverso da zero viene importato come riga di commissione separata.

## ⚠️ Limiti {: #limits }

- **La commissione conta due volte.** L'**Amount** di un acquisto o di una vendita include già il valore **Fees & Comm**, e quel valore viene importato anche come riga **Commissione** separata. Finché LibreFolio non collega le due, la tua liquidità risulta più bassa di quella di Schwab della somma di queste commissioni. Dopo l'importazione, elimina le righe **Commissione**, oppure togli la commissione dall'importo di ogni operazione e tieni la commissione, [collegata all'operazione](../form.md).

## 🔗 Riferimento per Sviluppatori

→ [Charles Schwab Provider — Implementation Details](../../../developer/backend/brim/providers_list.md)
