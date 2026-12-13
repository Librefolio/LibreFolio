# 🎲 Modalità di simulazione

La simulazione proietta un portafoglio in avanti generando molti futuri possibili e leggendo dove arrivano. È l'unico punto di questa sezione in cui **nulla nell'output è accaduto**: ogni percorso è fabbricato, e il modo in cui viene fabbricato decide ciò che i risultati possono contenere.

Ci sono cinque modi di fabbricarli. Il risultato indica quello usato, con le sue impostazioni, in un breve blocco — *Cosa ha assunto questa simulazione* — ma non ciò che tali impostazioni implicano. Queste pagine lo dichiarano.

---

## 🧭 Le cinque modalità {: #the-five-modes }

Nella scheda **Rischio** della dashboard e della pagina di un broker, la simulazione è il terzo strumento di **Cosa succede se…?**, dopo il replay storico e lo shock ipotetico. La scheda **Rischio e scenari** della pagina di dettaglio di un asset mostra lo stesso pannello per quel singolo asset, con le stesse cinque modalità.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="La casella Simulazione di Cosa succede se…? della dashboard: l'avviso sul modello, le cinque modalità con Storia rimescolata consigliata, orizzonte, percorsi e seme, e dopo Simula le cifre terminali, il cono e Cosa ha assunto questa simulazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Modalità | Come vengono creati i percorsi | Assunzione aggiunta alla storia |
|---|---|---|
| <span class="lf-recommended"></span>**Storia rimescolata** — *Consigliata*, l'impostazione predefinita | [Bootstrap a blocchi congiunto](bootstrap.md#block-bootstrap) | Nessuna: i tuoi stessi rendimenti, riordinati in blocchi |
| **Mercato calmo** | Bootstrap a blocchi congiunto con un [regime](regimes.md#prescribed-regimes) | Oscillazioni ridotte del 30% per l'intero orizzonte |
| **Crisi prolungata** | Bootstrap a blocchi congiunto con un regime | Oscillazioni ×2,5 e un livello che scende del 20% all'anno, per 14 mesi |
| **Shock e recupero** | Bootstrap a blocchi congiunto con un regime | Un calo del 35% nei primi due mesi, poi la storia così com'era |
| **Curva normale (GBM)** — *Avanzata* | [Moto browniano geometrico](normal-curve.md#the-process) | Rendimenti gaussiani con drift, volatilità e correlazione costanti |

Le prime quattro estraggono rendimenti reali dalla [finestra propria](#why-beta) della simulazione e differiscono solo per il regime che dichiarano sopra di essi. L'ultima estrae da un modello adattato a quella finestra. Un regime non può essere combinato con la curva normale, e l'elenco non offre una simile coppia.

### ⚙️ Le impostazioni {: #the-settings }

- **Orizzonte (giorni)** — 365 per impostazione predefinita, al massimo 3 650. Scrivi un numero di giorni, oppure anni, mesi e giorni: un anno conta 365 giorni e un mese 30, quindi `2y3m5d` equivale a 825 giorni. Il campo mostra i giorni risultanti.
- **Percorsi di simulazione** — 8 192 per impostazione predefinita, da 256 a 100 000. Vengono eseguiti come richiesto a meno che la richiesta non superi i [budget di dimensione](limits.md#limits), nel qual caso il conteggio scende alla più grande potenza di due che vi rientra.
- **Strategia di campionamento** — solo per la curva normale (vedi [Due modi di estrarre lo stesso modello](normal-curve.md#sampling-strategies)).
- **Seme casuale** — fissa le estrazioni, così che gli stessi input diano sempre lo stesso risultato. Il quasi-Monte Carlo non ne ha bisogno.

**Simula** la esegue. La risposta fornisce:

- il **Rendimento medio terminale**;
- la **Probabilità di perdita** — la quota di percorsi che termina sotto il punto di partenza;
- l'intervallo dal 5º al 95º percentile nell'ultimo giorno, sopra un cono che traccia il 5º, il 50º e il 95º percentile giorno per giorno.

---

## 🧪 Quanta storia legge la simulazione {: #why-beta }

La simulazione non legge il periodo scelto nella pagina. Come il [replay storico](../historical-replay/index.md), prepara una finestra propria: per impostazione predefinita tutta la storia condivisa dalle posizioni, dal giorno successivo al più recente dei primi prezzi tra esse — il primo giorno in cui ogni posizione ha un prezzo alle spalle — fino a oggi.

Il passaggio ha una propria scelta, **Giorni estratti da**:

- *Tutta la storia comune* — l'impostazione predefinita;
- *Un periodo scelto da me* — un selettore di date che restringe la finestra all'interno della storia comune. Un inizio anteriore alla storia comune si sposta su di essa, con un avviso; un periodo interamente fuori dalla storia comune viene rifiutato.

Quali posizioni partecipano è comunque deciso su tutta la storia disponibile, e il cono inizia comunque dove termina la storia disponibile. L'inizio non si sposta più indietro di quanto consenta il budget di prezzi di una preparazione:
1 000 000 di giorni di prezzi complessivi per tutte le posizioni, circa 27 anni di giorni di calendario con 100 posizioni, di più con meno.

Quanta parte di quella finestra usa ciascuna modalità dipende da ciò che porta al calcolo:

- **Le modalità a storia rimescolata** — il bootstrap e i suoi regimi — portano la storia stessa e ne conservano le osservazioni **più recenti** che vi rientrano: al massimo 5 000, e al massimo 250 000 diviso per il numero di posizioni. Il primo limite vale fino a 50 posizioni; il secondo oltre, fino a 2 500 osservazioni, circa dieci anni di giorni di negoziazione,
con 100. Una storia più lunga non viene mai rifiutata: le sue osservazioni più vecchie vengono lasciate fuori.
- **La curva normale** porta solo le sue stime — drift, volatilità, correlazione — e le adatta all'intera finestra.

### 💬 Cosa dice il risultato sulla sua storia {: #what-the-result-says-about-its-history }

| Quando | Cosa dice il risultato |
|---|---|
| Sempre | *Stimato su … di storia, dal … al … (… osservazioni), qualunque sia il periodo scelto sopra.* |
| Osservazioni più vecchie lasciate fuori | *Esiste una storia comune più lunga: queste sono le sue … osservazioni più recenti, quante il calcolo può sostenerne.* |
| È stato scelto un periodo | *(periodo scelto)* |
| Sempre, in cima al passaggio | *Questo è l'unico gradino che è un modello anziché una misurazione. Leggilo come un intervallo di possibilità, non come una previsione.* |

### ⚖️ L'orizzonte rispetto alla storia {: #horizon-against-history }

Ciò che resta in gioco è il rapporto tra l'orizzonte $H$, contato in passi, e le $n$ osservazioni che la simulazione legge. Un percorso ricampionato di $H$ passi riutilizza ciascuna osservazione $H/n$ volte in media.

!!! example "Un orizzonte di un anno da un quarto di storia"

    Con 63 osservazioni — circa un quarto dei giorni di negoziazione — e un orizzonte di 252 passi, ogni osservazione viene riutilizzata circa quattro volte. Qualunque cosa abbia fatto quel quarto — un rialzo, una fase calma, una discesa — diventa l'anno.

La curva normale non ne è immune: il suo drift e la sua volatilità sono quelli della finestra, mantenuti invariati per quanto lungo sia l'orizzonte. L'[incertezza del drift](drift.md#the-drift-is-an-estimate), mostrata accanto a ogni risultato, è quel rapporto in azione.

La storia condivisa è breve quando lo è una posizione (vedi [Qualità dei dati](../data-quality/alignment.md#alignment-what-missing-data-actually-costs)). Quindi:

- una posizione la cui storia propria è più breve dell'orizzonte resta fuori dalla simulazione — contata dal suo primo prezzo, o dal suo primo tasso di cambio nella valuta della pagina quando questo arriva dopo. Il suo peso conta come liquidità che non rende nulla, il risultato la nomina con la sua storia e l'orizzonte, e un orizzonte più breve la riporta dentro;
- quando nessuna posizione raggiunge l'orizzonte, vi partecipano tutte, e la storia condivisa cresce solo con il tempo;
- quando quella storia, contata in giorni di calendario fino a oggi, è più breve dell'orizzonte, una riga ambra lo dice — *La simulazione proietta … giorni da … giorni di storia: la banda è larga solo quanto quella storia.* — senza rifiutare la simulazione e senza contrassegnare il risultato come parziale.

---

## 💡 Interpretazione {: #interpretation }

Leggi l'output come ciò che la modalità implica, mai come ciò che ci si aspetta che accada:

- **Nulla in esso è prova.** Un percorso ricampionato riorganizza ciò che la finestra conteneva; un percorso del modello è una conseguenza del drift, della volatilità e delle correlazioni immesse. Un regime aggiunge solo l'ipotesi che dichiara.
- **Più percorsi riducono l'errore di campionamento, non l'errore di modello.** Aumentare il conteggio dei percorsi fa convergere il risultato — alla risposta che dà *questa modalità*. Nessun numero di percorsi aggiunge un crollo che la finestra non conteneva, rende più spessa una coda gaussiana o fa muovere una correlazione fissa.
- **Il centro della distribuzione è un'estrapolazione.** È la crescita media della finestra mantenuta invariata — spostata, sotto una crisi o uno shock, della quantità dichiarata dal regime. Una finestra che è salita produce futuri che salgono, e quanto precisamente quella media sia nota è l'[incertezza del drift](drift.md#the-drift-is-an-estimate).
- **La dispersione è larga quanto lo era la finestra, e non di più** — salvo il fattore dichiarato da un regime. Una finestra calma fornisce oscillazioni calme e un comovimento rassicurante, e la simulazione produce un futuro calmo in perfetta buona fede.

Le cifre che leggono ciò che è effettivamente accaduto — [Value at Risk](../value-at-risk/index.md), [Peggior realizzazione](../worst-realization.md), [drawdown massimo](../max-drawdown.md) — sono delimitate da una storia che si è verificata. Una simulazione è delimitata solo dalle proprie assunzioni:

- la curva normale può mostrare una perdita peggiore di qualunque cosa registrata, la cui forma è del modello anziché del mercato;
- un lungo percorso ricampionato può concatenare blocchi cattivi in un calo che il mercato non ha mai prodotto in un'unica tirata.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "La finestra è l'unica fonte"

    Ogni modalità legge una sola finestra — quella [propria](#why-beta) della simulazione, non il periodo della pagina. Il bootstrap riutilizza le sue righe più recenti che vi rientrano, la curva normale adatta le sue medie, ed entrambi pesano ogni osservazione allo stesso modo.

    Una finestra senza un crollo non ne contiene alcuno da estrarre, e una finestra che è salita viene proiettata in avanti in salita, per quanto lungo sia l'orizzonte. Le sue date e il suo conteggio di osservazioni sono riportati accanto al cono — vedi [Qualità dei dati](../data-quality/index.md).

!!! warning "La curva normale sottostima le code"

    I rendimenti reali di mercato producono movimenti estremi più spesso, e più grandi, di quanto una distribuzione normale consenta. La modalità *Curva normale (GBM)* riporta quindi gli esiti rari come più rari e più miti di quanto siano stati, con maggiore sicurezza all'estremità della distribuzione — la parte che una simulazione del rischio esiste per descrivere.

    [Value at Risk](../value-at-risk/index.md) copre lo stesso difetto nella sua forma parametrica. Il bootstrap conserva le code della finestra: né più sottili, né più spesse.

!!! warning "La volatilità si raggruppa solo per la durata di un blocco"

    Nella curva normale, la volatilità è un unico numero per l'intero orizzonte, quindi un giorno negativo non rende il giorno successivo più probabile che sia negativo. Il bootstrap conserva il raggruppamento della finestra all'interno di ogni blocco, lungo pochi giorni, e lo perde nelle giunzioni, a meno che una *Crisi prolungata* ne dichiari uno più lungo.

    I periodi turbolenti reali arrivano a raffiche, e le crisi persistono. La peggiore sequenza simulata non è lo stesso oggetto di una crisi storica e non dovrebbe essere confrontata con essa.

!!! warning "Le correlazioni non si rompono mai"

    La curva normale applica una sola matrice di correlazione a ogni futuro; il bootstrap trasporta il comovimento proprio della finestra, e i regimi lo lasciano invariato per costruzione. Nessuno dei due può produrre, a meno che la finestra lo contenga, l'evento che danneggia di più un portafoglio diversificato: correlazioni che salgono verso uno proprio quando i mercati cadono. [Correlazione](../correlation.md) copre la versione misurata.

!!! warning "La liquidità resta ferma, e non accade nient'altro"

    La quota di liquidità non cresce né varia lungo l'orizzonte, e la composizione è mantenuta senza ribilanciamento. Anche costi, flussi di cassa e inflazione sono esclusi: il risultato li elenca sotto *Esclusi dal cono*. Più lungo è l'orizzonte, più queste semplificazioni contano.

---

## 🔗 Correlati {: #related }

- 📊 **[Volatilità](../volatility.md)** — la misura di dispersione che la curva normale assume come uno dei suoi due parametri
- 🔗 **[Correlazione](../correlation.md)** — la struttura di comovimento che la simulazione mantiene fissa lungo ogni percorso
- 📅 **[Annualizzazione osservata](../observed-annualization.md)** — la frequenza misurata che trasforma i giorni di calendario in passi, e le statistiche della finestra in statistiche annue
- 📉 **[Value at Risk](../value-at-risk/index.md)** — la stessa domanda sulle code, risposta con rendimenti osservati anziché generati
- ⏮️ **[Replay storico](../historical-replay/index.md)** — un episodio reale applicato al portafoglio attuale, dove non viene generato nulla
- 🧪 **[Qualità dei dati](../data-quality/index.md)** — la finestra e il conteggio di osservazioni da cui sono stati stimati i parametri
