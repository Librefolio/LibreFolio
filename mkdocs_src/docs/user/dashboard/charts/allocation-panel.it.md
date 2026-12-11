# 🥧 Pannello di allocazione {: #allocation-panel }

Il pannello **Allocazione degli asset** mostra come è suddiviso il tuo portafoglio, oggi e nel tempo. Scegli una dimensione con i pulsanti **Tipo**, **Settore**, **Area** e **Asset**, ciascuno con la sua icona (la stessa della [scheda Allocazione](../allocation.md#dimensions-and-views)): quando la scheda è troppo stretta per i nomi, restano solo le icone, e posandosi su una di esse, o con una pressione prolungata, ne appare il nome. Scegli una vista con i due pulsanti nell'angolo in alto a destra: la torta per **Ora**, il grafico ad area per **Storico**.

<div class="lf-screenshot-carousel" data-carousel="carousel-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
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
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Settore (Storico)" alt="Storico dell'allocazione per Settore">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-history" alt="Storico dell'allocazione per Settore">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Area (Storico)" alt="Storico dell'allocazione per Area geografica">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-history" alt="Storico dell'allocazione per Area geografica">
  </div>
</div>

## 🗂️ Quattro dimensioni

| Dimensione | Cosa mostra |
|-----|--------------|
| **Tipo** | Cos'è ogni posizione — il suo [tipo di asset](../../../financial-theory/instruments/asset-types/index.md), come Azione, ETF, Obbligazione, Fondo o Cripto — più **Liquidità** per la tua liquidità. I sottotipi sono conteggiati con la loro [famiglia](../../../financial-theory/instruments/asset-types/index.md#families-and-subtypes), come un **ETF azionario** insieme agli altri tuoi ETF. |
| **Settore** | Settore industriale: 💻 Tecnologia, 🏦 Finanziari, 💊 Sanità, ecc. |
| **Area** | Dove sono investiti i tuoi asset, paese per paese, secondo la distribuzione geografica di ciascun asset |
| **Asset** | Quanto pesa ogni singolo asset: una fetta per asset, con **Liquidità** per la tua liquidità. Vedi [Asset](#allocation-by-asset). |

## 🕰️ Ora e Storico

- **Ora** — l'allocazione nell'ultimo giorno dell'intervallo selezionato: un donut per **Tipo**, **Settore** e **Asset**, una mappa mondiale per **Area**. Passa il mouse su una fetta o un paese per vederne percentuale e importo; per tipo, il tooltip mostra anche il tipo di asset come badge (Liquidità, la tua liquidità, non ne ha). Per tipo, il donut può avere [due anelli](#allocation-type-rings).
- **Storico** — un grafico ad area in pila al 100% di come l'allocazione è cambiata nel tempo, utile per vedere il ribilanciamento. Per tipo, ogni famiglia è un'area; passando il mouse su una data vengono elencati i suoi sottotipi, come *ETF generico* e *ETF azionario*.

Il pannello ricorda la vista e la scheda in questo browser, per ciascun utente, e le condivide con le pagine dei broker.

Per esaminare solo una parte del tuo portafoglio, con filtri, una tabella e una matrice classi per dimensione, fai clic sul badge **Analizza** a destra del pannello: chiude la riga delle schede quando il pannello è abbastanza largo, altrimenti si trova prima dei pulsanti della vista. Apre la [scheda Allocazione](../allocation.md).

## 🧩 Asset {: #allocation-by-asset }

Quali singoli asset pesano di più? **Asset** suddivide il portafoglio asset per asset anziché per categoria.

- **Ora** — una torta con il peso di ogni asset nell'ultimo giorno dell'intervallo selezionato. Ogni fetta mostra l'icona del suo asset — quella propria, o quella del suo tipo quando non ne ha una o non può essere caricata; la liquidità mostra quella di Liquidità. Non c'è legenda: passa il mouse su una fetta per leggere il tipo di asset, come badge, poi il nome, la quota e l'importo.
- **Storico** — come è cambiata nel tempo la distribuzione per asset. **Le posizioni chiuse sono incluse**, quindi un asset che hai venduto compare ancora nei giorni in cui lo detenevi.
- **I colori** seguono il peso di oggi: l'asset più pesante riceve il primo colore, poi gli altri per peso, quindi gli asset chiusi, a partire dal più recentemente chiuso. La torta, lo storico e le linee di [Rendimento delle posizioni](../positions/return-chart.md) usano lo stesso colore per lo stesso asset.

## 🍩 Due anelli per tipo {: #allocation-type-rings }

Non appena detieni un asset con un sottotipo, come un **ETF azionario** o il **Crowdfunding immobiliare**, il donut **Ora** di **Tipo** disegna due anelli:

- **Anello interno** — una fetta per famiglia, con la sua icona dove c'è spazio: tutti i tuoi ETF (l'**ETF** generico e ogni sottotipo) insieme, **Crowdfund** con il **Crowdfunding immobiliare**, e ogni altro tipo, **Liquidità** inclusa, separato. Queste sono le famiglie che il [menu Tipo](../../assets/create-edit/index.md#choosing-the-asset-type) dell'asset raggruppa.
- **Anello esterno** — più sottile e distanziato, suddivide ogni famiglia che contiene un sottotipo nei suoi membri, in sfumature del colore della famiglia, con didascalia dove c'è spazio. Il membro generico recita *ETF generico* o *Crowdfund generico*.
- **Passa il mouse** su una fetta per quota e importo; sull'anello esterno, un'ultima riga che inizia con **↳** indica la quota dell'intera famiglia.
- **La legenda** elenca solo le famiglie: facendo clic su una si nascondono le sue fette su entrambi gli anelli.

Senza alcun sottotipo, il donut mantiene un solo anello.

## 💵 La liquidità come voce Liquidità

La tua liquidità è la fetta **Liquidità** di **Tipo**, **Settore** e **Asset**; la mappa **Area** la esclude, poiché la liquidità non appartiene a nessun paese. Con il filtro broker attivo, il pannello mostra solo gli asset e la liquidità dei broker selezionati.

## ➖ Liquidità negativa {: #allocation-negative-cash }

La percentuale di ogni fetta è il suo importo diviso per la somma di tutte le fette, liquidità inclusa, quindi una liquidità negativa cambia le quote:

- **Liquidità sotto zero, asset sopra** — per esempio 1.500 € di azioni con liquidità a −500 € su uno scoperto: le fette si sommano a 1.000 €, quindi **Liquidità** segna −50% e le azioni 150%. Le percentuali si sommano comunque a 100%.
- **Niente da ripartire** — quando le fette si sommano a zero o meno, nessuna fetta ha una percentuale: 500 € di azioni acquistate con uno scoperto di −500 €, oppure un portafoglio che hai svuotato, la cui unica fetta è **Liquidità** a zero. Ogni fetta mostra `—` invece di una percentuale e mantiene il suo importo, e il grafico non ha nulla da disegnare e lo dice. In **Storico**, anche un giorno in cui le fette si sommano a zero o meno non ha percentuali.
- **Un minuscolo residuo** di 0,00001 unità o meno, che una vendita di quasi tutte le unità può lasciare, non è una posizione: non ha una fetta.

---

## 🔗 Correlati

- 💰 **[Schede KPI](../kpi-cards.md)** — Patrimonio netto, P&L periodo, Rendimenti
- 💼 **[NAV / Patrimonio netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capitale versato e P&L totale](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[effetto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Dettagli interni dei grafici](../../../developer/frontend/components/charts/index.md)** — per gli sviluppatori: come sono costruiti questi grafici

---

*[⬅️ Torna alla panoramica della dashboard](../index.md)*
