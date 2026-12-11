# 🧪 Scheda Correlazione

La scheda **Correlazione** della [pagina Asset](index.md) pone le stesse domande su una **selezione di asset** che hai messo insieme — asset che possiedi, asset che osservi soltanto o le posizioni presso un broker. Aprila da **Asset** nella barra laterale, quindi dalla scheda **Correlazione** nella barra degli strumenti. Una selezione non ha pesi, quindi la scheda mostra percentuali e rapporti, mai importi monetari: per i tuoi soldi, vedi la [scheda Rischio](../dashboard/risk.md) della dashboard.

Ogni blocco qui sotto segue lo stesso schema: a cosa risponde, uno screenshot, i suoi strumenti e come leggerli.

- 🧺 **[Costruire la selezione](#building-the-selection)** — quali asset vengono confrontati
- 🕸️ **[Correlazione](#correlation)** — quali di essi si muovono insieme
- 📉 **[Quanto ha perso ciascuno di questi?](#how-much-did-each-hurt)** — le perdite di ciascuno
- 📈 **[Come si è mosso ciascuno?](#how-did-each-move)** — i momenti migliori di ciascuno e com'erano le sue giornate
- ⚖️ **[Quanto ha pagato ciascuno di questi per il suo rischio?](#what-did-each-pay)** — rischio contro rendimento
- ⏮️ **[E se…?](#what-if)** — un episodio passato, riprodotto
- 🚩 **[Avvisi e dati mancanti](#each-section-speaks-for-itself)** — cosa mancava ai dati

---

## 🧺 Costruire la selezione {: #building-the-selection }

La scheda in alto risponde a *quali asset vengono confrontati?* Ogni chip è un asset selezionato, e la scheda ricorda la tua selezione in questo browser.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-asset-picker" alt="Il pannello + aperto sopra la scheda della selezione: ricerca, filtri Tipo e Valuta, due asset spuntati con Aggiungi 2 e, in sola lettura, gli asset che non possono essere analizzati nel periodo, ciascuno con il suo motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Verifica di idoneità** — se un asset ha abbastanza prezzi nel periodo per essere analizzato → [Qualità dei dati](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Come leggerlo**

- **Aggiungi asset con il +**, rimuovine uno con la sua **×**, oppure cambiane molti in una sola volta con **Seleziona tutti**, **Deseleziona tutti**, **Inverti** e **I miei asset** — fino a **100 asset**.
- **I miei asset** apre un menu: **Tutti i miei**, oppure un singolo broker sotto **Per broker**. La tua scelta sostituisce la selezione con gli asset detenuti nell'ultimo giorno del periodo.
- **Il contatore** — *3 nell'analisi, su 42 analizzabili* — conta gli asset selezionati che vengono analizzati, rispetto a tutti quelli che potrebbero esserlo nel periodo impostato nella barra degli strumenti.
- **Un chip tratteggiato** non può essere analizzato in questo periodo: resta selezionato, ma fuori dai risultati. **Un chip ambra** viene analizzato, con un avviso. Passa il mouse o tocca un chip per leggere il motivo.
- **Se il periodo lascia alcuni asset senza prezzi**, una fascia ambra offre **Usa il periodo in cui tutti hanno prezzi**, che sposta le date della pagina per includerli tutti.

---

## 🕸️ Correlazione {: #correlation }

Questa sezione risponde a *quali di questi si muovono insieme?* — per individuare gli asset che sono in realtà la stessa scommessa e quelli che fanno da cuscinetto agli altri.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sezione Correlazione con cinque asset: la matrice triangolare con la sua legenda, i cinque pulsanti di ordinamento e i badge di tipo, settore e regione; La lista Le più simili accosta RE Loan Roma a RE Loan Milano a 0,94, quasi identici, e la lista Quelle che compensano è vuota" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Coefficiente di correlazione (ρ)** — quanto strettamente due asset si sono mossi insieme, da −1 (sempre opposti) a +1 (sempre insieme) → [Correlazione](../../financial-theory/technical-analysis/risk-metrics/correlation.md#interpretation)
- **Ordina per similarità** — l'ordine predefinito: gli asset strettamente legati stanno fianco a fianco, così i gruppi ridondanti emergono come blocchi → [Correlazione](../../financial-theory/technical-analysis/risk-metrics/correlation.md#why-the-matrix-answers-am-i-diversified)

**Come leggerlo**

- **Un quadrato per ogni coppia**: blu quando i due asset si muovono insieme, rosso quando si muovono in direzioni opposte, grigio quando si muovono in modo indipendente. Passa il mouse o toccalo per il valore a parole.
- **Parti dalle due liste**: **Le più simili** indica le coppie che sono quasi la stessa esposizione; la lista **Quelle che compensano** indica le coppie che si fanno da cuscinetto. Una lista vuota è già un risultato. Clicca una coppia per trovarla nella matrice.
- **Un trattino non è uno zero**: non è stato possibile misurare la coppia — storia troppo breve, o un prezzo che non si è mai mosso.
- **I pulsanti di ordinamento** riordinano la matrice; non cambiano mai un valore. Ci sono sempre tutti e cinque — per similarità, tipo, settore, regione e nome; quello per cui la selezione non ha dati è in grigio, e toccandolo dice perché: nessun tipo, settore o regione noto per questi asset, oppure i loro dettagli ancora in caricamento o non caricati — ricarica la pagina per riprovare.
- **Sopra la matrice**, una riga di badge per tipo, settore e regione indica cosa contiene la selezione, indicando per ogni gruppo quanti asset copre.

---

## 📉 Quanto ha perso ciascuno di questi? {: #how-much-did-each-hurt }

Questa sezione mette ogni asset sulla stessa scala di danno: le sue perdite peggiori nel periodo e quanto resta ancora sotto il suo picco.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="La tabella Quanto ha perso ciascuno di questi?: una riga per asset con Giornata brutta, Mese brutto, Peggior calo e quanto è durato, Sotto il picco ora e Risalita al picco" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Giornata brutta** — la perdita media nel 5% peggiore delle giornate (CVaR al 95%) → [VaR condizionale](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Mese brutto** — lo stesso su periodi reali di un mese → [VaR condizionale](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Peggior calo** — la caduta più profonda da un picco; *durato N g* conta i giorni fino a quando l'asset è tornato lì, o fino alla fine del periodo → [Drawdown massimo](../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Sotto il picco ora** — quanto dista dal suo livello più alto nel periodo → [Drawdown attuale](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Risalita al picco** — il guadagno necessario per tornarci: essere sotto del 20% richiede un +25% → [Cosa serve per tornare su](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back)

**Come leggerlo**

- **Ogni colonna è un orizzonte a sé**, da un giorno all'intero periodo: confronta gli asset lungo una colonna, non sommare mai le colonne.
- **Non è una classifica**: la tabella si apre nell'ordine della tua selezione. Clicca il titolo di una colonna per ordinarla, o passaci sopra il mouse (su un telefono, tieni premuto) per sapere cosa misura.
- **Su un periodo breve**, **Giornata brutta** e **Mese brutto** possono restare vuoti mentre le colonne del drawdown sono compilate: richiedono più storia.

---

## 📈 Come si è mosso ciascuno? {: #how-did-each-move }

Questa sezione è l'altro lato di quella sopra: per ogni asset selezionato, i suoi momenti migliori nel periodo e com'erano le sue giornate.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="La tabella Come si è mosso ciascuno?: una riga per asset con Giornata migliore, Migliori 30 giorni e Rialzo maggiore con le loro date, Guadagni / perdite, Giornate positive e Semi-dev." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Giornata migliore** — la miglior singola giornata del periodo, con la data sotto il valore → [Giornata migliore](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day)
- **Migliori 30 giorni** — i migliori 30 giorni che l'asset ha davvero attraversato, da un giorno a un altro, con le date: il gemello di **Mese brutto**, letto sugli stessi periodi sovrapposti di un mese. Può essere negativo: un asset che è solo calato ha comunque un periodo migliore → [Migliori 30 giorni](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Rialzo maggiore** — il maggiore rialzo da un minimo a un massimo successivo, con le sue date e quanto è durato: il gemello di **Peggior calo** → [Rialzo maggiore](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally)
- **Guadagni / perdite** — per ogni euro perso nelle giornate brutte, quanti se ne sono guadagnati in quelle buone: *1,22×* significa 1,22 guadagnati per ogni 1 perso. Una giornata brutta è una sotto il tuo tasso privo di rischio, 0% finché non ne imposti uno → [Guadagni contro perdite (Omega)](../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md)
- **Giornate positive** — la quota di giornate con un guadagno; una giornata esattamente a zero non conta → [Giornate positive](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
- **Semi-dev.** — la semi-deviazione: quanto oscilla l'asset nella fase di discesa, su base annua, nella stessa unità della volatilità → [Deviazione al ribasso](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)

Altre quattro colonne sono nascoste all'inizio: apri l'interruttore delle colonne nell'intestazione della sezione, accanto all'icona del manuale, per mostrarle.

- **Giornata media ±** — la giornata media in rialzo e la giornata media in ribasso → [Giornata media](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Serie positiva** — la più lunga sequenza di giorni consecutivi con un guadagno, con le sue date → [Serie positiva](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Sotto il picco, in media** — quanto sotto il suo livello più alto stava l'asset in una giornata media del periodo: tutto il tempo passato sotto un picco, non solo il peggior calo. Un asset che non è mai calato mostra 0,0% → [Sotto il picco, in media](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
- **Giornate estreme** — quanto più spesso sono arrivate giornate molto grandi, in rialzo o in ribasso, rispetto a quanto darebbe una curva a campana: *1×* è la curva a campana, *2,4×* significa code più pesanti → [Giornate estreme](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Come leggerlo**

- **Confronta gli asset lungo una colonna**, non sommare mai le colonne: un giorno, 30 giorni e l'intero periodo sono orizzonti diversi.
- **Non è una classifica**: la tabella si apre nell'ordine della tua selezione. Clicca il titolo di una colonna per ordinarla, o passaci sopra il mouse (su un telefono, tieni premuto) per sapere cosa misura.
- **Un trattino dice perché.** Passaci sopra il mouse o toccalo: un asset che non ha mai guadagnato nel periodo non ha una giornata migliore, né una giornata media in rialzo, né una serie; uno senza giornate in perdita non ha una giornata media in ribasso; uno senza giornate sotto il tuo tasso privo di rischio non ha **Guadagni / perdite**; uno il cui prezzo non si è mai mosso non ha **Giornate estreme**.
- **Un asset che non è mai salito** mostra **0,0%** sotto **Rialzo maggiore**, senza date: uno zero misurato, non un dato mancante.
- **Su un periodo breve**, **Rialzo maggiore** e **Sotto il picco, in media** possono essere gli unici valori compilati: le altre colonne richiedono più storia.
- **Gli stessi giorni della tabella sopra.** Ogni valore è misurato sullo stesso periodo di *Quanto ha perso ciascuno di questi?*, e scegliere un benchmark sotto *Confrontato con* non cambia mai questa tabella.

---

## ⚖️ Quanto ha pagato ciascuno di questi per il suo rischio? {: #what-did-each-pay }

Questa sezione mette il rischio contro la ricompensa — quanto ha oscillato ogni asset e quanto ha reso in media all'anno — in una tabella e in un grafico. Con un benchmark scelto sotto *Confrontato con*, mostra anche come si è mosso ogni asset rispetto a esso.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Quanto ha pagato ciascuno di questi per il suo rischio? con S&P 500 come benchmark: la sua riga colorata che apre la tabella, la riga del periodo e il grafico con i cerchi degli asset, il rombo del benchmark e la linea tratteggiata" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Volatilità** — quanto hanno oscillato i rendimenti, su base annua → [Volatilità](../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rend. ann.** — il *rendimento medio annuo*: il rendimento medio del periodo, rapportato all'anno → [Annualizzazione osservata](../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — il rendimento guadagnato per unità di oscillazione al ribasso → [Indice di Sortino](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — il rendimento guadagnato per unità di volatilità → [Indice di Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — con un benchmark: quanto si è mosso l'asset quando si è mosso il benchmark → [Beta e rendimento attivo](../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Correlazione** — con un benchmark: quanto strettamente si sono mossi insieme → [Scelta del benchmark](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#interpretation)
- **Linea rischio/rendimento** — con un benchmark: la linea tratteggiata che attraversa il benchmark sul grafico → [La linea rischio/rendimento](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Come leggerlo**

- **Non è una classifica**: la tabella si apre con la riga del benchmark, poi la tua selezione nel proprio ordine. Clicca il titolo di una colonna per ordinarla.
- **La riga sotto la tabella** indica il periodo esatto alla base dei valori e segnala quando è più breve del tuo — di solito a causa di un asset con una storia più breve.
- **Sul grafico**, più a destra significa più oscillazione e più in alto significa più rendimento medio; il benchmark è il rombo. Un cerchio sopra la linea tratteggiata è stato ricompensato meglio per il suo rischio rispetto al benchmark. Clicca una riga o un cerchio per evidenziare quell'asset sia nella tabella sia nel grafico.

!!! warning "Il rendimento medio annuo non è il rendimento che hai vissuto"

    Su un asset molto volatile, il rendimento effettivamente vissuto è inferiore: non leggere l'altezza di un punto come ciò che l'asset ha guadagnato. Inoltre deriva solo dai prezzi — cedole e dividendi non sono ancora inclusi.

### 🎯 Scelta del benchmark {: #choosing-the-benchmark }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-benchmark-picker" alt="Il selettore Confrontato con aperto: ricerca, filtri Tipo e Valuta, gli asset utilizzabili, poi, in sola lettura, quelli non utilizzabili in questo periodo, ciascuno con il suo motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Un solo benchmark per ogni pagina di rischio**: la tua scelta sotto *Confrontato con* vale anche per la dashboard e per le pagine di rischio di broker e asset, così restano confrontabili.
- **La sua riga apre la tabella**, con un trattino sotto **Beta** e **Correlazione**: il benchmark non viene confrontato con se stesso. Può anche essere uno degli asset selezionati.
- **Gli asset che non possono essere misurati nel periodo** sono elencati a parte nel selettore, in sola lettura. Un benchmark tra questi resta scelto ma non viene usato finché non scegli un periodo adatto a esso.

---

## ⏮️ E se…? {: #what-if }

Questa sezione risponde a *come ha attraversato ciascuno di questi un vero episodio passato?* — una crisi predefinita o un periodo che scegli tu, riprodotto con rendimenti reali. Clicca il suo titolo per aprirla. È offerto solo il replay storico: uno shock ipotetico o una simulazione richiederebbero dei pesi.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="E se…? dopo Esegui replay: il riquadro degli asset esclusi, raggruppati per motivo, con il pulsante che riproduce il periodo più breve, sopra la tabella con Rendimento ed Effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Replay storico** — il rendimento reale di ogni asset su un periodo passato → [Replay storico](../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)

**Come leggerlo**

- **Scegli un Preset**, come la *Crisi finanziaria globale*, oppure imposta il **Periodo**, poi premi **Esegui replay**. Cambiare la selezione o le date della pagina azzera il risultato.
- **La tabella** mostra il **Rendimento** di ogni asset, dal peggiore, con una barra: rossa per una perdita, verde per un guadagno. Non c'è un totale: una selezione non ha pesi da sommare.
- **Gli asset senza prezzi agli estremi del periodo** vengono esclusi ed elencati sopra la tabella, con il motivo. Quando possibile, un pulsante riproduce il periodo più breve in cui tutti hanno prezzi.

---

## 🚩 Avvisi e dati mancanti {: #each-section-speaks-for-itself }

Quando qualcosa non va nei dati, la scheda lo dice una volta sola, subito sotto la scheda della selezione, e indica i risultati che ne sono colpiti.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Inizio della scheda Correlazione: il banner di qualità dei dati, ripiegato, l'avviso Alcuni risultati sono parziali con i suoi badge Misurazioni interessate e il banner ambra della sezione Correlazione Non disponibile per i dati selezionati" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Qualità dei dati** — prezzi e tassi di cambio mancanti o obsoleti, e i risultati che rendono parziali → [Qualità dei dati](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Come leggerlo**

- **Il banner di qualità dei dati** elenca cosa correggere, ogni problema con la sua azione, come **Sincronizza prezzi** o **Sincronizza tassi**. Cliccalo per aprire l'elenco.
- **Una coppia di valute senza un percorso di cambio** ha il proprio pulsante in quel banner, uno per coppia (tooltip **Aggiungi coppia FX**): apre la finestra **Aggiungi nuova coppia di valute** proprio lì, già compilata con quella coppia, e l'analisi si ricalcola da sola una volta salvata la coppia e scaricati i suoi tassi → [Aggiungere una coppia di valute](../fx/add-pair.md)
- **L'avviso sotto** indica i risultati **parziali** e la loro causa. Un risultato parziale mostra comunque i suoi valori: leggili tenendo presente quella causa.
- **Il banner ambra di una sezione** significa che un risultato non è arrivato affatto, spesso perché il periodo è troppo breve: scegline uno più lungo, o sincronizza i prezzi.
- **E se…?** segnala i propri problemi all'interno della sua sezione.

---

## 🔎 Buono a sapersi {: #reading-the-numbers }

- **Un unico periodo per tutti gli asset.** Ogni valore copre gli stessi giorni per ogni asset selezionato, così le righe sono confrontabili. Un asset con una storia più breve accorcia quel periodo per tutti e i loro valori cambiano: è previsto → [Qualità dei dati](../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Un'unica valuta.** I rendimenti sono misurati nella tua **Valuta predefinita**, impostata nelle [Preferenze](../settings/preferences.md) (quella predefinita dell'istanza se non ne hai mai scelta una), movimenti dei tassi di cambio inclusi.
- **Un trattino non è uno zero.** Non è stato possibile misurare il valore per quell'asset in questo periodo; passaci sopra il mouse o toccalo per leggere il motivo.
- **Il tasso privo di rischio**, accanto a **Confronta con**, è ciò che potresti guadagnare senza assumere rischio: 0% finché non lo imposti, applicato quando premi Invio o lasci il campo. Sharpe e Sortino contano il rendimento al di sopra di esso; **Guadagni / perdite** e la semi-deviazione contano a partire da esso, e le loro frasi indicano il tasso usato. È un unico valore per ogni pagina di rischio. La ⓘ accanto suggerisce dove leggerne uno: il rendimento più recente di un titolo di Stato a breve termine → [Indice di Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Un'altra pagina, un altro valore.** Un'altra pagina o un'altra selezione misura su giorni diversi: confronta i valori solo quando coprono lo stesso periodo.

---

## 🔗 Correlati {: #related }

- 📋 **[Elenco asset](index.md)** — la scheda Asset, la sua barra degli strumenti e il suo intervallo di date
- 🛡️ **[Scheda Rischio della dashboard](../dashboard/risk.md)** — le stesse domande, per il tuo portafoglio
- 📊 **[Metriche di rischio](../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoria dietro ogni sezione di questa scheda
- 🛠️ **[Dettagli tecnici](../../developer/frontend/components/features/risk-lab/index.md)** — per gli sviluppatori: come funziona questa scheda al suo interno
