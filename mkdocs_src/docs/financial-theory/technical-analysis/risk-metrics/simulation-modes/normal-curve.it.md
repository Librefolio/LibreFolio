# 📈 La curva normale (GBM)

## 📈 Moto browniano geometrico {: #the-process }

Nella modalità *Curva normale (GBM)*, ogni percorso proviene da un **moto browniano geometrico**. Per un singolo asset, il valore $S_t$ evolve come

$$
dS_t = \mu S_t \, dt + \sigma S_t \, dW_t
$$

dove $\mu$ è il drift, $\sigma$ la volatilità e $W_t$ un moto browniano, ed è qui che entra la casualità. Ogni asset simulato parte da 1,0, quindi il suo percorso è un fattore di crescita anziché un prezzo, e viene avanzato un giorno alla volta fino al raggiungimento dell'orizzonte.

Gli asset non vengono simulati separatamente e sommati dopo. Sono assemblati in un unico processo i cui shock sono legati insieme da **una matrice di correlazione**, così che un movimento in un asset arrivi accompagnato dai movimenti implicati dal suo comovimento misurato.

Integrando l'equazione si ottiene il percorso in forma chiusa:

$$
S_t = S_0 \exp\left(\left(\mu - \frac{\sigma^{2}}{2}\right) t + \sigma W_t\right)
$$

Due proprietà di questo modello fanno la maggior parte del lavoro, ed entrambe sono restrizioni:

- **$\mu$ e $\sigma$ sono costanti.** Ciascuno assume un valore e lo mantiene per l'intero orizzonte, e lo stesso fa ogni elemento della matrice di correlazione. Nulla nella simulazione cambia la propria volatilità, o le proprie correlazioni, mentre viene eseguita.
- **La casualità entra solo attraverso $W_t$**, quindi su qualunque intervallo il rendimento logaritmico è distribuito normalmente. La forma dei rendimenti simulati è decisa prima che venga estratto il primo percorso, e quella forma è la curva a campana.

La seconda proprietà è quella da portare in tutto ciò che segue: la distribuzione normale è **più sottile nelle code** di quanto siano i rendimenti che i mercati producono davvero, e le code sono ciò per cui si legge una simulazione del rischio.

---

## 🎲 Due modi di estrarre lo stesso modello {: #sampling-strategies }

La **Strategia di campionamento** offerta con la curva normale — e solo con essa — è tra **Monte Carlo** e **quasi-Monte Carlo**. È una scelta su come vengono prodotti i numeri casuali, e su nient'altro. Il bootstrap non ha tale scelta: estrae sempre gli inizi dei suoi blocchi da un generatore pseudo-casuale con seme.

!!! warning "Due voci non sono due modelli"

    Un menu con due voci induce a pensare che ci siano due modelli disponibili, e che uno di essi possa adattarsi meglio di un altro a un portafoglio. Non ce ne sono due. Entrambe le voci azionano lo stesso moto browniano geometrico, con lo stesso drift, la stessa volatilità e la stessa matrice di correlazione, ed entrambe estraggono numeri **gaussiani** per farlo.

    Quasi-Monte Carlo compra **convergenza**, non realismo. La sua sequenza a bassa discrepanza copre lo spazio campionario in modo più uniforme delle estrazioni pseudo-casuali, quindi la stima si assesta con meno percorsi. Non simula un mercato diverso, e non ripara nessuna delle assunzioni di questa pagina.

Ciò che differisce è ciò di cui ciascuna ha bisogno per essere riproducibile, e ciò che ciascuna richiede al conteggio dei percorsi:

| | Monte Carlo | Quasi-Monte Carlo |
|---|---|---|
| Numeri estratti da | un generatore pseudo-casuale | una sequenza a bassa discrepanza di Sobol |
| Riprodotta da | un seme casuale | un indice di partenza nella sequenza |
| Conteggio dei percorsi | nessun requisito aggiuntivo | deve essere una **potenza di due** |
| Limite aggiuntivo | — | posizioni × giorni dell'orizzonte al massimo 21 201 — vedi [La sequenza quasi-Monte Carlo](limits.md#the-quasi-monte-carlo-sequence) |

Entrambe sono pienamente riproducibili: lo stesso seme, o lo stesso indice di partenza, rigenera gli stessi percorsi. Un seme e un indice di partenza Sobol si escludono a vicenda.

L'interfaccia non offre alcun indice di partenza: il passaggio di simulazione parte sempre dall'indice 0 della sequenza, nella dashboard come nella pagina dell'asset. Solo l'API ne accetta un altro.

---

## 📐 Da dove provengono i parametri {: #parameters }

Nella curva normale, il modello è fornito dalla misurazione anziché dalla scelta. I rendimenti dell'[intera finestra](index.md#why-beta) della simulazione sono convertiti in rendimenti logaritmici, e da questi:

- la **covarianza** è la covarianza campionaria, simmetrizzata e scalata su base annua. Ogni osservazione nella finestra ha lo stesso peso — un rendimento del primo giorno conta esattamente quanto uno dell'ultimo;
- le **volatilità** sono le radici quadrate della sua diagonale, e la **matrice di correlazione** è ciò che resta una volta rimossa quella scala;
- la scalatura su base annua usa il fattore misurato dell'intervallo osservato descritto in [Annualizzazione osservata](../observed-annualization.md), non una convenzione fissa.

```mermaid
flowchart LR
    W["i rendimenti<br/>logaritmici della finestra"] --> C["covarianza<br/>× f"]
    C --> V["volatilità"]
    C --> R["matrice di correlazione"]
    W --> M["media × f<br/>+ σ²/2"]
    V --> G["un solo GBM<br/>per tutte le posizioni"]
    R --> G
    M --> G
    G --> P["percorsi: Monte Carlo<br/>o quasi-Monte Carlo"]
```

Il drift è l'unico parametro che non è semplicemente la media misurata:

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

con $\bar{r}_{\log}$ il rendimento logaritmico medio per osservazione, $f$ il fattore di annualizzazione e $\sigma^{2}$ la varianza annua. Il termine di metà varianza è la correzione di convessità di Itô.

Il drift del processo è un tasso di crescita *semplice* atteso, mentre ciò che è stato misurato è un rendimento *logaritmico* medio;
l'uno e l'altro differiscono esattamente di metà varianza. Aggiungerla rende la crescita logaritmica attesa dei percorsi simulati uguale al
rendimento logaritmico medio della finestra. Senza di essa, i percorsi crescerebbero più lentamente dei dati da cui provengono.

!!! example "Una finestra cresciuta del 6% annuo in termini logaritmici"

    $\bar{r}_{\log} \cdot f = 0.06$ e $\sigma = 0.20$, quindi $\sigma^2 / 2 = 0.02$ e $\mu = 0.08$. I percorsi simulati
    crescono allora di $\mu - \sigma^2/2 = 0.06$ all'anno in termini logaritmici, come la finestra.

La liquidità è trasportata diversamente dalle posizioni, in ogni modalità. Entra nel percorso del portafoglio al suo peso e vi resta: la componente di liquidità **rende esattamente zero** per l'intero orizzonte e non contribuisce con alcuna variazione propria.
