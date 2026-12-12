# ➗ Guadagni contro perdite (Omega)

Il rapporto Omega mette tutto ciò che una serie ha guadagnato sopra una soglia contro tutto ciò che ha perso sotto di essa. Risponde a una domanda che un investitore si pone senza bisogno di alcuna statistica: *per ogni euro perso nei giorni cattivi, quanti ne sono stati guadagnati in quelli buoni?*

A differenza degli indici di [Sharpe](sharpe-ratio.md) e [Sortino](sortino-ratio.md), non divide alcuna media per una dispersione. Confronta due somme degli stessi rendimenti, tagliate a una sola soglia, e quindi legge la distribuzione **intera** — l'entità di ogni guadagno e di ogni perdita — anziché i suoi primi due momenti.

---

## 🔢 Formula {: #formula }

Per $N$ rendimenti di periodo $r_1, \dots, r_N$ e una soglia per periodo $\tau$:

$$
\Omega(\tau) = \frac{\sum_{i=1}^{N} \max(r_i - \tau,\ 0)}{\sum_{i=1}^{N} \max(\tau - r_i,\ 0)}
$$

Il numeratore è la somma di quanto ogni osservazione è salita **sopra** la soglia; il denominatore è la somma di quanto ciascuna è scesa **sotto** di essa. Un'osservazione esattamente sulla soglia non aggiunge nulla a nessuno dei due lati. È ciò che calcola `omega_ratio()`, in `backend/app/services/risk/metrics.py`.

### 🎯 La soglia {: #threshold }

