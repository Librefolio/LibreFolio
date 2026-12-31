# 📈 Grafico della crescita del portafoglio {: #portfolio-growth-chart }

Come è cresciuto il portafoglio? L'interruttore **Abs / % / P&L** risponde in denaro, come tasso di rendimento o come denaro effettivamente guadagnato ([vista P&L](pnl.md)).

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Modalità assoluta" alt="Grafico della crescita — Modalità assoluta">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Grafico della crescita — Modalità assoluta: le aree Valore di acquisto, Rendimenti e Capitale, la linea del Valore netto e la linea tratteggiata del Capitale versato">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Modalità percentuale" alt="Grafico della crescita — Modalità percentuale">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Grafico della crescita — Modalità percentuale: le linee MWRR, TWRR e ROI da 0 % all'inizio del periodo">
  </div>
</div>

- **La tua vista viene ricordata** — con la sotto-vista P&L, in questo browser e per ciascun utente, e le pagine dei broker la condividono. Il grafico parte da **Abs**.
- **Nessun dato sui tassi di rendimento** — **%** è disattivato in grigio e il grafico mostra **Abs**, ma conserva la tua scelta: **%** ritorna non appena ci sono dati da disegnare (un altro periodo o broker, oppure la prossima volta che apri il grafico), a meno che nel frattempo tu scelga un'altra vista.
- **Un periodo lungo** viene raggruppato in settimane, poi mesi e, per una storia di molti decenni, anni; un badge **Settimanale**, **Mensile** o **Annuale** indica quale.
- **Nascondi importi** (il pulsante a forma di occhio nella barra superiore) trasforma ogni importo sull'asse e nei tooltip in `•••`; segni, valute, linee e colori restano. Vedi [Modalità privacy](../../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="La dashboard con Nascondi importi attivo: il pulsante a forma di occhio barrato nell'intestazione, gli importi delle schede KPI e dei Saldi di cassa mostrati come ••• con il loro segno e la valuta, le percentuali ancora leggibili e l'asse di Crescita del portafoglio mascherato" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💶 Abs — valori assoluti

