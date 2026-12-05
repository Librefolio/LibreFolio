# 🌊 Onda sinusoidale

Un benchmark a onda sinusoidale rappresenta un'**oscillazione periodica**. È l'unico benchmark non basato sulla crescita in LibreFolio.

---

## 💡 Significato finanziario

Utile per:

- Modellare la **stagionalità** (ad es. materie prime agricole, valute legate al turismo).
- Fornire un riferimento visivo per gli **schemi ciclici** che i trader sospettano nei dati.
- Testare la pipeline di rendering con una forma d'onda analitica nota.

---

## 🔢 Formula matematica

$$
y(t) = y_0 \cdot \left(1 + \frac{\text{offset}}{100} + \frac{A}{100} \cdot \sin\!\left(\frac{2\pi t}{T}\right)\right)
$$

dove:

- $A$ è l'ampiezza in % del valore base, ovvero la semiampiezza (da zero al picco), quindi la curva si muove di $A$% sopra e sotto la sua linea centrale e l'ampiezza picco-picco è $2A$%,
- $T$ è il periodo in giorni,
- $t$ è il numero di giorni dal primo punto dati,
- $y_0$ è il valore base (primo punto dati),
- $\text{offset}$ è uno spostamento verticale in % del valore base.

---

## ⚙️ Parametri

| Parametro | Chiave | Predefinito | Descrizione |
|---|---|---|---|
| Ampiezza | `amplitude` | 15 | Semiampiezza (da zero al picco) in % del valore base; l'ampiezza picco-picco è il doppio di questo valore. |
| Periodo | `period` | 45 | Durata del ciclo completo in giorni. |
| Offset | `offset` | 0 | Spostamento verticale in % del valore base. |

---

## 🔍 Interpretazione

Se il prezzo effettivo segue approssimativamente il riferimento sinusoidale, il mercato presenta una componente ciclica rilevabile a quella frequenza. Le deviazioni dalla sinusoide suggeriscono shock non periodici o deriva del trend. Regolando il parametro del periodo è possibile esplorare diverse lunghezze di ciclo — realizzando di fatto una versione manuale dell'analisi spettrale.

:material-link: [Onda sinusoidale su Wikipedia](https://en.wikipedia.org/wiki/Sine_wave){ target="_blank" }
