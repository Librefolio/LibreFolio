# 🧪 Scheda Correlazione

La scheda **Correlazione** della [pagina Asset](../index.md) pone le stesse domande su una **selezione di asset** che hai messo insieme — asset che possiedi, asset che osservi soltanto o le posizioni presso un broker. Aprila da **Asset** nella barra laterale, quindi dalla scheda **Correlazione** nella barra degli strumenti. Una selezione non ha pesi, quindi la scheda mostra percentuali e rapporti, mai importi monetari: per i tuoi soldi, vedi la [scheda Rischio](../../dashboard/risk/index.md) della dashboard.

Ogni blocco qui sotto segue lo stesso schema: a cosa risponde, uno screenshot, i suoi strumenti e come leggerli.

- 🧺 **[Costruire la selezione](#building-the-selection)** — quali asset vengono confrontati
- 🕸️ **[Correlazione](matrix.md){: #correlation }** — quali di essi si muovono insieme
- 📉 **[Quanto ha perso ciascuno di questi?](hurt.md){: #how-much-did-each-hurt }** — le perdite di ciascuno
- 📈 **[Come si è mosso ciascuno?](move.md){: #how-did-each-move }** — i momenti migliori di ciascuno e com'erano le sue giornate
- ⚖️ **[Quanto ha pagato ciascuno di questi per il suo rischio?](paid.md){: #what-did-each-pay }**<span id="choosing-the-benchmark"></span> — rischio contro rendimento
- ⏮️ **[E se…?](what-if.md){: #what-if }** — un episodio passato, riprodotto
- 🚩 **[Avvisi e dati mancanti](#each-section-speaks-for-itself)** — cosa mancava ai dati

---

## 🧺 Costruire la selezione {: #building-the-selection }

La scheda in alto risponde a *quali asset vengono confrontati?* Ogni chip è un asset selezionato, e la scheda ricorda la tua selezione in questo browser.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-asset-picker" alt="Il pannello + aperto sopra la scheda della selezione: ricerca, filtri Tipo e Valuta, due asset spuntati con Aggiungi 2 e, in sola lettura, gli asset che non possono essere analizzati nel periodo, ciascuno con il suo motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Verifica di idoneità** — se un asset ha abbastanza prezzi nel periodo per essere analizzato → [Qualità dei dati](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Come leggerlo**

- **Aggiungi asset con il +**, rimuovine uno con la sua **×**, oppure cambiane molti in una sola volta con **Seleziona tutti**, **Deseleziona tutti**, **Inverti** e **I miei asset** — fino a **100 asset**.
- **I miei asset** apre un menu: **Tutti i miei**, oppure un singolo broker sotto **Per broker**. La tua scelta sostituisce la selezione con gli asset detenuti nell'ultimo giorno del periodo.
- **Il contatore** — *3 nell'analisi, su 42 analizzabili* — conta gli asset selezionati che vengono analizzati, rispetto a tutti quelli che potrebbero esserlo nel periodo impostato nella barra degli strumenti.
- **Un chip tratteggiato** non può essere analizzato in questo periodo: resta selezionato, ma fuori dai risultati. **Un chip ambra** viene analizzato, con un avviso. Passa il mouse o tocca un chip per leggere il motivo.
- **Se il periodo lascia alcuni asset senza prezzi**, una fascia ambra offre **Usa il periodo in cui tutti hanno prezzi**, che sposta le date della pagina per includerli tutti.

---

## 🚩 Avvisi e dati mancanti {: #each-section-speaks-for-itself }

Quando qualcosa non va nei dati, la scheda lo dice una volta sola, subito sotto la scheda della selezione, e indica i risultati che ne sono colpiti.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Inizio della scheda Correlazione: il banner di qualità dei dati, ripiegato, l'avviso Alcuni risultati sono parziali con i suoi badge Misurazioni interessate e il banner ambra della sezione Correlazione Non disponibile per i dati selezionati" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Qualità dei dati** — prezzi e tassi di cambio mancanti o obsoleti, e i risultati che rendono parziali → [Qualità dei dati](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Come leggerlo**

- **Il banner di qualità dei dati** elenca cosa correggere, ogni problema con la sua azione, come **Sincronizza prezzi** o **Sincronizza tassi**. Cliccalo per aprire l'elenco.
- **Una coppia di valute senza un percorso di cambio** ha il proprio pulsante in quel banner, uno per coppia (tooltip **Aggiungi coppia FX**): apre la finestra **Aggiungi nuova coppia di valute** proprio lì, già compilata con quella coppia, e l'analisi si ricalcola da sola una volta salvata la coppia e scaricati i suoi tassi → [Aggiungere una coppia di valute](../../fx/add-pair.md)
- **L'avviso sotto** indica i risultati **parziali** e la loro causa. Un risultato parziale mostra comunque i suoi valori: leggili tenendo presente quella causa.
- **Il banner ambra di una sezione** significa che un risultato non è arrivato affatto, spesso perché il periodo è troppo breve: scegline uno più lungo, o sincronizza i prezzi.
- **E se…?** segnala i propri problemi all'interno della sua sezione.

---

## 🔎 Buono a sapersi {: #reading-the-numbers }

- **Un unico periodo per tutti gli asset.** Ogni valore copre gli stessi giorni per ogni asset selezionato, così le righe sono confrontabili. Un asset con una storia più breve accorcia quel periodo per tutti e i loro valori cambiano: è previsto → [Qualità dei dati](../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Un'unica valuta.** I rendimenti sono misurati nella tua **Valuta predefinita**, impostata nelle [Preferenze](../../settings/preferences.md) (quella predefinita dell'istanza se non ne hai mai scelta una), movimenti dei tassi di cambio inclusi.
- **Un trattino non è uno zero.** Non è stato possibile misurare il valore per quell'asset in questo periodo; passaci sopra il mouse o toccalo per leggere il motivo.
- **Il tasso privo di rischio**, accanto a **Confronta con**, è ciò che potresti guadagnare senza assumere rischio: 0% finché non lo imposti, applicato quando premi Invio o lasci il campo. Sharpe e Sortino contano il rendimento al di sopra di esso; **Guadagni / perdite** e la semi-deviazione contano a partire da esso, e le loro frasi indicano il tasso usato. È un unico valore per ogni pagina di rischio. La ⓘ accanto suggerisce dove leggerne uno: il rendimento più recente di un titolo di Stato a breve termine → [Indice di Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Un'altra pagina, un altro valore.** Un'altra pagina o un'altra selezione misura su giorni diversi: confronta i valori solo quando coprono lo stesso periodo.

---

## 🔗 Correlati {: #related }

- 📋 **[Elenco asset](../index.md)** — la scheda Asset, la sua barra degli strumenti e il suo intervallo di date
- 🛡️ **[Scheda Rischio della dashboard](../../dashboard/risk/index.md)** — le stesse domande, per il tuo portafoglio
- 📊 **[Metriche di rischio](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoria dietro ogni sezione di questa scheda
- 🛠️ **[Dettagli tecnici](../../../developer/frontend/components/features/risk-lab/index.md)** — per gli sviluppatori: come funziona questa scheda al suo interno
