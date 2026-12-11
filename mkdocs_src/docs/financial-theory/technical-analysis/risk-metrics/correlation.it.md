# 🔗 Correlazione

La correlazione misura **come due posizioni si muovono l'una rispetto all'altra**. È la metrica che stabilisce se un portafoglio è realmente diversificato o semplicemente lungo: possedere molte cose non è diversificazione se quelle cose salgono e scendono insieme.

---

## 🔢 Formula {: #formula }

Per due serie di rendimenti $r_i$ e $r_j$ osservate sugli stessi $N$ periodi, il coefficiente di correlazione di Pearson è la loro covarianza normalizzata per le rispettive deviazioni standard:

$$\rho_{i,j} = \frac{\mathrm{Cov}(r_i, r_j)}{\sigma_i \, \sigma_j}$$

con gli stimatori campionari non distorti ($N-1$):

$$\mathrm{Cov}(r_i, r_j) = \frac{1}{N-1} \sum_{t=1}^{N} (r_{i,t} - \bar{r_i})(r_{j,t} - \bar{r_j}) \qquad \sigma_i = \sqrt{\frac{1}{N-1} \sum_{t=1}^{N} (r_{i,t} - \bar{r_i})^2}$$

Dividere per le due deviazioni standard è ciò che rende il risultato confrontabile: la covarianza è espressa in unità di rendimento al quadrato e cresce con la volatilità dei suoi input, mentre $\rho$ è un numero puro limitato tra $-1$ e $+1$, qualunque siano gli asset.

!!! info "La correlazione è calcolata dopo la conversione di valuta"

    I rendimenti entrano nel calcolo già convertiti nella valuta di destinazione richiesta per l'analisi — la stessa regola per un portafoglio e per un insieme di asset. Il valore descrive quindi ciò che ha sperimentato un detentore che misura in quella valuta, movimenti del tasso di cambio inclusi — non ciò che lo strumento ha fatto nella sua valuta di origine. Due asset quotati in valute diverse vengono confrontati sulla stessa base convertita.

---

## 💡 Interpretazione {: #interpretation }

Il coefficiente ha tre punti di riferimento, e solo tre che non richiedono alcuna convenzione:

| Valore | Significato |
|---|---|
| $\rho = +1$ | Le due serie si muovono in perfetto sincronismo: una è una funzione lineare positiva esatta dell'altra |
| $\rho = 0$ | Nessuna relazione **lineare** tra le due serie nella finestra osservata |
| $\rho = -1$ | Opposizione perfetta: una serie è una funzione lineare negativa esatta dell'altra |

