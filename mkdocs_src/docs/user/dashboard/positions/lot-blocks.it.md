# 🧩 Analisi lotti — i cinque blocchi

## 💹 1. Costo medio / Prezzo di mercato

Come si confronta il prezzo con quanto hai pagato, e a che punto sta ciascun lotto?

**Metriche mostrate**

- **Prezzo di mercato** — tratteggiato dove LibreFolio lo stima dal tuo ultimo scambio → [Catena dei prezzi di valutazione](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **Costo medio** — una linea per broker e una linea **Combinata** tratteggiata quando l'asset è presente presso più broker → [Prezzo medio di carico (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bolle** — una per ogni lotto long, al suo rendimento totale, tra i marcatori delle tue transazioni e dei tuoi pagamenti → [Analisi lotti FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)

**Come leggerle**

- **Abs / %** mostra i prezzi o la loro variazione dal primo punto; **Auto / Da 0** imposta dove inizia l'asse.
- **Il colore della bolla** è il broker di apertura, la sua **dimensione** la quantità del lotto (**Abs**) o il suo valore di apertura (**%**); un **bordo tratteggiato** significa valutato al costo.
- **Un vuoto in una linea di Costo medio** è un giorno in cui il costo medio è sconosciuto: non viene tracciata una media errata.
- **La linea del Prezzo di mercato** copre l'intero periodo, giorni senza lotto aperto inclusi: dopo che hai venduto tutto, continua fino alla data finale.

## 🕒 2. Vita del lotto e custodia

Quando è stato aperto ciascun lotto, e quale broker lo deteneva?

**Metriche mostrate**

- **Barre** — una per lotto, colorata in base al broker che lo detiene e spessa quanto la quantità detenuta; viola tratteggiata durante il transito, con una corsia per broker dopo un trasferimento → [Motore FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)

**Come leggerle**

- **Aperti / Chiusi** mantiene solo i lotti aperti, solo quelli chiusi o entrambi.
- **Una barra più sottile** ha perso parte della sua quantità, per esempio per una vendita parziale.
- **Fai clic** su una barra per selezionare il suo lotto, **fai doppio clic** per trovarne la riga nella tabella.
- **I marcatori su una barra** sono gli eventi del lotto: ▲ acquisto, ▼ vendita, ◆ trasferimento, **+** rettifica in entrata, **×** rettifica in uscita e │ split. Passa sopra un marcatore, toccalo o raggiungilo con la tastiera per vedere cos'è successo, la data, la quantità (nascosta come ••• in modalità privacy) e il broker: un trasferimento tra i tuoi broker riporta **Da** e **A**, uno con un broker fuori dal pannello nomina solo il broker che stai guardando, e un punto in cui più eventi cadono lo stesso giorno li elenca tutti. Fai clic o doppio clic su un marcatore come faresti sulla sua barra.

## 📋 3. Tabella dei lotti

Ogni lotto con le sue cifre, seguendo il filtro e la selezione del pannello.

**Metriche mostrate**

- **Data di apertura**, **P&L totale**, **Rendimento totale**, **Annualizzato**, **Valore attuale**, **Quantità aperta** e **Custodia**, con una riga **Totali** → [Analisi lotti FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Redditi** quando un lotto ne ha ricevuti, e **Commissioni**, **Imposte**, **P&L netto** e **Rendimento netto** quando un lotto sostiene costi → [Costi e metriche nette](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)

**Come leggerle**

- **Fai clic** su una riga per selezionarla, **fai doppio clic** per trovarla nella timeline; il colore della riga è quello del broker di apertura.
- **Il menu ⋮** offre **Visualizza dettaglio lotto**, **Vai al lotto nel Gantt**, **Vai alla transazione di apertura** e **Copia identificatore lotto** — un riferimento stabile, utile per l'assistenza.
- **Altre colonne**, come **Valore di apertura**, attendono dietro l'icona a forma di occhio.
- **Reward** raggruppati in una riga: quando due o più lotti presso un broker sono stati aperti da [Reward](../../../financial-theory/instruments/transaction-types/reward.md), compaiono come un'unica riga, **N reward**, con la prima e l'ultima data e le somme delle loro cifre; il suo rendimento è la somma del loro P&L divisa per la somma del loro costo. Fai clic per aprirla o chiuderla: aperta, i suoi lotti seguono uno per uno, subito sotto, qualunque sia l'ordinamento. La sua casella di controllo seleziona tutti i suoi lotti per i grafici e mostra uno stato misto quando solo alcuni sono selezionati. Con **Reward nei lotti** vengono raggruppati solo i reward che hanno mantenuto un lotto proprio. Ogni lotto aperto da un Reward, raggruppato o da solo, mostra un'etichetta **Reward** accanto alla sua data. Con **Reward nei lotti**, un lotto che ha accolto dei reward dice quanti sotto la sua data: fai clic per elencarli, ciascuno con il suo giorno, la sua etichetta e le unità che il lotto ha accolto.

## 💰 4. Confronto valore / rendimento

Quanto valgono i lotti selezionati e quanto hanno guadagnato dall'apertura? Senza alcuna selezione, il grafico copre tutti i lotti visibili.

**Metriche mostrate**

- **Valore** — **Valore residuo**, **Proventi di vendita** e **Redditi cumulati** impilati fino al **Valore complessivo**, rispetto al **Valore di apertura** → [Analisi lotti FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Rendimento** — il risultato dall'apertura, in denaro (**Abs**) o in percentuale (**%**): un **Rendimento aggregato**, più una linea per lotto quando ne confronti diversi

**Come leggerle**

- **Valore complessivo sopra il Valore di apertura**: i lotti hanno guadagnato, vendite e redditi inclusi.
- **Una linea tratteggiata** in **Valore** significa che il valore attuale di un lotto è stimato al costo: il suo asset non ha alcun prezzo — nessun prezzo di mercato, nessun acquisto o vendita e nessun trasferimento il cui costo valga come prezzo fino alla data finale.
- **Un avvio piatto**: fino al primo prezzo dell'asset — prezzo di mercato, acquisto o vendita, oppure il costo di un trasferimento che lo ha fatto entrare prima di qualsiasi altra cosa — un lotto, per esempio uno ricevuto tramite una rettifica, è valutato a quanto ti è costato, senza guadagno o perdita. Un giorno il cui prezzo non ha un tasso di cambio viene invece omesso.

## 🧾 5. Dettaglio del lotto

L'intera storia di un lotto. Aprilo con **Visualizza dettaglio lotto** (⋮) o facendo clic sulla sua cella **Custodia**.

**Metriche mostrate**

- **Riepilogo** — valore di apertura e attuale, proventi, **P&L FIFO**, **P&L totale**, **Rendimento totale** e **Rendimento cash** quando il lotto ha ricevuto redditi → [Analisi lotti FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Dettaglio netto** — il P&L totale meno le commissioni e le imposte allocate al lotto → [Costi e metriche nette](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)
- **Custodia attuale** e **Storico** — dove si trova ora il lotto e ogni evento dalla sua apertura. Un trasferimento tra due tuoi broker appare come due righe, *A → In transito* e *In transito → B*, anche quando le unità partono e arrivano lo stesso giorno

**Come leggerle**

- **Le quantità rappresentano l'intera posizione presso il broker**, come dice l'ⓘ accanto.
- **Un trasferimento con un broker fuori dal pannello** conta come unità in entrata o in uscita. Le unità ricevute aprono un nuovo lotto il giorno in cui arrivano, al costo che il trasferimento porta con sé. Le unità inviate chiudono i loro lotti il giorno in cui partono, al prezzo di mercato di quel giorno, quindi il guadagno maturato presso questo broker conta come realizzato qui. Lo Storico del lotto etichetta questi movimenti **TRANSFER+** e **TRANSFER-**, e i grafici li contrassegnano come trasferimenti — ◆ su Vita del lotto e custodia, **Trasferimento in entrata** e **Trasferimento in uscita** sui marcatori di Costo medio / Prezzo di mercato — senza nominare l'altro broker. Per seguire i lotti originali attraverso il movimento, apri il pannello con entrambi i broker (nessun filtro broker nella Dashboard). Un trasferimento ancora in corso l'ultimo giorno del pannello mostra le sue unità come in transito.
- **Vai alla transazione** apre la transazione della riga dello Storico che hai scelto — per impostazione predefinita, quella di apertura.

??? warning "⚠️ Quando il pannello ti avvisa"

    - **Un banner compresso** elenca ciò che manca — un tasso, un prezzo, un valore di acquisto — con un chip per ogni lotto interessato che trova la sua bolla. Correggilo come per il [banner di qualità dei dati](../index.md#data-quality-banner): per un tasso di cambio il banner del pannello ha gli stessi pulsanti di quello della Dashboard — **Aggiungi coppia** quando la coppia non è configurata, **Sincronizza tassi** quando i suoi tassi mancano o sono vecchi — e il pannello e la Dashboard si aggiornano una volta che i tassi sono presenti. Ogni metodo ha il proprio banner: con lotti in due valute, un tasso può mancare in un metodo e non nell'altro. Il banner compresso elenca anche redditi e costi che nessun lotto ha potuto prendere — per esempio un dividendo pagato dopo che tutti i lotti erano stati venduti — ciascuno con il proprio importo e la propria data.
    - **Un messaggio rosso** significa che le quantità o i trasferimenti di alcune transazioni dell'asset non quadrano, quindi i suoi lotti non possono essere ricostruiti. Elenca ogni transazione da correggere con il giorno, il broker, ciò che non va e un pulsante **Vai alla transazione**. Nel frattempo il pannello nasconde i lotti, la loro timeline e il confronto, e il primo grafico mantiene solo le sue linee **Costo medio** e il **Prezzo di mercato**. Correggi quelle transazioni e i lotti tornano.
    - **Valutato al costo**: nei giorni precedenti il primo prezzo dell'asset — nessun prezzo di mercato, nessun acquisto o vendita, nessun trasferimento il cui costo valga come prezzo — i suoi lotti sono valutati a quanto sono costati, senza guadagno o perdita di mercato, e il banner nomina quei giorni. Senza alcun prezzo fino alla data finale, la bolla del lotto ha un bordo tratteggiato.
