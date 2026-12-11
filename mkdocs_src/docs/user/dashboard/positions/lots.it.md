# 🔬 Analisi lotti (FIFO / LIFO) {: #fifo-lots-analysis }

Quali acquisti compongono una posizione, dove sono detenuti e come è andato ciascuno? L'**Analisi lotti** risponde lotto per lotto: ogni acquisto apre un *lotto*, e ogni vendita chiude i lotti aperti nell'ordine del metodo che scegli nell'intestazione del pannello:

- **FIFO** (First-In, First-Out): prima il **lotto aperto più vecchio**. Il pannello si apre in FIFO.
- **LIFO** (Last-In, First-Out): prima il **lotto aperto più recente** — il metodo che la legge italiana indica per il regime fiscale autodichiarato (vedi [Tassazione](../../../financial-theory/fundamentals/taxation.md#italy)).

Il cambio è istantaneo e non viene salvato: la prossima volta il pannello si apre in FIFO. I lotti sono gli stessi in entrambi i metodi, quindi i lotti che hai selezionato restano selezionati; ciò che cambia è quale lotto ha chiuso ciascuna vendita, e le cifre che ne derivano — quantità aperta, P&L realizzato, valore e rendimento. All'interno di uno stesso giorno, gli acquisti contano prima delle vendite, in entrambi i metodi.

Quando la posizione ha dei [**Reward**](../../../financial-theory/instruments/transaction-types/reward.md) (staking, airdrop), ciascuno apre un lotto proprio al suo valore al momento della ricezione, e l'intestazione del pannello mostra un selettore, **Reward separati** / **Reward nei lotti**: compare solo quando l'ambito del pannello contiene almeno un Reward. **Reward nei lotti** legge le stesse transazioni in un altro modo: le unità di ciascun reward si uniscono, in proporzione, ai lotti detenuti il giorno prima, senza costo e senza reddito registrato, così ogni lotto mostra quanto sono costate davvero le sue unità tenendo conto dei reward che hanno prodotto. Un reward senza alcun lotto a cui unirsi mantiene il proprio, a costo zero, con una nota informativa. Il selettore funziona sia con FIFO sia con LIFO, non viene salvato e torna a **Reward separati** quando apri un altro asset o cambi i broker.

Scegli **Analizza lotti** su una posizione e il pannello si apre, per i broker della pagina: il tuo filtro broker nella Dashboard, il broker stesso nella sua pagina. Nella Dashboard, come nella pagina di un broker, si apre **sotto le posizioni**: la tabella delle posizioni e il grafico del rendimento restano sullo schermo. **Visualizza asset** (↗) apre l'asset; **✕** chiude il pannello, e così anche il pulsante Indietro del browser.

<div class="lf-screenshot-carousel" data-carousel="carousel-fifo-lots-analysis" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-panel" data-title="🔍 Panoramica" alt="Panoramica analisi lotti FIFO">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-wac-chart" data-title="📈 PMC / Prezzo di mercato" alt="Grafico PMC e prezzo di mercato">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-gantt-chart" data-title="🕒 Vita del lotto e custodia" alt="Grafico di Gantt vita del lotto e custodia">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-table" data-title="📋 Tabella unificata dei lotti" alt="Tabella unificata dei lotti">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Confronto del valore" alt="Grafico confronto del valore">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Confronto del rendimento" alt="Grafico confronto del rendimento">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-custody-modal" data-title="🧾 Modale dettaglio lotto" alt="Modale dettaglio lotto">
</div>

**Come funzionano insieme i blocchi**

- **Una sola selezione**: fai clic sulle bolle, sulle barre o sulle righe della tabella per scegliere i lotti; senza alcuna selezione, contano tutti i lotti visibili. **Aperti / Chiusi**, sulla timeline, filtra ogni blocco. La selezione sopravvive a un passaggio tra **FIFO** e **LIFO**, anche per un lotto che il filtro nasconde in uno dei due metodi.
- **Doppio clic per saltare**: da un marcatore del grafico ai lotti di quella transazione, da una barra della timeline alla sua riga della tabella, e ritorno.
- **Importi completi del broker**: su un broker di cui sei comproprietario, la tua quota non viene applicata qui, a differenza delle schede KPI e delle Posizioni.

🔗 **Teoria**: [Motore FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) · [Analisi lotti FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) · [Abbinamento FIFO](../../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) · [Tassazione](../../../financial-theory/fundamentals/taxation.md)
