# 🔍 Posizioni e analisi

La scheda **Posizioni** mostra ciò che possiedi, quanto ha guadagnato ciascuna posizione nel periodo e, a un clic di
distanza, i lotti dietro ogni posizione. La pagina di ciascun broker ha la stessa scheda, relativa a quel solo broker,
con le stesse impostazioni della tabella.

---

## 🎛️ Scegliere una vista

Sopra la tabella ci sono tre interruttori; sul telefono hanno una riga propria, sotto il titolo.

- **Portafoglio / Periodo**: ciò che possiedi, oppure quanto ha guadagnato ciascuna posizione nel periodo.
- **Globale / Broker** (il globo e la valigetta): una riga per asset, oppure una riga per asset e broker.
- **Tabella / Mappa** (le due icone): una tabella o un grafico.

In una tabella, **l'icona dell'occhio** mostra, nasconde o riordina le colonne, e **Ripristina disposizione** le ripristina. Il
badge **Vedi tutte** apre la pagina degli asset. LibreFolio ricorda le tue scelte su questo dispositivo.

Per approfondire una posizione, apri il suo menu **⋮** in una tabella, oppure fai clic con il tasto destro su di essa in
qualsiasi vista (sul telefono, tieni premuta la sua riga):

- **Analizza Lotti** apre l'[Analisi dei lotti](lots.md) sotto le posizioni;
- **Vedi Asset** apre la pagina dell'asset.

### 🌐 Globale o Broker {: #global-or-broker }

Quando lo stesso asset è presente presso due o più broker, **Broker** (l'impostazione predefinita) mostra una riga per
ciascun broker, mentre **Globale** una sola riga per l'asset. L'interruttore compare solo quando la dashboard mostra due
broker o più.

Una riga **Globale** è la **somma dei suoi broker**: ogni broker mantiene il proprio valore di acquisto, i propri lotti e
le proprie vendite.

- **Quantità, Valore, P&L, Δ1, proventi e costi** vengono sommati.
- **Le percentuali sono calcolate dalle somme**, mai mediate.
- **PMC** è il rapporto tra il costo totale e la quantità totale; **il rendimento sul costo** è il rapporto tra i
  proventi dei broker e il costo totale.
- **La colonna Broker** mostra le icone dei broker che detengono l'asset; passa il mouse su di esse per vederne i nomi.
- **Il grafico Rendimento delle posizioni** traccia una linea per ogni asset.

!!! example "Una percentuale calcolata dalle somme"

    Una posizione è +10 % su 1.000 € presso un broker e −10 % su 9.000 € presso un altro. In **Globale** è **−8 %**
    (−800 € su 10.000 €), non 0 %.

!!! example "Una vendita mantiene il costo del suo broker"

    Compri 10 a 100 € presso un broker e 10 a 200 € presso un altro, poi vendi 5 a 250 € presso il secondo. In
    **Periodo** la vendita realizza +250 €, non i +750 € che darebbe un'unica coda.

!!! note "Conti tassabili in Canada"

    Per le tasse canadesi il costo di un investimento (*adjusted cost base*) è un'unica media su tutti i tuoi conti
    tassabili, qualunque sia il broker. **Globale** mostra quella media solo fino alla prima vendita: da lì in poi ogni
    vendita usa il costo del proprio broker. Dopo la vendita qui sopra, a **Globale** restano 2.000 € per 15 unità; con la
    regola canadese sarebbero 2.250 €.

    LibreFolio non calcola le tue tasse. Vedi la guida ufficiale alle plusvalenze ([inglese](https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4037/capital-gains.html),
    [francese](https://www.canada.ca/fr/agence-revenu/services/formulaires-publications/publications/t4037/gains-capital.html))
    e un [esempio svolto con due broker](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/) (in inglese).

Un trasferimento tra due broker che vedi non sposta nulla fuori dall'asset.

---

## 📋 Posizioni — ciò che possiedi {: #holdings }

Ciò che possiedi alla data finale, come tabella o come mappa.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-holdings" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Tabella" alt="La scheda Posizioni su Portafoglio, vista tabella: una riga per ogni asset e broker con le colonne valore, peso, P&L e rendimento">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Mappa" alt="La scheda Posizioni su Portafoglio, vista mappa">
</div>

Le colonne, il rendimento sul costo e come leggerle: [Posizioni](holdings.md). Il rendimento di ciascuna posizione rispetto
al portafoglio: [Rendimento delle posizioni](return-chart.md).

## 📈 Periodo — quanto ha guadagnato ciascuna posizione {: #performance }

Quanto ha guadagnato ciascuna posizione nel periodo, come tabella o come grafico.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-period" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Tabella" alt="La scheda Posizioni su Periodo, vista tabella: una riga per ogni posizione del periodo con il suo P&L periodo suddiviso in variazione non realizzata, vendite, proventi e commissioni">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Mappa" alt="La scheda Posizioni su Periodo, vista mappa">
</div>

Le colonne, e ciò che non appartiene a nessuna posizione: [Periodo](period.md).

## 🔬 Analisi dei lotti (FIFO / LIFO) {: #fifo-lots-analysis }

I lotti dietro una posizione, in FIFO o LIFO.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-panel" alt="Il pannello Analisi dei lotti di un asset: i suoi avvisi compressi in alto, il grafico Costo medio / Prezzo di mercato con una bolla per lotto e, sotto, le barre Durata e custodia dei lotti" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Come aprirla e scegliere il metodo: [Analisi dei lotti](lots.md); cosa mostra ciascuno dei suoi
[cinque blocchi](lot-blocks.md).

---

## 🔗 Correlati

- 💰 **[Schede KPI](../kpi-cards.md)** — gli stessi risultati per l'intero portafoglio
- 💸 **[Transazioni](../../transactions/index.md)** — la scheda **Transazioni** della dashboard elenca le operazioni
  dell'intervallo e dei broker selezionati
- 🛠️ **[Dettagli tecnici](../../../developer/frontend/pages/index.md#dashboard)** — per gli sviluppatori: come funzionano
  internamente la scheda Posizioni e il pannello dei lotti

---

*[⬅️ Torna alla Panoramica della dashboard](../index.md)*
