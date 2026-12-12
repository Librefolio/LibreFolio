# 📐 Indice di Sharpe

L'indice di Sharpe è la metrica di **rendimento corretto per il rischio** più utilizzata. Misura quanto rendimento in eccesso si ottiene per unità di volatilità totale.

---

## 🔢 Formula {: #formula }

$$
S = \frac{R_p - R_f}{\sigma_p}
$$

dove:

- $R_p$ = rendimento del portafoglio (annualizzato)
- $R_f$ = tasso privo di rischio (ad es. tasso dei Buoni del Tesoro)
- $\sigma_p$ = deviazione standard del portafoglio (annualizzata)

!!! info "Come entra il tasso nel calcolo"

    Il tasso privo di rischio viene fornito come tasso **annuo effettivo** e convertito in un tasso **effettivo per periodo** prima dell'uso:

    $$
    r_{period} = (1 + r_{annual})^{1/f} - 1
    $$

    dove $f$ è lo stesso fattore di annualizzazione che scala la volatilità, misurato dai dati osservati — vedi [Annualizzazione](#annualization). Quel tasso per periodo viene sottratto a ciascun rendimento periodale, e i rendimenti in eccesso risultanti sono ciò su cui si costruisce l'indice.

    - **Condividere $f$ con la volatilità** mantiene numeratore e denominatore sullo stesso periodo: un tasso su giorni
      di calendario applicato a rendimenti su giorni di negoziazione sottostimerebbe l'onere e renderebbe l'indice più favorevole del dovuto.
    - **La conversione tiene conto della capitalizzazione**: un semplice $r_{annual}/f$ tratterebbe il tasso come se non si capitalizzasse
      nell'arco dell'anno.

---

## 🏦 Il tasso privo di rischio {: #risk-free-rate }

Il lettore imposta **un unico tasso annuo fisso**, nel campo del tasso di ogni pagina di rischio: sotto la riga del periodo nella scheda Rischio di un singolo asset, accanto al selettore del benchmark nelle altre. È 0% finché non viene impostato. Il valore è conservato nel browser, per account, e viene inviato con ogni richiesta: il backend non memorizza nulla.

### 🎯 Un'unica soglia per ogni misura di rendimento in eccesso {: #one-threshold }

Lo stesso valore viene usato ovunque una misura chieda "sopra cosa?":

| Misura | Ruolo del tasso | Parametro del motore |
|---|---|---|
| [Indice di Sharpe](#formula) | $R_f$, sottratto a ogni rendimento | `risk_free_annual_rate` |
| [Indice di Sortino](sortino-ratio.md) | La soglia applicata al numeratore e alla deviazione al ribasso | `target_annual_return` |
| [Guadagni rispetto alle perdite (Omega)](omega-ratio.md) | La soglia tra guadagni e carenze | `target_annual_return` |
| Semi-deviazione ([deviazione al ribasso](sortino-ratio.md#downside-deviation)) | Il livello sotto il quale un rendimento conta come carenza | `target_annual_return` |

Il motore dichiara i due parametri separatamente; l'app li compila entrambi a partire dall'unico tasso, così un indice di Sharpe e l'indice di Sortino ad esso affiancato non applicano mai due tassi diversi.

I tre segnali mobili del grafico dell'asset che richiedono un tasso — **Indice di Sharpe mobile**, **Semi-deviazione mobile** e **Guadagni / Perdite (Omega) mobili** — leggono lo stesso valore: il loro parametro del tasso è dichiarato con `x-control: "risk_free_rate"`, quindi il grafico mostra il tasso impostato dal lettore al posto di un campo.

Le analisi che richiedono il tasso — `historical_kpi`, `asset_set_kpi`, `comparison`, `asset_set_comparison` e `asset_risk_return` — riportano il tasso applicato in `metadata.risk_free.annual_rate`. Quello che una pagina indica come "il tasso usato" viene letto da lì, non dal campo: tra il momento della modifica e la nuova risposta i due valori differiscono.

### 📏 Perché un tasso a breve, non un'obbligazione a lungo termine {: #why-a-short-rate }

Il tasso di cui l'indice necessita è il rendimento di un investimento senza **alcun** rischio nel periodo di misurazione. L'osservabile più vicino è il rendimento di un titolo di Stato **a breve termine** — per esempio il rendimento più recente di un Buono del Tesoro a 12 mesi, o il titolo equivalente nella valuta in cui è misurata l'analisi.

Il rendimento di un'obbligazione governativa a 10 anni non è un sostituto:

- **Paga un premio per la scadenza.** Detenere un'obbligazione a lungo termine espone l'investitore al rischio di tasso d'interesse: il suo prezzo scende quando i rendimenti salgono. Il suo rendimento include un compenso per quel rischio, quindi è già un rendimento rischioso, non privo di rischio.
- **Per un singolo paese comporta rischio di credito.** Il rendimento dell'obbligazione a lungo termine di un singolo emittente include un premio per la possibilità che l'emittente non paghi, che un titolo a breve di un emittente con rating elevato presenta in misura molto minore.
- **Di solito si colloca sopra i tassi a breve.** Con una curva dei rendimenti inclinata verso l'alto — la forma abituale, anche se non l'unica — il rendimento a lungo termine supera quello del titolo a breve, e usarlo aumenta l'onere applicato a ogni rendimento.

L'effetto sull'indice è diretto. L'indice di Sharpe diminuisce approssimativamente della differenza tra i due tassi divisa per la volatilità annua:

$$
\Delta S \approx -\frac{\Delta R_f}{\sigma_p}
$$

!!! example "Una differenza di un punto percentuale nel tasso"

    Un asset con una volatilità annua del 14%, misurato con un tasso del 3,5% invece del 2,5%:

    $$
    \Delta S \approx -\frac{0.035 - 0.025}{0.14} \approx -0.07
    $$

    L'asset non è cambiato; il suo indice di Sharpe è sceso di circa 0,07 perché l'asticella rispetto a cui viene misurato è stata alzata da un premio che non è privo di rischio. (La conversione sopra riportata, che tiene conto della capitalizzazione, dà $-0.069$.)

!!! warning "Una costante per l'intera finestra"

    Il tasso è un unico valore annuo fisso applicato a ogni giorno del periodo, non una serie storica di tassi. Su una finestra che attraversa regimi di tasso diversi — anni vicini allo zero seguiti da anni di tassi elevati — è un'approssimazione, e l'indice ne eredita l'approssimazione. Impostalo al tasso che meglio rappresenta il periodo misurato.

---

## 💡 Interpretazione {: #interpretation }

| Indice di Sharpe | Cosa significa il valore |
|---|---|
| $< 0$ | Il portafoglio ha reso meno del tasso privo di rischio nella finestra: il rendimento in eccesso al numeratore è negativo, quindi nessun livello di volatilità può rendere l'indice positivo |
| $0 - 0.5$ | Meno di mezza unità di rendimento in eccesso per unità di volatilità: il portafoglio si è mosso molto rispetto a ciò che quel movimento ha fruttato |
| $0.5 - 1.0$ | Tra mezza unità e un'unità di rendimento in eccesso per unità di volatilità |
| $1.0 - 2.0$ | Da una a due unità di rendimento in eccesso per unità di volatilità: il rendimento in eccesso è stato maggiore della volatilità che lo ha prodotto |
| $> 2.0$ | Più di due unità di rendimento in eccesso per unità di volatilità — non comune su periodi lunghi, molto meno raro su periodi brevi e favorevoli |

Nella scheda **Rischio**, il blocco **Mi pagano per questo rischio?** riporta l'indice nella colonna *Sharpe*: una riga per
il portafoglio, una per ogni posizione e una per il benchmark quando non lo si detiene, ciascuna misurata sulla propria serie.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Il blocco Mi pagano per questo rischio? nella Dashboard: una tabella con il portafoglio, il benchmark e ogni posizione, con le colonne peso, volatilità, rendimento annuo, Sortino, Sharpe, beta e correlazione, e sotto il grafico rischio/rendimento con la linea tratteggiata che passa per il rombo del benchmark" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "Lo stesso numero non significa la stessa cosa"

    Un indice non significa nulla se separato dalla finestra e dalla classe di attività su cui è stato misurato. Un periodo breve e favorevole produce valori che un ciclo di mercato completo non sosterrebbe, e classi di attività con ritmi di rendimento diversi occupano per costruzione parti diverse della scala.

    Due indici sono confrontabili solo quando coprono lo stesso periodo e sono stati annualizzati sullo stesso fattore osservato — vedi [Annualizzazione osservata](observed-annualization.md). La tabella dice che cosa il numero *è*, non se il risultato sia stato buono: quel giudizio richiede l'obiettivo per cui il portafoglio è stato costruito.

!!! example "Esempio numerico"

    Rendimento del portafoglio: 12%, tasso privo di rischio: 3%, volatilità: 15%

    $$S = \frac{0.12 - 0.03}{0.15} = 0.60$$

    Per ogni 1% di volatilità, il portafoglio ha guadagnato lo 0,60% di rendimento in eccesso.

---

## ⚙️ Annualizzazione {: #annualization }

Un indice di Sharpe calcolato sui rendimenti per periodo viene scalato a un valore annuo tramite la radice quadrata del numero di periodi contenuti in un anno:

$$
S_{annual} = S_{period} \times \sqrt{f}
$$

Il fattore $f$ è **misurato dai dati osservati** — il numero di rendimenti effettivamente usati, riscalato a un anno solare completo sull'intervallo che coprono:

$$
f = \frac{N \times 365}{D}
$$

dove $N$ è il numero di rendimenti periodali e $D$ i giorni di calendario che coprono. La radice quadrata deriva dal fatto che la varianza si somma tra periodi indipendenti, quindi la scalatura presuppone che i rendimenti siano IID (indipendenti e identicamente distribuiti) — un'approssimazione che viene meno per rendimenti autocorrelati.

!!! info "√252 è un risultato, non una costante"

    Un'azione prezzata giornalmente contribuisce con circa 252 rendimenti in un anno solare completo, quindi $f \approx 252$ e il familiare $\sqrt{252}$ emerge come esito della misurazione anziché essere incorporato nella formula. Uno strumento prezzato ogni giorno di calendario dà invece $f \approx 365$, e un fondo prezzato settimanalmente $f \approx 52$.

    → Vedi **[Annualizzazione osservata](observed-annualization.md)** per la derivazione e gli esempi svolti.

---

## 🎛️ Equivalente nell'elaborazione del segnale — Un momentum normalizzato dal proprio rumore {: #signal-processing-equivalent }

Il segnale del grafico **Indice di Sharpe mobile** è il rapporto tra due finestre rettangolari di $w$ osservazioni (90 per impostazione predefinita)
sugli stessi rendimenti in eccesso:

$$
S_t^{(w)} = \frac{\text{MA}_w(R - r_{period})_t}{\sigma_t^{(w)}} \times \sqrt{f}
$$

- **Il numeratore è un momentum.** Per rendimenti piccoli $\sum R \approx \ln(P_t / P_{t-w})$, quindi la media su finestra è
  vicina a una [variazione percentuale (ROC)](../indicators/roc.md) su $w$ osservazioni, divisa per $w$: un filtro a pettine sul logaritmo
  del prezzo, che risponde al suo trend e annulla ogni ciclo il cui periodo divide $w$.
- **Il denominatore è un controllo automatico di guadagno.** Dividere per la [volatilità mobile](volatility.md#signal-processing-equivalent)
  riporta il momentum al livello di rumore della stessa finestra, come fa l'[NATR](../indicators/natr.md) con gli intervalli.

La linea si legge quindi come un rapporto segnale-rumore: quanta parte del movimento della finestra era deriva e quanta rumore. Una
finestra i cui rendimenti sono tutti uguali non ha rumore per cui dividere, e la linea lì non ha valore.

---

## ⚠️ Limitazioni {: #limitations }

### 📊 Penalizzazione simmetrica {: #symmetric-penalty }

L'indice di Sharpe penalizza la **volatilità al rialzo** tanto quanto quella al ribasso. Un asset che presenta spesso picchi verso l'alto (molto desiderabile!) avrà un indice di Sharpe inferiore rispetto a uno con lo stesso rendimento e minori movimenti al rialzo.

→ Per distribuzioni dei rendimenti asimmetriche, preferisci l'**[Indice di Sortino](sortino-ratio.md)**.

### 📈 Sensibilità ai valori anomali {: #sensitivity-to-outliers }

Alcuni rendimenti estremi possono distorcere significativamente la deviazione standard, rendendo l'indice di Sharpe instabile su periodi brevi.

### 🔄 Dipendenza dal periodo temporale {: #time-period-dependency }

L'indice di Sharpe può variare drasticamente in base alla finestra di osservazione. Una strategia con un indice di Sharpe eccellente a 5 anni può avere un indice di Sharpe scarso a 1 anno (o viceversa).

---

## 🔗 Correlati {: #related }

- 📊 **[Indice di Sortino](sortino-ratio.md)** — Variante solo al ribasso
- ➗ **[Guadagni rispetto alle perdite (Omega)](omega-ratio.md)** — Guadagni sopra lo stesso tasso rispetto alle carenze sotto di esso
- 📊 **[Volatilità](volatility.md)** — Il denominatore dell'indice di Sharpe
- 📈 **[Rendimenti](../../fundamentals/returns.md)** — Il numeratore dell'indice di Sharpe
