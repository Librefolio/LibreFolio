# 📈 Grafico della crescita del portafoglio {: #portfolio-growth-chart }

Il grafico della crescita mostra come è evoluto il tuo portafoglio nel periodo selezionato: l'interruttore **Abs / % / P&L** nell'angolo in alto a destra commuta tra valori assoluti, tassi di rendimento e il denaro effettivamente guadagnato.

Su un periodo lungo il grafico raggruppa i giorni per restare leggibile: in settimane, poi mesi e, per una storia di molti decenni, anni. Un badge **Settimanale**, **Mensile** o **Annuale** in alto a sinistra nel grafico indica quale. Quando non c'è alcun raggruppamento, non c'è alcun badge.

Il grafico ricorda la tua ultima vista, inclusa la sotto-vista P&L, in questo browser e per ciascun utente, e la condivide con le pagine dei broker. Parte da **Abs**. Senza dati sui tassi di rendimento, **%** è disattivato in grigio e il grafico mostra **Abs**, ma conserva la tua scelta: **%** ritorna non appena ci sono dati da disegnare — dopo che cambi il periodo o il broker, o la prossima volta che apri il grafico — a meno che nel frattempo tu scelga un'altra vista.

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Modalità assoluta" alt="Grafico della crescita — Modalità assoluta">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Grafico della crescita — Modalità assoluta">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Modalità percentuale" alt="Grafico della crescita — Modalità percentuale">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Grafico della crescita — Modalità percentuale">
  </div>
</div>

**Nascondi importi** (il pulsante a forma di occhio nella barra superiore) trasforma ogni importo sull'asse e nei tooltip in `•••`; segni, valute, linee e colori restano. Vedi [Modalità privacy](../../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="La dashboard con Nascondi importi attivo: il pulsante a forma di occhio barrato nell'intestazione, gli importi delle schede KPI e dei Saldi di cassa mostrati come ••• con il loro segno e la valuta, le percentuali ancora leggibili e l'asse di Crescita del portafoglio mascherato" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💶 Abs — valori assoluti

| Elemento | Colore | Significato |
|---------|-------|---------|
| Area — **Valore di acquisto** | Blu | Quanto ti costano le posizioni che detieni (costo medio × quantità) |
| Area — **Rendimenti** | Smeraldo | Rendimenti detenuti come liquidità (dividendi, interessi, plusvalenze realizzate non ancora reinvestite, guadagni di cambio sulla liquidità che detieni in un'altra valuta) |
| Area — **Capitale** | Grigio-verde | Depositi non ancora investiti, detenuti come liquidità |
| Linea — **[Valore netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** | Verde scuro pieno | Valore totale del portafoglio ai prezzi di mercato correnti |
| Linea — **[Capitale versato](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)** | Grigio tratteggiato | Capitale esterno netto conferito nel tempo |

**Il divario tra le due linee è il tuo P&L totale**: ogni guadagno mai ottenuto (plusvalenze non realizzate, realizzate, interessi, dividendi e guadagni o perdite di cambio sulla liquidità detenuta in un'altra valuta) meno commissioni e imposte. Il tooltip mostra entrambe le linee, il P&L totale in verde o rosso e la scomposizione: **Asset al costo** (l'area blu, inclusi gli asset che si spostano tra i tuoi broker), **Rendimenti** e **Capitale**.

**Gli asset valorizzati al loro prezzo di acquisto**, come i prestiti P2P senza un prezzo di mercato in tempo reale, mantengono il NAV vicino al Valore di acquisto, quindi il divario può essere sottile: leggi il **P&L totale** nel tooltip.

**Denaro da un broker fuori dalla vista.** Nella pagina di un broker, o con il filtro broker attivo, il denaro ricevuto da un broker fuori dalla vista è **Capitale**, come lo sarebbe un deposito — oppure di nuovo **Rendimenti**, se riporta indietro rendimenti che avevi prelevato in precedenza. Il denaro inviato a un broker fuori dalla vista lascia prima **Capitale**, poi **Rendimenti**, come fa un prelievo. Lo stesso vale per la metà di un trasferimento la cui altra metà è stata eliminata o scollegata, in ogni vista.

🔗 **Teoria**: [Capitale versato e P&L totale](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) · [Scomposizione della liquidità](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)

## 📉 % — tasso di rendimento

Ogni linea è il rendimento accumulato dall'inizio del periodo selezionato:

| Serie | Cosa mostra |
|--------|--------------|
| **[MWRR cumulativo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Il tuo rendimento personale ponderato per il denaro, incluso il timing dei depositi |
| **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Rendimento puro della strategia degli asset, ignorando quando hai depositato |
| **[ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Rendimento grezzo sul capitale netto investito |

La differenza tra MWRR e TWRR è l'[effetto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md). La linea MWRR presenta un'interruzione nei giorni senza MWRR — un valore pari a zero o inferiore, oppure prelievi netti che non lasciano capitale investito — secondo la stessa regola delle schede MWRR ([MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)). La linea TWRR presenta un'interruzione nei giorni in cui il tuo portafoglio vale zero o meno, per esempio dopo che hai venduto tutto e prelevato la liquidità, secondo la stessa regola della scheda TWRR; dopo nuovi depositi riparte da dove si trovava. Un periodo senza depositi né prelievi non ha TWRR in nessun giorno, quindi la linea è vuota ([Quando non viene mostrato alcun TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)). La linea ROI non presenta interruzioni. Quando l'ultimo giorno del periodo non ha MWRR, il [banner di qualità dei dati](../index.md#data-quality-banner) dice *Impossibile calcolare l'MWRR per questo periodo*.

---

## 〰️ Come vengono disegnate le linee {: #line-shape }

Ogni grafico unisce i suoi punti secondo una di tre forme: **Segmenti** (l'impostazione predefinita, una linea retta tra due punti), **Gradini** (ogni valore resta fino al successivo) o **Curva morbida** (una linea morbida che non supera mai in alto o in basso i due punti vicini, quindi non disegna valori mai esistiti). Scegli la forma nella prima pagina del tour di benvenuto e successivamente in **Impostazioni → Preferenze**; viene mantenuta con il tuo account e si applica a ogni grafico, in ogni browser da cui accedi, finché non assegni a un singolo grafico una forma propria. Finché non ne scegli una, segue l'impostazione predefinita dell'amministratore. Nelle pagine di dettaglio degli asset e del FX, le impostazioni grafico hanno anche una riga **Forma della linea**, per dare a quel singolo grafico una forma propria. La forma cambia solo il modo in cui i punti vengono uniti: il valore di un giorno nel tooltip è sempre quello che il report contiene per quel giorno. Dove un grafico mostra settimane o mesi, i punti non sono gradini, quindi **Gradini** lì disegna segmenti.

---

## 🔗 Correlati

- 💰 **[Schede KPI](../kpi-cards.md)** — Patrimonio netto, P&L periodo, Rendimenti
- 💼 **[NAV / Patrimonio netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capitale versato e P&L totale](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[effetto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Dettagli interni dei grafici](../../../developer/frontend/components/charts/index.md)** — per gli sviluppatori: come sono costruiti questi grafici

---

*[⬅️ Torna alla panoramica della dashboard](../index.md)*
