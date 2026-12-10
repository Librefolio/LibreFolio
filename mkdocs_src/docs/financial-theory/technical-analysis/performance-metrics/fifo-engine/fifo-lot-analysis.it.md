# 🔬 Analisi dei Lotti FIFO

L'analisi dei lotti FIFO è il complemento **per lotto** del [Prezzo Medio di Carico (PMC)](../weighted-average-cost.md).

Il PMC risponde a: _"Qual è il mio costo medio ponderato per questa posizione?"_ L'analisi dei lotti FIFO risponde a una domanda diversa: _"Come si comporta nel tempo ciascun singolo lotto di acquisto?"_

Invece di fondere tutti gli acquisti in un unico insieme, LibreFolio traccia ogni lotto attraverso il proprio ciclo di vita — **aperto**, **parzialmente chiuso**, **completamente chiuso** — e abbina le vendite in ordine **FIFO** (first in, first out) o in ordine **LIFO** (last in, first out): il pannello dei lotti calcola entrambi e consente di passare dall'uno all'altro (vedi [FIFO o LIFO](#fifo-or-lifo)).

!!! info "Complemento, non sostituto"

    Il PMC è aggregato e a livello di posizione. L'analisi dei lotti FIFO è granulare e a livello di lotto. Entrambe le viste sono utili: una per il costo di carico ponderato, una per l'attribuzione economica lotto per lotto.

---

## 💡 Che cos'è l'Analisi dei Lotti FIFO?

Un **lotto** è un singolo blocco di acquisizione: ad esempio, un BUY di 100 azioni, o un trasferimento in entrata che preserva il costo di carico storico.

Quando avviene una SELL, i lotti ancora aperti vengono chiusi nell'ordine previsto dal metodo: in FIFO prima i più vecchi, in LIFO prima i più recenti. Questo crea una cronologia lotto per lotto:

- quanto di ciascun lotto è ancora aperto
- quanto è già stato venduto
- quanti proventi di vendita quel lotto ha generato
- quanto reddito è stato guadagnato mentre quel lotto era detenuto
- quanta parte del rendimento è derivata dalla variazione di prezzo rispetto al reddito in contanti

Ciò rende l'analisi dei lotti FIFO particolarmente utile quando due posizioni nello stesso asset sono state acquistate a prezzi o date molto diversi.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="Cronologia Vita e Custodia dei Lotti — ogni barra è un lotto, colorata in base al broker depositario, spessore proporzionale alla quantità detenuta">
</div>

La cronologia **Vita e Custodia dei Lotti** qui sopra rende visivo il ciclo di vita: ogni barra è un lotto, colorata in base al broker che lo detiene attualmente, con spessore proporzionale alla quantità ancora detenuta in quel segmento. Una barra che termina a metà del grafico è un lotto completamente chiuso; una barra che arriva a "oggi" è ancora aperta.

---

## 🔀 FIFO o LIFO { #fifo-or-lifo }

Un metodo di abbinamento decide **quale lotto aperto chiude un'uscita**: una vendita, una rettifica in uscita, l'acquisto che copre una posizione short, un trasferimento a un altro broker. Non decide mai quali lotti esistono.

| | FIFO | LIFO |
|---|---|---|
| Un'uscita chiude | prima il lotto aperto più vecchio | prima il lotto aperto più recente |
| Ordine della coda | data di apertura, poi id lotto, crescente | data di apertura, poi id lotto, decrescente |

**I lotti sono gli stessi in entrambi i metodi.** Un lotto nasce da un afflusso — un acquisto, una rettifica in entrata — quindi la sua data di apertura, quantità e costo non dipendono dal metodo. Ciò che cambia è quanto di ciascun lotto è ancora aperto, cosa realizza ciascuna chiusura e quando. Una posizione chiusa per intero realizza lo stesso totale in entrambi i metodi; mentre è aperta, la quota realizzata e il costo aperto differiscono. Con l'esempio di [Tassazione](../../../fundamentals/taxation.md#italy) — 10 unità a 100, 10 a 120, 10 vendute a 130 — FIFO realizza $10 \times (130 - 100) = 300$ e mantiene aperto il lotto a 120; LIFO realizza $10 \times (130 - 120) = 100$ e mantiene aperto il lotto a 100.

Tre regole valgono in entrambi i metodi:

- **La coda è per broker.** Una vendita chiude i lotti detenuti presso il broker che vende.
- **Nell'arco di un giorno, gli afflussi precedono i deflussi.** Le date delle transazioni non hanno un orario: un acquisto e una vendita dello stesso giorno vengono applicati con l'acquisto per primo, qualunque sia l'ordine in cui sono stati registrati. Vendere e ricomprare nello stesso giorno presso un broker che consente le vendite allo scoperto genera quindi un lotto long, aperto e chiuso quel giorno, con lo stesso risultato realizzato che avrebbe avuto una posizione short.
- **Un lotto trasferito conserva la sua data di acquisto** nella coda del broker a cui arriva, quando entrambi i broker sono inclusi nell'analisi. Visto da un solo broker, le unità arrivano senza una data di acquisto e il lotto nasce il giorno in cui arrivano, quindi la Dashboard e la pagina di un broker possono chiudere un lotto diverso.

La legge italiana indica il LIFO per il regime autodichiarato e il prezzo medio di carico per quello gestito; vedi [Tassazione](../../../fundamentals/taxation.md#italy) per le fonti e i limiti dell'abbinamento di LibreFolio.

---

## 🧮 Rendimento Aperto per Lotto

Il **Rendimento Aperto** isola la variazione **solo di prezzo** di un lotto rispetto al suo prezzo di riferimento di apertura.

$$
\text{RelativeReturn} = \frac{\text{MarketPrice}}{\text{ReferenceUnitPrice}} - 1
$$

$\text{MarketPrice}$ è la quotazione dell'asset fornita dal [risolutore unificato](../portfolio-engine/price-resolution.md): alla data finale per il riepilogo del lotto, a ogni giorno per la cronologia dei rendimenti. Il riferimento dipende da ciò che ha aperto il lotto:

- **Un'operazione** — un BUY, o una SELL che apre un lotto short: il prezzo unitario del lotto stesso, anche quando l'asset ha una quotazione di mercato quel giorno. Un'operazione è un prezzo.
- **Una rettifica** — una posizione di apertura, una successione, un trasferimento da un broker non tracciato: il suo costo di carico è un costo, non un prezzo, quindi il riferimento è la quotazione dell'asset il giorno di apertura. Ovvero il prezzo dell'ultimo giorno, pari o precedente, che ne abbia uno — la sua quotazione di mercato o, in assenza di quotazione, il prezzo medio delle sue operazioni BUY e SELL, mai una rettifica — mantenuto. Per un asset ancora privo di altro, anche il costo di un trasferimento in entrata è un tale prezzo, come [stima](../portfolio-engine/price-resolution.md#transfer-cost-estimate): un trasferimento da un broker fuori dall'ambito, su un asset senza quotazione e senza altre operazioni in quel giorno o nei giorni precedenti, ottiene il proprio costo come riferimento, contrassegnato come fallback (`REFERENCE_PRICE_FALLBACK`).
- **Una rettifica prima di qualsiasi prezzo** — nessuna quotazione, BUY, SELL o stima del costo di trasferimento in quel giorno o nei giorni precedenti la sua data di apertura: il prezzo unitario del lotto stesso, il suo costo di carico unitario. Senza un costo di carico quel prezzo è zero, e il lotto non ha Rendimento Aperto.

`reference_price_source` è `exact` per una quotazione di mercato del giorno di apertura stesso e per il prezzo del lotto stesso, e `fallback` per una quotazione mantenuta da un giorno precedente o un prezzo derivato da operazioni. Il banner di qualità dei dati segnala tale fallback (`REFERENCE_PRICE_FALLBACK`), e una rettifica senza prezzo in quel giorno o nei giorni precedenti la sua data di apertura (`REFERENCE_PRICE_UNAVAILABLE`).

Ogni prezzo viene convertito nella valuta di destinazione al tasso del proprio giorno: $\text{MarketPrice}$ al tasso del giorno che valuta, il riferimento al tasso della data di apertura, anche quando deriva da una quotazione o un'operazione precedente. Per un prezzo in una valuta diversa da quella di destinazione, il Rendimento Aperto include quindi la variazione del tasso di cambio dall'apertura.

Questa metrica esclude dividendi, interessi e proventi di vendita realizzati. Risponde a: _"Quanto si è mosso il prezzo di mercato da quando questo lotto è stato aperto?"_

!!! example "Un lotto ricevuto per successione"

    Un asset è quotato a 50 il 7 marzo e acquistato a 52 il 9 marzo, senza quotazioni da allora. Un lotto ricevuto per successione il 10 marzo ha un riferimento di **52**: il BUY è il prezzo più recente dell'asset in quel giorno o nei giorni precedenti, mantenuto. Il suo `reference_price_source` è `fallback`, poiché 52 non è una quotazione del 10 marzo; una quotazione del 10 marzo stesso sarebbe il riferimento, con `exact`.

!!! tip "Il prezzo del lotto stesso, sull'asse della quotazione"

    Quando il riferimento è il prezzo del lotto stesso, LibreFolio lo adegua alla convenzione di quotazione dell'asset. Ciò evita rendimenti percentuali fuorvianti su strumenti quotati per 100 unità nominali. Una quotazione fornita dal risolutore è già su quell'asse.

    Il riferimento diventa quindi $\text{OpeningUnitPrice}\times qbq$. Con `qbq = 100`, un'obbligazione acquistata a `0.992` si confronta con l'asse della quotazione di mercato come `99.20`, non `0.992`.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Grafico PMC / Prezzo di Mercato — una bolla per lotto, colorata in base al broker di apertura, dimensionata in base al valore di apertura, tracciata rispetto alla linea del prezzo di mercato">
</div>

Il grafico **PMC / Prezzo di Mercato** traccia ogni lotto come una bolla rispetto alla linea del prezzo di mercato: il colore della bolla indica il broker presso cui il lotto è stato aperto, la dimensione della bolla è proporzionale al valore di apertura del lotto. Un lotto il cui valore corrente è stimato al costo — il suo asset non ha alcun prezzo alla data finale, vedi [Stimato al Costo](#estimated-at-cost) — viene disegnato con un contorno tratteggiato.

---

## 💰 Rendimento Totale per Lotto

Il **Rendimento Totale** è più ampio del Rendimento Aperto. Include il valore di mercato residuo del lotto, eventuali proventi di vendita già realizzati da quel lotto — una rettifica in uscita non ne aggiunge, non avendo valore — e qualsiasi reddito allocato ricevuto mentre il lotto era detenuto.

Il calcolo dei lotti di LibreFolio utilizza esattamente questi elementi costitutivi:

$$
\text{OpeningValue} = \text{OriginalCost}
$$

$$
\text{Proceeds}(t) = \sum \text{Closure Proceeds} \text{ up to } t
$$

$$
\text{TotalValue}(t) = \text{OpenValue}(t) + \text{Proceeds}(t)
$$

$$
\text{PnL}(t) = \text{TotalValue}(t) - \text{OriginalCost}
$$

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL}
$$

$$
\text{RealizedPnL} = \sum \text{Closure Realized PnL}
$$

$$
\text{AssetIncome} = \sum_t \text{Income}_i(t)
$$

$$
\text{TotalPnL} = \text{MarketPnL} + \text{RealizedPnL} + \text{AssetIncome}
$$

Ogni importo è nella valuta di destinazione dell'analisi. Per un lotto acquistato o venduto in un'altra valuta, ogni chiusura converte i suoi due lati alle rispettive date — vedi [Lotti in Un'Altra Valuta](#lots-in-another-currency).

Per il riepilogo scalare del lotto, la percentuale di rendimento è:

$$
\text{TotalReturn} = \frac{\text{TotalPnL}}{\text{OpeningValue}}
$$

Per la cronologia dei rendimenti nel tempo, LibreFolio utilizza:

$$
\text{TotalReturn}(t) = \frac{\text{TotalValue}(t) + \text{Income}(t)}{\text{OriginalCost}} - 1
$$

Questa risponde a: _"Qual è il rendimento economico completo di questo lotto, includendo sia la variazione di prezzo sia il rendimento in contanti?"_

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" alt="Grafico di confronto Valore / Rendimento in modalità Rendimento — rendimento percentuale per lotto dalla data di apertura di ciascun lotto">
</div>

Il grafico di confronto **Valore / Rendimento**, impostato sulla modalità **Rendimento**, traccia esattamente questa percentuale — una linea per lotto, ciascuna misurata dalla propria data di apertura, sull'insieme di lotti attualmente selezionato.

### 💱 Lotti in Un'Altra Valuta {: #lots-in-another-currency }

I due lati di una chiusura vengono convertiti nella valuta di destinazione **ciascuno nella propria valuta, alla propria data**: il costo delle unità nella valuta del lotto alla data di apertura del lotto — il tasso di acquisto — e il prezzo di chiusura nella valuta della transazione di chiusura alla data di chiusura — il tasso di vendita. Con $\text{Convert}(x, ccy, D)$ l'importo $x$ nella valuta $ccy$ convertito nella valuta di destinazione al tasso della data $D$, una chiusura di $q$ unità di un lotto LONG aperto il $D_{\text{open}}$ a $\text{LotUnitCost}$ in $ccy_{\text{lot}}$, e chiuso il $D_{\text{close}}$ a $\text{ClosePrice}$ in $ccy_{\text{close}}$, dà:

$$
\text{Closure Proceeds} = \text{Convert}\left(q \cdot \text{ClosePrice},\ ccy_{\text{close}},\ D_{\text{close}}\right)
$$

$$
\text{Closure Cost} = \text{Convert}\left(q \cdot \text{LotUnitCost},\ ccy_{\text{lot}},\ D_{\text{open}}\right)
$$

$$
\text{Closure Realized PnL} = \text{Closure Proceeds} - \text{Closure Cost}
$$

$\text{ClosePrice}$ è il prezzo unitario di una vendita, nella valuta della vendita, oppure zero, nella valuta del lotto, per una rettifica in uscita, che non ha valore (vedi [Rettifiche in Uscita](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)). $ccy_{\text{close}}$ non deve necessariamente essere $ccy_{\text{lot}}$: un lotto spostato a un broker di un'altra valuta e venduto lì converte la vendita da quella valuta. Un lotto SHORT rispecchia la regola: realizza i proventi della sua vendita di apertura, $\text{Convert}(q \cdot \text{LotUnitCost}, ccy_{\text{lot}}, D_{\text{open}})$, meno il costo dell'acquisto che lo chiude, $\text{Convert}(q \cdot \text{ClosePrice}, ccy_{\text{close}}, D_{\text{close}})$.

Quando un lotto è acquistato e venduto in un'unica valuta, con tassi $r_{\text{open}}$ e $r_{\text{close}}$ alle due date, il suo risultato realizzato si scompone in guadagno di prezzo al tasso di vendita e variazione del tasso di cambio sul costo delle unità vendute:

$$
\text{Closure Realized PnL} = q\,(\text{ClosePrice} - \text{LotUnitCost})\,r_{\text{close}} + q\,\text{LotUnitCost}\,(r_{\text{close}} - r_{\text{open}})
$$

La variazione del tasso di cambio tra acquisto e vendita viene quindi realizzata con le unità, come nella Dashboard, dove i proventi di una vendita vengono convertiti alla sua data e le unità escono al loro costo storico (vedi [PMC](../weighted-average-cost.md)). Un tasso mancante rende sconosciuto il P&L realizzato della chiusura, e con esso il $\text{RealizedPnL}$ del lotto: non viene mai calcolato dagli importi nativi.

Il costo di ogni chiusura viene convertito alla data di apertura, come $\text{OriginalCost}$, quindi il P&L di mercato di un lotto LONG è il valore delle sue unità aperte meno il loro costo al tasso di acquisto:

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = \text{OpenValue} - \left(\text{OriginalCost} - \sum \text{Closure Cost}\right)
$$

Un lotto LONG completamente chiuso non ha P&L di mercato: i costi delle sue chiusure ammontano al suo $\text{OriginalCost}$, e il suo intero P&L è realizzato.

!!! example "Un lotto in dollari, valuta di destinazione EUR"

    Acquista 1 unità a 100 USD quando 1 USD = 1.00 EUR; vendila a 110 USD quando 1 USD = 0.90 EUR.

    $$
    \text{Closure Proceeds} = 110 \times 0.90 = 99 \text{ EUR}
    \qquad
    \text{Closure Cost} = 100 \times 1.00 = 100 \text{ EUR}
    $$

    $$
    \text{RealizedPnL} = 99 - 100 = -1 \text{ EUR}
    \qquad
    \text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = (99 - 100) - (-1) = 0
    $$

    Il guadagno di prezzo, $10 \times 0.90 = +9$ EUR, è superato dal calo del dollaro sul costo, $100 \times (0.90 - 1.00) = -10$ EUR. Convertire il P&L realizzato nativo, 10 USD, al tasso di vendita riporterebbe invece $+9$ EUR realizzati e $-10$ EUR di P&L di mercato su un lotto non più detenuto; il totale, $-1$ EUR, è lo stesso in entrambi i modi.

---

## ⚙️ Scalatura qbq

Alcuni strumenti sono quotati **per quantità base**, non per singola unità. LibreFolio chiama questa quantità base `qbq` (`quote_base_quantity`).

- Per la maggior parte delle azioni, `qbq = 1`
- Per molte obbligazioni, `qbq = 100`

La regola di valutazione esatta è:

$$
\text{HoldingValue}(qty, price, qbq) = \left(\frac{qty}{qbq}\right)\cdot price
$$

$$
\text{OpenValue}(t) = \left(\frac{\text{OpenQuantity}(t)}{qbq}\right)\cdot \text{MarketPrice}(t)
$$

!!! warning "La scalatura qbq è importante"

    Supponiamo che un'obbligazione abbia quantità nominale 1,000 e sia quotata a **101.50 per 100 nominali**.

    - `qbq = 100`
    - quantità del lotto = `1,000`
    - valore di mercato = `(1,000 / 100) × 101.50 = 1,015.00`

    Se confronti `101.50` direttamente con un costo di carico per singola unità come `0.992`, ottieni un risultato privo di senso perché i due numeri vivono su scale diverse.

    Il confronto corretto riscala il costo del lotto sull'asse della quotazione di mercato:

    $$
    0.992 \times 100 = 99.20
    $$

    Quindi il confronto di prezzo significativo è **101.50 vs 99.20**, non **101.50 vs 0.992**.

Senza questa scalatura, i rendimenti e le valutazioni delle obbligazioni possono essere sbagliati di ordini di grandezza.

---

## 🛟 Stimato al Costo {: #estimated-at-cost }

Ogni giorno, un lotto viene valutato alla quotazione dell'asset fornita dal [risolutore unificato](../portfolio-engine/price-resolution.md): una quotazione di mercato, oppure il prezzo medio delle operazioni BUY e SELL di un giorno, mantenuto. Una rettifica non è mai un prezzo, con o senza un costo di carico; il costo di un trasferimento in entrata lo è solo come [stima](../portfolio-engine/price-resolution.md#transfer-cost-estimate), fintanto che l'asset non ha quotazione e nessun'altra operazione in quel giorno o nei giorni precedenti. Un giorno **senza alcun prezzo** — nessuna quotazione di mercato, nessun BUY o SELL e nessuna tale stima in quel giorno o nei giorni precedenti — **non** fa fallire l'analisi: LibreFolio valuta la porzione ancora aperta di un lotto LONG al costo in quel giorno, la regola giorno per giorno che la Dashboard applica a una posizione senza prezzo:

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

con $\text{OpeningValue}$ il costo originale del lotto convertito alla sua data di apertura. La scelta viene fatta giorno per giorno, senza look-ahead. Un prezzo, una volta osservato, viene mantenuto, quindi questi giorni precedono tutti la prima quotazione, BUY, SELL o stima del costo di trasferimento dell'asset: vanno dalla prima transazione dell'analisi al giorno precedente quel primo prezzo, oppure alla data finale quando l'asset non ne ha alcuno — e non ve ne sono quando l'asset ha già un prezzo il giorno della prima transazione.

- **Prima del primo prezzo.** Un lotto aperto prima del primo prezzo dell'asset — per esempio da una rettifica — viene valutato al costo dalla sua apertura al giorno precedente quel prezzo, anche quando l'asset viene prezzato più tardi: la sua linea di valore resta piatta al costo, senza guadagno o perdita di mercato, poi segue il prezzo.
- **Nessun prezzo del tutto.** Un asset senza quotazione, BUY, SELL o stima del costo di trasferimento fino alla data finale — detenuto solo tramite rettifiche, o tramite trasferimenti senza un costo di carico — viene valutato al costo in ogni giorno, e il riepilogo del lotto riporta `value_source = ESTIMATED_AT_COST`. Con un prezzo alla data finale o prima, il riepilogo valuta invece il lotto a quel prezzo: `value_source = MARKET_PRICE`, l'etichetta di qualsiasi quotazione, prezzo, operazione o stima del costo di trasferimento. Un asset arrivato solo tramite trasferimenti con un costo di carico non ha quindi alcun giorno al costo: dal suo primo trasferimento viene valutato a quel costo, convertito al tasso di cambio di ciascun giorno, e le serie dei prezzi hanno un punto per esso, contrassegnato come stimato.
- **Un prezzo senza un tasso.** Un giorno la cui quotazione non ha un tasso di cambio verso la valuta di destinazione non viene valutato al costo: un lotto ancora aperto non ha valore quel giorno, e alla data finale il riepilogo del lotto non ha valore e non ha `value_source`.
- **Una rettifica senza un costo di carico.** Una rettifica senza costo, come una donazione o uno spin-off, apre un lotto a costo zero, e quel lotto vale 0 nei giorni valutati al costo finché non arriva un prezzo. Viene contato a zero in quei giorni, mentre il costo medio della Dashboard tratta quel costo come sconosciuto e lascia la posizione non valutata. Una tale riga è rara: una [rettifica](../../../instruments/transaction-types/adjustment.md) positiva può essere salvata senza un costo di carico solo mentre è collegata a uno split, e in tal caso non apre alcun lotto, quindi proviene da una versione precedente, o da una versione il cui evento di split è stato successivamente modificato in una rettifica di prezzo.

Implicazione pratica, nei giorni valutati al costo:

- il lotto mostra comunque un valore residuo
- i proventi già realizzati restano comunque visibili
- i dividendi o gli interessi allocati restano comunque visibili
- **la volatilità non realizzata è temporaneamente sottostimata**
- `market_pnl = 0`, e nessun Rendimento Aperto: non c'è un prezzo di mercato da confrontare con il riferimento
- nessun ROI o TWRR nella cronologia delle prestazioni dei lotti, che legge solo i giorni con un prezzo

!!! info "Interpretazione"

    Stimato al costo è un fallback operativo conservativo. Significa: _"Sappiamo quanto hai pagato, ma al momento non sappiamo quanto pagherebbe il mercato."_

Il banner di qualità dei dati `CURRENT_PRICE_ASSUMED_AT_COST` — *"Nessun prezzo di mercato disponibile tra {date_from} e {date_to} — valore aperto stimato al costo, P&L di mercato escluso"* — indica esattamente quei giorni: dalla prima transazione al giorno precedente il primo prezzo dell'asset, oppure alla data finale quando l'asset non ne ha alcuno. Viene mostrato ogni volta che tali giorni esistono e viene richiesto il riepilogo del lotto o la cronologia di valore, rendimento, prezzo o prestazioni.

---

## 💸 Allocazione del Reddito tra i Lotti {: #income-allocation-across-lots }

I dividendi e gli interessi collegati a un asset (e il valore di un REWARD, reddito in natura, allocato come un dividendo) sono allocati **pro quota tra i lotti LONG ammissibili al giorno precedente la data del reddito (D-1)**, e solo tra i lotti detenuti **presso il broker pagatore**.

Regola di allocazione esatta:

$$
w_i(D) = \frac{\text{EligibleQty}_i(D)}{\sum_j \text{EligibleQty}_j(D)}, \qquad
\text{EligibleQty}_i(D) = \text{OpenQty}_i(D-1)
$$

$$
\text{Income}_i = \text{Convert}(I, ccy, D)\cdot w_i(D)
$$

Dove:

- $I$ = importo del reddito ricevuto alla data $D$
- $\text{Convert}(I, ccy, D)$ = reddito convertito nella valuta di destinazione alla data $D$
- $\text{EligibleQty}_i(D)$ = quantità del lotto $i$ aperta presso il **broker pagatore** il giorno $D-1$ (la quantità che ha lasciato quel broker in transito conta comunque come originata lì)
- solo i lotti LONG partecipano al denominatore

La regola **D-1** mantiene pulito il giorno di registrazione: un acquisto effettuato *il* giorno del reddito non guadagna quella distribuzione, e nemmeno un lotto venduto il giorno prima. I lotti ammissibili più grandi ricevono una quota maggiore; i lotti detenuti presso altri broker, o non ancora (o non più) ammissibili, non ricevono nulla.

Il reddito mantiene il suo segno: una correzione negativa di un dividendo o di un pagamento di interessi riduce il reddito del lotto, come accade nella Dashboard.

!!! warning "Modificato in FIFO v5"

    Le versioni precedenti utilizzavano la data del reddito stessa con **tutti** i broker ($\text{OpenQty}_i(t)$ su ogni lotto).
    Il motore attuale utilizza l'ammissibilità D-1 limitata al broker pagatore. Se nessun lotto è ammissibile, il reddito viene
    conservato come **reddito orfano a livello di asset** (mai scartato, mai assegnato al lotto sbagliato).

!!! tip "Regola di conservazione"

    Gli importi allocati ai lotti ricompongono esattamente il totale dell'evento di reddito convertito. Il reddito è distribuito, non creato.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Modale di dettaglio del lotto — la riga Reddito dell'Asset mostra il dividendo/interesse pro quota allocato a questo lotto specifico, insieme al badge Stimato al Costo quando il valore corrente del lotto è stimato al costo">
</div>

La riga **Reddito dell'Asset** del modale di dettaglio del lotto è esattamente $\text{Income}_i$ della formula sopra — la quota pro rata ricevuta da questo lotto specifico. Quando il valore corrente del lotto è stimato al costo — il suo asset non ha alcun prezzo alla data finale —, lo stesso modale mostra anche il badge **Stimato al Costo** della sezione precedente.

---

## 💸 Costi e Metriche Nette {: #costs-and-net-metrics }

Le `FEE` e `TAX` collegate all'asset sono allocate ai lotti con una **scala deterministica di abbinamento delle operazioni**, poi sottratte per produrre cifre **nette** accanto a quelle lorde.

### 🧭 Allocazione deterministica dei costi

Un **onere collegato** — una commissione o un'imposta che hai collegato all'acquisto o alla vendita per cui è stata pagata — va direttamente ai lotti che quell'operazione ha aperto o chiuso, qualunque sia la sua data: una commissione sull'acquisto del mattino resta sul lotto del mattino, un'imposta sulle plusvalenze registrata tre giorni dopo una vendita ricade sui lotti che quella vendita ha chiuso. Il collegamento rende certo l'obiettivo: l'onere non viene mai condiviso con le altre operazioni del suo giorno. Un onere collegato la cui operazione è fuori dall'analisi (dopo la sua data finale) resta non allocato, come costo orfano con il proprio avviso, finché l'operazione non vi entra.

Una commissione o un'imposta collegata a un **dividendo o a un interesse** — una commissione di incasso, una ritenuta fiscale — segue quel reddito: viene suddivisa tra i lotti che l'hanno guadagnato, i lotti aperti il giorno precedente il reddito, in proporzione alle loro quantità, esattamente come il reddito stesso. Un dividendo di 50 € con il lotto A che detiene 10 unità e il lotto B 30 il giorno prima assegna ad A 12.50 € e a B 37.50 €; una commissione di incasso di 1 € a esso collegata assegna ad A 0.25 € e a B 0.75 €, anche quando un acquisto nello stesso giorno ha aperto un terzo lotto. Quando nessun lotto ha guadagnato il reddito, l'onere collegato resta un costo orfano con esso, con il proprio avviso; quando il reddito è successivo alla fine dell'analisi, l'onere attende, come per un'operazione.

Un onere collegato non entra mai nel costo di carico dell'acquisto per cui è stato pagato. Il costo del lotto, il prezzo medio e il P&L lordo restano quelli di ciò che è stato acquistato; l'onere è elencato tra le commissioni o le imposte del lotto ($\text{Fees}_i$, $\text{Taxes}_i$ in *Lordo vs netto* sotto), quindi cambiano solo le cifre nette. Una commissione di 9 € su un acquisto di 10 unità per 500 € dà un lotto che è costato 500 € (50 € per unità) e sostiene 9 € di commissioni.

Gli altri oneri formano un pool di costi (stesso broker, stesso giorno, stesso tipo, stessa valuta), abbinato al primo obiettivo non vuoto in questo ordine:

| Costo | Ordine di abbinamento |
|------|----------------|
| `FEE` | operazioni dello stesso giorno → operazioni del giorno precedente → posizioni aperte → orfano dell'asset |
| `TAX` | reddito dello stesso giorno → operazioni dello stesso giorno → reddito del giorno precedente → operazioni del giorno precedente → posizioni aperte → orfano dell'asset |

All'interno di un'operazione abbinata il costo **passa esattamente ai lotti che quell'operazione ha toccato** — il costo di un BUY ricade sul lotto che ha aperto, il costo di una SELL ricade sui lotti che ha consumato nel metodo visualizzato — così l'attribuzione dei costi non contraddice mai l'abbinamento stesso. Gli importi vengono convertiti nella valuta di destinazione e memorizzati come grandezze positive.

!!! tip "Conservazione"

    Per pool, $\sum_i \text{Cost}_i + \text{Orphan} = \text{Convert}(\text{pool}, ccy, D)$. Un costo che non trova
    alcun lotto ammissibile (ad es. una commissione registrata dopo che la posizione è completamente chiusa) diventa **costo orfano a livello di asset**
    anziché essere scartato o forzato su un lotto non correlato.

### ⚖️ Lordo vs netto

Con i costi attribuiti per lotto, LibreFolio riporta sia la performance lorda sia quella netta:

$$
\text{NetTotalPnL}_i = \text{TotalPnL}_i - \text{Fees}_i - \text{Taxes}_i
$$

$$
\text{NetTotalReturn}_i = \frac{\text{NetTotalPnL}_i}{\text{OpeningValue}_i}
$$

dove $\text{TotalPnL}_i$ **include** già il reddito (P&L di mercato + P&L realizzato + reddito dell'asset). La serie della cronologia del valore per lotto riporta invece un P&L netto *solo capitale*, $\text{pnl}_i - \text{Fees}_i - \text{Taxes}_i$, che **esclude** il reddito — ciascuna linea netta rispecchia la propria controparte lorda meno i costi.

Il rendimento annualizzato del lotto utilizza il rendimento **netto**, non quello lordo:

$$
\mathrm{AnnualizedReturn}_i =
\left(1+\mathrm{NetTotalReturn}_i\right)^{365/d_i}-1
$$

con $d_i$ dalla data di apertura alla data di chiusura per i lotti chiusi, o alla data finale dell'analisi per i lotti aperti. Le finestre inferiori a 30 giorni non restituiscono alcun valore annualizzato; vedi [Rendimento Annualizzato Netto](../portfolio-engine/net-annualized-return.md).

!!! example "Numeri canonici"

    BUY 10×100, SELL 4×120, prezzo corrente 110, dividendo 50, commissioni 8, imposte 5:
    P&L Totale Lordo $= 60 + 80 + 50 = 190$; P&L Totale Netto $= 190 - 13 = 177$; su un valore di apertura di 1000 ciò corrisponde a un
    rendimento totale **19%** lordo vs **17.7%** netto.

I costi con `asset_id = null` **non** fanno parte di questa vista a livello di lotto — sono a livello di portafoglio e gestiti dal [Motore di Portafoglio](../portfolio-engine/roi.md). Vedi [Commissioni e Imposte](../../../instruments/transaction-types/fee.md) per la teoria a livello di strumento.

---

## 📝 Esempio Svolto

??? example "Esempio: due lotti, un dividendo, un prezzo di mercato"

    Assumi lo stesso titolo, la stessa valuta, `qbq = 1`.

    | Data | Evento | Q.tà Aperta Lotto A | Q.tà Aperta Lotto B | Note |
    |------|-------|----------------|----------------|-------|
    | 2 gen | BUY 100 @ $10 | 100 | 0 | Il lotto A si apre con costo originale $1,000 |
    | 10 feb | BUY 50 @ $14 | 100 | 50 | Il lotto B si apre con costo originale $700 |
    | 15 mar | DIVIDENDO $30 | 100 | 50 | Entrambi i lotti sono ancora aperti |
    | 1 apr | Prezzo di mercato = $16 | 100 | 50 | Valuta entrambi i lotti |

    **Passo 1 — Alloca il dividendo pro quota**

    $$
    w_A = \frac{100}{100 + 50} = \frac{2}{3}
    \qquad
    w_B = \frac{50}{100 + 50} = \frac{1}{3}
    $$

    $$
    \text{Income}_A = 30 \times \frac{2}{3} = 20
    \qquad
    \text{Income}_B = 30 \times \frac{1}{3} = 10
    $$

    **Passo 2 — Rendimento Aperto per ciascun lotto**

    $$
    \text{RelativeReturn}_A = \frac{16}{10} - 1 = 60.00\%
    $$

    $$
    \text{RelativeReturn}_B = \frac{16}{14} - 1 \approx 14.29\%
    $$

    **Passo 3 — Valore di mercato e Rendimento Totale**

    $$
    \text{OpenValue}_A = 100 \times 16 = 1,600
    \qquad
    \text{OpenValue}_B = 50 \times 16 = 800
    $$

    Poiché non sono ancora state vendute azioni, i proventi e il P&L realizzato sono entrambi zero.

    $$
    \text{TotalPnL}_A = (1,600 - 1,000) + 20 = 620
    $$

    $$
    \text{TotalReturn}_A = \frac{620}{1,000} = 62.00\%
    $$

    $$
    \text{TotalPnL}_B = (800 - 700) + 10 = 110
    $$

    $$
    \text{TotalReturn}_B = \frac{110}{700} \approx 15.71\%
    $$

    **Passo 4 — Rendimento aggregato tra i lotti visualizzati**

    $$
    \text{AggregateReturn} = \frac{620 + 110}{1,000 + 700} = \frac{730}{1,700} \approx 42.94\%
    $$

    Anche se entrambi i lotti appartengono allo stesso asset, i loro rendimenti differiscono perché sono stati aperti a prezzi diversi.

---

## 📚 Dai Lotti alle Metriche Aggregate

I rendimenti a livello di lotto possono essere consolidati in una serie di rendimenti aggregati, ma **le percentuali non devono essere sommate direttamente**.

LibreFolio utilizza questa esatta regola di aggregazione tra i lotti visualizzati:

$$
\text{AggregatePnL}(t) = \sum_i \left(\text{PnL}_i(t) + \text{Income}_i(t)\right)
$$

$$
\text{AggregateOpeningValue}(t) = \sum_i \text{OriginalCost}_i
$$

$$
\text{AggregateReturn}(t) = \frac{\text{AggregatePnL}(t)}{\text{AggregateOpeningValue}(t)}
$$

Questa vista a livello di lotto aiuta a spiegare **da dove** proviene il rendimento. Metriche di livello superiore come [ROI](../portfolio-engine/roi.md) e [TWRR](../portfolio-engine/twrr.md) rispondono a domande più ampie sul portafoglio:

- **ROI** si concentra sul guadagno relativo al capitale investito
- **TWRR** neutralizza la tempistica dei flussi di cassa esterni
- l'analisi dei lotti FIFO spiega il contributo e il percorso **all'interno** di una posizione

La ricerca del prezzo è deliberatamente esterna al motore FIFO stesso. Il motore produce lotti e chiusure, e richiede un prezzo solo per dare a un lotto aperto da una rettifica il suo riferimento; `LotsAnalysisService` risponde dal risolutore unificato ([Risoluzione dei Prezzi](../portfolio-engine/price-resolution.md)), poi applica lo stesso risolutore e il fallback stimato-al-costo quando deriva le metriche di valutazione.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Tabella Unificata dei Lotti — una riga per lotto con data di apertura, rendimento totale, valore corrente, custodia e stato, esattamente le righe per lotto che le formule di aggregazione sopra sommano">
</div>

La **Tabella Unificata dei Lotti** elenca esattamente le righe per lotto $i$ che le formule di aggregazione sopra sommano — data di apertura, rendimento totale, valore corrente, custodia e stato, tutte filtrabili sullo stesso insieme di lotti visibili usato dai grafici.

---

## 🔗 Correlati

- 📊 **[Prezzo Medio di Carico (PMC)](../weighted-average-cost.md)** — vista del costo di carico ponderato
- 🔁 **[Acquisto e Vendita](../../../instruments/transaction-types/buy-sell.md#fifo-matching)** — breve panoramica dell'abbinamento FIFO
- 💸 **[Dividendi e Interessi](../../../instruments/transaction-types/dividend-interest.md)** — fonte degli eventi di reddito collegati all'asset
- 💰 **[Tassazione](../../../fundamentals/taxation.md)** — plusvalenze, metodi di abbinamento e la regola italiana (LIFO nel regime autodichiarato)
- ⚙️ **[Lots Analysis Service](../../../../developer/backend/transactions/lots_analysis_service/index.md)** — approfondimento sull'implementazione per sviluppatori
