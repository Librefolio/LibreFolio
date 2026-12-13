# 📊 Indice di Sortino

L'indice di Sortino è una modifica dell'indice di Sharpe che penalizza solo la **volatilità al ribasso**. Riconosce che gli investitori sono principalmente preoccupati delle perdite, non delle sorprese al rialzo.

---

## 🔢 Formula {: #formula }

$$
So = \frac{R_p - R_f}{\sigma_d}
$$

dove:

- $R_p$ = rendimento del portafoglio (annualizzato)
- $R_f$ = tasso privo di rischio (o rendimento minimo accettabile)
- $\sigma_d$ = **deviazione al ribasso** (annualizzata)

In LibreFolio la soglia è il **tasso privo di rischio** del lettore: l'unico tasso annuo fisso impostato nel campo del tasso di ogni pagina di rischio (sotto la riga del periodo nella scheda Rischio di un singolo asset, accanto a **Confronta con** nelle altre), 0% finché non viene impostato, e lo stesso valore del $R_f$ dell'indice di Sharpe e della soglia di [Guadagni contro perdite (Omega)](omega-ratio.md) e della semi-deviazione. Quale tasso scegliere, e perché un titolo a breve termine piuttosto che un'obbligazione a lungo termine, è spiegato in [Il tasso privo di rischio](sharpe-ratio.md#risk-free-rate).

!!! info "Come la soglia entra nel calcolo"

    La soglia — il rendimento minimo accettabile — è fornita come tasso **effettivo annuo** e convertita in un tasso **effettivo per periodo** tramite la stessa conversione usata dall'indice di Sharpe:

    $$
    r_{period} = (1 + r_{annual})^{1/f} - 1
    $$

    dove $f$ è lo stesso fattore di annualizzazione che scala la deviazione al ribasso, misurato dai dati osservati — vedi [Annualizzazione osservata](observed-annualization.md). Tale soglia per periodo viene poi sottratta da ciascun rendimento del periodo, sia nei rendimenti in eccesso sia all'interno della deviazione al ribasso di seguito, così un'unica definizione di "accettabile" governa sia il numeratore sia il denominatore.

### 📐 Deviazione al ribasso {: #downside-deviation }

$$
\sigma_d = \sqrt{\frac{1}{N} \sum_{i=1}^{N} \min(R_i - R_f, 0)^2}
$$

Solo i rendimenti **al di sotto** della soglia contribuiscono alla deviazione al ribasso. I rendimenti al di sopra della soglia danno un contributo nullo.

---

## ⚖️ Due convenzioni sulla deviazione al ribasso {: #two-downside-conventions }

Due grandezze diverse vengono comunemente chiamate "deviazione al ribasso", e differiscono in due modi — uno trascurabile, uno decisivo.

| | Punto di riferimento | Divisore |
|---|---|---|
| **Convenzione della soglia** (usata qui) | Una soglia **scelta** — il rendimento minimo accettabile | $N$, tutte le osservazioni |
| **Convenzione della media** | La **media campionaria della serie stessa** | $N - 1$, le osservazioni meno una |

**Il divisore è la differenza trascurabile.** Quando la soglia coincide con la media campionaria, i due risultati differiscono solo per il fattore $\sqrt{N/(N-1)}$ — su un anno di osservazioni giornaliere, circa due parti su mille. È una scelta contabile, non un cambiamento di significato.

**Il punto di riferimento è quello decisivo**, e il divario che apre non ha limite superiore. I valori seguenti derivano direttamente dalle due definizioni applicate a serie costruite — sono calcoli aritmetici che un lettore può riprodurre, non il risultato di un'esecuzione di LibreFolio:

| Serie su 250 osservazioni | Convenzione della media | Convenzione della soglia (soglia $= 0$) |
|---|---|---|
| **Perde esattamente lo 0,5% ogni giorno** | **0,000000** | **0,005000** |
| Alterna $+1\%$ e $-1\%$ attorno allo zero | 0,007085 | 0,007071 |
| Guadagna esattamente lo 0,5% ogni giorno | 0,000000 | 0,000000 |

La prima riga racchiude tutta l'argomentazione. Un portafoglio che perde mezzo punto percentuale **ogni singolo giorno per un anno** non si discosta mai dalla propria media, perché la sua media *è* quella perdita giornaliera — quindi la convenzione della media misura il suo rischio al ribasso come esattamente zero. Se interrogata su quanto la serie sia scesa sotto zero, la convenzione della soglia risponde che vi è scesa in ognuno dei 250 giorni.

!!! warning "Non sono due stime della stessa grandezza"

    Le due convenzioni rispondono a domande diverse. Misurare rispetto alla media della serie stessa chiede *quanto sono incoerente rispetto a me stesso*; misurare rispetto a una soglia scelta chiede *quanto scendo sotto ciò che ho richiesto*. Solo la seconda può segnalare che perdere in modo costante è un rischio — la prima, per costruzione, non può vedere una perdita che non varia mai.

    Nessuna delle due è sbagliata in generale. La convenzione della media appartiene naturalmente all'ottimizzazione di portafoglio, dove la grandezza da minimizzare è la dispersione attorno alla media che l'allocazione raggiunge. La domanda al centro di questa pagina è l'altra: la soglia è qualcosa che l'investitore dichiara in anticipo, e l'indice riporta il risultato rispetto ad essa.