| Serie | Significato |
|--------|---------|
| **Valore di acquisto** (area) | Quanto ti costano le posizioni che detieni (costo medio × quantità) |
| **Rendimenti** (area) | Rendimenti detenuti come liquidità (dividendi, interessi, plusvalenze realizzate non ancora reinvestite, guadagni di cambio sulla liquidità che detieni in un'altra valuta) |
| **Capitale** (area) | Depositi non ancora investiti, detenuti come liquidità |
| **[Valore netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** (linea) | Valore totale del portafoglio ai prezzi di mercato correnti |
| **[Capitale versato](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)** (linea tratteggiata) | Capitale esterno netto conferito nel tempo |

**Il divario tra le due linee è il tuo P&L totale**: ogni guadagno mai ottenuto (plusvalenze non realizzate, realizzate, interessi, dividendi e guadagni o perdite di cambio sulla liquidità detenuta in un'altra valuta) meno commissioni e imposte. Il tooltip lo mostra in verde o rosso, con le tre aree come **Asset al costo** (inclusi gli asset che si spostano tra i tuoi broker), **Rendimenti** e **Capitale**.

- **Gli asset valorizzati al loro prezzo di acquisto**, come i prestiti P2P senza un prezzo di mercato in tempo reale, mantengono il NAV vicino al Valore di acquisto, quindi il divario può essere sottile: leggi il **P&L totale** nel tooltip.
- **Denaro da un broker fuori dalla vista** (la pagina di un broker, o il filtro broker attivo) è **Capitale**, come lo sarebbe un deposito — oppure di nuovo **Rendimenti**, se riporta indietro rendimenti che avevi prelevato in precedenza.
- **Denaro inviato a un broker fuori dalla vista** lascia prima **Capitale**, poi **Rendimenti**, come fa un prelievo. Lo stesso vale, in ogni vista, per la metà di un trasferimento la cui altra metà è stata eliminata o scollegata.

🔗 **Teoria**: [Capitale versato e P&L totale](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) · [Scomposizione della liquidità](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)

---

## 📉 % — tasso di rendimento

Ogni linea è il rendimento accumulato dall'inizio del periodo selezionato:

| Serie | Cosa mostra |
|--------|--------------|
| **[MWRR cumulativo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Il tuo rendimento personale ponderato per il denaro, incluso il timing dei depositi |
| **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Rendimento puro della strategia degli asset, ignorando quando hai depositato |
| **[ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Rendimento grezzo sul capitale netto investito |

La differenza tra MWRR e TWRR è l'[effetto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md): ciò che il momento dei tuoi depositi ha aggiunto o tolto.

??? info "📉 Giorni senza linea"

    - **MWRR** presenta un'interruzione nei giorni senza MWRR, secondo la stessa regola delle schede MWRR ([MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)): un valore pari a zero o inferiore, prelievi netti che non lasciano capitale investito, o un valore non noto. Dopo che hai venduto tutto e prelevato la liquidità, invece, resta piatto.
      Quando l'ultimo giorno del periodo non ne ha, il [banner di qualità dei dati](../index.md#data-quality-banner) dice *Impossibile calcolare l'MWRR per questo periodo*.
    - **TWRR** presenta un'interruzione nei giorni in cui i tuoi debiti superano ciò che possiedi, secondo la stessa regola della scheda TWRR. Dopo che hai venduto tutto e prelevato la liquidità resta piatto, e i nuovi depositi ripartono da lì. Un periodo senza depositi né prelievi non ha TWRR in nessun giorno, quindi la linea è vuota ([Quando non viene mostrato alcun TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - **ROI** non presenta interruzioni.

---

## 🔎 Le tue transazioni sul grafico {: #operations }

Piccoli segni sulla linea mostrano i giorni in cui hai comprato, venduto o incassato qualcosa: così vedi come andava il portafoglio in quel momento. Compaiono in **Abs**, in **%** e nella **Linea** e nelle **Candele** di P&L.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Linea: i segni tondi di acquisti, dividendi e interessi sulla linea, una voce di legenda per tipo e l'elenco aperto degli acquisti sotto un segno">
     <img class="gallery-img" data-category="dashboard" data-name="growth-operations" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Linea: i segni tondi di acquisti, dividendi e interessi sulla linea, una voce di legenda per tipo e l'elenco aperto degli acquisti sotto un segno">
  </div>
</div>

1. Ferma il mouse su un segno, o toccalo: si apre l'elenco di quelle transazioni, al massimo cinque e poi *e altre N*.
2. Ingrandisci per separare i segni uniti perché i loro giorni sono troppo vicini.
3. Clicca un tipo nella legenda per nascondere o mostrare solo i suoi segni. Il pulsante con le due frecce accanto ad **Abs**, *Transazioni sul grafico*, li nasconde o li mostra tutti.

| Segno | Transazione | All'inizio |
|------|-------------|----------|
| Triangolo in su | Acquisto | Acceso |
| Triangolo in giù | Vendita | Acceso |
| Monete | Dividendo | Acceso |
| Simbolo di percentuale | Interesse | Acceso |
| Regalo | Premio in natura | Acceso |
| Freccia che entra | Deposito | Spento |
| Freccia che esce | Prelievo | Spento |

- **Un segno per tipo e per giorno** — due acquisti dello stesso giorno ne condividono uno; un acquisto e un dividendo stanno uno sopra l'altro.
- **Ogni riga è la transazione come l'hai registrata**, nella sua valuta; l'elenco non ha un totale.
- **Le tue scelte vengono ricordate** in questo browser, per ciascun utente.
- **Nessun segno** per commissioni, imposte, cambi di valuta, trasferimenti e rettifiche.
- **In Proventi** il pulsante è spento: le barre mostrano già lo stesso denaro.

---

## 〰️ Come vengono disegnate le linee {: #line-shape }

Ogni grafico unisce i suoi punti secondo una di tre forme:

- **Segmenti** (l'impostazione predefinita) — una linea retta tra due punti;
- **Gradini** — ogni valore resta fino al successivo;
- **Curva morbida** — una linea morbida che non supera mai in alto o in basso i due punti vicini, quindi non disegna valori mai esistiti.

Scegli la forma nella prima pagina del tour di benvenuto e successivamente in **Impostazioni → Preferenze**. Viene mantenuta con il tuo account e si applica a ogni grafico, in ogni browser da cui accedi; finché non ne scegli una, segue l'impostazione predefinita dell'amministratore. Nelle pagine di dettaglio degli asset e del FX, la riga **Forma della linea** delle impostazioni del grafico dà a quel singolo grafico una forma propria.

La forma cambia solo il modo in cui i punti vengono uniti: il valore di un giorno nel tooltip è sempre quello che il report contiene per quel giorno. Dove un grafico mostra settimane o mesi, i punti non sono gradini, quindi **Gradini** lì disegna segmenti.

---

## 🔗 Correlati

- 💰 **[Schede KPI](../kpi-cards.md)** — Patrimonio netto, P&L periodo, Rendimenti
- 💼 **[NAV / Patrimonio netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capitale versato e P&L totale](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[effetto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Dettagli interni dei grafici](../../../developer/frontend/components/charts/index.md)** — per gli sviluppatori: come sono costruiti questi grafici

---

*[⬅️ Torna alla panoramica della dashboard](../index.md)*
