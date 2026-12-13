# 🧪 Scheda Correlazione

La scheda **Correlazione** della [pagina Asset](../index.md) pone le domande della scheda Rischio a una **selezione di asset** che hai messo insieme — asset che possiedi, asset che osservi soltanto o le posizioni presso un broker.

Aprila da **Asset** nella barra laterale, quindi dalla scheda **Correlazione** nella barra degli strumenti. Una selezione non ha pesi, quindi la scheda mostra percentuali e rapporti, mai importi monetari: per i tuoi soldi, vedi la [scheda Rischio](../../dashboard/risk/index.md) della dashboard.

Ogni domanda qui sotto ha una pagina propria, con i suoi strumenti e come leggerli.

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

## 🕸️ Correlazione {: #correlation }

Quali asset selezionati si muovono insieme.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sezione Correlazione con cinque asset: la matrice triangolare con la sua legenda, i cinque pulsanti di ordinamento e i badge di tipo, settore e regione; La lista Le più simili accosta RE Loan Roma a RE Loan Milano a 0,94, quasi identici, e la lista Quelle che compensano è vuota" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La matrice, i suoi pulsanti di ordinamento e i due elenchi di coppie: [Correlazione](matrix.md)

---

## 📉 Quanto ha perso ciascuno di questi? {: #how-much-did-each-hurt }

Le perdite di ciascun asset, affiancate.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="La tabella Quanto ha perso ciascuno di questi?: una riga per asset con Giornata brutta, Mese brutto, Peggior calo e quanto è durato, Sotto il picco ora e Risalita al picco" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le colonne e come leggerle: [Quanto ha perso ciascuno di questi?](hurt.md)

---

## 📈 Come si è mosso ciascuno? {: #how-did-each-move }

I momenti migliori di ciascun asset e com'erano le sue giornate.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="La tabella Come si è mosso ciascuno?: una riga per asset con Giornata migliore, Migliori 30 giorni e Rialzo maggiore con le loro date, Guadagni / perdite, Giornate positive e Semi-dev." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le colonne e come leggerle: [Come si è mosso ciascuno?](move.md)

---

## ⚖️ Quanto ha pagato ciascuno di questi per il suo rischio? {: #what-did-each-pay }

Rischio contro rendimento, asset per asset e rispetto a un benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Quanto ha pagato ciascuno di questi per il suo rischio? con S&P 500 come benchmark: la sua riga colorata che apre la tabella, la riga del periodo e il grafico con i cerchi degli asset, il rombo del benchmark e la linea tratteggiata" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La tabella, il grafico e la [scelta del benchmark](paid.md#choosing-the-benchmark){: #choosing-the-benchmark }: [Quanto ha pagato ciascuno di questi per il suo rischio?](paid.md)

---

## ⏮️ E se…? {: #what-if }

Un episodio passato, riprodotto su ciascun asset.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="E se…? dopo Esegui replay: il riquadro degli asset esclusi, raggruppati per motivo, con il pulsante che riproduce il periodo più breve, sopra la tabella con Rendimento ed Effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Scegliere l'episodio e leggere il risultato: [E se…?](what-if.md)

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
- **Una coppia di valute senza un percorso di cambio** ha il proprio pulsante **Aggiungi coppia FX** in quel banner, come nella [scheda Rischio](../../dashboard/risk/index.md#notices); l'analisi si ricalcola da sola una volta scaricati i tassi della coppia.
- **L'avviso sotto** indica i risultati **parziali** e la loro causa. Un risultato parziale mostra comunque i suoi valori: leggili tenendo presente quella causa.
- **Il banner ambra di una sezione** significa che un risultato non è arrivato affatto, spesso perché il periodo è troppo breve: scegline uno più lungo, o sincronizza i prezzi.
- **E se…?** segnala i propri problemi all'interno della sua sezione.

---

## 🔎 Buono a sapersi {: #reading-the-numbers }

- **Un unico periodo per tutti gli asset.** Ogni valore copre gli stessi giorni per ogni asset selezionato, così le righe sono confrontabili. Un asset con una storia più breve accorcia quel periodo per tutti e i loro valori cambiano: è previsto → [Qualità dei dati](../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Un'unica valuta.** I rendimenti sono misurati nella tua **Valuta predefinita**, impostata nelle [Preferenze](../../settings/preferences.md) (quella predefinita dell'istanza se non ne hai mai scelta una), movimenti dei tassi di cambio inclusi.
- **Un trattino non è uno zero.** Non è stato possibile misurare il valore per quell'asset in questo periodo; passaci sopra il mouse o toccalo per leggere il motivo.
- **Il tasso privo di rischio**, accanto a **Confronta con**, è lo stesso di ogni pagina di rischio: cos'è e cosa cambia → [Tasso privo di rischio](../../dashboard/risk/index.md#risk-free-rate)
- **Un'altra pagina, un altro valore.** Un'altra pagina o un'altra selezione misura su giorni diversi: confronta i valori solo quando coprono lo stesso periodo.

---

## 🔗 Correlati {: #related }

- 📋 **[Elenco asset](../index.md)** — la scheda Asset, la sua barra degli strumenti e il suo intervallo di date
- 🛡️ **[Scheda Rischio della dashboard](../../dashboard/risk/index.md)** — le stesse domande, per il tuo portafoglio
- 📊 **[Metriche di rischio](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoria dietro ogni sezione di questa scheda
- 🛠️ **[Dettagli tecnici](../../../developer/frontend/components/features/risk-lab/index.md)** — per gli sviluppatori: come funziona questa scheda al suo interno
