# 📊 Grafici

Sotto le schede KPI, il grafico **Crescita del portafoglio** e il pannello **Allocazione degli asset** mostrano dove è stato il tuo portafoglio e di cosa è composto. Entrambi seguono l'intervallo temporale e il filtro broker della dashboard, e la pagina di un broker li mostra solo per quel broker.

## 📈 Crescita del portafoglio {: #portfolio-growth-chart }

Come è cresciuto il portafoglio, in denaro (**Abs**) o come tasso di rendimento (**%**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Modalità assoluta" alt="Grafico della crescita — Modalità assoluta">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Grafico della crescita — Modalità assoluta: le aree Valore di acquisto, Rendimenti e Capitale, la linea del Valore netto e la linea tratteggiata del Capitale versato">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Modalità percentuale" alt="Grafico della crescita — Modalità percentuale">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Grafico della crescita — Modalità percentuale: le linee MWRR, TWRR e ROI da 0 % all'inizio del periodo">
  </div>
</div>

Cosa significa ogni area e ogni linea, e come vengono disegnate le linee: [Grafico della crescita](growth.md).

## 💰 P&L — il denaro che hai guadagnato {: #pnl-mode }

La terza vista dello stesso grafico: il denaro che il portafoglio ha guadagnato, come linea, come candele o come barre del denaro che si è mosso.

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-pnl" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="Linea" alt="Modalità P&L, vista Linea">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Linea: la linea del P&L totale in verde, la linea grigia tratteggiata al P&L del primo giorno visibile e una linea tratteggiata per ciascun broker">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Candele" alt="Modalità P&L, vista Candele">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Candele a 3D: le candele sintetiche di P&L, i pulsanti di larghezza da 3D a 6M nell'angolo in alto a destra del grafico, le etichette dei periodi sull'asse e la didascalia Sintetico sotto il grafico">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Proventi" alt="Modalità P&L, vista Proventi">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Proventi a 1M: gruppi mensili di barre per Interessi, Commissioni e imposte sotto zero, Deposito e Valore di acquisto">
  </div>
</div>

Quando usare ogni vista, e cosa una candela può e non può dire: [Vista P&L](pnl.md).

## 🥧 Pannello di allocazione {: #allocation-panel }

Di cosa è fatto il portafoglio, per tipo, settore, area o asset, oggi (**Now**) e nel tempo (**History**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active alloc-crop-container" data-title="Tipo (Attuale)" alt="Allocazione per Tipo — Attuale">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-now" alt="Allocazione per Tipo — Attuale">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Settore (Attuale)" alt="Allocazione per Settore — Attuale">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-now" alt="Allocazione per Settore — Attuale">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Area (Attuale)" alt="Allocazione per Area geografica — Attuale">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-now" alt="Allocazione per Area geografica — Attuale">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Tipo (Storico)" alt="Storico dell'allocazione per Tipo">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-history" alt="Storico dell'allocazione per Tipo">
  </div>
</div>

Le quattro dimensioni, i due anelli per tipo e come viene conteggiata la liquidità: [Pannello di allocazione](allocation-panel.md).

---

## 🔗 Correlati

- 💰 **[Schede KPI](../kpi-cards.md)** — Patrimonio netto, P&L periodo, Rendimenti
- 💼 **[NAV / Patrimonio netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capitale versato e P&L totale](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[effetto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Dettagli interni dei grafici](../../../developer/frontend/components/charts/index.md)** — per gli sviluppatori: come sono costruiti questi grafici

---

*[⬅️ Torna alla panoramica della dashboard](../index.md)*
