# 📊 Crescita composta

Un benchmark di crescita composta rappresenta l'**interesse composto** — il valore cresce in modo esponenziale, il che significa che i rendimenti vengono reinvestiti.

---

## 💡 Significato finanziario

Questo è il modello di crescita naturale per la maggior parte degli asset finanziari e l'ipotesi standard nell'analisi dei flussi di cassa attualizzati (DCF). La crescita composta produce una curva esponenziale che accelera nel tempo — la base della costruzione di ricchezza nel lungo periodo.

---

## 🔢 Formula matematica

$$
y(t) = y_0 \cdot (1 + o) \cdot (1 + r)^t
$$

dove:

- $y_0$ è il valore iniziale (il primo punto della serie base mostrata sul grafico),
- $o$ è l'**Offset**, come decimale (ad es. 0,05 per 5%): uno spostamento verticale espresso come frazione di $y_0$, applicato una volta al valore iniziale,
- $r$ è il tasso di crescita annuo (decimale),
- $t$ è il tempo in anni dal primo punto, con un anno conteggiato come 365 giorni di calendario (Actual/365 Fixed).

Con $o = 0$ questa è la formula dell'**interesse composto** $A = P(1 + r)^t$ con capitalizzazione annuale. La formula generalizzata con $n$ periodi di capitalizzazione all'anno è:

$$
A = P \cdot \left(1 + \frac{r}{n}\right)^{n \cdot t}
$$

Il benchmark Crescita composta non ha un'opzione di frequenza di capitalizzazione: usa la forma annuale $y_0(1+o)(1+r)^t$ sopra, calcolata giorno per giorno (vedi sotto), quindi i suoi unici parametri sono il tasso annuo e l'Offset.

Quando $n \to \infty$ (capitalizzazione continua):

$$
A = P \cdot e^{r \cdot t}
$$

---

## 🔄 Calcolo iterativo (passo giornaliero)

In LibreFolio la curva composta è calcolata **iterativamente**: ogni punto è il valore precedente moltiplicato per il fattore giornaliero, a sua volta elevato al numero di giorni dal punto precedente:

$$
\text{dailyFactor} = (1 + r)^{1/365}
$$

Il primo punto è $y_0(1+o)$ (l'Offset viene applicato una volta, all'inizio). Poi, per ogni punto dati successivo, con $\Delta d_i$ i giorni di calendario dal punto precedente (1 nei giorni consecutivi, di più nei fine settimana e nei giorni festivi):

$$
y_{i+1} = y_i \cdot \text{dailyFactor}^{\,\Delta d_i}
$$

Il fattore viene calcolato una volta e ogni punto è concatenato al precedente. Questo è matematicamente equivalente alla forma chiusa $y_0(1+o)(1+r)^t$, e segue lo stesso principio delle banche che maturano interesse composto su base giornaliera. Poiché le date possono presentare intervalli, ogni punto richiede comunque un elevamento a potenza, con l'intervallo di giorni come esponente.

!!! tip "Regola del 72"

    Una rapida scorciatoia mentale: un investimento che cresce a un tasso annuo del $r$% raddoppia in circa $72/r$ anni. Al 7% → ~10,3 anni.

---

## ⚙️ Parametri

| Parametro | Chiave | Predefinito | Descrizione |
|---|---|---|---|
| Tasso annuo | `annualRate` | 8 | Tasso di crescita composto in percentuale annua. |
| Offset | `offset` | 0 | Spostamento verticale come % del valore base. |

---

## 🔍 Interpretazione

La curva appare come una retta in scala **logaritmica** — questo è il segno rivelatore della crescita esponenziale. Sovrapporre un benchmark di crescita composta a un grafico in scala logaritmica è il modo più chiaro per giudicare se un asset sta crescendo più velocemente o più lentamente di un tasso obiettivo.

:material-link: [Interesse composto su Wikipedia](https://en.wikipedia.org/wiki/Compound_interest){ target="_blank" }
