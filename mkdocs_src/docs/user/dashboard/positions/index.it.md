# 🔍 Posizioni e analisi

La scheda **Posizioni** mostra ciò che detieni, quanto ha guadagnato ciascuna posizione nel periodo e, a un clic di distanza, i lotti dietro ogni posizione, in FIFO o LIFO. La pagina di ciascun broker ha la stessa scheda per quel solo broker, con le stesse impostazioni della tabella.

- 📋 **[Posizioni](holdings.md)** — ciò che possiedi alla data finale
- 📈 **[Periodo](period.md)** — quanto ha guadagnato ciascuna posizione nel periodo
- 🔬 **[Analisi lotti](lots.md)** — i lotti dietro una posizione, in FIFO o LIFO

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-views" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Portafoglio (Tabella)" alt="Vista tabella del portafoglio">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Portafoglio (Mappa / Treemap)" alt="Vista mappa del portafoglio">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Periodo (Tabella)" alt="Vista tabella del periodo">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Periodo (Mappa / Grafico)" alt="Vista mappa del periodo">
</div>

---

## 🎛️ Scelta di una vista

- **[Portafoglio](holdings.md) / [Periodo](period.md)** passa tra ciò che possiedi e quanto ha guadagnato ciascuna posizione; **[Globale / Broker](#global-or-broker)** (il globo e la valigetta) tra una riga per asset e una riga per asset e broker; **Tabella / Mappa** (le due icone) tra una tabella e un grafico. Su smartphone i tre controlli stanno su una riga propria, sotto il titolo.
- **L'icona a forma di occhio** (in Tabella) mostra, nasconde o riordina le colonne; **Reimposta layout** le ripristina. Il badge **Vedi tutto** apre la pagina Asset.
- **Per approfondire una posizione**, apri il suo menu **⋮** in una tabella oppure fai clic con il tasto destro in qualsiasi vista (su smartphone, tieni premuta la riga in una tabella): **Analizza lotti** apre l'[Analisi lotti](lots.md) sotto le posizioni (nella Dashboard come nella pagina di un broker), **Visualizza asset** apre la pagina dell'asset.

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

Ciò che possiedi alla data finale, con il rendimento sul costo: [Posizioni — ciò che possiedi](holdings.md). Il rendimento di ogni posizione rispetto al portafoglio: [Rendimento delle posizioni](return-chart.md).

## 📈 Periodo — quanto ha guadagnato ciascuna posizione {: #performance }

Quanto ha guadagnato ciascuna posizione nel periodo: [Periodo — quanto ha guadagnato ciascuna posizione](period.md).

## 🔬 Analisi lotti (FIFO / LIFO) {: #fifo-lots-analysis }

I lotti dietro una posizione, in FIFO o LIFO: [Analisi lotti (FIFO / LIFO)](lots.md), e [i suoi cinque blocchi](lot-blocks.md).

## 🔗 Correlati

- 💰 **[Schede KPI](../kpi-cards.md)** — gli stessi risultati per l'intero portafoglio
- 💸 **[Transazioni](../../transactions/index.md)** — la scheda **Transazioni** della Dashboard elenca le operazioni dell'intervallo e dei broker selezionati
- 🛠️ **[Dettagli tecnici](../../../developer/frontend/pages/index.md#dashboard)** — per gli sviluppatori: come funzionano internamente la scheda Posizioni e il pannello dei lotti

---

*[⬅️ Torna alla Panoramica della Dashboard](../index.md)*
