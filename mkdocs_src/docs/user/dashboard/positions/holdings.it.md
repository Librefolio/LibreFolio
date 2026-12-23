# 📋 Posizioni — ciò che possiedi {: #holdings }

Cosa possiedi alla data finale e come sta andando ogni posizione? Il **Portafoglio** elenca una riga per ogni asset e broker,
a partire dal valore più alto.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-holdings-table" alt="La scheda Posizioni di Portafoglio, vista tabella: una riga per ogni asset e broker con le colonne valore, peso, P&L e rendimento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

In fondo, in corsivo, compaiono le posizioni **vendute interamente nel periodo**. Non hanno valore, peso né
rendimento, ma puoi spuntarle per tracciarne la linea nel [grafico](return-chart.md), e dispongono delle consuete azioni di riga.

---

## 📊 Colonne

| Colonna | Cosa mostra |
|:---|:---|
| **Asset** | L'asset, con l'icona del suo tipo |
| **Δ1** / **Δ1%** | La variazione odierna del P&L latente sulla quantità odierna, in denaro e in % del valore di ieri |
| **P&L latente** / **P&L %** | Il valore corrente meno quanto è costata la posizione aperta, in denaro e in % di quel costo → [Valore contabile](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualizzato** | Rendimento composto annuo dalla prima transazione, redditi e commissioni inclusi → [Rendimento annualizzato netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | I dividendi e gli interessi dell'ultimo anno per unità, rispetto al suo prezzo medio → [Rendimento sul costo](#yield-on-cost-yoc) |
| **Valore** / **Peso** | Quanto vale la posizione e la sua quota del tuo patrimonio netto, liquidità inclusa |
| **Qtà** | Azioni, unità o monete detenute |
| **Prezzo** *(nascosto)* | Il prezzo unitario usato: il prezzo di mercato, oppure il prezzo del tuo ultimo acquisto o della tua ultima vendita quando non c'è una quotazione → [Determinazione del prezzo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **PMC** *(nascosto)* | Prezzo medio di acquisto per unità, ogni acquisto al tasso di cambio della propria data → [Prezzo medio di carico (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Lotto aperto più vecchio** *(nascosto)* | Data di apertura del lotto più vecchio ancora aperto presso questo broker; uno split azionario mantiene le date |
| **Broker** | Il broker che detiene la posizione |

## 👁️ Come leggerlo

- **Il peso include la liquidità**, quindi la somma delle righe è inferiore al 100% quando detieni liquidità. Mostra `—` quando il tuo patrimonio netto
  è zero o inferiore.
- **Il PMC mantiene il tasso di cambio di ogni acquisto**, mentre il valore usa quello della data finale: il P&L latente include
  ciò che il tasso di cambio ha fatto da allora.
- **Δ1 confronta due prezzi a due tassi di cambio**: il prezzo di oggi al tasso di oggi rispetto all'ultimo prezzo di mercato fino a
  ieri al tasso di ieri.
- **Nella Mappa**, i riquadri sono raggruppati per broker e tipo di asset (solo per tipo di asset in [Globale](index.md#global-or-broker)); la dimensione è il valore, il colore il P&L %. Scorri per lo zoom,
  trascina per spostarti e **Reimposta zoom** (↺) mostra di nuovo tutto.

!!! note "Conti imponibili in Canada"

    La tabella delle posizioni mostra il costo di ciascuna posizione per broker. Se detieni lo stesso investimento presso due broker, consulta questo [esempio canadese di costo fiscale aggregato](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/) (in inglese).

!!! example "Δ1 di un fondo quotato in dollari"

    Un fondo quotato in USD non si è mosso oggi, ma il dollaro ha guadagnato l'1% sull'euro. In un portafoglio in euro il suo Δ1% è
    +1%: si è mosso solo il tasso di cambio.

??? info "➖ Celle vuote — quando manca un valore"

    - **`—` in P&L latente, P&L % o PMC**: parte di ciò che hai pagato è sconosciuta (un tasso di cambio mancante a una
      data di acquisto, oppure un trasferimento o una rettifica senza costo di carico), o manca il tasso di cambio della data finale.
      Il [banner di qualità dei dati](../index.md#data-quality-banner) indica cosa correggere.
    - **`—` in Prezzo, con un P&L latente di `0`**: l'asset non ha alcun prezzo, come quando l'hai ricevuto tramite
      una rettifica o un trasferimento, quindi il suo valore è quanto ti è costato.
    - **Δ1** e **Δ1%** richiedono un prezzo di mercato di oggi e uno di ieri o precedente: nel primo giorno del tuo portafoglio
      restano vuoti. **Annualizzato** richiede una posizione abbastanza vecchia perché un tasso annuo abbia senso.

---

## 💸 Rendimento sul costo (YOC) {: #yield-on-cost-yoc }

Quanto reddito ti paga ogni unità, rispetto a quanto è costata? **YOC** confronta i dividendi e gli interessi che ogni
unità ha ricevuto negli **ultimi 365 giorni** con il suo prezzo medio di acquisto.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-yoc" alt="La tabella di Portafoglio con la colonna YOC accanto a Valore: un rendimento per le posizioni che hanno pagato reddito negli ultimi 365 giorni, un trattino per le altre" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "Un rendimento sul costo del 5%"

    Hai acquistato azioni a un prezzo medio di 20,00 €. Nell'ultimo anno ogni azione ha pagato 1,00 € di dividendi: lo YOC è del 5%,
    qualunque sia il prezzo oggi.

- **Un valore per asset e broker**, sull'anno che termina alla data finale: spostare la data di inizio non lo cambia.
- **Lordo, non al netto delle imposte**: le transazioni separate di imposte e commissioni non vengono sottratte.
- **Passa il mouse su un valore** per il reddito per unità, il periodo e i tassi di cambio usati, ogni pagamento al tasso della propria data.
- **Passa il mouse sul titolo YOC** (su un telefono, tieni premuto) per ciò che misura; **Guida ↗** apre la pagina teorica.
- **`0.00%`** significa reddito registrato a zero, o correzioni che lo annullano; un semplice **`-`** significa nessun reddito nell'ultimo anno.

🔗 **Teoria**: [Rendimento sul costo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md)
— le regole esatte e in cosa lo YOC differisce dal rendimento da dividendi o dal CAGR

??? info "🚦 Un trattino con un'icona ⓘ — quando lo YOC non è disponibile"

    LibreFolio non mostra un YOC parziale. Passa il mouse sull'ⓘ ambra per il motivo:

    - meno di un anno di storico presso questo broker e nessun reddito ancora;
    - un pagamento senza unità detenute il giorno prima;
    - uno storico di acquisti, vendite, trasferimenti o split che non quadra;
    - un tasso di cambio mancante o un prezzo medio sconosciuto;
    - correzioni nell'ultimo anno (righe di dividendi o interessi negativi più vecchie) maggiori del reddito stesso.

    Una volta corretto, lo YOC viene calcolato di nuovo.

---

## 🔗 Correlati

- 📉 **[Rendimento delle posizioni](return-chart.md)** — il grafico sotto la tabella
- 📈 **[Periodo](period.md)** — quanto ha guadagnato ogni posizione nel periodo
