# 📈 Crescita lineare

Un benchmark di crescita lineare rappresenta l'**interesse semplice** — il valore aumenta di un importo assoluto fisso a ogni periodo.

---

## 💡 Significato finanziario

Questo descrive lo scenario in cui **non reinvesti** i guadagni (dividendi, interessi, cedole): i pagamenti in denaro vengono ricevuti ma messi da parte, quindi solo il capitale originario genera rendimenti.

Se invece **reinvesti** quei guadagni — manualmente o automaticamente tramite strumenti ad accumulazione (ad es. ETF ad accumulazione, che reinvestono i dividendi internamente e beneficiano del [differimento fiscale](../../fundamentals/taxation.md#tax-deferral-advantage)) — dovresti aspettarti una **[crescita composta](compound.md)**, in cui i rendimenti generano ulteriori rendimenti.

In pratica, la differenza tra crescita lineare e composta si amplia notevolmente su orizzonti lunghi. È per questo che il benchmark lineare appare come una linea retta, mentre quello composto curva verso l'alto in modo esponenziale.

!!! abstract "Plusvalenze e minusvalenze"

    Quando si vende un asset al di sopra del suo prezzo di acquisto, la differenza è una **plusvalenza**;
    al di sotto, una **minusvalenza**. Ogni giurisdizione ha le proprie regole riguardo alle aliquote fiscali,
    alle soglie del periodo di detenzione, alla durata del riporto delle perdite e ai metodi di
    abbinamento (FIFO, LIFO, identificazione specifica). Per una panoramica teorica, vedi
    [Tassazione ed efficienza fiscale](../../fundamentals/taxation.md).

---

## 🔢 Formula matematica

$$
y(t) = y_0 \cdot (1 + o + r \cdot t)
$$

dove:

- $y_0$ è il valore iniziale (il primo punto della serie base mostrata nel grafico),
- $o$ è l'**Offset**, come decimale (ad es. 0.05 per 5%): uno spostamento verticale espresso come frazione di $y_0$,
- $r$ è il tasso di crescita annuo (espresso come decimale, ad es. 0.07 per 7%),
- $t$ è il tempo in anni dal primo punto, calcolato dividendo i giorni di calendario trascorsi per un valore fisso di 365 (Actual/365 Fixed); non viene applicata alcuna altra convenzione di conteggio dei giorni.

Con $o = 0$ questa è la formula dell'**interesse semplice** $A = P(1 + rt)$.

Nella vista percentuale la linea viene tracciata come $(o + r \cdot t) \times 100$.

---

## ⚙️ Parametri

| Parametro | Chiave | Predefinito | Descrizione |
|---|---|---|---|
| Tasso annuo | `annualRate` | 2 | Tasso di crescita in percentuale all'anno. |
| Offset | `offset` | 0 | Spostamento verticale in % del valore base. |

---

## 🔍 Interpretazione

La linea è perfettamente retta su scala lineare. Qualsiasi punto in cui il prezzo effettivo è *sopra* la linea indica che l'asset ha sovraperformato l'obiettivo; qualsiasi punto *sotto* indica una sottoperformance. Poiché la crescita è additiva, la linea curva verso il basso su scala logaritmica — rendendo facile distinguerla visivamente dalla crescita composta.

:material-link: [Interesse semplice su Wikipedia](https://en.wikipedia.org/wiki/Interest#Simple_interest){ target="_blank" }
