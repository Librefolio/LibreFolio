# 💡 Stato del risultato

Ogni risultato analitico porta con sé uno stato proprio, distinto dallo [stato dei dati di origine](index.md#source-data-status):
indica se questo singolo valore è stato calcolato e se presenta un'imperfezione nota.

---

## 💡 Interpretazione {: #interpretation }

| Stato del risultato | Significato |
|---|---|
| `ok` | Calcolato senza valori mancanti o obsoleti nei dati di origine, senza nulla escluso da ciò che legge e senza avvisi che ne degradino il risultato |
| `partial` | Calcolato, ma con dati di origine mancanti o obsoleti, qualcosa escluso da ciò che legge, oppure un avviso che ne degrada il risultato |
| `unavailable` | Non calcolato; un codice motivo stabile spiega perché (cronologia insufficiente, dati non disponibili, parametri non validi, un calcolo troppo oneroso da eseguire, ambito o modalità incompatibili, …) |
| `failed` | Il calcolo si è interrotto a causa di un errore che l'analitica non dichiara — un difetto del calcolo, mai un giudizio sui dati. Porta il codice `execution_failed` (*Il calcolo backend non è riuscito.*), il server lo registra e la schermata mostra **Calcolo non riuscito** |

Un fallimento non è un valore indefinito. Una metrica che per dati ben formati non ha davvero alcun valore — la correlazione di una
serie che non si è mai mossa, un indice di Sharpe su volatilità nulla — non fallisce.

Quel valore torna vuoto, contrassegnato come `undefined` in una cella di correlazione o spiegato da un avviso come
`sharpe_undefined`, e il resto del risultato rimane utilizzabile.

Al contrario, un errore che l'analitica non ha previsto non viene mai riportato come metrica indefinita: ciò trasformerebbe un difetto
del calcolo in un'affermazione sui tuoi dati.

### ⚠️ Quando un risultato è parziale {: #when-a-result-is-partial }

Un risultato è `partial` quando vale **una qualsiasi** di queste condizioni:

- è presente un avviso che degrada il risultato;
- un asset dell'ambito che il risultato legge è stato [escluso](exclusions.md#which-results-carry-an-exclusion);
- l'analitica stessa ha escluso qualcosa;
- lo stato del report dei dati di origine su cui il risultato viene valutato è diverso da `ok`. In questo caso viene allegato anche un avviso
  esplicito, così il degrado non viene mai dedotto dal solo stato.

Quel report è quello delle serie utilizzate dal risultato:

- **Un risultato costruito dalle serie per asset dell'ambito** — compresi i KPI, i valori di Value at Risk, il
  drawdown e il confronto quando vengono ricalcolati a partire da quelle serie, sulla composizione corrente o su una porzione — viene
  valutato in base al report della loro preparazione. Quando l'ambito è un portafoglio, quel report viene unito a quello del
  portafoglio stesso.
- **I KPI, i valori di Value at Risk e il drawdown sul TWRR di un portafoglio** vengono valutati in base al report dei dati di origine
  del portafoglio stesso. Una posizione che non è stato possibile valutare, un tasso di cambio mancante o un giorno in cui non è stato
  possibile valutare per intero il patrimonio netto li rende `partial`.
- **Il confronto con un benchmark sul TWRR** viene valutato in base al report del portafoglio più la preparazione del suo
  benchmark, allineati sul calendario condiviso dell'ambito. Un prezzo o un tasso di cambio ivi mantenuto oltre la
  [soglia di obsolescenza](freshness.md#staleness-threshold) — del benchmark o di una posizione — oppure una data persa da esso
  rende il confronto `partial`.

Il report del portafoglio registra ciò che non è stato possibile valutare, non quanto è vecchia una valutazione: un prezzo mantenuto oltre la
soglia di obsolescenza all'interno dello storico del portafoglio non degrada i valori letti sul TWRR. E le posizioni
escluse dall'ambito non sono mai entrate nel calendario del benchmark, quindi la loro esclusione non degrada il confronto.

!!! info "Come leggere un risultato parziale"

    `partial` non significa *errato*. Il valore porta con sé un'imperfezione nota: può basarsi su prezzi o tassi di cambio
    mantenuti oltre la soglia di obsolescenza, oppure rispondere a una domanda leggermente diversa — su un calendario con date incomplete
    o su meno posizioni.

    Il valore e il motivo viaggiano insieme, e vanno letti insieme: un contributo al rischio calcolato
    con due posizioni escluse descrive un portafoglio in cui quelle due sono rimaste ferme, come la liquidità — non il portafoglio così
    com'è.

### 🔢 Il numero minimo di osservazioni {: #the-minimum-number-of-observations }

Le funzioni analitiche rifiutano di rispondere anziché rispondere male. Ognuna dichiara il numero minimo di osservazioni di cui ha bisogno;
sotto tale soglia restituisce `unavailable` con un motivo `insufficient_history`, riportando sia le osservazioni
disponibili sia il numero richiesto. Il contributo al rischio e il confronto con un benchmark, per esempio, richiedono entrambi almeno 20.

- **Value at Risk** conta le sue finestre composte per orizzonte anziché i suoi rendimenti, quindi un orizzonte più lungo richiede una finestra
  più lunga — vedi
  [Value at Risk](../value-at-risk/order-statistic.md#the-observation-count-is-not-the-history-length).
- **[Correlazione](../correlation.md#how-each-cell-is-computed)** non viene mai rifiutata per uno storico breve. La sua soglia minima — un
  parametro regolabile, 20 osservazioni per impostazione predefinita — si applica alla matrice nel suo insieme: ogni coppia condivide un unico calendario,
  quindi sotto la soglia ogni cella restituisce `insufficient` senza alcun coefficiente, in un risultato contrassegnato come `partial`
  anziché `unavailable`.
