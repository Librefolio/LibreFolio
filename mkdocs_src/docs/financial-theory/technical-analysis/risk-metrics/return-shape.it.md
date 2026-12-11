# 🌗 La forma dei giorni

Le misure di «Come si muove?» sono l'altro lato di «Quanto può fare male?». Dove le misure di perdita leggono la coda sinistra di una serie — il suo giorno peggiore, il suo mese peggiore, la sua caduta più profonda — queste leggono il resto: i momenti migliori del periodo e com'era un giorno ordinario.

Ognuna è calcolata dal backend a partire dalla stessa serie di rendimenti, sugli stessi giorni, su cui si basano le misure di perdita che le affiancano. Le funzioni condivise si trovano in `backend/app/services/risk/metrics.py` (`return_shape()` e i suoi helper, `largest_rally()`, `best_horizon_window()`) e in `backend/app/services/risk/acquired.py` (`best_realization()`, `average_drawdown()`).

---

## 🧭 Da dove provengono le cifre {: #where-the-figures-come-from }

Nessuna analisi dedicata le calcola. Sono campi delle risposte di cui le misure di perdita hanno già bisogno:

| Risposta | Una serie (scheda Rischio) | Una riga per asset (scheda Correlazione) | Campi |
|---|---|---|---|
| KPI storici | `historical_kpi` | `asset_set_kpi` | `best_realization` (+ data), `positive_observation_share`, `mean_positive_return`, `mean_negative_return`, `longest_positive_run_*`, `omega_ratio`, `downside_deviation`, `extreme_day_ratio` |
| Drawdown | `drawdown_summary` | `asset_set_drawdown` | `largest_rally` (+ date e durata), `average_drawdown` |
| Value at Risk a 30 giorni | `historical_var` | `asset_set_var` | `best_horizon` |

Nella scheda Rischio la serie è quella dell'ambito: il rendimento ponderato per il tempo su un portafoglio o un broker, i rendimenti di prezzo su un asset. Nella scheda Correlazione ogni asset è misurato sui propri rendimenti di prezzo, sul calendario condiviso dalla selezione.

