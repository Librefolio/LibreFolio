# 🚧 Rifiuti e limiti di dimensione {: #limits }

Una simulazione viene rifiutata, anziché eseguita male, nei casi seguenti. Il rifiuto è esso stesso il risultato — la simulazione torna non disponibile — e il banner di **Cosa succede se…?** ne indica il motivo:

| Rifiuto | Quando | A schermo | Cosa cambiare |
|---|---|---|---|
| Storico troppo ridotto | Meno di 30 osservazioni nella finestra della simulazione | *Storico insufficiente per questo calcolo.* | Nessuna impostazione: lo storico condiviso cresce nel tempo, oppure un broker senza la posizione in un titolo quotato di recente può essere simulato dalla propria pagina |
| Blocco più lungo dello storico | Una lunghezza di blocco richiesta copre più osservazioni di quante ne legga la simulazione | *Parametri di calcolo non validi.* | Un blocco più corto |
| Numero di percorsi | Quasi-Monte Carlo con un numero di percorsi che non è una potenza di due | *Parametri di calcolo non validi.* | Una potenza di due: 4 096, 8 192, 16 384… |
| Troppo grande anche a 1 024 percorsi | Qualsiasi modalità, quando una richiesta oltre i budget supererebbe comunque uno di essi a 1 024 percorsi — in pratica quando 1 024 × giorni dell'orizzonte × posizioni supera 200 000 000 | *Questa simulazione è troppo grande da eseguire, anche abbassando i percorsi a 1.024. Usa un orizzonte più breve.* | Un orizzonte più breve (una richiesta di meno di 1 024 percorsi che rientra come richiesto viene eseguita come richiesto) |
| Sequenza troppo grande | Curva normale con quasi-Monte Carlo, quando posizioni × giorni dell'orizzonte supera 21 201 | *Questa simulazione Quasi-Monte Carlo è troppo grande per essere eseguita. Accorcia l'orizzonte o scegli il campionamento Monte Carlo.* | Un orizzonte più breve, oppure il campionamento Monte Carlo |
| Troppe posizioni | Qualsiasi modalità, quando prendono parte più di 100 posizioni | *Una simulazione può includere al massimo 100 posizioni, e questo portafoglio ne ha di più. Simula invece un broker con meno posizioni.* | Nessuna impostazione: un broker con meno posizioni, simulato dalla propria pagina |

Una richiesta che supera diversi limiti li incontra uno alla volta: ogni rifiuto ne indica uno, e il successivo compare una volta risolto. In ogni conteggio riportato di seguito, le posizioni sono quelle che la simulazione legge, quindi una posizione [esclusa](../data-quality/exclusions.md#exclusions) non è conteggiata in nessuno di essi.

---

## 📦 I budget dei percorsi {: #the-path-budgets }

Due budget limitano ogni simulazione:

| Budget | Tetto |
|---|---|
| percorsi × (giorni dell'orizzonte + 1) | 20 000 000 |
| percorsi × giorni dell'orizzonte × posizioni | 200 000 000 |

Una richiesta che rientra in entrambi i budget viene eseguita come richiesto. Al di sopra di essi la simulazione non viene rifiutata: il numero di percorsi scende alla più grande potenza di due che rientra, mai sotto 1 024. Nel passaggio **Cosa succede se…?** il risultato lo indica — *… percorsi invece di …: quanti ne stanno nel calcolo per questo portafoglio e questo orizzonte.*

!!! example "Dove scendono gli 8 192 percorsi predefiniti"

    - **365 giorni.** 66 posizioni eseguono 8 192 percorsi; 67 ne eseguono 4 096, perché 8 192 × 365 × 67 = 200 335 360.
    - **Oltre 2 440 giorni** il primo budget vincola con qualsiasi numero di posizioni: a 3 650 giorni, 8 192 × 3 651 =
      29 908 992, quindi il conteggio scende a 4 096 (14 954 496).
    - **3 650 giorni, molte posizioni.** Anche il secondo budget vincola: 4 096 percorsi rientrano fino a 13 posizioni
      (4 096 × 3 650 × 13 = 194 355 200).

La simulazione viene rifiutata solo quando non rientrano nemmeno 1 024 percorsi. Poiché 1 024 percorsi restano entro il primo budget a ogni orizzonte offerto, ciò accade solo a causa del secondo: con 100 posizioni, 1 024 percorsi rientrano fino a 1 953 giorni (1 024 × 1 953 × 100 = 199 987 200), e un orizzonte più lungo viene rifiutato.

Oltre 100 posizioni nessuna impostazione aiuta: l'ambito viene rifiutato prima che qualsiasi cosa venga ricampionata o stimata, e non resta che simulare un singolo broker con meno posizioni.

---

## 🔢 La sequenza quasi-Monte Carlo {: #the-quasi-monte-carlo-sequence }

Il rifiuto Sobol indica il numero di dimensioni della sequenza necessarie — una per posizione e per giorno dell'orizzonte — e il limite, 21 201. Il numero di percorsi non vi ha alcun ruolo, e il campionamento Monte Carlo non ha un simile limite.

| Orizzonte | Posizioni ammesse |
|---|---|
| 365 giorni (il valore predefinito) | fino a 58 |
| 3 650 giorni (il più lungo) | fino a 5: cinque richiedono 18 250 dimensioni, sei richiedono 21 900 |

---

## 🧾 Cosa contiene un rifiuto {: #what-a-refusal-carries }

- **Un limite di dimensione** restituisce `resource_limit`: la simulazione è troppo grande per essere eseguita, il che non è né un fallimento né un difetto nei parametri. I suoi dettagli indicano il limite incontrato, il valore raggiunto e il tetto massimo.
- **Il suo `remedy`** indica ciò che riporta la richiesta entro i limiti e sceglie la frase mostrata a schermo. Un rifiuto per limite di dimensione che non indica alcun rimedio, o che indica un rimedio per cui il banner non ha una frase, viene mostrato con la frase generica *Questo calcolo è troppo grande per essere eseguito.*
- **Il rifiuto relativo alla lunghezza del blocco** è invece il rifiuto di un'impostazione: parametri non validi anziché storico insufficiente. Indica la lunghezza richiesta, le osservazioni che copre e le osservazioni che la simulazione legge. Il rimedio è un blocco più corto, poiché non si può avere più storico.