Tutto ciò che sta tra quei poli è una questione di grado. Per rendere leggibile la matrice, LibreFolio interpreta ogni coefficiente in una di quattro fasce, ovunque produca una matrice di correlazione — nella scheda Rischio della dashboard e in quella della pagina di un broker, e nella [scheda Correlazione](../../../user/assets/correlation.md#correlation) della pagina Asset — nel tooltip di ogni cella e nelle due liste di coppie accanto alla matrice:

| Fascia | Intervallo | Lettura mostrata |
|---|---|---|
| Alta | $\rho > 0.7$ | si muovono insieme |
| Moderata | $0.3 \le \rho \le 0.7$ | si muovono in parte insieme |
| Bassa | $-0.3 < \rho < 0.3$ | si muovono in modo indipendente |
| Inversa | $\rho \le -0.3$ | si muovono in direzioni opposte |

Le soglie sono simmetriche rispetto allo zero, quindi un coefficiente debole viene letto come indipendenza qualunque sia il suo segno: $\rho = -0.01$ non è prova che due asset si compensino. Le due liste mantengono solo i casi netti — *i più simili* della fascia alta, *quelli che si compensano* della fascia inversa — e una coppia con $\rho \ge 0.9$ è ulteriormente contrassegnata come *quasi identica*: due strumenti che, in pratica, sono un'unica esposizione. Una cella senza coefficiente non ricade in nessuna fascia: una correlazione sconosciuta non viene mai letta come una correlazione bassa.

Le fasce sono ausili di lettura, non verdetti. Non esiste un livello al quale una coppia diventi "troppo correlata", perché la risposta dipende da quanto del portafoglio rappresentano quelle due posizioni — una domanda a cui la sola matrice di correlazione non può rispondere.

### 🧩 Perché la matrice risponde a "Sono diversificato?" {: #why-the-matrix-answers-am-i-diversified }

Il numero di posizioni è un conteggio; la diversificazione è un comportamento. Dieci posizioni che rispondono tutte allo stesso driver si comportano, in un mese negativo, come una sola posizione detenuta dieci volte. La matrice di correlazione è ciò che rende visibile questo: è la mappa delle relazioni, non un verdetto su di esse.

Leggila per struttura più che per singoli valori — i cluster di posizioni che si muovono insieme, le coppie che davvero non si muovono insieme, e se un presunto diversificatore si comporta davvero come tale. La diagonale non porta alcuna informazione: ovunque contenga un valore, quel valore è $+1$ per costruzione — ma la cella diagonale di una serie piatta è `undefined`, e una matrice al di sotto della soglia minima di osservazioni non contiene alcun valore (vedi [Come viene calcolata ogni cella](#how-each-cell-is-computed)).

L'ordine predefinito della matrice serve a questa lettura. Dispone gli asset tramite clustering agglomerativo con legame medio sulla distanza

$$d_{ij} = 1 - |\rho_{ij}|$$

così che le coppie fortemente legate — nella stessa direzione o in direzioni opposte — finiscano l'una accanto all'altra, e i cluster si mostrino come blocchi. Legame medio anziché legame singolo, perché il legame singolo crea catene: due gruppi non correlati uniti attraverso un solo asset intermedio verrebbero disegnati come un unico blocco. Una coppia senza coefficiente è collocata alla distanza massima, $d_{ij} = 1$, così che un valore mancante non possa mai trascinare due asset nello stesso blocco; i pareggi sono risolti per posizione, quindi la stessa matrice produce sempre lo stesso ordine.

La correlazione risponde a *come* le posizioni si muovono insieme. Non dice nulla su **quanto** del portafoglio rappresenti ciascuna, ed è per questo che va letta insieme a [Concentrazione](concentration.md) e [Contributo al Rischio](risk-contribution.md): una forte correlazione tra due posizioni marginali conta molto meno di una moderata tra le due più grandi.

---

## 🧮 Come viene calcolata ogni cella {: #how-each-cell-is-computed }

Ogni cella della matrice restituisce uno di tre stati, e ogni cella riporta il numero di osservazioni su cui è stata valutata, insieme al dato di copertura del calendario (vedi sotto).

| Stato della cella | Quando | Cosa viene pubblicato |
|---|---|---|
| `ok` | Il calendario condiviso contiene osservazioni sufficienti e nessuna delle due serie è piatta | Il coefficiente, limitato a $[-1, +1]$ |
| `insufficient` | Il calendario condiviso contiene meno osservazioni del minimo richiesto — ogni cella della matrice è allora in questo stato | Nessun valore — il conteggio è pubblicato senza coefficiente |
| `undefined` | Almeno una delle due serie ha varianza (numericamente) nulla | Nessun valore — una serie che non si muove mai non ha una direzione da condividere |

Il minimo è applicato alla **matrice nel suo complesso**, non coppia per coppia. Poiché ogni serie sta sullo stesso calendario condiviso (vedi sotto), ogni coppia è calcolata esattamente sulle stesse date, quindi c'è un unico conteggio di osservazioni per l'intera matrice: o supera la soglia oppure no, e quando non la supera ogni cella è segnalata come insufficiente. Una storia breve non lascia quindi mai alcune coppie calcolate e altre vuote — accorcia il calendario, e con esso il campione, per tutte le coppie contemporaneamente. La soglia predefinita è di 20 osservazioni, ed è un parametro regolabile dell'analisi (`min_observations`) anziché una regola codificata in modo fisso.

Ogni stato diverso da `ok` che si verifica almeno una volta genera anche un avviso sul risultato — rispettivamente `insufficient_pair_history` e `flat_series` — così una matrice totalmente o parzialmente inutilizzabile lo dichiara esplicitamente invece di lasciare che le celle vuote vengano interpretate. Nonostante il nome, `insufficient_pair_history` riguarda sempre l'intera matrice.

Un terzo avviso, `low_pair_coverage`, riguarda il calendario stesso anziché una cella. L'analisi ha un secondo parametro regolabile, `min_coverage` (predefinito 0.6, ovvero 60%): quando la copertura del calendario condiviso sul periodo richiesto è inferiore a questa soglia, viene generato l'avviso. È esattamente ciò che causa una storia breve, poiché accorcia il calendario. La copertura è un unico valore per l'intera matrice, quello delle osservazioni del calendario rispetto a quelle del periodo richiesto, e ogni cella lo riporta; le coppie non vengono mai giudicate sulla propria copertura, perché condividono tutte le stesse date. La soglia di copertura non cambia lo stato di una cella: le celle possono ancora essere `ok` mentre l'avviso segnala che la finestra è molto più breve di quanto richiesto. Una serie piatta, al contrario, svuota solo la propria riga e la propria colonna e lascia intatte tutte le altre correlazioni.

!!! info "Tutte le serie condividono un unico calendario"

    Prima che venga calcolata qualsiasi correlazione, ogni serie nell'ambito viene allineata su un unico calendario condiviso: una data entra nell'analisi solo se **ogni** posizione può essere valorizzata in quella data nella valuta di destinazione. Le coppie non vengono quindi mai calcolate su date non corrispondenti o interpolate — ma il costo è collettivo, perché una data che fallisce per una posizione viene scartata per tutte. Una posizione con una storia breve — una che non può essere valorizzata prima dell'inizio richiesto — accorcia la finestra per l'intera matrice: il calendario inizia alla prima data in cui ogni posizione può essere valorizzata, e il report sulla qualità dei dati nomina le posizioni interessate anziché elencare le date saltate. Un vuoto all'interno di una storia non rimuove date: un prezzo mancante, come un tasso di cambio mancante, viene sostituito con l'ultimo noto, mantenuto senza limite di età, e il report conta come punti mantenuti solo quelli portati oltre la [soglia di obsolescenza](data-quality/freshness.md#staleness-threshold). Una volta avviato il calendario, una data viene scartata solo se qualche posizione non ha ancora alcun valore in quella data nella valuta di destinazione, e tali date sono elencate nel report come incomplete. Vedi [Qualità dei Dati](data-quality/index.md).

    Quando la matrice è costruita su un insieme di asset scelti direttamente, senza alcun portafoglio alle spalle, un asset **senza alcuna serie di prezzi** non è una storia breve ma una storia assente: viene escluso dall'ambito prima che il calendario sia costruito. Il risultato lo elenca come escluso — con il motivo `no_price_source` quando non gli è assegnata alcuna fonte di prezzo e nessun prezzo è mai stato registrato per esso, `missing_price` altrimenti — genera un avviso `assets_excluded` ed è contrassegnato come `partial`. L'asset non compare come riga piatta e non accorcia la finestra per gli altri asset. Vedi [Esclusioni](data-quality/exclusions.md#exclusions).

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "La correlazione vede solo la parte lineare di una relazione"

    $\rho$ misura quanto bene la relazione tra due serie è descritta da una linea retta. Una dipendenza reale ma curva — per esempio un asset che reagisce solo ai grandi movimenti di un altro — può produrre un coefficiente vicino a zero. Una correlazione bassa significa "nessun legame lineare rilevato in questa finestra", mai "queste posizioni non sono correlate".

!!! warning "Un solo numero per l'intera finestra"

    Una correlazione è una media sul periodo richiesto. Una coppia rimasta non correlata per gran parte della finestra e mossa insieme nel momento peggiore produce una media rassicurante. È questa l'asimmetria ben documentata della diversificazione: le correlazioni osservate in condizioni tranquille non sono una promessa sul comportamento sotto stress, quando posizioni che sembravano indipendenti smettono spesso di esserlo. La matrice descrive la finestra su cui è stata misurata, e nulla più.

!!! warning "La correlazione non è causalità, e non è grandezza"

    Due asset possono essere fortemente correlati attraverso un driver comune senza alcuna relazione tra loro. E la correlazione non dice nulla sulla dimensione: una coppia correlata a $+1$, in cui un asset si muove violentemente e l'altro quasi per nulla, condivide la direzione, non il rischio. La grandezza appartiene alla [Volatilità](volatility.md), il peso appartiene al [Contributo al Rischio](risk-contribution.md).

---

## 🔗 Correlati {: #related }

- 🧩 **[Concentrazione](concentration.md)** — quanto del portafoglio rappresenta effettivamente ogni posizione
- ⚖️ **[Contributo al Rischio](risk-contribution.md)** — quali posizioni determinano il rischio di portafoglio una volta combinati correlazione e peso
- 📊 **[Volatilità](volatility.md)** — la grandezza che la correlazione normalizza deliberatamente
- 🧪 **[Qualità dei Dati](data-quality/index.md)** — il calendario condiviso, e quanto una data mancante costa all'intera matrice
