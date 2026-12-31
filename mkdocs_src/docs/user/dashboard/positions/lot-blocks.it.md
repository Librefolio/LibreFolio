# 🧩 Analisi dei lotti — i cinque blocchi

Il pannello [Analisi dei lotti](lots.md) mostra i lotti di una posizione in cinque blocchi. Condividono un'unica selezione e un unico filtro **Aperti / Chiusi**.

---

## 💹 1. Prezzo medio di carico (PMC) / Prezzo di mercato

Come si confronta il prezzo con quanto hai pagato, e a che punto si trova ciascun lotto?

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Il grafico Prezzo medio di carico (PMC) / Prezzo di mercato: la linea del prezzo di mercato, una linea PMC per broker con la linea tratteggiata Combinato, e una bolla per lotto tra i marcatori delle transazioni" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Prezzo di mercato**: tratteggiato dove LibreFolio lo stima dalla tua ultima operazione →
  [Catena dei prezzi di valutazione](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **Prezzo medio di carico (PMC)**: una linea per broker, e una linea tratteggiata **Combinato** quando l'asset è detenuto presso più broker →
  [Prezzo medio di carico (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bolle**: una per ogni lotto long, al suo rendimento totale, tra i marcatori delle tue transazioni e dei tuoi pagamenti

**Come leggerlo**

- **Abs / %** mostra i prezzi o la loro variazione rispetto al primo punto; **Auto / Da 0** stabilisce dove inizia l'asse.
- **Il colore della bolla** è il broker di apertura; la sua **dimensione** è la quantità del lotto (**Abs**) o il suo
  valore di apertura (**%**). Un **bordo tratteggiato** significa valutato al costo.
- **Un'interruzione in una linea PMC** è un giorno il cui PMC non è noto: nessuna media errata viene disegnata.
- **La linea del Prezzo di mercato** copre l'intero periodo: dopo che hai venduto tutto, continua fino alla data finale.

## 🕒 2. Ciclo di vita e custodia del lotto

Quando è stato aperto ciascun lotto, e quale broker lo deteneva? Una **barra** per lotto, colorata in base al broker che
lo detiene e spessa quanto la quantità detenuta. È blu tratteggiata mentre è in transito, con una corsia per broker
dopo un trasferimento.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="Il grafico Ciclo di vita e custodia del lotto: una barra orizzontale per lotto dall'apertura alla chiusura, colorata in base al broker che lo detiene" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Aperti / Chiusi** mantiene solo i lotti aperti, solo quelli chiusi, o entrambi.
- **Una barra più sottile** ha perso parte della sua quantità, per esempio a causa di una vendita parziale.
- **Clicca** una barra per selezionare il suo lotto, **doppio clic** per trovarne la riga nella tabella.

I **marcatori su una barra** sono gli eventi del lotto: ▲ acquisto, ▼ vendita, ◆ trasferimento, **+** rettifica in
entrata, **×** rettifica in uscita e │ split. Passa il mouse, tocca o porta il focus su un marcatore per vedere
cos'è successo, la data, la quantità e il broker.

??? info "Trasferimenti ed eventi nello stesso giorno sui marcatori"

    Un trasferimento tra i tuoi broker riporta **Da** e **A**. Uno con un broker esterno al pannello indica solo il
    broker che stai guardando. Un punto in cui più eventi cadono nello stesso giorno li elenca tutti.

## 📋 3. Tabella dei lotti

Ogni lotto con le sue cifre, in base al filtro e alla selezione del pannello.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="La tabella unificata dei lotti: una riga per lotto, aperti e chiusi, con broker, date, quantità, valori e rendimenti" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Data apertura**, **P&L complessivo**, **Rendimento totale**, **Annualizzato**, **Valore corrente**, **Quantità aperta** e
  **Custodia**, con una riga **Totali** →
  [Analisi dei lotti FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Proventi** quando un lotto ne ha ricevuto, e **Commissioni**, **Imposte**, **P&L netto** e **Rendimento netto** quando un
  lotto sostiene dei costi →
  [Costi e metriche nette](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)
- Altre colonne, come **Valore apertura**, sono nascoste dietro l'icona a forma di occhio.

**Clicca** una riga per selezionarla, **doppio clic** per trovarla nella timeline; il colore della riga è il broker di
apertura. Il menu **⋮** offre **Visualizza dettaglio lotto**, **Vai al lotto nel Gantt**, **Vai alla transazione di
apertura** e **Copia identificatore del lotto**, un riferimento stabile utile per l'assistenza.

??? info "🎁 Premi raccolti in un'unica riga"

    Quando due o più lotti presso un broker sono stati aperti da
    [Premi](../../../financial-theory/instruments/transaction-types/reward.md), vengono mostrati come un'unica riga,
    **N premi**, con la data del primo e dell'ultimo e le somme delle loro cifre.

    - Clicca la riga per aprirla: i suoi lotti seguono uno per uno, subito sotto di essa.
    - La sua casella di controllo seleziona tutti i suoi lotti, e mostra uno stato misto quando solo alcuni sono
      selezionati.
    - Ogni lotto aperto da un Premio mostra un'etichetta **Premio** accanto alla sua data.
    - Con **Premi nei lotti**, un lotto che ha ricevuto dei premi indica quanti sotto la sua data: clicca per
      elencarli.

## 💰 4. Confronto valore / rendimento

Quanto valgono i lotti selezionati, e quanto hanno guadagnato dall'apertura? Se non ne è selezionato nessuno, il grafico
copre tutti i lotti visibili.

<div class="lf-screenshot-carousel" data-carousel="carousel-lot-comparison" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Valore" alt="Il grafico Confronto valore / rendimento in modalità Valore: valore residuo, ricavato della vendita e reddito cumulato impilati fino al valore complessivo, a confronto con il valore di apertura">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Rendimento" alt="Il grafico Confronto valore / rendimento in modalità Rendimento: il rendimento totale di ciascun lotto in percentuale dall'apertura">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-net-line" data-title="➖ Al netto" alt="Il grafico Confronto valore / rendimento in modalità Rendimento per un prestito che paga interessi tassati: il rendimento aggregato e, sotto, la linea tratteggiata Al netto con quello che resta dopo l'imposta">
</div>

- **Valore**: **Valore residuo**, **Incassi da vendite** e **Proventi cumulati** impilati fino al
  **Valore complessivo**, a confronto con il **Valore di apertura**.
- **Rendimento**: il risultato dall'apertura, in denaro (**Abs**) o in percentuale (**%**): un **Rendimento aggregato**,
  più una linea per lotto quando ne confronti diversi.
- **Al netto**, una linea tratteggiata in entrambe le viste: quello che resta dopo commissioni e imposte. Compare solo
  quando i lotti ne hanno; passaci sopra per leggere quanto hanno tolto.

!!! example "Valore complessivo"

    Un lotto aperto a 1.000 €. Hai venduto metà per 600 €, ricevuto 30 € di dividendi, e il resto vale 550 €. Il suo
    **Valore complessivo** è 1.180 €: il lotto ha guadagnato 180 €.

??? info "Linee tratteggiate, interruzioni e partenze piatte"

    - **Una linea tratteggiata** in **Valore**, oltre a **Al netto**, significa che il valore attuale di un lotto è
      stimato al costo: il suo asset non ha alcun prezzo. La linea **Al netto** è allora punteggiata.
    - **Un'interruzione nella linea Al netto**: una commissione, un'imposta o un provento di quei giorni non ha un tasso di
      cambio, quindi quello che resta non è noto.
    - **Una partenza piatta**: fino al primo prezzo dell'asset (prezzo di mercato, acquisto o vendita, o il costo di un
      trasferimento che lo ha fatto entrare), un lotto è valutato a quanto ti è costato. Un giorno per il quale non è
      disponibile il tasso di cambio del prezzo viene escluso.

## 🧾 5. Dettaglio del lotto

L'intera storia di un lotto. Aprilo con **Visualizza dettaglio lotto** (⋮) o cliccando la sua cella **Custodia**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="La finestra Dettaglio del lotto di un acquisto: il suo riepilogo — direzione, quantità, prezzo e valore di apertura, valore attuale, ricavato, reddito, P&L di mercato, P&L FIFO, P&L totale e rendimento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Riepilogo**: valore di apertura e attuale, ricavato, **P&L di mercato**, **P&L FIFO** (**P&L LIFO** in
  [LIFO](lots.md)), **P&L complessivo** e **Rendimento complessivo**; **Proventi dell'asset** e **Rendimento da proventi** quando il
  lotto ha ricevuto reddito.
- **Scomposizione netta**: il P&L totale meno le commissioni e le imposte attribuite al lotto.
- **Custodia attuale** e **Cronologia**: dove si trova ora il lotto, e ogni evento dalla sua apertura. Un trasferimento
  tra due dei tuoi broker appare come due righe, *A → In transito* e *In transito → B*.

**Vai alla transazione** apre la transazione della riga di Cronologia che hai scelto, per impostazione predefinita quella
di apertura. Le quantità rappresentano l'intera posizione del broker, come indica la ⓘ accanto a esse.

??? info "Un trasferimento con un broker esterno al pannello"

    Conta come unità in entrata o in uscita. Le unità ricevute aprono un nuovo lotto il giorno in cui arrivano, al costo
    che il trasferimento porta con sé. Le unità inviate chiudono i loro lotti il giorno in cui partono, al prezzo di
    mercato di quel giorno, così il guadagno ottenuto viene conteggiato qui come realizzato.

    La Cronologia etichetta questi movimenti come **TRASFERIMENTO+** e **TRASFERIMENTO-**. Per seguire i lotti originali attraverso
    il movimento, apri il pannello con entrambi i broker (nessun filtro broker nella Dashboard).

---

## 🔗 Correlati

- 🔬 **[Analisi dei lotti](lots.md)** — apri il pannello, FIFO o LIFO, gli avvisi