LibreFolio usa la **convenzione della soglia con il divisore $N$** — la formula indicata sopra. La soglia è un parametro esplicito dell'analisi ed è zero a meno che non venga impostata su qualcos'altro, quindi per impostazione predefinita la domanda posta è *quanto è sceso il portafoglio sotto il punto di pareggio, e se il suo risultato è stato al di sopra di esso*.

---

## 💡 Interpretazione {: #interpretation }

| Indice di Sortino | Cosa significa il valore |
|---|---|
| $< 0$ | Il rendimento non ha raggiunto la soglia: il numeratore è negativo qualunque sia stata la deviazione al ribasso |
| $0 - 1.0$ | Meno di un'unità di rendimento in eccesso per unità di deviazione al ribasso |
| $1.0 - 2.0$ | Da una a due unità di rendimento in eccesso per unità di deviazione al ribasso |
| $> 2.0$ | Più di due unità di rendimento in eccesso per unità di deviazione al ribasso — poco comune su periodi lunghi, molto meno comune su periodi brevi e favorevoli |

!!! warning "Leggi la scala prima di leggere il numero"

    Questi intervalli sono espressi in unità di deviazione **al ribasso**, quindi un indice di Sortino e un indice di Sharpe con lo stesso valore numerico non sono la stessa affermazione su un portafoglio. E, come per qualsiasi indice di questa famiglia, il valore dipende dalla finestra e dalla classe di attività su cui è stato misurato: un breve periodo favorevole e un ciclo di mercato completo non producono cifre confrontabili, nemmeno per lo stesso portafoglio. La tabella dice cosa *è* il numero, non se è buono.

!!! example "Esempio numerico"

    Rendimento del portafoglio: 12%, tasso privo di rischio: 3%, deviazione al ribasso: 10%

    $$So = \frac{0.12 - 0.03}{0.10} = 0.90$$

    Confronta con l'indice di Sharpe (se σ totale = 15%): $S = 0.60$. L'indice di Sortino è più alto perché la volatilità al rialzo è esclusa.

---

## 📊 Sharpe vs Sortino {: #sharpe-vs-sortino }

| Aspetto | Sharpe | Sortino |
|--------|--------|---------|
| **Misura del rischio** | Deviazione standard totale | Solo deviazione al ribasso |
| **Penalizza il rialzo?** | Sì ❌ | No ✅ |
| **Ideale per** | Distribuzioni dei rendimenti simmetriche | Rendimenti asimmetrici / con skew |
| **Esempio** | Indice di mercato ampio | Strategie su opzioni, portafogli concentrati |

### 🔑 Quando preferire Sortino {: #when-to-prefer-sortino }

- **Distribuzioni asimmetriche**: strategie con guadagni occasionali elevati ma perdite controllate
- **Portafogli basati su opzioni**: payoff intrinsecamente asimmetrici
- **Azioni growth**: tendono ad avere distribuzioni dei rendimenti con asimmetria positiva
- **Qualsiasi investitore** a cui interessa il rischio al ribasso più del rischio totale

---

## 🎛️ Equivalente nell'elaborazione del segnale — Un rivelatore RMS a semionda {: #signal-processing-equivalent }

Il segnale del grafico **Semi-deviazione mobile** tiene solo la parte di ogni rendimento sotto l'obiettivo, la eleva al quadrato, ne fa
la media su una finestra rettangolare di $w$ osservazioni (30 per impostazione predefinita) e ne prende la radice:

$$
d_t^{(w)} = \sqrt{\frac{1}{w}\sum_{i=t-w+1}^{t} \min(R_i - R_f,\ 0)^2}\ \times \sqrt{f}
$$

Il $\min(\cdot, 0)$ è un **raddrizzatore a semionda**: la metà superiore dell'onda viene tagliata prima di misurare la potenza, così un
rialzo non aggiunge nulla e un ribasso aggiunge il proprio quadrato. Il divisore è l'intera finestra $w$, non il numero dei ribassi — la
convenzione di [Due convenzioni sulla deviazione al ribasso](#two-downside-conventions) — quindi una finestra senza un solo ribasso legge
zero, un valore definito.

Rispetto alla [volatilità mobile](volatility.md#signal-processing-equivalent), che misura l'energia di entrambe le metà
attorno alla loro media, lo scarto tra le due linee legge l'asimmetria della finestra. Per rendimenti distribuiti uniformemente attorno
all'obiettivo, la semi-deviazione vale circa $\sigma/\sqrt{2}$; ben al di sotto di questo valore, l'energia stava nei rialzi.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Distorsione da campione piccolo"

    La deviazione al ribasso richiede un numero sufficiente di punti dati sotto la soglia. Con pochi rendimenti negativi (ad es., brevi periodi di mercato rialzista), la stima diventa inaffidabile e l'indice di Sortino può risultare ingannevolmente alto.

---

## 🔗 Correlati {: #related }

- 📐 **[Indice di Sharpe](sharpe-ratio.md)** — Variante con volatilità totale
- ➗ **[Guadagni contro perdite (Omega)](omega-ratio.md)** — Lo stesso numeratore, rapportato alla carenza media invece che alla semi-deviazione
- 📊 **[Volatilità](volatility.md)** — Capire la deviazione standard
- 📈 **[Drawdown massimo](max-drawdown.md)** — Un'altra metrica focalizzata sul ribasso
