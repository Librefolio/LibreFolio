# 🌦️ Regimi prescritti {: #prescribed-regimes }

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

con $f$ la frequenza osservata della finestra e $m$ il numero di passi coperti dallo shock. Gli intervalli sono convertiti in passi allo stesso modo dell'orizzonte.

- **Crisi prolungata.** Su un anno di passi, lo spostamento si compone in un fattore $0.8$ — un livello inferiore del 20% ogni anno rispetto a quello che darebbe la sola storia — oltre a oscillazioni larghe due volte e mezzo.
- **Shock e recupero.** Nel suo intervallo lo spostamento si compone in $0.65$, un calo del 35% oltre la storia, e sempre per intero: su un orizzonte più breve di due mesi, l'intero calo cade dentro l'orizzonte.

!!! example "Uno shock nei giorni di negoziazione"

    Su una finestra di giorni di negoziazione, $f = 252$, i due mesi dello shock sono $m = 42$ passi. Ognuno di essi sposta ogni posizione di $\ln(0.65)/42 \approx -0.0103$: dopo i 42 passi il livello è $e^{\ln 0.65} = 0.65$ di quello che darebbe la sola storia.

Un regime è **dichiarato, mai stimato**: questi numeri sono l'ipotesi, messa per iscritto, non qualcosa misurato sui tuoi dati. Ogni passo applica lo stesso $k_s$ e lo stesso $\delta_s$ a ogni posizione, il che lascia tra esse le correlazioni della storia.

Quando l'orizzonte è più breve dell'intervallo di un regime, il regime copre solo l'orizzonte, e il risultato lo dice. Per una crisi su un orizzonte di un anno: *Dichiarato su 426 giorni, applicato su 365: il cono risponde alla domanda più breve.*