!!! info "Due punti di riferimento"

    - **Intorno allo zero**: le misure basate sul conteggio dei giorni — il giorno migliore, la quota di giorni positivi, la media dei giorni in rialzo e in ribasso,
      la sequenza positiva. Un guadagno è un rendimento superiore a $0$.
    - **Intorno al tasso privo di rischio del lettore**: guadagni contro perdite (Omega) e la semi-deviazione, come ogni misura di «eccesso»
      — vedi [Il tasso privo di rischio](sharpe-ratio.md#risk-free-rate).

    Al tasso predefinito dello 0% i due punti di riferimento coincidono.

In tutta la pagina, $r_1, \dots, r_N$ sono i rendimenti del periodo e $W_0 = 1,\ W_t = \prod_{s \le t}(1 + r_s)$ è l'indice di crescita composta che il [drawdown massimo](max-drawdown.md) percorre.

---

## ☀️ Il giorno migliore {: #best-day }

$$
r_{best} = \max_{i} r_i
$$

Il singolo miglior rendimento del periodo, con la sua data. A parità di rendimento viene riportato quello che si verifica prima. È il gemello della [peggior realizzazione](worst-realization.md): un fatto osservato, non una stima.

**Vuota** («—») quando nessuna osservazione ha guadagnato: $r_{best} \le 0$ non è un «giorno migliore» nel senso indicato dalla scheda, e riportarlo indicherebbe un giorno che ha perso o è rimasto fermo. L'avviso è `best_realization_undefined`, che rende vuote anche la media dei giorni in rialzo e la sequenza positiva.

---

## 📆 I migliori 30 giorni {: #best-30-days }

$$
R^{(n)}_{best} = \max_{k} \prod_{i=k}^{k+n-1} (1 + r_i) - 1
$$

La migliore finestra composta di 30 giorni di calendario che la serie ha effettivamente attraversato, con la prima e l'ultima data. Si legge dalle finestre del [Value at Risk](value-at-risk/index.md) a 30 giorni (`best_horizon`, il gemello del suo `worst_horizon`).

I 30 giorni vengono convertiti in $n = \max(1, \operatorname{round}(30 f / 365))$ osservazioni secondo il [fattore di annualizzazione osservato](observed-annualization.md) $f$ della serie — 21 su una serie quotata nei giorni di negoziazione, 30 su una quotata ogni giorno di calendario — e ogni finestra di $n$ rendimenti consecutivi viene composta. A parità di finestre viene riportata quella che inizia prima.

**Non è troncato a zero**: in un periodo in cui ogni finestra di 30 giorni ha perso, anche la migliore ha perso, e la cifra è negativa. È la verità del periodo, non un valore mancante.

**Vuota** quando il Value at Risk a 30 giorni stesso non è disponibile — meno di 20 finestre composte, cioè $N < n + 19$ rendimenti. Non ha un codice di avviso proprio: la risposta che dovrebbe contenere la finestra è quella che segnala uno storico insufficiente.

Le finestre si sovrappongono, quindi vale anche qui l'avvertenza della [pagina del Value at Risk](value-at-risk/index.md#limitations).

---

## 🚀 Il più grande rialzo {: #largest-rally }

$$
\text{Rally} = \max_{t} \left( \frac{W_t}{\min_{s < t} W_s} - 1 \right)
$$

Il maggiore rialzo da un minimo a un massimo **successivo**, misurato sullo stesso indice composto del [drawdown massimo](max-drawdown.md) — il gemello della caduta peggiore.

Il risultato riporta la data del minimo, la data del massimo e i giorni di calendario tra di essi; a parità di rialzi viene riportato quello che si verifica prima. Il minimo può essere il punto di partenza dell'indice, il giorno precedente al primo rendimento.

Poiché è misurato sui rendimenti, un deposito non è un rialzo: su un portafoglio l'indice è il rendimento ponderato per il tempo, che i movimenti di denaro in entrata e in uscita non fanno salire.

**Mai vuota.** Una serie che non è mai risalita da alcun minimo riporta un rialzo esattamente pari a $0$, senza date e con durata zero: uno zero misurato, non una cifra mancante. Un valore pari a zero (una perdita totale) non può essere il minimo da cui parte un rialzo.

---

## ➕ Giorni positivi {: #positive-days }

$$
p = \frac{\#\{\, i : r_i > 0 \,\}}{N}
$$

La quota di osservazioni con un guadagno. Un giorno a **zero esatto** non conta come positivo — su uno strumento poco movimentato, o laddove un prezzo è invariato rispetto all'osservazione precedente, tali giorni possono essere numerosi, e contarli gonfierebbe la quota.

**Mai vuota**: una serie senza alcun giorno in guadagno ha una quota di $0$.

---

## ⚖️ La media del giorno in rialzo e del giorno in ribasso {: #average-day }

$$
\bar r_{+} = \frac{1}{N_{+}} \sum_{r_i > 0} r_i,
\qquad
\bar r_{-} = \frac{1}{N_{-}} \sum_{r_i < 0} r_i
$$

dove $N_{+}$ e $N_{-}$ sono i numeri delle osservazioni in guadagno e in perdita. Ciascuna è la media solo dei propri giorni; i giorni a zero esatto non entrano in nessuna delle due. Lette insieme alla quota di giorni positivi, distinguono una serie che vince spesso e poco da una che vince raramente e molto.

**Vuota** quando il suo lato è vuoto: senza giorni in guadagno $\bar r_{+}$ resta vuota (avviso `best_realization_undefined`), senza giorni in perdita $\bar r_{-}$ resta vuota (avviso `average_loss_undefined`).

---

## 🔁 La più lunga sequenza positiva {: #positive-streak }

La più lunga sequenza di osservazioni **consecutive** con un guadagno, con la sua prima e ultima data. Un giorno a zero esatto interrompe la sequenza; a parità di sequenze viene riportata quella che si verifica prima.

La lunghezza è contata in osservazioni della serie: su una serie quotata nei giorni di negoziazione, il fine settimana tra venerdì e lunedì non interrompe una sequenza, perché non contiene osservazioni.

**Vuota** in assenza totale di osservazioni in guadagno (avviso `best_realization_undefined`).

---

## 🌊 Sotto il picco, in media {: #average-drawdown }

$$
ADD = \frac{1}{N} \sum_{t=1}^{N} DD_t,
\qquad
DD_t = \frac{W_t - \max_{\tau \le t} W_\tau}{\max_{\tau \le t} W_\tau}
$$

Il drawdown medio: la media della curva sotto il picco, sullo stesso indice composto su cui si basano il [drawdown massimo](max-drawdown.md), l'[indice di Ulcer](ulcer-index.md) e i quantili di drawdown. Dove il massimo riporta il singolo punto più profondo, questo calcola la media di **ogni** giorno — la misura di un periodo trascorso sotto il picco, non di una sola brutta caduta.

È un numero non positivo. La somma comprende anche il punto di partenza dell'indice, dove il drawdown è zero, ma è divisa per il numero di rendimenti $N$ — lo stesso divisore usato dall'indice di Ulcer.

**Mai vuota**: una serie che non è mai scesa sotto un picco precedente riporta $0$.

---

## 📉 La semi-deviazione {: #semi-deviation }

La volatilità delle osservazioni **sotto il tasso privo di rischio**, annualizzata: il denominatore dell'indice di Sortino, che viene pubblicato separatamente. La sua formula e la scelta della convenzione (intorno a una soglia, su $N$) sono nella pagina dell'indice di Sortino — vedi [Deviazione al ribasso](sortino-ratio.md#downside-deviation).

L'app la scrive accanto alla volatilità della stessa serie — *9,8% al ribasso · su un'oscillazione del 13,9%* — perché il confronto è la lettura: quando i rendimenti sono simmetrici intorno alla soglia, la semi-deviazione è circa $1/\sqrt{2} \approx 71\%$ della volatilità; ben sotto tale valore, le cadute sono state più leggere dei rialzi; sopra, più pesanti.

**Mai vuota**: senza nulla sotto la soglia è $0$ — che è proprio il caso che lascia indefiniti l'indice di Sortino e l'Omega.

---

## ➗ Guadagni contro perdite {: #omega }

La misura di spicco del blocco: la somma dei guadagni sopra il tasso privo di rischio divisa per la somma delle carenze sotto di esso, confrontata con **1×**. Ha una pagina propria — vedi [Guadagni contro perdite (Omega)](omega-ratio.md).

**Vuota** quando nessuna osservazione è scesa sotto la soglia (avviso `omega_undefined`).

---

## 🎲 Giorni estremi {: #extreme-days }

$$
\text{Extreme days} = \frac{K}{3},
\qquad
K = \frac{m_4}{m_2^{2}},
\qquad
m_k = \frac{1}{N} \sum_{i=1}^{N} (r_i - \bar r)^k
$$

$K$ è la **curtosi di Pearson** dei rendimenti, calcolata dai momenti della popolazione — il valore che SciPy restituisce come `kurtosis(x, fisher=False)` con il suo stimatore distorto predefinito, non la curtosi in eccesso $K - 3$. Una distribuzione normale ha $K = 3$, quindi la cifra è **1×** su una curva a campana. La calcola `extreme_day_ratio()`.

L'app interpreta la cifra come *quanto più spesso si siano verificati giorni molto grandi, in rialzo o in ribasso, rispetto a quanto darebbe una curva a campana*.

Questa è l'intuizione, e la direzione è corretta, ma non è un rapporto letterale di conteggi: la curtosi è il peso della quarta potenza degli scostamenti rispetto alla varianza al quadrato, quindi misura quanta parte della dispersione si trova nelle **code** anziché vicino alla media.

- **1×** — code come una distribuzione normale della stessa volatilità
- **sopra 1×** — code più grasse: i grandi movimenti, in entrambe le direzioni, trasportano più varianza di quanto consentirebbe una curva a campana; i rendimenti azionari giornalieri si collocano tipicamente ben sopra 1
- **sotto 1×** — code più sottili di una curva a campana, ad es. $0.6\times$ per rendimenti distribuiti uniformemente su un intervallo, $\approx 0.33\times$ per una serie che alterna soltanto due valori

La cifra è simmetrica: non dice se i giorni estremi siano stati guadagni o perdite. Per sapere da quale parte sono caduti, confronta il giorno migliore con la [peggior realizzazione](worst-realization.md).

**Vuota** quando la serie non si muove — meno di due osservazioni, o una deviazione standard campionaria indistinguibile da zero, lo stesso test che lascia indefinito l'indice di Sharpe (avviso `extreme_day_ratio_undefined`).

---

## ➖ Quando una cifra è vuota {: #when-blank }

Una cifra vuota non è mai uno zero. L'app mostra «—» con il motivo, ricavato dall'avviso che la risposta porta; nessuno di questi avvisi contrassegna il risultato come parziale, perché una serie che non ha mai guadagnato, non ha mai perso o non si è mai mossa è completa — solo resa tale.

| Avviso | Rende vuota | Condizione |
|---|---|---|
| `best_realization_undefined` | Giorno migliore, media dei giorni in rialzo, sequenza positiva | Nessuna osservazione sopra zero |
| `average_loss_undefined` | Media dei giorni in ribasso | Nessuna osservazione sotto zero |
| `omega_undefined` | Guadagni contro perdite | Nessuna osservazione sotto il tasso privo di rischio |
| `extreme_day_ratio_undefined` | Giorni estremi | La serie non si muove |

Nella tabella della scheda Correlazione ciascuno di questi è un avviso che nomina gli asset a cui si riferisce. I migliori 30 giorni non hanno un codice proprio (sono vuoti quando il Value at Risk a 30 giorni non è disponibile); la quota di giorni positivi, la semi-deviazione, il più grande rialzo e il drawdown medio sono sempre definiti.

---

## ⚠️ Limiti {: #limitations }

!!! warning "Fatti di un solo periodo, non proprietà dell'asset"

    Il giorno migliore, i migliori 30 giorni e il più grande rialzo sono singoli episodi osservati. Un periodo diverso ne mostrerebbe altri, e un periodo breve potrebbe semplicemente non contenere il tipo di giorno di cui si chiede conto.

!!! warning "Non additivi tra orizzonti diversi"

    Un giorno, 30 giorni e l'intero periodo sono orizzonti diversi: il giorno migliore, i migliori 30 giorni e il più grande rialzo non vanno sommati né confrontati tra loro, ma solo tra soggetti misurati sullo stesso periodo.

---

## 🔗 Correlati {: #related }

- ➗ **[Guadagni contro perdite (Omega)](omega-ratio.md)** — la misura di spicco del blocco
- 📊 **[Indice di Sortino](sortino-ratio.md)** — la semi-deviazione e la sua convenzione
- 📉 **[Drawdown massimo](max-drawdown.md)** — la curva percorsa dal rialzo e dal drawdown medio
- 🔻 **[Peggior realizzazione](worst-realization.md)** — la gemella del giorno migliore
- 📉 **[Value at Risk](value-at-risk/index.md)** — le finestre a 30 giorni da cui si leggono i migliori 30 giorni
