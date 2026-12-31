# 📈 Periodo — quanto ha guadagnato ogni posizione {: #performance }

Quali posizioni hanno guadagnato o perso denaro nel periodo, e come? **Periodo** elenca ogni posizione del periodo, aperta o
chiusa nel frattempo, con le variazioni maggiori per prime. LibreFolio lo calcola la prima volta che lo apri, quindi può volerci un momento.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="La scheda Posizioni in Periodo, visualizzazione tabella: una riga per ogni posizione del periodo con il relativo P&L periodo suddiviso in variazione non realizzata, vendite, proventi e commissioni" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Colonne

- **P&L periodo**, ripartito, come nella [scheda P&L periodo](../kpi-cards.md#card-1-period-pl), in **Variazione non realizzata**,
  **Vendite**, **Proventi** e **Costi** →
  [P&L periodo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Annualizzato**: il risultato del periodo espresso come tasso annuo, rapportato al tempo di detenzione della posizione nel periodo →
  [Rendimento netto annualizzato](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** per le posizioni aperte e, nascosti inizialmente, **Valore iniziale**, **Valore finale**, **Lotto aperto più vecchio** e
  **Stato**

!!! example "Una posizione detenuta per tutto il periodo"

    Una posizione che valeva 1.000 € all'inizio vale 1.080 € alla fine e ha pagato 20 € di dividendi. Il suo P&L periodo
    è +100 €: **Variazione non realizzata** +80 €, **Proventi** +20 €.

## 👁️ Come leggerlo {: #how-to-read-it }

- Le **posizioni chiuse** sono in corsivo, oppure riportano un badge **Chiusa** nel grafico. Per elencare un solo tipo, mostra
  **Stato** e usalo come filtro.
- Il **P&L periodo di una posizione** può differire dal suo guadagno complessivo: conta solo il periodo.
- **Valore iniziale** e **Valore finale** sono calcolati come il **Valore** in **Portafoglio**, quindi le righe, sommate agli
  **Altri effetti del Periodo**, coincidono con il totale della [scheda P&L periodo](../kpi-cards.md#card-1-period-pl).
- **Un `—` in Variazione non realizzata** significa che non è stato possibile calcolare un valore, ad esempio perché manca un tasso di cambio o un valore di acquisto:
  non significa che sia zero.
- **I titoli trasferiti tra due dei tuoi broker** dividono il risultato: il broker di origine conserva il risultato prodotto fino
  al loro arrivo, quello di destinazione quello prodotto dopo. Il totale non cambia.
- **Le percentuali**, nella Mappa e in **Annualizzato**, sono sul valore iniziale più tutto ciò che è entrato nella posizione
  durante il periodo. Una vendita non toglie nulla, e un acquisto conta allo stesso modo il primo giorno o l'ultimo.
- **Nella Mappa**, i guadagni si impilano a destra dello zero e le perdite a sinistra, con il risultato netto che chiude la riga.

??? info "`—` in Annualizzato"

    Una posizione chiusa nel periodo dopo meno di 30 giorni di detenzione mostra `—`: troppo poco perché un tasso annuo
    abbia significato.

---

## 🧩 Altri effetti del Periodo

Ciò che non appartiene a nessuna posizione riceve righe proprie:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="La tabella degli Altri effetti del Periodo sotto l'elenco del Periodo: l'effetto cambio sulla liquidità di due broker, ciascuna voce con la propria categoria e il P&L periodo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Riga | Cosa contiene |
|---|---|
| **Reddito non allocato** / **Costi non allocati** | Proventi e costi registrati senza un asset |
| **Effetto cambio sulla liquidità** | L'effetto dei tassi di cambio sulla liquidità che detieni in un'altra valuta, una riga per ogni broker la cui liquidità è stata movimentata dai tassi di cambio |
| **Trasferimenti al valore di mercato** | Quando consideri solo alcuni broker: il guadagno dei titoli trasferiti da o verso un broker esterno alla tua selezione, maturato prima del loro passaggio ([Trasferimenti al valore di mercato](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value)) |
| **Altro / residuo di riconciliazione** | Ciò che rimane (sotto) |

??? info "Cosa entra nel residuo di riconciliazione"

    - Un cambio valuta con un costo.
    - La variazione dovuta al cambio sulla liquidità in transito tra due dei tuoi broker.
    - Titoli in transito tra di essi nel primo o nell'ultimo giorno del periodo.
    - Una vendita esclusa da **Vendite** perché manca un tasso di cambio o un valore di acquisto.
    - Il valore di acquisto di un minuscolo residuo, pari o inferiore a 0,00001 unità, che una vendita di quasi tutte le unità può lasciare.

    → [Effetto cambio sulla liquidità](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#fx-on-cash)

??? tip "🙈 Nascondi importi — cosa mostra ancora il grafico"

    Con **Nascondi importi** attivo (il pulsante a forma di occhio nella barra superiore), gli importi e l'asse del grafico diventano `•••`, come in
    `+€•••`. Segni, valute, percentuali, lunghezze delle barre e colori restano, quindi vedi comunque chi ha guadagnato o perso. Vedi
    [Modalità privacy](../../settings/preferences.md#privacy-mode).

---

## 🔗 Correlati

- 📋 **[Posizioni](holdings.md)** — ciò che possiedi alla data finale
- 💰 **[Schede KPI](../kpi-cards.md)** — il P&L periodo dell'intero portafoglio
