# 💡 Stato del risultato

## 💡 Interpretazione {: #interpretation }

Ogni risultato analitico porta uno stato proprio, distinto da quello dei dati di origine:

| Stato del risultato | Significato |
|---|---|
| `ok` | Calcolato senza nulla di mancante o obsoleto nei suoi dati di origine, senza nulla di escluso da ciò che legge e senza avvisi degradanti |
| `partial` | Calcolato, ma con dati di origine mancanti o obsoleti, qualcosa escluso da ciò che legge, o un avviso degradante |
| `unavailable` | Non calcolato; un codice di motivazione stabile spiega perché (storia insufficiente, dati non disponibili, parametri non validi, un calcolo troppo grande da eseguire, perimetro o modalità incompatibili, …) |
| `failed` | Il calcolo si è interrotto su un errore che l'analisi non dichiara — un difetto del calcolo, mai un giudizio sui dati. Porta il codice `execution_failed` (*Il calcolo backend non è riuscito.*), il server lo registra nei log, e la schermata mostra **Calcolo fallito** |

Un fallimento non è un valore indefinito. Una metrica che genuinamente non ha valore per dati ben formati — la correlazione di una serie che non si è mai mossa, un indice di Sharpe su volatilità zero — non fallisce: quel valore torna vuoto, contrassegnato `undefined` in una cella di correlazione o spiegato da un avviso come `sharpe_undefined`, e il resto del risultato resta utilizzabile. Viceversa, un errore che l'analisi non ha previsto non viene mai riportato come una metrica indefinita: ciò trasformerebbe un difetto del calcolo in un'affermazione sui tuoi dati.

Un risultato è `partial` quando **una qualsiasi** di queste condizioni vale: è presente un avviso che degrada il risultato; un asset del perimetro che il risultato legge è stato [escluso](exclusions.md#which-results-carry-an-exclusion); l'analisi stessa ha escluso qualcosa; oppure lo stato del report sui dati di origine su cui il risultato è giudicato è qualcosa di diverso da `ok`. Nell'ultimo caso viene anche allegato un avviso esplicito, così il degrado non è mai dedotto dal solo stato.

Quel report è quello delle serie che il risultato ha consumato:

- un risultato costruito dalle serie per asset del perimetro — inclusi i KPI, le cifre del Value at Risk, il drawdown e il confronto quando sono riprodotti da quelle serie, sulla composizione attuale o su una porzione — è giudicato sul report della loro preparazione, unito, quando il perimetro è un portafoglio, al report proprio del portafoglio;
- sul TWRR di un portafoglio, i KPI, le cifre del Value at Risk e il drawdown sono giudicati sul report sui dati di origine proprio del portafoglio: se la storia del portafoglio stessa è incompleta — una posizione che non ha potuto essere valorizzata, un tasso di cambio mancante, un giorno in cui il patrimonio netto non ha potuto essere valorizzato per intero — sono comunque `partial`, con l'avviso. Quel report traccia ciò che non ha potuto essere valorizzato, non quanto sia vecchia una valorizzazione, quindi un prezzo mantenuto oltre la soglia di obsolescenza dentro la storia del portafoglio non li degrada;
- il confronto con un benchmark sul TWRR è giudicato sul report del portafoglio più la preparazione del suo benchmark, allineato sul calendario condiviso del perimetro: un prezzo o un tasso di cambio su quel calendario mantenuto oltre la [soglia di obsolescenza](freshness.md#staleness-threshold) — del benchmark o di una posizione — o una data persa da esso, lo rende comunque `partial`; le posizioni escluse dal perimetro non sono mai entrate in quel calendario, quindi la loro esclusione non lo fa.

!!! info "Come leggere un risultato partial"

    `partial` non significa *sbagliato*. Significa che il valore porta un'imperfezione nota: può poggiare su prezzi o tassi di cambio mantenuti oltre la soglia di obsolescenza — stessa finestra, stesse posizioni — oppure rispondere a una domanda leggermente diversa da quella posta, su un calendario con date incomplete o su meno posizioni. Il valore e il motivo viaggiano insieme nello stesso payload, e vanno letti insieme: un contributo al rischio calcolato con due posizioni escluse descrive un portafoglio in cui quelle due sono rimaste ferme, come liquidità — non il portafoglio così com'è.

Le analisi preferiscono anche rifiutarsi di rispondere piuttosto che rispondere male. Ognuna dichiara il numero minimo di osservazioni di cui ha bisogno, e sotto quella soglia minima non viene calcolata affatto: il risultato torna `unavailable` con una motivazione `insufficient_history` che riporta sia le osservazioni disponibili sia il numero richiesto. Il contributo al rischio e il confronto con un benchmark, per esempio, ne richiedono entrambi almeno 20. Le cifre del Value at Risk contano le loro finestre composte sull'orizzonte anziché i loro rendimenti, quindi un orizzonte più lungo richiede una finestra più lunga — vedi [Value at Risk](../value-at-risk/order-statistic.md#the-observation-count-is-not-the-history-length). La [correlazione](../correlation.md#how-each-cell-is-computed) è un'eccezione: non viene mai rifiutata per storia breve. La sua soglia minima — un parametro regolabile dell'analisi, 20 osservazioni per impostazione predefinita — si applica alla matrice nel suo complesso: ogni serie condivide un unico calendario, quindi ogni coppia ha lo stesso numero di osservazioni, e sotto la soglia ogni cella torna `insufficient` senza coefficiente, in un risultato marcato `partial` anziché `unavailable`.
