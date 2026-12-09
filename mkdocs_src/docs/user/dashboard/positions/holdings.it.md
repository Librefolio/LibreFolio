# 📋 Posizioni — ciò che possiedi {: #holdings }

Cosa possiedi alla data finale e come sta andando ciascuna posizione? **Portafoglio** elenca una riga per asset e broker, partendo dal valore più alto. In fondo, in corsivo, compaiono le posizioni **vendute interamente nel periodo**: non hanno valore, peso né rendimento, ma puoi selezionarle per tracciare la loro linea nel [grafico](return-chart.md), e dispongono delle consuete azioni di riga.

**Colonne mostrate**

| Colonna | Cosa mostra |
|:---|:---|
| **Asset** | L'asset, con l'icona del suo tipo |
| **Δ1** / **Δ1%** | La variazione odierna del P&L latente alla quantità odierna, in denaro e in % del valore di ieri |
| **P&L latente** / **P&L %** | Il valore attuale meno quanto è costata la posizione aperta, in denaro e in % di quel costo → [Valore contabile](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualizzato** | Rendimento composto annuo dalla prima transazione, redditi e commissioni inclusi → [Rendimento annualizzato netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | I dividendi e gli interessi per unità dell'ultimo anno, rispetto al suo prezzo medio → [Rendimento sul costo](#yield-on-cost-yoc) |
| **Valore** / **Peso** | Quanto vale la posizione e la sua quota del tuo Patrimonio netto, liquidità inclusa |
| **Qtà** | Azioni, unità o monete detenute |
| **Prezzo** *(nascosto)* | Il prezzo unitario usato: il prezzo di mercato, oppure il prezzo del tuo ultimo acquisto o della tua ultima vendita quando non esiste una quotazione; `—` per un asset valutato a quanto ti è costato, che non ha alcun prezzo → [Determinazione del prezzo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **Costo medio** *(nascosto)* | Prezzo medio di acquisto per unità, con ogni acquisto al tasso di cambio della propria data → [Prezzo medio di carico (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Lotto aperto più vecchio** *(nascosto)* | Data di apertura del lotto più vecchio ancora aperto presso questo broker; uno split azionario mantiene le date |
| **Broker** | Il broker che detiene la posizione |

**Come leggerle**

- **Il peso include la liquidità**, quindi le righe sommano a meno del 100% quando detieni liquidità.
- **Il peso mostra `—` quando il tuo Patrimonio netto è zero o negativo**, per esempio quando hai preso in prestito più liquidità di quanto valgano le tue posizioni: una sua quota non significherebbe nulla.
- **Il Costo medio mantiene il tasso di cambio di ogni acquisto**, mentre il Valore usa quello della data finale: il P&L latente include ciò che ha fatto il tasso nel frattempo.
- **Δ1 confronta due prezzi a due tassi di cambio**: il prezzo odierno, quello a cui è valutata la posizione, al tasso odierno, rispetto all'ultimo prezzo di mercato fino a ieri al tasso di ieri. Per un asset quotato in un'altra valuta il cui prezzo non si è mosso, Δ1 è solo ciò che ha fatto il tasso di cambio in un giorno, e `0` quando anche il tasso non si è mosso.
- **Nella Mappa**, i riquadri sono raggruppati per broker e tipo di asset; la dimensione è il valore, il colore il P&L %. Scorri per zoomare, trascina per spostarti e **Reimposta zoom** (↺) mostra di nuovo tutto.

??? info "➖ Celle vuote — quando manca un valore"

    - **`—` in P&L latente, P&L % o Costo medio**: parte di quanto hai pagato è sconosciuta — un tasso di cambio mancante in una data di acquisto, oppure un trasferimento o una rettifica senza costo di carico —, oppure, solo per P&L latente e P&L %, il prezzo non può essere convertito perché manca il tasso di cambio della data finale. Il [banner di qualità dei dati](../index.md#data-quality-banner) indica cosa correggere.
    - **`—` in Prezzo, con un P&L latente di `0`**: l'asset non ha alcun prezzo — nessun prezzo di mercato e nessun acquisto o vendita, come quando lo hai ricevuto tramite una rettifica o un trasferimento — quindi il suo Valore è quanto ti è costato.
    - **Δ1** e **Δ1%** richiedono un prezzo di mercato oggi e uno a ieri o prima; il primo giorno del tuo portafoglio non c'è un giorno precedente, quindi restano vuoti. **Annualizzato** richiede una posizione abbastanza vecchia perché un tasso annuo significhi qualcosa.

## 💸 Rendimento sul costo (YOC) {: #yield-on-cost-yoc }

Quanto reddito ti paga ciascuna unità, rispetto a quanto è costata? **YOC** confronta i dividendi e gli interessi ricevuti per ciascuna unità negli **ultimi 365 giorni** con il suo prezzo medio di acquisto.

**Come leggerlo**

- **Un valore per asset e broker**, sull'anno che termina alla data finale: spostare la data iniziale non lo cambia.
- **Lordo, non al netto delle imposte**: le transazioni separate di imposte e commissioni non vengono sottratte.
- **Passa sopra un valore** per vedere il reddito per unità, il periodo e i tassi di cambio usati — ogni pagamento al tasso della propria data.
- **Passa sopra il titolo YOC** (su smartphone, tienilo premuto) per sapere cosa misura; **Guida ↗** alla fine del fumetto apre la pagina teorica. Un clic sul titolo ordina la colonna.
- **`0.00%`** significa reddito registrato a zero, oppure correzioni che si annullano esattamente; un semplice **`-`** significa nessun reddito nell'ultimo anno.

🔗 **Teoria**: [Rendimento sul costo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) — le regole esatte e in che cosa YOC differisce dal rendimento da dividendi o dal CAGR

??? info "🚦 Un trattino con un'icona ⓘ — quando YOC non è disponibile"

    LibreFolio non mostra un YOC parziale. Quando un input non è disponibile, passa sopra l'ⓘ ambra per il motivo: meno di un anno di storico presso questo broker e nessun reddito ancora, un pagamento senza unità detenute il giorno prima, uno storico di acquisti, vendite, trasferimenti o split che non quadra, un tasso di cambio mancante oppure un prezzo medio sconosciuto. Una volta corretto, YOC viene calcolato di nuovo. Un trattino compare anche quando le correzioni registrate nell'ultimo anno — righe negative più vecchie relative a dividendi o interessi — superano nel complesso il reddito stesso: l'ⓘ riporta allora *Le correzioni superano il reddito dell'ultimo anno.*