La soglia non viene scelta di volta in volta. È il **tasso privo di rischio** del lettore — l'unico tasso di ogni pagina di rischio, lo stesso usato dall'[indice di Sortino](sortino-ratio.md) e dalla semi-deviazione; vedi [Il tasso privo di rischio](sharpe-ratio.md#risk-free-rate).

Il motore lo riceve come parametro `target_annual_return`, un tasso **annuo effettivo** $R_f$, e lo converte in un tasso effettivo per periodo tramite il fattore di annualizzazione osservato $f$ della serie:

$$
\tau = (1 + R_f)^{1/f} - 1
$$

È la stessa conversione degli indici di Sharpe e Sortino, tramite la stessa funzione (`daily_risk_free_rate`), così le tre misure applicano un solo tasso su un solo periodo — vedi [Annualizzazione osservata](observed-annualization.md) per $f$.

!!! info "Il rapporto in sé non è annualizzato"

    Il fattore $f$ entra **solo** attraverso $\tau$. Entrambe le somme sono calcolate sulle stesse osservazioni, quindi il loro rapporto è un numero puro senza unità di tempo: non c'è nulla da riscalare per $\sqrt{f}$ o per $f$.

    Due Omega misurati su finestre di lunghezza diversa sono quindi direttamente confrontabili come rapporti — anche se la finestra più corta è quella meno affidabile.

Al tasso predefinito dello 0%, $\tau = 0$, e la formula si limita a dividere la somma dei guadagni per la somma delle perdite.

!!! example "Esempio numerico"

    Cinque rendimenti giornalieri: $+2\%$, $-1\%$, $+1\%$, $-0.5\%$, $+0.5\%$, a un tasso privo di rischio dello 0%.

    $$
    \Omega = \frac{2 + 1 + 0.5}{1 + 0.5} = \frac{3.5}{1.5} \approx 2.33
    $$

    Per ogni 1 perso nei due giorni cattivi, circa 2.33 sono stati guadagnati nei tre giorni buoni.

---

## 💡 Come leggerlo {: #interpretation }

Il valore di riferimento è **1×**: i guadagni sopra la soglia equivalgono alle perdite sotto di essa.

| Omega | Che cosa significa il valore |
|---|---|
| $< 1$ | Le perdite sotto la soglia hanno superato i guadagni sopra di essa: nel complesso la serie ha fatto peggio del tasso privo di rischio |
| $= 1$ | Guadagni e perdite si bilanciano esattamente: il rendimento medio è uguale alla soglia |
| $> 1$ | I guadagni hanno superato le perdite: *1.25×* significa 1.25 guadagnati sopra la soglia per ogni 1 perso sotto di essa |

L'app scrive il valore come un multiplo con due decimali — *1.25×* — e la frase del blocco lo legge come *per ogni 1 perso nei giorni cattivi, 1.25 sono stati guadagnati in quelli buoni*.

Con un tasso privo di rischio diverso da zero la frase nomina il tasso usato per la risposta: un «giorno cattivo» è allora qualsiasi giorno sotto quel tasso, non solo un giorno che ha perso denaro.

Il rapporto non è mai negativo (entrambe le somme sono non negative) e non ha limite superiore: una serie le cui poche carenze sono minime può mostrare un Omega molto grande. È una lettura veritiera del periodo, ma di un denominatore piccolo — il caso da guardare due volte.

---

## 🔗 Relazione con l'indice di Sortino e con la semi-deviazione {: #relation-to-sortino }

Omega e l'indice di Sortino condividono la soglia e, tramite essa, il segno. Dividendo numeratore e denominatore di $\Omega$ per $N$ e riordinando si ottiene:

$$
\Omega - 1 = \frac{\sum_i (r_i - \tau)}{\sum_i \max(\tau - r_i,\ 0)} = \frac{\bar r - \tau}{LPM_1(\tau)}
\qquad\text{dove}\qquad
LPM_1(\tau) = \frac{1}{N}\sum_{i=1}^{N} \max(\tau - r_i,\ 0)
$$

L'indice di Sortino ha lo **stesso numeratore** su una diversa misura delle carenze:

$$
So = \frac{\bar r - \tau}{\sqrt{LPM_2(\tau)}}\cdot\sqrt{f}
\qquad\text{dove}\qquad
LPM_2(\tau) = \frac{1}{N}\sum_{i=1}^{N} \min(r_i - \tau,\ 0)^2
$$

e $\sqrt{LPM_2(\tau)}\cdot\sqrt{f}$ è la semi-deviazione annualizzata, la [deviazione al ribasso](sortino-ratio.md#downside-deviation) che pubblicano sia l'indice di Sortino sia il blocco «Come si muove?».

Ne derivano tre conseguenze, ciascuna esatta:

- **Lo stesso segno.** $\Omega > 1$ esattamente quando l'indice di Sortino è positivo, $\Omega = 1$ esattamente quando l'indice di Sortino è nullo e $\Omega < 1$ esattamente quando l'indice di Sortino è negativo.
- **Lo stesso vuoto.** Entrambi sono indefiniti in un solo caso: nessuna osservazione sotto la soglia. Il codice verifica quel caso una volta sola, sulla semi-deviazione (`_no_downside`), per entrambe le misure — così l'app non stampa mai un indice di Sortino mancante accanto a un Omega enorme.
- **Una diversa ponderazione delle perdite.** $LPM_1$ è la carenza *media*; $LPM_2$ eleva al quadrato ogni carenza prima di mediare, quindi poche perdite profonde dominano questo valore.

    Due serie con lo stesso rendimento in eccesso medio e lo stesso totale di carenze hanno lo stesso Omega; quella in cui poche carenze ampie si addensano in pochi giorni ha l'indice di Sortino più basso. Letti insieme, i due indicatori dicono se le perdite sono state molte e piccole oppure poche e grandi.

---

## 📍 Dove compare {: #where-it-appears }

| Superficie | Che cosa mostra | Calcolato da |
|---|---|---|
| Scheda Rischio, blocco «Come si muove?» | La scheda *Come sono fatti i giorni* (nome tecnico *Guadagni contro perdite · Omega*) e la frase di intestazione del blocco | `historical_kpi` (campo `omega_ratio`), sulla serie dell'ambito |
| Scheda Correlazione, tabella «Come si è mosso ciascuno?» | La colonna *Guadagni / perdite*, un valore per ogni asset selezionato | `asset_set_kpi`, un `omega_ratio` per elemento |
| Grafico dell'asset, segnale **Guadagni / perdite mobili (Omega)** | Una linea del rapporto su una finestra mobile, con una linea di riferimento a **1×** (*Guadagni = perdite*) | Segnale `RISK_ROLLING_OMEGA` (`rolling_omega_values`) |

Nella scheda Rischio la serie è quella storica che leggono le schede «Quanto può fare male?»:

- il rendimento ponderato per il tempo su un portafoglio o un broker;
- i rendimenti di prezzo su un asset;
- i pesi odierni riapplicati, su un portafoglio ristretto ad alcuni dei suoi asset — vedi la pagina [Drawdown massimo](max-drawdown.md#formula).

Nella scheda Correlazione ogni asset è misurato sui propri rendimenti di prezzo sul calendario condiviso della selezione.

### 📈 Il segnale mobile {: #rolling-signal }

Il segnale del grafico applica la stessa formula a ogni finestra di $w$ rendimenti di prezzo consecutivi — 90 per impostazione predefinita, tra 2 e 500 — e traccia il risultato alla fine di ogni finestra. La sua soglia è il tasso privo di rischio del lettore, condiviso con le pagine di rischio (il parametro è dichiarato con `x-control: "risk_free_rate"`), non un campo del segnale.

- Una finestra con **nessun rendimento sotto la soglia** non ha alcun valore in quel punto (`null`, mai un numero segnaposto), e il segnale porta l'avviso `undefined_metric_window` con il numero di finestre indefinite. Solo quando **tutte** le finestre sono indefinite il segnale è indisponibile nel suo complesso.
- L'asse parte da 0 e il livello di riferimento è a **1×**: sopra di esso, la finestra ha guadagnato più di quanto ha perso.
- Con una finestra corta su un tratto calmo, il denominatore può contenere una o due piccole carenze e la linea presenta picchi. Il picco è aritmetica reale; impostando manualmente la scala dell'asse si riporta in vista la regione attorno a 1.

---

## 🎛️ Equivalente nell'elaborazione dei segnali — le due semionde raddrizzate, confrontate {: #signal-processing-equivalent }

L'Omega mobile scompone ogni rendimento in eccesso nelle sue due parti **raddrizzate a semionda**, somma ciascuna sulla stessa finestra rettangolare e divide una somma per l'altra:

$$
\Omega_t^{(w)} = \frac{\sum_{i} \max(R_i - \tau,\ 0)}{\sum_{i} \max(\tau - R_i,\ 0)}, \qquad i = t-w+1, \dots, t
$$

È così che è costruito l'[RSI](../indicators/rsi.md), su rendimenti invece che su variazioni di prezzo: con una soglia pari a zero, Omega svolge il ruolo della forza relativa $RS$ dell'RSI. Sulla scala dell'RSI, $100\,\Omega / (1 + \Omega)$, l'esempio qui sopra ($\Omega \approx 2.33$) si colloca a 70, la linea di ipercomprato.

La [pagina dell'RSI](../indicators/rsi.md) leviga invece ciascuna metà con la media esponenziale di Wilder: la finestra rettangolare dimentica un giorno ampio tutto in una volta dopo $w$ osservazioni, mentre l'RSI lo lascia affievolire.

---

## ➖ Quando è vuoto {: #when-it-is-blank }

Omega è indefinito — `null`, mostrato come «—» — quando **nessuna osservazione è scesa sotto la soglia**: il denominatore è zero, e un rapporto su nulla non è un numero grande, ma non è affatto un numero.

Il risultato porta allora l'avviso `omega_undefined` — nella tabella della scheda Correlazione, un avviso di quel codice che nomina gli asset interessati. Non contrassegna il risultato come parziale: la serie è completa, semplicemente non è mai scesa sotto il tasso.

Con un tasso privo di rischio dello 0% questo significa un periodo senza una sola osservazione in perdita. Con un tasso positivo è ancora più raro, perché qualsiasi rendimento sotto il tasso — anche un piccolo guadagno — è una carenza.

---

## ⚠️ Limiti {: #limitations }

!!! warning "Sensibile a un denominatore piccolo"

    Il rapporto non è più stabile della somma delle carenze. Su una finestra corta, o in un periodo calmo con pochi giorni sotto la soglia, un giorno cattivo in più può spostarlo di molto. Il valore descrive il periodo; non è una proprietà dell'asset.

!!! warning "Dipende dalla soglia"

    Omega è una funzione di $\tau$, non un numero unico: alzare il tasso privo di rischio sposta guadagni nel denominatore e abbassa il rapporto. Due Omega sono confrontabili solo se misurati allo stesso tasso — ed è per questo che l'app mostra il tasso usato per la risposta.

!!! warning "Ignora l'ordine dei giorni"

    Come l'indice di Sortino e il [Value at Risk](value-at-risk/index.md), Omega legge la distribuzione, non il percorso: rimescola i rendimenti e non cambia. Quanto sono state profonde e lunghe le cadute è la domanda a cui risponde il [Drawdown massimo](max-drawdown.md).

---

## 🔗 Correlati {: #related }

- 📊 **[Indice di Sortino](sortino-ratio.md)** — lo stesso numeratore, sulla semi-deviazione
- 📐 **[Indice di Sharpe](sharpe-ratio.md)** — dove è spiegato il tasso privo di rischio
- 🌗 **[La forma dei giorni](return-shape.md)** — le altre misure di «Come si muove?»
- 🗓️ **[Annualizzazione osservata](observed-annualization.md)** — il fattore che converte il tasso annuo nella soglia
