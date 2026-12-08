# 🔍 Posizioni e analisi

La scheda **Posizioni** mostra ciò che detieni, quanto ha guadagnato ciascuna posizione nel periodo e, a un clic di distanza, i lotti dietro ogni posizione, in FIFO o LIFO. La pagina di ciascun broker ha la stessa scheda per quel solo broker, con le stesse impostazioni della tabella.

- 📋 **[Posizioni](#holdings)** — ciò che possiedi alla data finale
- 📈 **[Periodo](#performance)** — quanto ha guadagnato ciascuna posizione nel periodo
- 🔬 **[Analisi lotti](#fifo-lots-analysis)** — i lotti dietro una posizione, in FIFO o LIFO

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-views" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Portafoglio (Tabella)" alt="Vista tabella del portafoglio">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Portafoglio (Mappa / Treemap)" alt="Vista mappa del portafoglio">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Periodo (Tabella)" alt="Vista tabella del periodo">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Periodo (Mappa / Grafico)" alt="Vista mappa del periodo">
</div>

---

## 🎛️ Scelta di una vista

- **[Portafoglio](#holdings) / [Periodo](#performance)** passa tra ciò che possiedi e quanto ha guadagnato ciascuna posizione; **[Globale / Broker](#global-or-broker)** (il globo e la valigetta) tra una riga per asset e una riga per asset e broker; **Tabella / Mappa** (le due icone) tra una tabella e un grafico. Su smartphone i tre controlli stanno su una riga propria, sotto il titolo.
- **L'icona a forma di occhio** (in Tabella) mostra, nasconde o riordina le colonne; **Reimposta layout** le ripristina. Il badge **Vedi tutto** apre la pagina Asset.
- **Per approfondire una posizione**, apri il suo menu **⋮** in una tabella oppure fai clic con il tasto destro in qualsiasi vista (su smartphone, tieni premuta la riga in una tabella): **Analizza lotti** apre l'[Analisi lotti](#fifo-lots-analysis) sotto le posizioni (nella Dashboard come nella pagina di un broker), **Visualizza asset** apre la pagina dell'asset.

LibreFolio ricorda le tue scelte.

### 🌐 Globale o Broker {: #global-or-broker }

Quando lo stesso asset è presente presso due o più broker, **Broker** (l'impostazione predefinita) mostra una riga per ciascun broker, mentre **Globale** una riga per l'asset. L'interruttore compare solo quando la Dashboard mostra due o più broker; la pagina di un broker non lo ha mai, perché lì le due viste coincidono.

Una riga **Globale** è la **somma dei suoi broker**, mai un ricalcolo come se tutto fosse presso un unico broker: ogni broker mantiene il proprio valore di acquisto, i propri lotti e le proprie vendite.

- **Quantità, Valore, P&L, Δ1, redditi e costi** vengono sommati.
- **Le percentuali sono calcolate dalle somme**, mai mediate. Una posizione +10 % su 1.000 € presso un broker e −10 % su 9.000 € presso un altro è **−8 %** in Globale (−800 € su 10.000 €), non 0 %.
- **PMC** è il costo totale diviso per la quantità totale; **Rendimento sul costo** è il reddito dei broker diviso per il costo totale (`—` quando un broker non ha nulla da fornire); anche il rendimento **Annualizzato** è calcolato sulle somme.
- **La colonna Broker** mostra le icone dei broker che detengono l'asset; passaci sopra il mouse per vedere i nomi.
- **Nel Periodo**, una vendita mantiene il costo del broker che ha venduto: acquistando 10 a 100 € presso un broker e 10 a 200 € presso un altro, poi vendendo 5 a 250 € presso il secondo, si realizzano +250 €, non i +750 € che inventerebbe un'unica coda. Un trasferimento tra due broker che vedi non sposta nulla fuori dall'asset. Anche gli **Altri effetti del periodo** dello stesso tipo vengono sommati, con le icone dei rispettivi broker.
- **Il grafico Rendimento delle posizioni** traccia una linea per asset, la somma dei suoi broker, invece di una linea continua e una tratteggiata sovrapposte. Le tue selezioni seguono l'interruttore.

LibreFolio ricorda la scelta su questo dispositivo, come per le colonne.

---

## 📋 Posizioni — ciò che possiedi {: #holdings }

Cosa possiedi alla data finale e come sta andando ciascuna posizione? **Portafoglio** elenca una riga per asset e broker, partendo dal valore più alto. In fondo, in corsivo, compaiono le posizioni **vendute interamente nel periodo**: non hanno valore, peso né rendimento, ma puoi selezionarle per tracciare la loro linea nel [grafico](#return-of-the-positions), e dispongono delle consuete azioni di riga.

**Colonne mostrate**

| Colonna | Cosa mostra |
|:---|:---|
| **Asset** | L'asset, con l'icona del suo tipo |
| **Δ1** / **Δ1%** | La variazione odierna del P&L latente alla quantità odierna, in denaro e in % del valore di ieri |
| **P&L latente** / **P&L %** | Il valore attuale meno quanto è costata la posizione aperta, in denaro e in % di quel costo → [Valore contabile](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualizzato** | Rendimento composto annuo dalla prima transazione, redditi e commissioni inclusi → [Rendimento annualizzato netto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | I dividendi e gli interessi per unità dell'ultimo anno, rispetto al suo prezzo medio → [Rendimento sul costo](#yield-on-cost-yoc) |
| **Valore** / **Peso** | Quanto vale la posizione e la sua quota del tuo Patrimonio netto, liquidità inclusa |
| **Qtà** | Azioni, unità o monete detenute |
| **Prezzo** *(nascosto)* | Il prezzo unitario usato: il prezzo di mercato, oppure il prezzo del tuo ultimo acquisto o della tua ultima vendita quando non esiste una quotazione; `—` per un asset valutato a quanto ti è costato, che non ha alcun prezzo → [Determinazione del prezzo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **Costo medio** *(nascosto)* | Prezzo medio di acquisto per unità, con ogni acquisto al tasso di cambio della propria data → [Prezzo medio di carico (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Lotto aperto più vecchio** *(nascosto)* | Data di apertura del lotto più vecchio ancora aperto presso questo broker; uno split azionario mantiene le date |
| **Broker** | Il broker che detiene la posizione |

**Come leggerle**

- **Il peso include la liquidità**, quindi le righe sommano a meno del 100% quando detieni liquidità.
- **Il peso mostra `—` quando il tuo Patrimonio netto è zero o negativo**, per esempio quando hai preso in prestito più liquidità di quanto valgano le tue posizioni: una sua quota non significherebbe nulla.
- **Il Costo medio mantiene il tasso di cambio di ogni acquisto**, mentre il Valore usa quello della data finale: il P&L latente include ciò che ha fatto il tasso nel frattempo.
- **Δ1 confronta due prezzi a due tassi di cambio**: il prezzo odierno, quello a cui è valutata la posizione, al tasso odierno, rispetto all'ultimo prezzo di mercato fino a ieri al tasso di ieri. Per un asset quotato in un'altra valuta il cui prezzo non si è mosso, Δ1 è solo ciò che ha fatto il tasso di cambio in un giorno, e `0` quando anche il tasso non si è mosso.
- **Nella Mappa**, i riquadri sono raggruppati per broker e tipo di asset; la dimensione è il valore, il colore il P&L %. Scorri per zoomare, trascina per spostarti e **Reimposta zoom** (↺) mostra di nuovo tutto.

??? info "➖ Celle vuote — quando manca un valore"

    - **`—` in P&L latente, P&L % o Costo medio**: parte di quanto hai pagato è sconosciuta — un tasso di cambio mancante in una data di acquisto, oppure un trasferimento o una rettifica senza costo di carico —, oppure, solo per P&L latente e P&L %, il prezzo non può essere convertito perché manca il tasso di cambio della data finale. Il [banner di qualità dei dati](index.md#data-quality-banner) indica cosa correggere.
    - **`—` in Prezzo, con un P&L latente di `0`**: l'asset non ha alcun prezzo — nessun prezzo di mercato e nessun acquisto o vendita, come quando lo hai ricevuto tramite una rettifica o un trasferimento — quindi il suo Valore è quanto ti è costato.
    - **Δ1** e **Δ1%** richiedono un prezzo di mercato oggi e uno a ieri o prima; il primo giorno del tuo portafoglio non c'è un giorno precedente, quindi restano vuoti. **Annualizzato** richiede una posizione abbastanza vecchia perché un tasso annuo significhi qualcosa.

### 📉 Rendimento delle posizioni {: #return-of-the-positions }

Quali delle tue posizioni hanno fatto meglio del portafoglio e quali peggio? Nella Dashboard, la vista **Tabella** sia di **Portafoglio** sia di **Periodo** mette una casella di controllo su ogni riga e, sotto la tabella, un grafico **Rendimento delle posizioni**. Si trova accanto all'allocazione per asset — la torta di oggi e l'area storica, con due pulsanti, il cui badge **Analizza** apre la scheda [Allocazione](allocation.md) sulla dimensione **Asset** — a circa 3/5 e 2/5 della riga, come il grafico Crescita e l'Allocazione della Panoramica. La vista **Mappa** non ha grafico.

- **Nessuna selezione**: il grafico mostra solo la linea del portafoglio. **Seleziona una riga**, in una delle due tabelle, per aggiungere una linea per quella posizione, e selezionane altre per confrontarle.
- **La legenda** sotto il titolo ha un pulsante per linea, con il nome dell'asset (un nome troppo lungo per il suo pulsante scorre da solo): fai clic per disattivare e riattivare la linea. Una **bandierina** segnala una posizione chiusa, un **segno di avvertimento** una con un prezzo o un tasso di cambio mancante, la cui linea omette quei giorni.
- **Abs / % / Rolling** cambiano la vista; i pulsanti sono sul grafico, in alto a destra, disegnati come nella lista Asset: l'icona del **grafico a linee** per **Abs**, **%** per la percentuale, l'icona del **calendario con frecce** per **Rolling** (passa sopra un pulsante per leggerne il nome). **Abs** è il profitto o la perdita della posizione in denaro, dall'inizio del periodo. **%** è il suo rendimento in *base 100*: ogni linea parte da 100 il primo giorno del periodo, quindi 112 significa +12%. **Rolling** è descritto più sotto. LibreFolio ricorda la vista.
- **I colori** sono quelli dell'asset: una linea indossa il colore che il suo asset ha nella torta di allocazione e nella storia accanto, qualunque cosa tu selezioni e in qualunque ordine. Quando due broker detengono lo stesso asset, le loro linee condividono il colore e differiscono per il motivo: la prima è continua, l'altra tratteggiata (poi puntinata, poi tratto-punto); in [Globale](#global-or-broker) l'asset ha una sola linea.
- **Il riquadro che segue il cursore** elenca ogni linea tracciata in quel giorno; un nome troppo lungo per il riquadro scorre da solo.
- **La linea di una posizione chiusa termina il giorno in cui è stata chiusa**; passa sopra il pulsante della legenda per vedere la data.
- **Fino a 50 posizioni** possono essere tracciate contemporaneamente.

**Rolling — confrontare gli asset tra loro.** Per ogni posizione selezionata, la linea mostra la percentuale di cui si è mosso il **prezzo** dell'asset in una finestra che scorre lungo il periodo, così asset acquistati in giorni diversi possono essere confrontati sullo stesso piano. La finestra è la più ampia tra 1 settimana, 1 mese, 3 mesi e 1 anno che entra nel periodo, finché non ne scegli un'altra: la riga **Finestra** sopra il grafico offre quelle quattro e **Personalizzata**, una durata a tua scelta in settimane, mesi o anni. La tua scelta resta mentre cambi il periodo e torna alla finestra automatica quando lasci la pagina. È **per asset**: due broker che detengono lo stesso asset condividono una sola linea. Non c'è **alcuna linea del portafoglio** in questa vista, poiché il portafoglio non ha un prezzo.

??? info "📐 Perché la linea del portafoglio può differire dalle posizioni"

    La linea del portafoglio è il rendimento misurato dalla Dashboard, il [rendimento ponderato nel tempo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md), non il profitto delle tue posizioni sul capitale impiegato. I due possono quindi differire, anche quando ogni posizione è selezionata; una frase sotto il grafico lo dice. Nei giorni in cui il tuo portafoglio vale zero o meno non esiste un rendimento ponderato nel tempo, quindi la linea del portafoglio ha un vuoto in **%** ([Quando non viene mostrato il TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

### 💸 Rendimento sul costo (YOC) {: #yield-on-cost-yoc }

Quanto reddito ti paga ciascuna unità, rispetto a quanto è costata? **YOC** confronta i dividendi e gli interessi ricevuti per ciascuna unità negli **ultimi 365 giorni** con il suo prezzo medio di acquisto.

**Come leggerlo**

- **Un valore per asset e broker**, sull'anno che termina alla data finale: spostare la data iniziale non lo cambia.
- **Lordo, non al netto delle imposte**: le transazioni separate di imposte e commissioni non vengono sottratte.
- **Passa sopra un valore** per vedere il reddito per unità, il periodo e i tassi di cambio usati — ogni pagamento al tasso della propria data.
- **Passa sopra il titolo YOC** (su smartphone, tienilo premuto) per sapere cosa misura; **Guida ↗** alla fine del fumetto apre la pagina teorica. Un clic sul titolo ordina la colonna.
- **`0.00%`** significa reddito registrato a zero, oppure correzioni che si annullano esattamente; un semplice **`-`** significa nessun reddito nell'ultimo anno.

🔗 **Teoria**: [Rendimento sul costo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) — le regole esatte e in che cosa YOC differisce dal rendimento da dividendi o dal CAGR

??? info "🚦 Un trattino con un'icona ⓘ — quando YOC non è disponibile"

    LibreFolio non mostra un YOC parziale. Quando un input non è disponibile, passa sopra l'ⓘ ambra per il motivo: meno di un anno di storico presso questo broker e nessun reddito ancora, un pagamento senza unità detenute il giorno prima, uno storico di acquisti, vendite, trasferimenti o split che non quadra, un tasso di cambio mancante oppure un prezzo medio sconosciuto. Una volta corretto, YOC viene calcolato di nuovo. Un trattino compare anche quando le correzioni registrate nell'ultimo anno — righe negative più vecchie relative a dividendi o interessi — superano nel complesso il reddito stesso: l'ⓘ riporta allora *Le correzioni superano il reddito dell'ultimo anno.*

---

## 📈 Periodo — quanto ha guadagnato ciascuna posizione {: #performance }

Quali posizioni hanno guadagnato o perso denaro nel periodo, e come? **Periodo** elenca ogni posizione del periodo, aperta o chiusa nel frattempo, partendo dalle variazioni maggiori. LibreFolio lo calcola la prima volta che lo apri, quindi può richiedere un momento.

**Metriche mostrate**

- **P&L periodo**, suddiviso come nella [scheda P&L periodo](kpi-cards.md#card-1-period-pl) in **Variazione non realizzata**, **Vendite**, **Redditi** e **Costi** → [P&L periodo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)
- **Annualizzato** — il risultato del periodo come tasso annuo, sul tempo in cui la posizione è stata detenuta nel periodo; `—` per una posizione chiusa nel periodo dopo meno di 30 giorni di detenzione, troppo poco perché un tasso annuo significhi qualcosa → [Rendimento annualizzato netto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** per le posizioni aperte e, nascosti per impostazione predefinita, **Valore iniziale**, **Valore finale**, **Lotto aperto più vecchio** e **Stato**
- **Altri effetti del periodo** — ciò che non appartiene a nessuna posizione: **Redditi non allocati** e **Costi non allocati**, registrati senza un asset; **Effetto cambio sulla liquidità**, ciò che i tassi di cambio hanno fatto nel periodo sulla liquidità che detieni in un'altra valuta, con una riga solo per un broker la cui liquidità si è mossa; **Trasferimenti a valore di mercato**, quando guardi solo alcuni dei tuoi broker, il guadagno che i titoli trasferiti verso o da un broker fuori dalla tua selezione hanno maturato prima di attraversare il confine, una riga per broker ([Trasferimenti a valore di mercato](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#transfers-at-market-value)); e il **residuo Altro / riconciliazione**, ciò che resta — una valuta scambiata a un costo, la variazione del tasso di cambio della liquidità in viaggio tra due tuoi broker, titoli in viaggio tra loro il primo o l'ultimo giorno del periodo, una vendita esclusa dalle **Vendite** perché manca un tasso o un valore di acquisto, oppure il valore di acquisto di un minuscolo residuo — 0,00001 unità o meno, che una vendita di quasi tutte le unità può lasciare e che non conta come posizione → [Effetto cambio sulla liquidità](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#fx-on-cash)

**Come leggerlo**

- **Le posizioni chiuse** sono in corsivo, oppure portano un badge **Chiuso** nel grafico; per elencare un solo tipo, mostra **Stato** e filtralo.
- **Nella Mappa**, i guadagni si impilano a destra dello zero e le perdite a sinistra, con il risultato netto che chiude la riga; ogni percentuale si confronta con il valore iniziale della posizione.
- **Il P&L periodo di una posizione** può differire dal suo guadagno complessivo: conta solo il periodo.
- **Valore iniziale** e **Valore finale** sono calcolati come il **Valore** in **Portafoglio** — stessi prezzi, un asset senza prezzo a quanto ti è costato, il tasso di cambio di ogni giorno — quindi le righe più gli **Altri effetti del periodo** danno come totale la [scheda P&L periodo](kpi-cards.md#card-1-period-pl). Un **`—`** in **Variazione non realizzata** significa che non è stato possibile calcolare un valore, come per un tasso di cambio o un valore di acquisto mancante: non è uno zero.
- **I titoli spostati tra due tuoi broker** durante il periodo dividono il loro risultato: la riga del broker mittente conserva ciò che hanno fatto fino all'arrivo, quella del broker ricevente ciò che hanno fatto dopo; il totale non cambia.

??? tip "🙈 Nascondi importi — cosa mostra ancora il grafico"

    Con **Nascondi importi** attivo (il pulsante a forma di occhio nella barra superiore), gli importi e l'asse del grafico diventano `•••`, come in `+€•••`. Segni, valute, percentuali, lunghezze delle barre e colori restano, quindi vedi comunque chi ha guadagnato o perso e quanto rispetto agli altri. Vedi [Modalità privacy](../settings/preferences.md#privacy-mode).

---

## 🔬 Analisi lotti (FIFO / LIFO) {: #fifo-lots-analysis }

Quali acquisti compongono una posizione, dove sono detenuti e come è andato ciascuno? L'**Analisi lotti** risponde lotto per lotto: ogni acquisto apre un *lotto*, e ogni vendita chiude i lotti aperti nell'ordine del metodo che scegli nell'intestazione del pannello:

- **FIFO** (First-In, First-Out): prima il **lotto aperto più vecchio**. Il pannello si apre in FIFO.
- **LIFO** (Last-In, First-Out): prima il **lotto aperto più recente** — il metodo che la legge italiana indica per il regime fiscale autodichiarato (vedi [Tassazione](../../financial-theory/fundamentals/taxation.md#italy)).

Il cambio è istantaneo e non viene salvato: la prossima volta il pannello si apre in FIFO. I lotti sono gli stessi in entrambi i metodi, quindi i lotti che hai selezionato restano selezionati; ciò che cambia è quale lotto ha chiuso ciascuna vendita, e le cifre che ne derivano — quantità aperta, P&L realizzato, valore e rendimento. All'interno di uno stesso giorno, gli acquisti contano prima delle vendite, in entrambi i metodi.

Quando la posizione ha dei [**Reward**](../../financial-theory/instruments/transaction-types/reward.md) (staking, airdrop), ciascuno apre un lotto proprio al suo valore al momento della ricezione, e l'intestazione del pannello mostra un selettore, **Reward separati** / **Reward nei lotti**: compare solo quando l'ambito del pannello contiene almeno un Reward. **Reward nei lotti** legge le stesse transazioni in un altro modo: le unità di ciascun reward si uniscono, in proporzione, ai lotti detenuti il giorno prima, senza costo e senza reddito registrato, così ogni lotto mostra quanto sono costate davvero le sue unità tenendo conto dei reward che hanno prodotto. Un reward senza alcun lotto a cui unirsi mantiene il proprio, a costo zero, con una nota informativa. Il selettore funziona sia con FIFO sia con LIFO, non viene salvato e torna a **Reward separati** quando apri un altro asset o cambi i broker.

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

🔗 **Teoria**: [Motore FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) · [Analisi lotti FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md) · [Abbinamento FIFO](../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) · [Tassazione](../../financial-theory/fundamentals/taxation.md)

### 💹 1. Costo medio / Prezzo di mercato

Come si confronta il prezzo con quanto hai pagato, e a che punto sta ciascun lotto?

**Metriche mostrate**

- **Prezzo di mercato** — tratteggiato dove LibreFolio lo stima dal tuo ultimo scambio → [Catena dei prezzi di valutazione](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **Costo medio** — una linea per broker e una linea **Combinata** tratteggiata quando l'asset è presente presso più broker → [Prezzo medio di carico (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bolle** — una per ogni lotto long, al suo rendimento totale, tra i marcatori delle tue transazioni e dei tuoi pagamenti → [Analisi lotti FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)

**Come leggerle**

- **Abs / %** mostra i prezzi o la loro variazione dal primo punto; **Auto / Da 0** imposta dove inizia l'asse.
- **Il colore della bolla** è il broker di apertura, la sua **dimensione** la quantità del lotto (**Abs**) o il suo valore di apertura (**%**); un **bordo tratteggiato** significa valutato al costo.
- **Un vuoto in una linea di Costo medio** è un giorno in cui il costo medio è sconosciuto: non viene tracciata una media errata.
- **La linea del Prezzo di mercato** copre l'intero periodo, giorni senza lotto aperto inclusi: dopo che hai venduto tutto, continua fino alla data finale.

### 🕒 2. Vita del lotto e custodia

Quando è stato aperto ciascun lotto, e quale broker lo deteneva?

**Metriche mostrate**

- **Barre** — una per lotto, colorata in base al broker che lo detiene e spessa quanto la quantità detenuta; viola tratteggiata durante il transito, con una corsia per broker dopo un trasferimento → [Motore FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)

**Come leggerle**

- **Aperti / Chiusi** mantiene solo i lotti aperti, solo quelli chiusi o entrambi.
- **Una barra più sottile** ha perso parte della sua quantità, per esempio per una vendita parziale.
- **Fai clic** su una barra per selezionare il suo lotto, **fai doppio clic** per trovarne la riga nella tabella.
- **I marcatori su una barra** sono gli eventi del lotto: ▲ acquisto, ▼ vendita, ◆ trasferimento, **+** rettifica in entrata, **×** rettifica in uscita e │ split. Passa sopra un marcatore, toccalo o raggiungilo con la tastiera per vedere cos'è successo, la data, la quantità (nascosta come ••• in modalità privacy) e il broker: un trasferimento tra i tuoi broker riporta **Da** e **A**, uno con un broker fuori dal pannello nomina solo il broker che stai guardando, e un punto in cui più eventi cadono lo stesso giorno li elenca tutti. Fai clic o doppio clic su un marcatore come faresti sulla sua barra.

### 📋 3. Tabella dei lotti

Ogni lotto con le sue cifre, seguendo il filtro e la selezione del pannello.

**Metriche mostrate**

- **Data di apertura**, **P&L totale**, **Rendimento totale**, **Annualizzato**, **Valore attuale**, **Quantità aperta** e **Custodia**, con una riga **Totali** → [Analisi lotti FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Redditi** quando un lotto ne ha ricevuti, e **Commissioni**, **Imposte**, **P&L netto** e **Rendimento netto** quando un lotto sostiene costi → [Costi e metriche nette](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)

**Come leggerle**

- **Fai clic** su una riga per selezionarla, **fai doppio clic** per trovarla nella timeline; il colore della riga è quello del broker di apertura.
- **Il menu ⋮** offre **Visualizza dettaglio lotto**, **Vai al lotto nel Gantt**, **Vai alla transazione di apertura** e **Copia identificatore lotto** — un riferimento stabile, utile per l'assistenza.
- **Altre colonne**, come **Valore di apertura**, attendono dietro l'icona a forma di occhio.
- **Reward** raggruppati in una riga: quando due o più lotti presso un broker sono stati aperti da [Reward](../../financial-theory/instruments/transaction-types/reward.md), compaiono come un'unica riga, **N reward**, con la prima e l'ultima data e le somme delle loro cifre; il suo rendimento è la somma del loro P&L divisa per la somma del loro costo. Fai clic per aprirla o chiuderla: aperta, i suoi lotti seguono uno per uno, subito sotto, qualunque sia l'ordinamento. La sua casella di controllo seleziona tutti i suoi lotti per i grafici e mostra uno stato misto quando solo alcuni sono selezionati. Con **Reward nei lotti** vengono raggruppati solo i reward che hanno mantenuto un lotto proprio. Ogni lotto aperto da un Reward, raggruppato o da solo, mostra un'etichetta **Reward** accanto alla sua data. Con **Reward nei lotti**, un lotto che ha accolto dei reward dice quanti sotto la sua data: fai clic per elencarli, ciascuno con il suo giorno, la sua etichetta e le unità che il lotto ha accolto.

### 💰 4. Confronto valore / rendimento

Quanto valgono i lotti selezionati e quanto hanno guadagnato dall'apertura? Senza alcuna selezione, il grafico copre tutti i lotti visibili.

**Metriche mostrate**

- **Valore** — **Valore residuo**, **Proventi di vendita** e **Redditi cumulati** impilati fino al **Valore complessivo**, rispetto al **Valore di apertura** → [Analisi lotti FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Rendimento** — il risultato dall'apertura, in denaro (**Abs**) o in percentuale (**%**): un **Rendimento aggregato**, più una linea per lotto quando ne confronti diversi

**Come leggerle**

- **Valore complessivo sopra il Valore di apertura**: i lotti hanno guadagnato, vendite e redditi inclusi.
- **Una linea tratteggiata** in **Valore** significa che il valore attuale di un lotto è stimato al costo: il suo asset non ha alcun prezzo — nessun prezzo di mercato, nessun acquisto o vendita e nessun trasferimento il cui costo valga come prezzo fino alla data finale.
- **Un avvio piatto**: fino al primo prezzo dell'asset — prezzo di mercato, acquisto o vendita, oppure il costo di un trasferimento che lo ha fatto entrare prima di qualsiasi altra cosa — un lotto, per esempio uno ricevuto tramite una rettifica, è valutato a quanto ti è costato, senza guadagno o perdita. Un giorno il cui prezzo non ha un tasso di cambio viene invece omesso.

### 🧾 5. Dettaglio del lotto

L'intera storia di un lotto. Aprilo con **Visualizza dettaglio lotto** (⋮) o facendo clic sulla sua cella **Custodia**.

**Metriche mostrate**

- **Riepilogo** — valore di apertura e attuale, proventi, **P&L FIFO**, **P&L totale**, **Rendimento totale** e **Rendimento cash** quando il lotto ha ricevuto redditi → [Analisi lotti FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Dettaglio netto** — il P&L totale meno le commissioni e le imposte allocate al lotto → [Costi e metriche nette](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)
- **Custodia attuale** e **Storico** — dove si trova ora il lotto e ogni evento dalla sua apertura. Un trasferimento tra due tuoi broker appare come due righe, *A → In transito* e *In transito → B*, anche quando le unità partono e arrivano lo stesso giorno

**Come leggerle**

- **Le quantità rappresentano l'intera posizione presso il broker**, come dice l'ⓘ accanto.
- **Un trasferimento con un broker fuori dal pannello** conta come unità in entrata o in uscita. Le unità ricevute aprono un nuovo lotto il giorno in cui arrivano, al costo che il trasferimento porta con sé. Le unità inviate chiudono i loro lotti il giorno in cui partono, al prezzo di mercato di quel giorno, quindi il guadagno maturato presso questo broker conta come realizzato qui. Lo Storico del lotto etichetta questi movimenti **TRANSFER+** e **TRANSFER-**, e i grafici li contrassegnano come trasferimenti — ◆ su Vita del lotto e custodia, **Trasferimento in entrata** e **Trasferimento in uscita** sui marcatori di Costo medio / Prezzo di mercato — senza nominare l'altro broker. Per seguire i lotti originali attraverso il movimento, apri il pannello con entrambi i broker (nessun filtro broker nella Dashboard). Un trasferimento ancora in corso l'ultimo giorno del pannello mostra le sue unità come in transito.
- **Vai alla transazione** apre la transazione della riga dello Storico che hai scelto — per impostazione predefinita, quella di apertura.

??? warning "⚠️ Quando il pannello ti avvisa"

    - **Un banner compresso** elenca ciò che manca — un tasso, un prezzo, un valore di acquisto — con un chip per ogni lotto interessato che trova la sua bolla. Correggilo come per il [banner di qualità dei dati](index.md#data-quality-banner): per un tasso di cambio il banner del pannello ha gli stessi pulsanti di quello della Dashboard — **Aggiungi coppia** quando la coppia non è configurata, **Sincronizza tassi** quando i suoi tassi mancano o sono vecchi — e il pannello e la Dashboard si aggiornano una volta che i tassi sono presenti. Ogni metodo ha il proprio banner: con lotti in due valute, un tasso può mancare in un metodo e non nell'altro. Il banner compresso elenca anche redditi e costi che nessun lotto ha potuto prendere — per esempio un dividendo pagato dopo che tutti i lotti erano stati venduti — ciascuno con il proprio importo e la propria data.
    - **Un messaggio rosso** significa che le quantità o i trasferimenti di alcune transazioni dell'asset non quadrano, quindi i suoi lotti non possono essere ricostruiti. Elenca ogni transazione da correggere con il giorno, il broker, ciò che non va e un pulsante **Vai alla transazione**. Nel frattempo il pannello nasconde i lotti, la loro timeline e il confronto, e il primo grafico mantiene solo le sue linee **Costo medio** e il **Prezzo di mercato**. Correggi quelle transazioni e i lotti tornano.
    - **Valutato al costo**: nei giorni precedenti il primo prezzo dell'asset — nessun prezzo di mercato, nessun acquisto o vendita, nessun trasferimento il cui costo valga come prezzo — i suoi lotti sono valutati a quanto sono costati, senza guadagno o perdita di mercato, e il banner nomina quei giorni. Senza alcun prezzo fino alla data finale, la bolla del lotto ha un bordo tratteggiato.

---

## 🔗 Correlati

- 💰 **[Schede KPI](kpi-cards.md)** — gli stessi risultati per l'intero portafoglio
- 💸 **[Transazioni](../transactions/index.md)** — la scheda **Transazioni** della Dashboard elenca le operazioni dell'intervallo e dei broker selezionati
- 🛠️ **[Dettagli tecnici](../../developer/frontend/pages/index.md#dashboard)** — per gli sviluppatori: come funzionano internamente la scheda Posizioni e il pannello dei lotti

---

*[⬅️ Torna alla Panoramica della Dashboard](index.md)*
