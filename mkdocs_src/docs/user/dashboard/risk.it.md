# 🛡️ Scheda Rischio

La scheda **Rischio** della [Dashboard](index.md) mostra quanto è rischioso il tuo portafoglio, attraverso domande semplici — da ciò che è realmente accaduto a ciò che potrebbe accadere. Si trova tra **Allocazione** e **Transazioni**, e la pagina di ogni broker ha la stessa scheda, relativa solo a quel broker.

Ogni blocco qui sotto segue uno schema: a cosa risponde, uno screenshot, i suoi strumenti e come leggerli.

- 📉 **[Quanto può fare male?](#how-much-can-it-hurt)** — le perdite che il tuo portafoglio ha effettivamente subito
- 📈 **[Come si muove?](#how-does-it-move)** — il gemello positivo del primo: i momenti migliori del periodo e com'erano le giornate
- 🧩 **[Sono diversificato quanto penso?](#diversification)** — quali posizioni portano il rischio e quali si muovono insieme
- ⚖️ **[Mi pagano per questo rischio?](#being-paid)** — rendimento rispetto al rischio, posizione per posizione e rispetto a un benchmark
- 🔮 **[E se…?](#what-if)** — una crisi passata, uno shock che scegli tu o una simulazione
- 🚩 **[Avvisi e dati mancanti](#notices)** — cosa mancava nei dati e cosa fare al riguardo

---

## 📉 Quanto può fare male? {: #how-much-can-it-hurt }

Quanto potresti perdere e quanto è già andata male? Ogni valore qui rappresenta qualcosa che il tuo portafoglio ha realmente attraversato nel periodo; depositi e prelievi non contano come guadagni o perdite.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Il blocco Quanto può fare male?: le schede Un brutto giorno, Trenta brutti giorni e La caduta peggiore, ciascuna con il suo importo, e le relative righe di dettaglio (il giorno peggiore e quando, i 30 giorni peggiori e quando, le date della caduta peggiore e quanto è durata, recupero necessario, Drawdown a rischio, Media oltre la soglia, Indice di Ulcer); poi Tempo trascorso sotto il picco e la Distribuzione dei rendimenti giornalieri con la soglia VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Un brutto giorno**, **Trenta brutti giorni** — la tua perdita media nel 5% peggiore dei giorni, o dei periodi di 30 giorni → [VaR condizionale](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Soglia VaR** — su *Distribuzione dei rendimenti giornalieri*: la perdita giornaliera che solo il 5% peggiore dei giorni ha superato; una linea tratteggiata la contrassegna sul grafico, e passando il mouse su una barra si vede quanti giorni vi sono ricaduti e se la barra si trova oltre la soglia; la rotellina o due dita ingrandiscono il grafico, e con molte barre compare un dispositivo di scorrimento (slider) sotto il grafico → [Value at Risk](../../financial-theory/technical-analysis/risk-metrics/value-at-risk/index.md)
- **I giorni migliori** — sullo stesso grafico, la coda destra in verde: il guadagno che solo il 5% migliore dei giorni ha superato, lo specchio della soglia VaR; la riga sotto il grafico dice da dove inizia, e passando il mouse su una barra verde viene indicato che è tra i giorni migliori
- **Il giorno peggiore** — sotto *Un brutto giorno*: il singolo giorno peggiore del periodo e quando è avvenuto → [Peggior realizzazione](../../financial-theory/technical-analysis/risk-metrics/worst-realization.md)
- **I 30 giorni peggiori** — sotto *Trenta brutti giorni*: il periodo di 30 giorni peggiore che il portafoglio ha realmente attraversato, e quando è avvenuto. *Trenta brutti giorni* è di per sé una media del 5% peggiore, che nessun singolo periodo ha mai registrato
- **La caduta peggiore** — il calo più profondo da un massimo a un minimo successivo, quando è iniziata e finita e quanto è durata → [Drawdown massimo](../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Drawdown a rischio** — quanto sotto il proprio picco si trovava il portafoglio, escludendo il 5% peggiore dei suoi giorni → [Drawdown a rischio](../../financial-theory/technical-analysis/risk-metrics/drawdown-at-risk.md)
- **Media oltre la soglia** — quanto sotto il proprio picco si trovava, in media, in quei giorni peggiori → [Drawdown a rischio condizionale](../../financial-theory/technical-analysis/risk-metrics/conditional-drawdown-at-risk.md)
- **Sotto il picco, oggi** — quanto sotto il proprio ultimo massimo si trova oggi il portafoglio → [Drawdown attuale](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Indice di Ulcer** — sotto *La caduta peggiore*, accanto a Drawdown a rischio: quanto sono state profonde e lunghe le cadute; più basso è, più calmo è il portafoglio → [Indice di Ulcer](../../financial-theory/technical-analysis/risk-metrics/ulcer-index.md)

**Come leggerlo**

- **Orizzonti diversi**: le schede passano da un giorno a un mese fino alla caduta peggiore, quindi non sommarle mai.
- **L'importo** accanto a ogni percentuale è quella perdita applicata al tuo patrimonio netto.
- **Ogni scheda ha la stessa struttura**: un titolo e un sottotitolo, la percentuale con il suo importo, poi righe di dettaglio con il nome a sinistra e il valore a destra. Una data è scritta come la scrive la tua lingua.
- **Sotto il picco, oggi** compare solo finché il tuo portafoglio è sotto il suo ultimo massimo.
- **Le icone ? e ⓘ** accanto a un valore aprono la relativa pagina teorica.

---

## 📈 Come si muove? {: #how-does-it-move }

L'altro lato di *Quanto può fare male?*: i momenti migliori del periodo e com'erano le giornate. Ogni scheda è il gemello verde di una scheda rossa qui sopra, misurata sugli stessi giorni.

**Strumenti mostrati**

- **Il giorno migliore** — il singolo giorno migliore del periodo, e quando è avvenuto; sotto, il **Giorno medio**: il giorno medio in rialzo e il giorno medio in ribasso → [Giorno migliore](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day), [Giorno medio](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Trenta giorni buoni** — i migliori 30 giorni che il portafoglio ha realmente attraversato, da un giorno a un altro, e quando: il gemello di *I 30 giorni peggiori*. Può essere negativo: un portafoglio che è solo sceso ha comunque un periodo migliore → [Migliori 30 giorni](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Il rialzo più ampio** — il rialzo più ampio da un minimo a un massimo successivo, quando è iniziato e finito e quanto è durato: il gemello di *La caduta peggiore*. Sotto, la **Sequenza positiva**: la più lunga serie di giorni consecutivi con un guadagno → [Rialzo più ampio](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally), [Sequenza positiva](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Com'erano le giornate** — **guadagni contro perdite** (Omega): per ogni 1 perso nei giorni negativi, quanti sono stati guadagnati in quelli positivi (*1,25×* significa 1,25 guadagnati per ogni 1 perso; un giorno negativo è uno sotto il tuo tasso privo di rischio, 0% finché non ne imposti uno) → [Guadagni contro perdite (Omega)](../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md). Sotto:
    - **Giorni positivi** — la quota di giorni con un guadagno; un giorno esattamente a zero non conta → [Giorni positivi](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
    - **Semi-deviazione** — quanto oscilla il portafoglio nella fase discendente, su base annua, scritta accanto all'oscillazione complessiva di cui fa parte: *9,8% al ribasso · su un'oscillazione del 13,9% nel periodo* significa che le cadute pesano meno dei rialzi. Entrambe provengono dagli stessi giorni delle schede → [Deviazione al ribasso](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)
    - **Sotto il picco, in media** — quanto sotto il proprio livello massimo si trovava il portafoglio in un giorno medio: tutto il tempo trascorso sotto un picco, non solo la caduta peggiore → [Sotto il picco, in media](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
    - **Giorni estremi** — quanto più spesso si sono verificati giorni molto ampi, in rialzo o in ribasso, rispetto a quanto prevedrebbe una curva a campana: *1×* è la curva a campana; sopra, le code sono più spesse → [Giorni estremi](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Come leggerlo**

- **L'importo** accanto al giorno migliore, ai trenta giorni buoni e al rialzo più ampio è quel guadagno applicato al tuo patrimonio netto di oggi; il rialzo più ampio lo dice, come fa la caduta peggiore.
- **Un trattino dice perché**: un periodo senza giorni in guadagno non ha giorno migliore, né giorno medio in rialzo, né sequenza; uno senza giorni in perdita non ha giorno medio in ribasso; uno senza giorni sotto il tuo tasso privo di rischio non ha guadagni contro perdite; la riga sotto il valore ne indica il motivo.
- **Un rialzo dello 0,0%**, senza date, significa che il portafoglio non è mai risalito da un minimo nel periodo: uno zero misurato, non un valore mancante.
- **Volatilità, rendimento annuo, Sharpe e Sortino** non sono ripetuti qui: si trovano nella tabella di *Mi pagano per questo rischio?*, misurati sul portafoglio come lo detieni oggi, mentre questo blocco legge il periodo come l'hai vissuto; l'oscillazione accanto alla semi-deviazione può quindi differire dalla volatilità di quella tabella, e il tooltip della semi-deviazione lo dice. Nella pagina di un asset le due sono la stessa serie.

---

## 🧩 Sono diversificato quanto penso? {: #diversification }

Possedere molte posizioni non equivale a essere diversificati. Questo blocco mostra quali posizioni portano davvero il tuo rischio e quali si muovono così strettamente insieme da essere la stessa scommessa.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Il blocco Sono diversificato quanto penso?: la frase sotto il titolo; le schede Quante scommesse indipendenti detengo davvero?, Distribuire il denaro ha ottenuto qualcosa? e Quanto di me non è misurato qui?; le posizioni con peso, contributo al rischio e barra a due lati; e Quali di queste sono la stessa scommessa?, con la sua matrice, Le più simili e Quelle che si compensano" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Quante scommesse indipendenti detengo davvero?** — il numero effettivo di posizioni: quanto uniformemente il tuo denaro è distribuito tra le posizioni che hanno un prezzo — liquidità e posizioni senza prezzi sono escluse, quindi non supera mai il loro numero → [Concentrazione](../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **Distribuire il denaro ha ottenuto qualcosa?** — quanto le tue posizioni si fanno da cuscinetto a vicenda: 1 significa nessun beneficio, un valore più alto significa di più, fino a circa √N per N posizioni → [Concentrazione](../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **Quanto di me non è misurato qui?** — liquidità, più le posizioni senza prezzi utilizzabili → [Qualità dei dati](../../financial-theory/technical-analysis/risk-metrics/data-quality/exclusions.md#excluded-weight)
- **Peso** e **contributo al rischio** — la quota di ciascuna posizione nel tuo denaro e nel tuo rischio → [Contributo al rischio](../../financial-theory/technical-analysis/risk-metrics/risk-contribution.md)
- **Quali di queste sono la stessa scommessa?** — quanto strettamente si muove insieme ogni coppia di posizioni → [Correlazione](../../financial-theory/technical-analysis/risk-metrics/correlation.md)

**Come leggerlo**

- **Una lunga barra rossa** a destra segnala una posizione che porta più rischio di quanto suggerisca il suo peso; quando una spicca, la frase sotto il titolo la nomina.
- **Nella matrice**, le coppie blu si muovono insieme, quindi detenerle entrambe aggiunge poco; le coppie rosse si muovono in direzioni opposte e si compensano. I suoi cinque pulsanti di ordinamento — per somiglianza, tipo, settore, regione e nome — sono sempre presenti; uno per cui le tue posizioni non hanno dati è in grigio e, se toccato, spiega il perché.
- **Passa il mouse su un quadrato** per vederne il valore a parole. Gli elenchi *Le più simili* e *Quelle che si compensano* individuano le coppie che vale la pena guardare.

---

## ⚖️ Mi pagano per questo rischio? {: #being-paid }

Il rischio vale la pena solo se ripaga. Questo blocco confronta il rendimento del tuo portafoglio e di ciascuna posizione con le sue oscillazioni — in una tabella e in un grafico — e, se ne scegli uno, con un benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Il blocco Mi pagano per questo rischio?, con Confronta con impostato su MSCI World Index: la tabella aperta dalle righe Portafoglio e benchmark, con Peso, Volatilità, Rend. ann., Sortino, Sharpe, Beta e Correlazione; il grafico rischio/rendimento con i punti delle posizioni e del portafoglio dimensionati in base al peso, il rombo del benchmark e la linea tratteggiata dal tasso privo di rischio; e le note sotto il grafico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Volatilità** — quanto oscillano i rendimenti nell'arco di un anno → [Volatilità](../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rend. ann.** — il rendimento medio, rapportato a un anno → [Annualizzazione osservata](../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — il rendimento ottenuto per ogni unità di oscillazione al ribasso → [Indice di Sortino](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — il rendimento ottenuto per ogni unità di oscillazione, in rialzo o in ribasso → [Indice di Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — quanto si muove una posizione quando si muove il benchmark → [Beta e rendimento attivo](../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Correlazione** — quanto strettamente una posizione si muove con il benchmark → [Correlazione](../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Confrontato con** e la linea tratteggiata — il tuo benchmark e la linea che separa chi è pagato meglio da chi è pagato peggio → [Selezione del benchmark](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Come leggerlo**

- **Scegli un benchmark** in **Confronta con** — un tracker di un ampio indice mondiale è il più significativo. Si applica a ogni pagina Rischio e aggiunge le colonne **Beta** e **Correlazione**.
- **Sopra la linea tratteggiata**, un punto è stato pagato meglio per il suo rischio rispetto al benchmark — o, senza benchmark, rispetto al tuo portafoglio.
- **Fai clic** sul titolo di una colonna per ordinare la tabella, o su una riga per trovare il suo punto nel grafico. Passa il mouse su un titolo (su un telefono, tieni premuto) per sapere cosa misura.
- **La riga Portafoglio** (*Portafoglio, posizioni di oggi*) riproduce le posizioni di oggi, ai pesi di oggi, nel periodo — il titolo dice *sulla composizione attuale* — quindi non è lo storico delle tue operazioni. I rendimenti provengono solo dai prezzi, senza dividendi o cedole per ora.

---

## 🔮 E se…? {: #what-if }

Cosa farebbe una crisi passata, o uno shock che immagini, al portafoglio che detieni oggi — e cosa potrebbe esserci in futuro? Il blocco parte chiuso: fai clic sul suo titolo per aprirlo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Il blocco E se…? aperto: il Replay storico: avviso Parziale, Aggiungi: Shock ipotetico e Simulazione, e il riquadro Replay storico dopo Esegui replay, con il preset Crisi finanziaria globale e il suo periodo, il riquadro dell'asset escluso, la frase totale e la tabella con Peso, Rendimento, Contributo, Impatto ed Effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Replay storico** — un periodo passato reale, applicato al tuo portafoglio così com'è oggi → [Replay storico](../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
- **Shock ipotetico** — un calo o un rialzo che assumi per ciascuna classe di asset, settore o area geografica → [Shock ipotetico](../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- **Simulazione** — una gamma di futuri possibili, costruita dalla tua storia → [Modalità di simulazione](../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md)

**Come leggerlo**

- **Aggiungi uno strumento** con i pulsanti **Aggiungi:**; la sua **×** lo chiude e ne elimina il risultato. Gli strumenti che lasci aperti tornano la volta successiva, in questo browser.
- **Replay storico**: scegli una crisi in **Preset**, o un tuo **Periodo**, poi **Esegui replay**. Le posizioni senza prezzi per quel periodo vengono escluse, e un pulsante può proporre un periodo in cui hanno tutte dei prezzi.
- **Shock ipotetico**: fai clic su uno scenario, come *Crollo azionario*, per eseguirlo; **Mostra lo shock per bucket** ti permette di modificarne le ipotesi.
- **Simulazione**: scegli una modalità — *Storia rimescolata* è consigliata — e un orizzonte, in giorni o come anni, mesi e giorni (`2y3m5d`), poi **Simula**. Leggi il cono come una gamma di possibilità, non come una previsione.

!!! note "La simulazione dipende dalla storia che legge"

    Non legge il periodo della pagina: per impostazione predefinita usa tutta la storia condivisa dalle tue posizioni, fino a oggi, e il risultato indica quali date e quante osservazioni. In **Giorni estratti da** puoi scegliere invece **Un periodo che scelgo io** — un tratto più calmo o più turbolento di quella storia condivisa, mai prima del suo inizio e mai dopo oggi: un inizio troppo anticipato viene spostato all'inizio della storia condivisa, e il risultato lo dice. Una posizione con meno storia dell'orizzonte resta fuori — il suo peso conta come liquidità, e il risultato la nomina — a meno che nessuna di esse raggiunga l'orizzonte: in tal caso partecipano tutte, e quando la loro storia condivisa è più breve dell'orizzonte una riga color ambra lo segnala — vedi [Quanta storia legge la simulazione](../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="Il riquadro Simulazione di E se…?: l'avviso sul modello, le cinque modalità con Storia rimescolata consigliata, orizzonte, percorsi e seed, e dopo Simula i valori terminali, il cono e Cosa ha ipotizzato questa simulazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚩 Avvisi e dati mancanti {: #notices }

Un valore di rischio è affidabile solo quanto i prezzi su cui si basa. Quando i dati mancano o sono obsoleti, la scheda lo segnala, insieme a ciò che questo ha cambiato.

**Strumenti mostrati**

- **Qualità dei dati** — prezzi e tassi mancanti o obsoleti, e le posizioni che ne restano escluse → [Qualità dei dati](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Come leggerlo**

- **Il banner in alto** elenca prezzi e tassi di cambio mancanti o obsoleti: correggili con i suoi pulsanti, oppure con **Sincronizza** in alto a destra.
- **Una coppia di valute senza un percorso per il tasso di cambio** riceve un proprio pulsante nel banner, uno per coppia (tooltip **Aggiungi coppia FX**): apre direttamente lì la finestra **Aggiungi nuova coppia di valute**, già compilata con quella coppia, e la scheda si ricalcola da sola una volta salvata la coppia e scaricati i suoi tassi → [Aggiunta di una coppia di valute](../fx/add-pair.md)
- **L'avviso sopra i blocchi** indica quali risultati sono parziali e perché.
- **Un banner dentro un blocco** nomina un valore che non è stato possibile calcolare, con il motivo.
- **Un trattino (—)** significa che un valore non è stato misurabile: non significa mai zero.
- **Per riprovare**, premi **Aggiorna**, oppure esegui di nuovo lo strumento E se…?

---

## 🔎 Da sapere {: #good-to-know }

- **La scheda della Dashboard copre il tuo portafoglio** — ogni broker di cui possiedi una quota superiore allo 0%, nella misura della tua quota — nell'intervallo di date e nella valuta della Dashboard. Un filtro broker la restringe come restringe le altre schede: il rischio è allora quello dei broker mantenuti dal filtro, e un sottotitolo lo dice.
- **Nella pagina di un broker**, la scheda mostra gli stessi blocchi solo per quel broker.
- **Cambiare il periodo o la valuta** ricalcola ogni blocco e cancella i risultati di E se…?: rieseguili.
- **Il tasso privo di rischio**, accanto a **Confronta con** nel blocco *Mi pagano per questo rischio?* (nella scheda di un singolo asset, sotto la riga con il periodo e la valuta), è ciò che potresti guadagnare senza assumere rischio: 0% finché non lo imposti; viene applicato quando premi Invio o esci dal campo. Sharpe e Sortino conteggiano il rendimento al di sopra di esso; **Guadagni / perdite** e la semi-deviazione conteggiano a partire da esso, e le rispettive frasi indicano il tasso utilizzato. È un unico valore per ogni pagina Rischio. L'icona ⓘ accanto suggerisce dove leggerne uno: il rendimento più recente di un titolo di Stato a breve termine → [Indice di Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Dettagli di calcolo**, ripiegati in fondo a ogni blocco, mostrano su quanti dati si basano i valori.

---

## 🔗 Correlati {: #related }

- 🧪 **[Scheda Correlazione](../assets/correlation.md)** — le stesse domande, applicate a una selezione di asset che scegli tu
- 📚 **[Metriche di rischio](../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoria dietro ogni valore; l'icona a forma di libro di ogni blocco la apre
- 📊 **[Dashboard](index.md)** — le altre schede, l'intervallo di date, la valuta e il filtro broker
- 🏦 **[Broker](../brokers/index.md)** — la pagina di ogni broker, con la propria scheda Rischio
- 🛠️ **[Dettagli tecnici](../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — per gli sviluppatori: come funziona questa scheda al suo interno
