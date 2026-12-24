# 💰 Schede KPI

Le tre schede in cima alla Dashboard rispondono a colpo d'occhio a tre domande: **quanto ho guadagnato in questo periodo**, **quanto bene ha lavorato il mio denaro** e **quanto vale il mio portafoglio**.

Seguono l'intervallo temporale e il filtro broker in cima alla pagina, e la pagina di un broker mostra le stesse schede per quel solo broker. L'icona **?** nell'angolo di una scheda apre la sua sezione qui sotto.

<div class="screenshot-container" style="max-width: 700px; margin: 1.5rem auto 2rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="La parte alta della Dashboard: i controlli di periodo, valuta e broker, poi le tre schede KPI — P&L periodo con le sue quattro righe, Rendimenti con l'effetto timing e quattro rendimenti, Patrimonio netto con le sue righe e barre">
</div>

- 📉 **[Scheda 1 — P&L periodo](#card-1-period-pl)** — il denaro che i tuoi investimenti hanno prodotto nel periodo
- 📈 **[Scheda 2 — Rendimenti](#card-2-returns)** — i tuoi rendimenti in percentuale, e cosa ha fatto il tuo timing ai rendimenti
- 💰 **[Scheda 3 — Patrimonio netto](#card-3-net-worth)** — ciò che possiedi, e il tuo guadagno dall'inizio

!!! note "I broker condivisi contano per la tua quota"

    La Dashboard somma i broker che **possiedi** con una quota superiore allo 0%, ciascuno in proporzione a quella quota: un proprietario al 50% vede metà del valore e del P&L del broker. I broker in cui sei un editor o un visualizzatore non sono conteggiati qui; la loro pagina li mostra, con gli importi completi. Vedi [Condivisione broker](../brokers/sharing.md).

---

## 📉 Scheda 1 — P&L periodo {: #card-1-period-pl }

Quanto denaro hanno prodotto i tuoi investimenti nel periodo selezionato? La scheda **P&L periodo** risponde, lasciando fuori il denaro che hai depositato o prelevato tu stesso.

<div class="kpi-card-crop-container card-period-pnl">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Scheda P&L periodo">
</div>

**Metriche mostrate**

- **P&L periodo** — il numero grande: $\text{NAV}_{\text{fine}} - \text{NAV}_{\text{inizio}} - \text{Flussi netti}$, dove i flussi netti sono il capitale che hai fatto entrare o uscire → [P&L periodo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **La riga sottostante** — per esempio `-1.141 € (-1,95%)`: di quanto si è mosso il tuo P&L totale da ieri, e quella variazione in percentuale del valore del portafoglio di ieri (pannello sotto)
- **Variazione non realizzata** — come si sono mosse nel periodo la plusvalenza o la minusvalenza non realizzate delle tue posizioni, effetto cambio incluso → [P&L periodo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Vendite** — la plusvalenza o minusvalenza realizzata delle vendite del periodo, rispetto al prezzo medio di carico delle unità vendute → [Prezzo medio di carico (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md). Una rettifica che rimuove unità conta come una vendita senza ricavo: una perdita pari a quanto sono costate quelle unità ([Rettifiche in uscita](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments))
- **Proventi** — quanto ti hanno pagato i tuoi asset e la tua liquidità: dividendi, interessi (cedole e interessi P2P inclusi) e [Rewards](../../financial-theory/instruments/transaction-types/reward.md) al loro valore al momento dell'incasso; il suo tooltip riporta le tre cifre → [Dividendi e interessi](../../financial-theory/instruments/transaction-types/dividend-interest.md)
- **Commissioni e imposte** — commissioni e imposte registrate come transazioni; passa il mouse sulla riga per la ripartizione → [Commissioni e imposte](../../financial-theory/instruments/transaction-types/fee.md)

**Come leggerla**

- **Il verde è un guadagno, il rosso una perdita** — e un deposito o un prelievo non rientrano in nessuna delle due categorie.
- **Le quattro righe spiegano il numero grande.** Ciò che non riescono a vedere è nella [Vista del periodo](positions/period.md):
    - **Effetto cambio sulla liquidità** — quello che i tassi di cambio hanno fatto alla liquidità che detieni in un'altra valuta, una riga per ogni broker la cui liquidità è stata mossa dai cambi;
    - **Trasferimenti a valore di mercato** — quando consideri solo alcuni dei tuoi broker, i titoli trasferiti da o verso un broker fuori dalla tua selezione contano al loro valore di mercato del giorno, una riga per ogni broker coinvolto ([come funziona](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value));
    - **Altro / residuo di riconciliazione** — il resto, per esempio asset che si spostano tra due dei tuoi broker il primo o l'ultimo giorno.
- **La barra più lunga** è la riga che ha influito di più sul tuo risultato.

??? info "📏 La riga sotto il numero grande — come si calcola"

    È la variazione del tuo P&L totale — il tuo guadagno o la tua perdita dall'inizio — da ieri a oggi, dove *oggi* è la data finale del periodo. La percentuale lo confronta con il patrimonio netto di ieri — il valore dell'intero portafoglio — preso senza segno:

    $$
    \Delta = \text{P}\&\text{L totale}_{\text{oggi}} - \text{P}\&\text{L totale}_{\text{ieri}} \qquad \text{percentuale} = \frac{\Delta}{\left|\text{Patrimonio netto}_{\text{ieri}}\right|} \times 100
    $$

    - **Il segno e il colore seguono la variazione**, anche mentre il P&L totale è una perdita: da `-558,10 €` a `-466,79 €` su un patrimonio netto di 10.000 €, la riga mostra `+91,31 € (+0,91%)`.
    - **La base è il portafoglio, non il P&L totale**: vicino allo zero, un P&L totale trasformerebbe la stessa variazione in una percentuale enorme che non dice nulla.
    - **Manca solo quando il periodo termina il primo giorno del tuo portafoglio**: non c'è un giorno precedente con cui confrontare. La percentuale è omessa quando il patrimonio netto di ieri è esattamente zero; un giorno senza variazioni mostra `0,00%`.
    - **Di lunedì** la riga copre l'intero fine settimana, dato che un giorno senza mercato mantiene i prezzi dell'ultimo giorno di contrattazione.

### 💱 Variazione non realizzata per valuta {: #unrealized-change-by-currency }

Passa il mouse su **Variazione non realizzata** per suddividerla in base alla valuta in cui sono prezzati i tuoi asset — qui con l'euro come valuta di visualizzazione:

| Riga | Cosa mostra |
|-----|---------------|
| 📈 **Asset in USD** | Cosa hanno fatto i tuoi asset in dollari *in dollari* — la loro variazione di prezzo — conteggiati al tasso di cambio del giorno |
| 💱 **Tasso di cambio USD → EUR** | Cosa ha fatto il tasso di cambio rispetto a quanto li hai pagati |
| ❔ **USD, non suddiviso** | Solo quando, il primo o l'ultimo giorno, alcuni di quegli asset non avevano un tasso di cambio o avevano un valore di acquisto incompleto: la loro variazione, in un unico blocco |

C'è una riga 📈 per ogni valuta, euro compreso, e una riga 💱 per ogni valuta diversa dalla tua valuta di visualizzazione; insieme le righe sommano **esattamente** alla Variazione non realizzata.

Un asset senza alcun prezzo è valutato a quanto ti è costato: in quel giorno non ha plusvalenze o minusvalenze non realizzate e non aggiunge nulla a nessuna riga.

??? example "Un ETF statunitense su una dashboard in euro"

    Nel periodo hai acquistato 10 unità per 400 €, quando valevano 500 USD. Alla fine del periodo valgono 550 USD e 1 USD = 0,75 €. Il tooltip mostra:

    - 📈 **Asset in USD**: (550 − 500) × 0,75 = **+37,50 €** — il tuo ETF ha guadagnato il 10% in dollari;
    - 💱 **Tasso di cambio USD → EUR**: 500 × 0,75 − 400 = **−25,00 €** — il dollaro ha perso valore rispetto all'euro;
    - insieme, la **variazione non realizzata**: 550 × 0,75 − 400 = **+12,50 €**.

🔗 **Teoria**: [Variazione non realizzata per valuta](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/by-currency.md#unrealized-change-by-currency) — le formule dietro ogni riga

---

## 📈 Scheda 2 — Rendimenti {: #card-2-returns }

Quanto bene ha lavorato il tuo denaro, qualunque sia la dimensione del portafoglio? La scheda **Rendimenti** risponde in percentuali, e il suo numero grande ti dice se il tuo timing ha aiutato.

<div class="kpi-card-crop-container card-returns">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Scheda Rendimenti">
</div>

**Metriche mostrate**

- **Effetto timing** — il numero grande, in punti percentuali (pp): $\text{MWRR}_{\text{cumulato}} - \text{TWRR}$ → [Effetto timing](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)
- **ROI** — il guadagno del periodo rispetto al capitale investito: quanto valeva il portafoglio all'inizio del periodo, più i depositi e meno i prelievi effettuati da allora. Quando l'intervallo inizia prima della tua prima transazione, anche il tuo primo deposito conta come capitale, così il ROI è lo stesso dell'intera storia → [ROI semplice](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#dashboard-period-roi)
- **TWRR** — come si sono comportate le tue scelte di asset, indipendentemente dal timing dei tuoi depositi → [TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)
- **MWRR cumulato** e **MWRR annualizzato** — il tuo rendimento personale, timing dei depositi incluso, sul periodo e come tasso annuo → [MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)

**Come leggerla**

- **Timing favorevole** (verde): tendevi a depositare prima che i prezzi salissero. **Timing sfavorevole** (rosso): tendevi a depositare sui massimi. Vicino allo zero si legge **Timing neutro**, né verde né rosso.
- **Il TWRR giudica la strategia, il MWRR il tuo risultato personale** — come per un gestore di fondi e un investitore.
- **Le quattro righe coprono l'intero periodo**.
- **`—` significa nessun valore**: un rendimento che LibreFolio non riesce a calcolare per il periodo.
    - **Il MWRR** mostra `—` quando il tuo portafoglio vale zero o meno alla fine del periodo, per esempio dopo che hai venduto tutto e prelevato la liquidità ([MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)). Il TWRR resta allora sul rendimento che avevi raggiunto ([Un portafoglio che hai svuotato](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#emptied)).
    - **Il TWRR** mostra `—` quando i tuoi debiti superano ciò che possiedi, o quando il periodo non contiene alcun deposito o prelievo ([Quando non viene mostrato il TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - **L'effetto timing** richiede entrambi: quando ne manca uno mostra un `—` grigio, senza etichetta di timing.
    - **Il ROI non è mai `—`**: senza capitale investito nel periodo mostra `0,00%`.
- **Dopo che hai venduto tutto e prelevato la liquidità**, il ROI è il tuo guadagno o la tua perdita su tutto il denaro che hai versato, qui e nella scheda Patrimonio netto ([Un portafoglio che hai svuotato](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#emptied)).

---

## 💰 Scheda 3 — Patrimonio netto {: #card-3-net-worth }

Quanto vale il tuo portafoglio alla fine del periodo, e quanto ha guadagnato da quando hai iniziato? La scheda **Patrimonio netto** risponde, liquidità inclusa.

<div class="kpi-card-crop-container card-net-worth">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Scheda Patrimonio netto">
</div>

**Metriche mostrate**

- **Patrimonio netto** — il numero grande: titoli al valore di mercato, più la liquidità, più tutto ciò che è in transito tra i tuoi broker → [NAV / Patrimonio netto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **La riga sottostante** — per esempio `-1.141 € (-1,95%)`: il tuo P&L totale dall'inizio e, tra parentesi, il ROI, cioè il P&L totale in percentuale del capitale che hai conferito (pannello sotto)
- **Valore di mercato** — quanto valgono ai prezzi di mercato gli asset che detieni → [NAV / Patrimonio netto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **Valore di acquisto** — quanto ti sono costate le posizioni che detieni ancora, ogni acquisto al tasso di cambio della propria data → [Valore contabile](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)
- **Liquidità** — la liquidità presso i tuoi broker; passaci sopra il mouse per separare il capitale versato dai rendimenti ottenuti → [Pool di liquidità](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)
- **Capitale versato (periodo)** — depositi meno prelievi nel periodo, verde a destra e rosso a sinistra; passaci sopra il mouse per i totali → [Capitale versato](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)

$$
\text{P}\&\text{L totale} = \text{Patrimonio netto} - \text{Capitale conferito dall'inizio}
$$

Quel capitale è ogni deposito meno ogni prelievo, più il valore di acquisto dei titoli che hai immesso senza liquidità, come una posizione di apertura; il ROI tra parentesi divide il P&L totale per esso.

**Come leggerla**

- **Data finale o periodo?** Il numero grande e le prime tre righe sono valori alla data finale; Capitale versato (periodo) conta solo i movimenti tra inizio e fine.
- **Il piccolo caret** su una barra ne segna il valore all'inizio del periodo (passaci sopra il mouse); Valore di mercato diventa rosso quando termina al di sotto di quel valore.
- **Il patrimonio netto include la liquidità**, a differenza del "valore titoli" di un estratto conto bancario.
- **Il P&L totale non è una variazione giornaliera**: per il polso di oggi, guarda la riga piccola sulla Scheda 1.

---

## 🔗 Correlati

- 🔍 **[Posizioni e analisi](positions/index.md)** — gli stessi risultati, posizione per posizione
- 📊 **[Grafici](charts/index.md)** — la vista **P&L** del grafico Growth segue il tuo P&L totale nel tempo
- 📐 **[Panoramica delle metriche di performance](../../financial-theory/technical-analysis/performance-metrics/index.md)** — ogni metrica di queste schede, con la sua formula
- 🛠️ **[Dettagli tecnici](../../developer/frontend/pages/index.md#dashboard)** — per gli sviluppatori: da dove provengono le cifre delle schede

---

*[⬅️ Torna alla panoramica della Dashboard](index.md)*
