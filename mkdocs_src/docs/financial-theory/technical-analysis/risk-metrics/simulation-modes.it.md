# 🎲 Modalità di simulazione

La simulazione proietta un portafoglio in avanti generando un gran numero di futuri possibili e leggendo la distribuzione dei punti in cui arrivano. È l'unico punto di questa sezione in cui **nulla nell'output è accaduto**: ogni percorso è fabbricato, e il modo in cui viene fabbricato decide ciò che i risultati possono contenere e ciò che non possono.

Ci sono cinque modi di fabbricarli. Il risultato indica quello usato, con le sue impostazioni, in un breve blocco — *Cosa ha assunto questa simulazione* — ma non ciò che tali impostazioni implicano. Questa pagina lo dichiara.

---

## 🧭 Le cinque modalità {: #the-five-modes }

Nella scheda **Rischio** della dashboard e della pagina di un broker, la simulazione è il terzo strumento di **E se…?**, dopo il replay storico e lo shock ipotetico. Offre cinque modalità, ciascuna con la propria assunzione scritta sotto il nome:

| Modalità | Come vengono creati i percorsi | Assunzione aggiunta alla storia |
|---|---|---|
| **Storia rimescolata** — *Consigliata*, l'impostazione predefinita | [Bootstrap a blocchi congiunto](#block-bootstrap) | Nessuna: i tuoi stessi rendimenti, riordinati in blocchi |
| **Mercato calmo** | Bootstrap a blocchi congiunto con un [regime](#prescribed-regimes) | Oscillazioni ridotte del 30% per l'intero orizzonte |
| **Crisi prolungata** | Bootstrap a blocchi congiunto con un regime | Oscillazioni ×2,5 e un livello che scende del 20% all'anno, per 14 mesi |
| **Shock e recupero** | Bootstrap a blocchi congiunto con un regime | Un calo del 35% nei primi due mesi, poi la storia così com'era |
| **Curva normale (GBM)** — *Avanzata* | [Moto browniano geometrico](#the-process) | Rendimenti gaussiani con drift, volatilità e correlazione costanti |

Le prime quattro estraggono rendimenti reali dalla [finestra propria](#why-beta) della simulazione e differiscono solo per il regime che dichiarano sopra di essi; l'ultima estrae da un modello adattato a quella finestra. Un regime non può essere combinato con la curva normale, e l'elenco non offre una simile coppia.

Accanto alla modalità, il passaggio richiede un **Orizzonte (giorni)** — 365 per impostazione predefinita, al massimo 3 650; scrivi un numero di giorni, oppure anni, mesi e giorni (`2y3m5d`: 2 anni, 3 mesi e 5 giorni), dove un anno conta 365 giorni e un mese 30, quindi `2y3m5d` equivale a 825 giorni; il campo mostra i giorni risultanti — e un numero di **Percorsi di simulazione** — 8 192 per impostazione predefinita, da 256 a 100 000, eseguiti come richiesto a meno che la richiesta non superi i [budget di dimensione](#limits), nel qual caso il conteggio scende alla più grande potenza di due che vi rientra — e, solo per la curva normale, una **Strategia di campionamento**. Un **Seme casuale** fissa le estrazioni — quasi-Monte Carlo non ne ha bisogno — così che gli stessi input diano sempre lo stesso risultato. **Simula** la esegue. La risposta fornisce il **Rendimento medio terminale**, la **Probabilità di perdita** — la quota di percorsi che termina sotto il punto di partenza — e l'intervallo dal 5º al 95º percentile nell'ultimo giorno, sopra un cono che traccia il 5º, il 50º e il 95º percentile giorno per giorno.

La scheda **Rischio e scenari** della pagina di dettaglio di un asset mostra lo stesso pannello della dashboard, per quel singolo asset: il suo passaggio **E se…?** offre le stesse cinque modalità, con *Storia rimescolata* come impostazione predefinita. La **Strategia di campionamento** compare lì, come nella dashboard, solo per la curva normale.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="La casella Simulazione di E se…? della dashboard: l'avviso sul modello, le cinque modalità con Storia rimescolata consigliata, orizzonte, percorsi e seme, e dopo Simula le cifre terminali, il cono e Cosa ha assunto questa simulazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧪 Quanta storia legge la simulazione {: #why-beta }

La simulazione non legge il periodo scelto nella pagina. Come il [replay storico](historical-replay.md), prepara una finestra propria: per impostazione predefinita tutta la storia condivisa dalle posizioni, dal giorno successivo al più recente dei primi prezzi tra esse — il primo giorno in cui ogni posizione ha un prezzo alle spalle — fino a oggi. Cambiare il periodo della pagina lascia quella finestra invariata. Il passaggio ha una propria scelta, **Giorni estratti da**: *Tutta la storia comune* (l'impostazione predefinita) oppure *Un periodo scelto da me*, con un selettore di date. Un periodo scelto restringe la finestra a quel periodo all'interno della storia comune; un inizio anteriore alla storia comune si sposta su di essa, con un avviso, e un periodo che termina prima che la storia comune inizi o inizia dopo che essa termina viene rifiutato. Quali posizioni partecipano è comunque deciso su tutta la storia disponibile, e il cono inizia comunque dove termina la storia disponibile, non dove termina il periodo scelto. Il suo inizio, inoltre, non può essere anticipato oltre il limite consentito dal budget di prezzi di una preparazione, 1 000 000 di giorni di prezzi complessivi per tutte le posizioni: circa 27 anni di giorni di calendario con 100 posizioni, di più con meno.

Quanta parte di quella finestra usa ciascuna modalità dipende da ciò che porta al calcolo:

- **Le modalità a storia rimescolata** — il bootstrap e i suoi regimi — portano la storia stessa e ne conservano le osservazioni **più recenti** che vi rientrano: al massimo 5 000, e al massimo 250 000 diviso per il numero di posizioni. Il primo limite vale fino a 50 posizioni; il secondo oltre, fino a 2 500 osservazioni, circa dieci anni di giorni di negoziazione, con 100. Una storia più lunga non viene mai rifiutata: le sue osservazioni più vecchie vengono lasciate fuori.
- **La curva normale** porta solo le sue stime — drift, volatilità, correlazione — e le adatta all'intera finestra.

Nel passaggio **E se…?**, il risultato dichiara la storia su cui si basa: *Stimato su … di storia, dal … al … (… osservazioni), qualunque sia il periodo scelto sopra.* Quando sono state lasciate fuori osservazioni più vecchie, aggiunge: *Esiste una storia comune più lunga: queste sono le sue … osservazioni più recenti, quante il calcolo può sostenerne.* Quando è stato scelto un periodo, il risultato aggiunge *(periodo scelto)*. Il cono inizia dove termina quella storia. In cima al passaggio di simulazione, un avviso resta sempre, perché un modello resta un modello: *Questo è l'unico gradino che è un modello anziché una misurazione. Leggilo come un intervallo di possibilità, non come una previsione.*

Ciò che resta in gioco è il rapporto tra l'orizzonte $H$, contato in passi, e le $n$ osservazioni che la simulazione legge. Un percorso ricampionato di $H$ passi riutilizza ciascuna osservazione $H/n$ volte in media: da un quarto di storia, un orizzonte di un anno è quel quarto, rimescolato e ripetuto circa quattro volte, e qualunque cosa abbia fatto quel quarto — un rialzo, una fase calma, una discesa — diventa l'anno. La curva normale non ne è immune, perché il suo drift e la sua volatilità sono quelli della finestra, mantenuti invariati per quanto lungo sia l'orizzonte. La storia condivisa è breve quando lo è una posizione: una posizione quotata di recente la accorcerebbe per tutte (vedi [Qualità dei dati](data-quality.md#alignment-what-missing-data-actually-costs)). Quindi una posizione la cui storia propria — dal suo primo prezzo, o dal suo primo tasso di cambio nella valuta della pagina quando questo arriva dopo — è più breve dell'orizzonte resta fuori dalla simulazione: il suo peso conta come liquidità che non rende nulla, e il risultato la nomina, con la sua storia e l'orizzonte; un orizzonte più breve la riporta dentro. Quando nessuna posizione raggiunge l'orizzonte, vi partecipano tutte, e la storia condivisa cresce solo con il tempo. Quando quella storia, contata in giorni di calendario fino a oggi, è più breve dell'orizzonte, una riga ambra lo dice — *La simulazione proietta … giorni da … giorni di storia: la banda è larga solo quanto quella storia.* — senza rifiutare la simulazione e senza contrassegnare il risultato come parziale. L'[incertezza del drift](#the-drift-is-an-estimate), mostrata accanto a ogni risultato, è quel rapporto in azione.

---

## 🔁 Storia rimescolata: il bootstrap a blocchi congiunto {: #block-bootstrap }

La modalità predefinita non stima nulla. Prende i rendimenti semplici delle posizioni sulle osservazioni più recenti della [finestra propria](#why-beta) della simulazione che vi rientrano, allineate su un unico calendario condiviso — una riga per data di osservazione, una colonna per posizione — li trasforma in rendimenti logaritmici $x_{s,i} = \ln(1 + r_{s,i})$, e costruisce ogni futuro con **blocchi** di righe consecutive di quella matrice.

Con $n$ osservazioni nella finestra e blocchi di $b$ osservazioni, un percorso di $H$ passi è assemblato da $\lceil H/b \rceil$ blocchi. Ogni blocco inizia da una riga estratta uniformemente a caso tra le $n$ e prende da lì le $b$ righe, ricominciando dall'inizio dopo l'ultima riga; i blocchi sono disposti uno dopo l'altro e tagliati a $H$ passi. La posizione $i$ cresce lungo il percorso secondo la somma composta dei suoi rendimenti logaritmici estratti, e il portafoglio è la composizione odierna mantenuta senza ribilanciamento, con la sua quota di liquidità $c$ che non rende nulla:

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

dove $w_i$ sono i pesi odierni e $R(s)$ è il rendimento del portafoglio dopo $s$ passi. Dalla costruzione derivano tre proprietà:

- **Vengono estratte righe intere.** Il rendimento di una data di ciascuna posizione viaggia con il rendimento della stessa data di ogni altra posizione, quindi il loro comovimento è trasportato per costruzione: nessuna covarianza viene stimata, invertita o verificata, e nessuna può fallire.
- **I rendimenti consecutivi restano insieme all'interno di un blocco.** La dipendenza a breve raggio — una settimana turbolenta, una serie di giorni tranquilli — sopravvive all'interno di ogni blocco, e si spezza solo nelle giunzioni.
- **Senza un regime, ogni passo è accaduto.** Le code sono quelle della finestra, non quelle di una curva a campana: un singolo passo non può muoversi più della maggiore variazione registrata nella finestra, e un percorso non contiene nulla che la finestra non contenesse.

### 📏 Giorni di calendario e passi {: #calendar-days-and-steps }

L'orizzonte è espresso in giorni di calendario, ma la storia è una sequenza di osservazioni: una serie quotata nei giorni di negoziazione ne contiene circa 252 all'anno, non 365. Un orizzonte di $D$ giorni di calendario viene quindi convertito alla frequenza osservata della finestra $f$, il numero di osservazioni che essa contiene per anno (vedi [Annualizzazione osservata](observed-annualization.md)):

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

I $H$ passi vengono simulati e poi riletti un punto per giorno di calendario: il giorno $d$ mostra il passo $\lfloor d \, H / D \rfloor$, quindi un giorno che cade tra due passi ripete quello precedente — nessuna negoziazione, nessun movimento.

### 🧱 La lunghezza del blocco {: #block-length }

Se non viene richiesta una lunghezza del blocco, questa segue la regola empirica del blocco mobile, proporzionale alla radice cubica del campione:

$$
b = \min\big(n,\ \max(2,\ \operatorname{round}(n^{1/3}))\big)
$$

Questo dà 6 osservazioni per un anno di giorni di negoziazione, e 9 per tre anni: abbastanza lungo da trasportare il raggruppamento della volatilità attraverso alcuni giorni consecutivi, abbastanza corto da lasciare molti blocchi distinti da cui estrarre. Il risultato riporta la lunghezza usata, riconvertita in giorni di calendario, come *Lunghezza del blocco*.

L'analisi accetta anche una lunghezza richiesta, `block_length_days`, da 1 a 5 000 giorni di calendario, convertita in osservazioni alla stessa frequenza $f$. Il passaggio **E se…?** non la offre e usa sempre la regola sopra, quindi solo una richiesta inviata direttamente all'analisi può impostarla — e solo una tale richiesta può incontrare il rifiuto descritto in [Limiti](#limits).

---

## 🌦️ Regimi prescritti {: #prescribed-regimes }

*Mercato calmo*, *Crisi prolungata* e *Shock e recupero* ricampionano esattamente come sopra, poi trasformano ogni rendimento logaritmico estratto durante l'intervallo del regime:

$$
\tilde{x}_{s,i} = \bar{x}_i + k_s \, (x_{s,i} - \bar{x}_i) + \delta_s
$$

dove $\bar{x}_i$ è il rendimento logaritmico medio della posizione $i$ sulla finestra, $k_s$ scala le oscillazioni attorno a esso e $\delta_s$ ne sposta il livello. Fuori dall'intervallo, $k_s = 1$ e $\delta_s = 0$: la storia viene estratta così com'era.

| Modalità | Intervallo | $k_s$ | $\delta_s$, per passo |
|---|---|---|---|
| Mercato calmo | l'intero orizzonte | $0.7$ | $0$ |
| Crisi prolungata | i primi 426 giorni di calendario (14 mesi) | $2.5$ | $\ln(0.8)/f$ |
| Shock e recupero | i primi 61 giorni di calendario (2 mesi) | $1$ | $\ln(0.65)/m$ |

con $f$ la frequenza osservata della finestra e $m$ il numero di passi coperti dallo shock. Su un anno di passi, lo spostamento della crisi si compone in un fattore $0.8$ — un livello inferiore del 20% ogni anno rispetto a quello che darebbe la sola storia — oltre a oscillazioni larghe due volte e mezzo. Lo shock si compone in $0.65$, un calo del 35% oltre la storia, nel suo intervallo, e sempre per intero: su un orizzonte più breve di due mesi, l'intero calo cade dentro l'orizzonte. Gli intervalli sono convertiti in passi allo stesso modo dell'orizzonte.

Un regime è **dichiarato, mai stimato**: questi numeri sono l'ipotesi, messa per iscritto, non qualcosa misurato sui tuoi dati. Ogni passo applica lo stesso $k_s$ e lo stesso $\delta_s$ a ogni posizione, il che lascia tra esse le correlazioni della storia.

Quando l'orizzonte è più breve dell'intervallo di un regime, il regime copre solo l'orizzonte, e il risultato lo dice — per una crisi su un orizzonte di un anno: *Dichiarato su 426 giorni, applicato su 365: il cono risponde alla domanda più breve.*

---

## 📈 La curva normale: moto browniano geometrico {: #the-process }

Nella modalità *Curva normale (GBM)*, ogni percorso proviene da un **moto browniano geometrico**. Per un singolo asset, il valore $S_t$ evolve come

$$
dS_t = \mu S_t \, dt + \sigma S_t \, dW_t
$$

dove $\mu$ è il drift, $\sigma$ la volatilità e $W_t$ un moto browniano, ed è qui che entra la casualità. Ogni asset simulato parte da 1,0, quindi il suo percorso è un fattore di crescita anziché un prezzo, e viene avanzato un giorno alla volta fino al raggiungimento dell'orizzonte.

Gli asset non vengono simulati separatamente e sommati dopo. Sono assemblati in un unico processo i cui shock sono legati insieme da **una matrice di correlazione**, così che un movimento in un asset arrivi accompagnato dai movimenti implicati dal suo comovimento misurato.

Integrando l'equazione si ottiene il percorso in forma chiusa:

$$
S_t = S_0 \exp\left(\left(\mu - \frac{\sigma^{2}}{2}\right) t + \sigma W_t\right)
$$

Due proprietà di questo modello fanno la maggior parte del lavoro, ed entrambe sono restrizioni:

- **$\mu$ e $\sigma$ sono costanti.** Ciascuno assume un valore e lo mantiene per l'intero orizzonte, e lo stesso fa ogni elemento della matrice di correlazione. Nulla nella simulazione cambia la propria volatilità, o le proprie correlazioni, mentre viene eseguita.
- **La casualità entra solo attraverso $W_t$**, quindi su qualunque intervallo il rendimento logaritmico è distribuito normalmente. La forma dei rendimenti simulati è decisa prima che venga estratto il primo percorso, e quella forma è la curva a campana.

La seconda proprietà è quella da portare in tutto ciò che segue: la distribuzione normale è **più sottile nelle code** di quanto siano i rendimenti che i mercati producono davvero, e le code sono ciò per cui si legge una simulazione del rischio.

---

## 🎲 Due modi di estrarre lo stesso modello {: #sampling-strategies }

La **Strategia di campionamento** offerta con la curva normale — e solo con essa — è tra **Monte Carlo** e **quasi-Monte Carlo**. È una scelta su come vengono prodotti i numeri casuali, e su nient'altro. Il bootstrap non ha tale scelta: estrae sempre gli inizi dei suoi blocchi da un generatore pseudo-casuale con seme.

!!! warning "Due voci non sono due modelli"

    Un menu con due voci induce a pensare che ci siano due modelli disponibili, e che uno di essi possa adattarsi meglio di un altro a un portafoglio. Non ce ne sono due. Entrambe le voci azionano lo stesso moto browniano geometrico, con lo stesso drift, la stessa volatilità e la stessa matrice di correlazione, ed entrambe estraggono numeri **gaussiani** per farlo.

    Quasi-Monte Carlo compra **convergenza**, non realismo. La sua sequenza a bassa discrepanza copre lo spazio campionario in modo più uniforme delle estrazioni pseudo-casuali, quindi la stima si assesta con meno percorsi. Non simula un mercato diverso, e non ripara nessuna delle assunzioni di questa pagina.

Ciò che differisce è ciò di cui ciascuna ha bisogno per essere riproducibile, e ciò che ciascuna richiede al conteggio dei percorsi:

| | Monte Carlo | Quasi-Monte Carlo |
|---|---|---|
| Numeri estratti da | un generatore pseudo-casuale | una sequenza a bassa discrepanza di Sobol |
| Riprodotta da | un seme casuale | un indice di partenza nella sequenza |
| Conteggio dei percorsi | nessun requisito aggiuntivo | deve essere una **potenza di due** |
| Limite aggiuntivo | — | posizioni × giorni dell'orizzonte al massimo 21 201 — vedi [Limiti](#limits) |

Entrambe sono pienamente riproducibili: lo stesso seme, o lo stesso indice di partenza, rigenera gli stessi percorsi. Nessuna delle due accetta il parametro dell'altra — un seme e un indice di partenza Sobol si escludono a vicenda. L'interfaccia non offre alcun indice di partenza: il passaggio di simulazione parte sempre dall'indice 0 della sequenza, nella dashboard come nella pagina dell'asset. Solo l'API ne accetta un altro.

---

## 📐 Da dove provengono i parametri {: #parameters }

Nella curva normale, il modello è fornito dalla misurazione anziché dalla scelta. I rendimenti dell'[intera finestra](#why-beta) della simulazione sono convertiti in rendimenti logaritmici, e da questi:

- la **covarianza** è la covarianza campionaria, simmetrizzata e scalata su base annua. Ogni osservazione nella finestra ha lo stesso peso — un rendimento del primo giorno conta esattamente quanto uno dell'ultimo;
- le **volatilità** sono le radici quadrate della sua diagonale, e la **matrice di correlazione** è ciò che resta una volta rimossa quella scala;
- la scalatura su base annua usa il fattore misurato dell'intervallo osservato descritto in [Annualizzazione osservata](observed-annualization.md), non una convenzione fissa.

Il drift è l'unico parametro che non è semplicemente la media misurata:

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

con $\bar{r}_{\log}$ il rendimento logaritmico medio per osservazione, $f$ il fattore di annualizzazione e $\sigma^{2}$ la varianza annua. Il termine di metà varianza è la correzione di convessità di Itô. Il parametro di drift del processo è un tasso di crescita *semplice* atteso, mentre ciò che è stato misurato è un rendimento *logaritmico* medio, e i due differiscono esattamente di metà varianza; aggiungerla è ciò che rende la crescita logaritmica attesa dei percorsi simulati uguale al rendimento logaritmico medio della finestra. Senza di essa, i percorsi crescerebbero più lentamente dei dati da cui provengono.

La liquidità è trasportata diversamente dalle posizioni, in ogni modalità. Entra nel percorso del portafoglio al suo peso e vi resta: la componente di liquidità **rende esattamente zero** per l'intero orizzonte e non contribuisce con alcuna variazione propria.

---

## 🧮 Il drift è una stima {: #the-drift-is-an-estimate }

Qualunque sia la modalità, il centro del cono poggia sulla crescita media della finestra — il bootstrap estrae ogni riga con la stessa probabilità, la curva normale imposta il proprio drift dalla stessa media — e quella media è una stima campionaria, con un proprio errore standard. Il cono non contiene quell'errore: è la dispersione dei percorsi *dato* il drift. Perciò accanto al risultato, una riga dichiara di quanto quell'errore da solo sposta la mediana.

Con $\hat{\sigma}$ la deviazione standard del rendimento logaritmico del portafoglio per osservazione sulle $n$ osservazioni lette dalla simulazione — liquidità conteggiata al suo peso, che non rende nulla — e $H$ l'orizzonte in passi, il fattore al 95% è

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

e alla mediana $M$ dell'ultimo giorno viene assegnato l'intervallo $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *Il drift proviene da … osservazioni: questo da solo colloca questa mediana tra … e ….* Quando $\varphi$ supera la dispersione del cono stesso, $(1 + P_{95})/(1 + P_{5})$, la riga diventa un avviso ambra: l'incertezza sul solo drift è allora più ampia della banda disegnata dalla simulazione.

L'esponente cresce con $H$ e si riduce solo con $\sqrt{n}$: raddoppiare l'orizzonte lo raddoppia, mentre dimezzarlo richiede quattro volte più storia. È il [rapporto tra orizzonte e storia](#why-beta), scritto come numero.

---

## 🚧 Limiti {: #limits }

Una simulazione viene rifiutata, anziché eseguita male, nei casi seguenti. Il rifiuto è esso stesso il risultato — la simulazione torna non disponibile — e il banner di **E se…?** ne dice il motivo:

| Rifiuto | Quando | Sullo schermo | Cosa cambiare |
|---|---|---|---|
| Storia insufficiente | Meno di 30 osservazioni nella finestra della simulazione | *Storia insufficiente per questo calcolo.* | Nessuna impostazione: la storia condivisa cresce con il tempo, oppure un broker senza la posizione quotata di recente può essere simulato dalla sua pagina |
| Blocco più lungo della storia | Una lunghezza del blocco richiesta copre più osservazioni di quante la simulazione ne legga | *Parametri di calcolo non validi.* | Un blocco più corto |
| Conteggio dei percorsi | Quasi-Monte Carlo con un conteggio dei percorsi che non è una potenza di due | *Parametri di calcolo non validi.* | Una potenza di due: 4 096, 8 192, 16 384… |
| Troppo grande anche con 1 024 percorsi | Qualsiasi modalità, quando una richiesta sopra i budget supererebbe comunque uno con 1 024 percorsi — in pratica 1 024 × giorni dell'orizzonte × posizioni sopra 200 000 000 | *Questa simulazione è troppo grande per essere eseguita, anche dopo aver ridotto i percorsi di simulazione a 1 024. Usa un orizzonte più breve.* | Un orizzonte più breve (una richiesta di meno di 1 024 percorsi che vi rientra come richiesto viene eseguita come richiesto) |
| Sequenza troppo grande | Curva normale con quasi-Monte Carlo, quando posizioni × giorni dell'orizzonte supera 21 201 | *Questa simulazione quasi-Monte Carlo è troppo grande per essere eseguita. Accorcia l'orizzonte o scegli il campionamento Monte Carlo.* | Un orizzonte più breve, oppure il campionamento Monte Carlo |
| Troppe posizioni | Qualsiasi modalità, quando partecipano più di 100 posizioni | *Una simulazione può includere al massimo 100 posizioni, e questo portafoglio ne ha di più. Simula invece un broker con meno posizioni.* | Nessuna impostazione: un broker con meno posizioni, simulato dalla sua pagina |

Ogni limite di dimensione risponde `resource_limit` — troppo grande per essere eseguito, il che non è né un fallimento né un difetto nei parametri. I suoi dettagli indicano il limite incontrato, il valore raggiunto e il tetto, e un `remedy` indica ciò che riporta la richiesta entro la portata. Il campo `remedy` sceglie la frase sullo schermo, quindi ciascuna frase dice cosa cambiare; un rifiuto di dimensione che non indica alcun `remedy`, o per cui il banner non ha una frase, viene mostrato con la frase generale *Questo calcolo è troppo grande per essere eseguito.* Il rifiuto della lunghezza del blocco è invece il rifiuto di un'impostazione, e il suo codice lo dice — parametri non validi anziché storia insufficiente. Esso dichiara la lunghezza richiesta, le osservazioni che copre e le osservazioni lette dalla simulazione: il `remedy` è un blocco più corto, poiché non si può avere più storia. Il rifiuto di Sobol dichiara il numero di dimensioni della sequenza necessarie — una per posizione e per giorno dell'orizzonte — e il limite. All'orizzonte predefinito di 365 giorni, il limite ammette 58 posizioni; a quello massimo, 3 650 giorni, scende tra cinque e sei: cinque posizioni richiedono 18 250 dimensioni, sei ne richiedono 21 900. Il conteggio dei percorsi non vi svolge alcun ruolo, e il campionamento Monte Carlo non ha tale limite.

Due budget di percorsi vincolano ogni simulazione: percorsi × (giorni dell'orizzonte + 1) al massimo 20 000 000, e percorsi × giorni dell'orizzonte × posizioni al massimo 200 000 000. Una richiesta entro entrambi viene eseguita come richiesto. Al di sopra, la simulazione non viene rifiutata: il conteggio dei percorsi scende alla più grande potenza di due che vi rientra, mai sotto 1 024, e nel passaggio **E se…?** il risultato lo dice — *… percorsi invece di …: quanti ne stanno nel calcolo per questo portafoglio e questo orizzonte.* Con i valori predefiniti di 365 giorni e 8 192 percorsi, 66 posizioni eseguono 8 192 percorsi e 67 ne eseguono 4 096: 8 192 × 365 × 67 = 200 335 360. Con gli 8 192 percorsi predefiniti, qualunque orizzonte oltre 2 440 giorni supera il primo budget — al massimo, 3 650 giorni, 8 192 × 3 651 = 29 908 992 — e scende a 4 096 percorsi, 14 954 496 — o meno quando anche il secondo budget vincola: a 3 650 giorni, 4 096 percorsi stanno fino a 13 posizioni (4 096 × 3 650 × 13 = 194 355 200). Solo quando nemmeno 1 024 percorsi vi rientrano la simulazione viene rifiutata, e poiché 1 024 percorsi restano entro il primo budget a ogni orizzonte offerto, ciò accade solo per effetto del secondo: con 100 posizioni, 1 024 percorsi stanno fino a 1 953 giorni (1 024 × 1 953 × 100 = 199 987 200), e un orizzonte più lungo viene rifiutato. Oltre 100 posizioni nessuna impostazione aiuta: l'ambito viene rifiutato prima che qualsiasi cosa sia ricampionata o stimata, qualunque siano le impostazioni, e ciò che resta è simulare un singolo broker con meno posizioni. In ogni conteggio, le posizioni sono quelle lette dalla simulazione, quindi una posizione [esclusa](data-quality.md#exclusions) non conta in nessuno di essi. Una richiesta oltre più limiti li incontra uno alla volta: ogni rifiuto ne indica uno, e il successivo compare una volta risolto.

---

## 💡 Interpretazione {: #interpretation }

Leggi l'output come ciò che la modalità implica, mai come ciò che ci si aspetta che accada:

- **Nulla in esso è prova.** Un percorso ricampionato riorganizza ciò che la finestra conteneva; un percorso del modello è una conseguenza del drift, della volatilità e delle correlazioni immesse. Nessuno dei due porta informazioni che la finestra non contenesse già, e un regime aggiunge solo l'ipotesi che dichiara.
- **Più percorsi riducono l'errore di campionamento, non l'errore di modello.** Aumentare il conteggio dei percorsi fa convergere il risultato — alla risposta che dà *questa modalità*. Nessun numero di percorsi aggiunge un crollo che la finestra non conteneva, rende più spessa una coda gaussiana o fa muovere una correlazione fissa.
- **Il centro della distribuzione è un'estrapolazione.** È la crescita media della finestra mantenuta invariata — spostata, sotto una crisi o uno shock, della quantità dichiarata dal regime. Una finestra che è salita produce futuri che salgono, per tutta la durata dell'orizzonte, e quanto precisamente quella media sia nota è l'[incertezza del drift](#the-drift-is-an-estimate).
- **La dispersione è larga quanto lo era la finestra, e non di più** — salvo il fattore dichiarato da un regime. Un periodo di stima calmo fornisce oscillazioni calme e un comovimento rassicurante, e la simulazione produce poi un futuro calmo in perfetta buona fede.

Le cifre che leggono ciò che è effettivamente accaduto — [Value at Risk](value-at-risk.md), [Peggior realizzazione](worst-realization.md), [drawdown massimo](max-drawdown.md) — sono almeno delimitate da una storia che si è verificata. Una simulazione è delimitata solo dalle proprie assunzioni. La curva normale può mostrare una perdita peggiore di qualunque cosa registrata, la cui forma è del modello anziché del mercato; un lungo percorso ricampionato può concatenare blocchi cattivi in un calo che il mercato non ha mai prodotto in un'unica tirata.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "La finestra è l'unica fonte"

    Ogni modalità legge una sola finestra — quella [propria](#why-beta) della simulazione, tutta la storia condivisa dalle posizioni o il periodo scelto al suo interno, non il periodo della pagina: il bootstrap riutilizza le sue righe più recenti che vi rientrano, la curva normale adatta le sue medie, ed entrambi pesano ogni osservazione allo stesso modo, senza peso aggiuntivo su quelle recenti. Una finestra senza un crollo non ne contiene alcuno da estrarre, e una finestra che è salita viene proiettata in avanti in salita, per quanto lungo sia l'orizzonte. La finestra su cui è stato calcolato ogni risultato è pubblicata con esso, con le sue date e il suo conteggio di osservazioni riportati accanto al cono nel passaggio **E se…?** — vedi [Qualità dei dati](data-quality.md).

!!! warning "La curva normale sottostima le code"

    I rendimenti reali di mercato producono movimenti estremi più spesso, e più grandi, di quanto una distribuzione normale consenta. La modalità *Curva normale (GBM)*, costruita su incrementi gaussiani, riporta quindi gli esiti rari come più rari e più miti di quanto siano stati storicamente, e lo fa con maggiore sicurezza all'estremità della distribuzione — la parte che una simulazione del rischio esiste per descrivere. [Value at Risk](value-at-risk.md) copre lo stesso difetto nella sua forma parametrica. Il bootstrap conserva le code della finestra: né più sottili, né più spesse.

!!! warning "La volatilità si raggruppa solo per la durata di un blocco"

    Nella curva normale, la volatilità è un unico numero per l'intero orizzonte, quindi un giorno negativo non rende il giorno successivo più probabile che sia negativo. Il bootstrap conserva il raggruppamento della finestra all'interno di ogni blocco, lungo pochi giorni, e lo perde nelle giunzioni: un periodo turbolento ricampionato dura all'incirca quanto un blocco, non quanto quello da cui proviene, a meno che una *Crisi prolungata* ne dichiari uno. I mercati reali si comportano diversamente: i periodi turbolenti arrivano a raffiche, e le crisi persistono. La peggiore sequenza simulata non è lo stesso oggetto di una crisi storica e non dovrebbe essere confrontata con essa.

!!! warning "Le correlazioni non si rompono mai"

    La curva normale applica una sola matrice di correlazione a ogni futuro; il bootstrap trasporta il comovimento proprio della finestra, e i regimi lo lasciano invariato per costruzione. Nessuno dei due può produrre, a meno che la finestra lo contenga, l'evento che danneggia di più un portafoglio diversificato: correlazioni che salgono verso uno proprio quando i mercati cadono, lasciando che posizioni che si erano compensate cadano invece insieme. [Correlazione](correlation.md) copre la versione misurata, e quanto essa dipenda dalla finestra da cui è stata tratta.

!!! warning "La liquidità resta ferma, e non accade nient'altro"

    La quota di liquidità del portafoglio non cresce né varia lungo l'orizzonte, qualunque cosa possa rendere nella realtà, e la composizione è mantenuta senza ribilanciamento. Anche costi, flussi di cassa e inflazione sono esclusi: il risultato li elenca sotto *Esclusi dal cono*. Più lungo è l'orizzonte, più queste semplificazioni contano.

---

## 🔗 Correlati {: #related }

- 📊 **[Volatilità](volatility.md)** — la misura di dispersione che la curva normale assume come uno dei suoi due parametri
- 🔗 **[Correlazione](correlation.md)** — la struttura di comovimento che la simulazione mantiene fissa lungo ogni percorso
- 📅 **[Annualizzazione osservata](observed-annualization.md)** — la frequenza misurata che trasforma i giorni di calendario in passi, e le statistiche della finestra in statistiche annue
- 📉 **[Value at Risk](value-at-risk.md)** — la stessa domanda sulle code, risposta con rendimenti osservati anziché generati
- ⏮️ **[Replay storico](historical-replay.md)** — un episodio reale applicato al portafoglio attuale, dove non viene generato nulla
- 🧪 **[Qualità dei dati](data-quality.md)** — la finestra e il conteggio di osservazioni da cui sono stati stimati i parametri
