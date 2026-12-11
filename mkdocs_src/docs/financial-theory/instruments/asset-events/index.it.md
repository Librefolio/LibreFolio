# 📅 Eventi degli asset

Gli eventi degli asset rappresentano **operazioni societarie o occorrenze finanziarie programmate** che influenzano un asset a livello globale — indipendentemente dal portafoglio di un singolo investitore. Sono distinti dalle [transazioni](../transaction-types/index.md), che tracciano ciò che accade a livello di portafoglio (ad es., l'acquisto o la vendita di azioni da parte di un utente).

Comprendere gli eventi degli asset è essenziale per un'analisi accurata dei prezzi, per il calcolo del rendimento totale e per l'interpretazione dei grafici storici.

---

## 📊 Panoramica dei tipi di evento

| Tipo | Emoji | Impatto sul prezzo | Asset tipici | Dettagli |
|------|-------|----------------|----------------|---------|
| **Dividendo** | 💰 | Il prezzo scende dell'importo del dividendo (data ex) | Azioni, ETF | [📖](dividend.md) |
| **Interesse** | 📈 | La maturazione riduce il rendimento residuo | Obbligazioni, Prestiti, Titoli a reddito fisso | [📖](interest.md) |
| **Split** | ✂️ | Il prezzo si divide, la quantità si moltiplica | Azioni, ETF | [📖](split.md) |
| **Rettifica prezzo** | 📊 | Variazione algebrica (+/−) del fair value | Obbligazioni, Asset illiquidi | [📖](price-adjustment.md) |
| **Liquidazione a scadenza** | 🏁 | Rimborso finale del capitale, nessuna ulteriore valorizzazione | Obbligazioni, Depositi a termine | [📖](maturity-settlement.md) |

---

## 🔄 Eventi vs transazioni

| Concetto | Eventi | Transazioni |
|---------|--------|-------------|
| **Ambito** | Globale — influenza l'asset stesso | Personale — influenza il portafoglio di un utente |
| **Esempio** | "Apple ha dichiarato un dividendo di $0.25 il 2024-05-10" | "Ho ricevuto $12.50 dalle mie 50 azioni AAPL" |
| **Effetto sul grafico** | Indicatore sul grafico dei prezzi | Non visibile sul grafico dei prezzi |
| **Chi li crea** | Provider (automatico) o utente (manuale) | Importazione dai report del broker (BRIM) |

---

## ⚙️ Origini degli eventi

### 🤖 Generati dal provider (automatici)

Alcuni provider producono eventi durante la sincronizzazione dei dati:

- **Investimento programmato**: genera eventi `INTEREST` e `MATURITY_SETTLEMENT` dal piano interessi configurato (`PRICE_ADJUSTMENT` resta un evento manuale: il plugin lo legge solo nel valore corrente)
- **Yahoo Finance**: può produrre eventi `DIVIDEND` dai dati storici ed eventi `SPLIT` dai rapporti di split
- **justETF**: produce eventi `DIVIDEND` dai dati del grafico (storico delle distribuzioni dell'ETF)

Gli eventi generati dal provider hanno un `provider_assignment_id` e vengono aggiornati automaticamente durante la sincronizzazione: le righe memorizzate dello stesso asset e della stessa assegnazione del provider vengono abbinate in base a `date + type` e aggiornate, aggiunte o eliminate (quando il provider ne invia meno) per corrispondere all'elenco in arrivo. Non esiste un vincolo di unicità su `asset_id + date + type`, quindi un evento manuale e uno automatico possono coesistere sulla stessa data e con lo stesso tipo.

### ✏️ Creati dall'utente (manuali)

Gli eventi possono essere aggiunti manualmente tramite l'**editor dati** o l'**Importazione CSV**. Gli eventi manuali non hanno `provider_assignment_id` e non vengono mai eliminati automaticamente durante la sincronizzazione.

---

## 📈 Indicatori degli eventi sul grafico

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Grafico di dettaglio dell'asset con gli indicatori degli eventi">
</div>

Gli eventi appaiono come **indicatori colorati** sul grafico interattivo dei prezzi. Ogni tipo di evento ha un colore e una forma distinti: rombo per l'Interesse, triangolo per il Dividendo, rettangolo per la rettifica prezzo, rettangolo arrotondato per la Liquidazione a scadenza, freccia per lo Split. Passa il mouse su un indicatore per vedere tutti i dettagli (data, tipo, valore, valuta, note).

Facendo doppio clic su un indicatore di evento mentre l'editor dati è aperto, **si scorre direttamente fino alla riga di quell'evento** nella scheda Eventi.

---

## 🔗 Correlati

- 📈 **[Grafico interattivo](../../../user/assets/detail/chart.md)** — Indicatori degli eventi sul grafico
- ✏️ **[editor dati](../../../user/assets/detail/data-editor.md)** — Gestione manuale degli eventi
- 💸 **[Tipi di transazione](../transaction-types/index.md)** — Operazioni a livello di portafoglio
