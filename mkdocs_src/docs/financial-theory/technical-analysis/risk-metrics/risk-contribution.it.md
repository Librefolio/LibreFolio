# 🧩 Contributo al rischio

Il contributo al rischio attribuisce il rischio totale di portafoglio alle singole posizioni, e ciò che ciascuna posizione contribuisce generalmente non coincide con la quota di portafoglio che essa rappresenta.

I pesi sono visibili nel portafoglio stesso. Da dove proviene il **rischio**, invece, no: il contributo di una posizione dipende da quanto è volatile e da come si muove insieme a tutto ciò con cui è detenuta.

---

## 🔢 Formula {: #formula }

La scomposizione parte dalla varianza di portafoglio scritta tramite la matrice di covarianza $\Sigma$ dei rendimenti degli asset e il vettore dei pesi $w$:

$$
\sigma_p = \sqrt{w^{\top} \Sigma\, w}
$$

Da essa si ricavano tre quantità, in questo ordine:

$$
MCTR_i = \frac{(\Sigma w)_i}{\sigma_p}, \qquad
CCTR_i = w_i \cdot MCTR_i, \qquad
PCTR_i = \frac{CCTR_i}{\sigma_p}
$$

| Quantità | Si legge come | Risponde a |
|---|---|---|
| $MCTR_i$ — marginale | Sensibilità della volatilità di portafoglio al peso di $i$ | *Se aggiungo un po' di questa posizione, quanto si muove il rischio totale?* |
| $CCTR_i$ — componente | Quella sensibilità moltiplicata per il peso effettivamente detenuto | *Quanto del rischio totale apporta questa posizione, in unità di volatilità?* |
| $PCTR_i$ — percentuale | La componente come quota della volatilità totale | *Quale frazione del rischio del portafoglio è questa posizione?* |

Il contributo marginale è la derivata $\partial \sigma_p / \partial w_i$: descrive la **prossima** unità della posizione, non quella detenuta. Il contributo di componente descrive la posizione così com'è.

!!! example "Due posizioni a metà ciascuna"

    Un asset oscilla del 20% all'anno, l'altro del 10%, con una correlazione di 0,5, ciascuno con un peso del 50%. Allora $(\Sigma w) = (0.025,\ 0.010)$ e $\sigma_p = \sqrt{0.0175} \approx 13.2\%$:

    | Posizione | Peso | $MCTR$ | $CCTR$ | $PCTR$ |
    |---|---|---|---|---|
    | L'asset al 20% | 50% | 18,9% | 9,4% | **71%** |
    | L'asset al 10% | 50% | 7,6% | 3,8% | **29%** |

    Metà del denaro, quasi tre quarti del rischio. Le due componenti sommano al 13,2% del portafoglio.

!!! info "L'annualizzazione è applicata alla matrice di covarianza"

    Ogni voce di $\Sigma$ è moltiplicata per il fattore di annualizzazione osservato $f$ prima che venga eseguita la scomposizione, così la volatilità di portafoglio e tutti e tre i valori di contributo risultano su base annua.

    Scalare una covarianza per $f$ è la forma matriciale di moltiplicare una deviazione standard per $\sqrt{f}$ — la stessa operazione, e lo stesso fattore misurato, usati da [Volatilità](volatility.md). Vedi [Annualizzazione osservata](observed-annualization.md) per l'origine di $f$.

---

## ➗ Perché le parti si sommano {: #why-the-parts-add-up }

I contributi di componente sommano **esattamente** alla volatilità di portafoglio, e quindi i contributi percentuali sommano a $1$:

$$
\sum_i CCTR_i = \sum_i w_i \frac{(\Sigma w)_i}{\sigma_p} = \frac{w^{\top} \Sigma\, w}{\sigma_p} = \frac{\sigma_p^{2}}{\sigma_p} = \sigma_p
\qquad\Longrightarrow\qquad
\sum_i PCTR_i = 1
$$

Non è un'approssimazione, né una normalizzazione applicata a posteriori per forzare un totale tondo. È la scomposizione di Eulero, e vale perché $\sigma_p$ è **omogenea di grado 1** nei pesi: raddoppiare ogni peso raddoppia la volatilità di portafoglio. Qualsiasi funzione di questo tipo è ricostruita esattamente dalla somma di ciascun argomento moltiplicato per la propria derivata parziale.

Poiché le quote sono esatte e sommano a uno, **un contributo percentuale può essere confrontato direttamente con un peso**. Una posizione al 10% del portafoglio che porta il 30% del rischio è un'affermazione in cui non c'è alcuna scalatura nascosta.

---

## ⚖️ Il contributo non è il peso {: #contribution-is-not-weight }

I due numeri rispondono a domande diverse e si separano per due ragioni che si combinano:

- **Volatilità.** Una posizione che si muove il doppio rispetto al resto apporta più rischio per unità di capitale.
- **Correlazione.** Una posizione che si muove *con* le altre aggiunge la propria volatilità a quella delle altre; una che si muove in senso opposto annulla in parte ciò che fanno le altre. La stessa posizione, allo stesso peso, contribuisce in modo diverso a seconda delle altre posizioni che ha accanto.

È per questa seconda ragione che il contributo non può essere letto da una singola posizione isolata: $(\Sigma w)_i$ contiene ogni covarianza tra l'asset $i$ e il resto del portafoglio, quindi modificare una posizione *non correlata* cambia il contributo di questa.

!!! tip "Dove la metrica guadagna il suo posto"

    Una piccola posizione in qualcosa di volatile e strettamente legato al resto del portafoglio può portare una quota di rischio parecchie volte superiore alla sua quota di capitale — e la vista d'insieme del portafoglio, che mostra i pesi, non lo mostrerà mai. Al contrario, una grande posizione che si muove fuori passo rispetto a tutto il resto può contribuire con molto meno rischio di quanto suggerisca la sua dimensione.

    La [correlazione](correlation.md) dice quali coppie si muovono insieme; questa dice quanto ciò costa una volta tenuti conto gli importi detenuti.

Nella scheda **Rischio**, il blocco **Sono diversificato come credo?** disegna una barra per posizione: lo scarto tra la sua quota di rischio e il suo peso, rossa dove porta più rischio che peso, verde dove ne porta meno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Il blocco Sono diversificato come credo? nella Dashboard: sotto tre schede di riepilogo, una riga per posizione con una barra dal centro, rossa a destra per una posizione che porta più rischio che peso e verde a sinistra per una che ne porta meno, con il suo peso e il suo contributo al rischio scritti sotto la barra" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 Cosa devono soddisfare gli input {: #what-the-inputs-must-satisfy }

La scomposizione rifiuta gli input che non può scomporre onestamente. Questi sono **confini dichiarati** del contratto, non lacune lasciate per omissione:

| Requisito | Comportamento in caso di violazione |
|---|---|
| I pesi devono essere non negativi | Rifiutato — le posizioni short sono fuori dal contratto |
| La composizione non deve essere a leva | Rifiutato a monte — pesi degli asset superiori al 100% del valore dell'ambito sono fuori dal contratto |
| La matrice di covarianza deve essere simmetrica | Rifiutato, applicando una tolleranza numerica per il rumore in virgola mobile |
| Le dimensioni della matrice devono corrispondere ai pesi | Rifiutato |
| Tutte le serie di rendimenti devono condividere un unico calendario comune | Rifiutato — la matrice di covarianza è costruita su un unico calendario di osservazione |

I pesi negativi sono rifiutati (`risk_contributions_from_covariance` solleva un'eccezione su di essi), quindi ogni posizione vista dalla scomposizione è long. Ciò **non** rende positivo ogni contributo.

Il segno di un contributo di componente è il segno di $(\Sigma w)_i = \sum_j \sigma_{ij} w_j$, la covarianza dell'asset $i$ con il portafoglio nel suo complesso. Una posizione long che tende a muoversi **contro** il resto del portafoglio — una copertura — ha $(\Sigma w)_i < 0$, e quindi un contributo marginale, di componente e percentuale negativo, pur in presenza di un peso positivo.

Tale quota negativa è pubblicata così come calcolata: nulla la limita a zero. La posizione **rimuove** volatilità dal portafoglio, e le quote sommano comunque esattamente a $1$, mentre le altre insieme sommano a più di $1$.

La liquidità è gestita senza comparire affatto nella matrice. I pesi degli asset sommano a uno meno la quota di liquidità, quindi la volatilità calcolata è già quella dell'**intero** portafoglio, liquidità inclusa. La liquidità non figura mai come voce di contributo, perché una posizione che non si muove ha un contributo marginale pari a zero; la quota di liquidità è pubblicata accanto ai contributi.

---

## 💡 Interpretazione {: #interpretation }

Leggi il contributo percentuale **rispetto al peso**, non da solo:

- contributo ≈ peso — la posizione porta la propria quota, non di più
- contributo > peso — è una fonte concentrata di rischio rispetto al capitale impiegato
- contributo < peso — diluisce il rischio di portafoglio, sia perché è calma sia perché si muove diversamente dal resto
- contributo < 0 — fa da copertura: si muove contro il portafoglio nel suo complesso, quindi detenerla riduce la volatilità totale, e la quota di ogni altra posizione è corrispondentemente più grande

Il contributo marginale risponde a una domanda diversa ed è quello da usare quando si pensa a un cambiamento: dice cosa fa il **prossimo** euro in quella posizione alla volatilità totale. Una posizione può portare un grande contributo di componente semplicemente perché è grande, mentre il suo contributo marginale non ha nulla di notevole.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Scompone la volatilità, non la perdita"

    Ogni valore in questa pagina è una quota della **volatilità di portafoglio**. La volatilità conta i movimenti in entrambe le direzioni, quindi una posizione che contribuisce al 30% del rischio non per questo ci si aspetta che produca il 30% di una qualsiasi perdita. I contributi a una misura di downside sono una scomposizione diversa. Per ciò che la fluttuazione cattura e ciò che non cattura, vedi [Volatilità](volatility.md).

!!! warning "È un'istantanea della composizione attuale"

    I pesi sono quelli detenuti ora, e la matrice di covarianza è stimata sulla finestra analizzata. Il risultato descrive il portafoglio di oggi misurato rispetto a quella storia — non è un'affermazione su come il rischio fosse distribuito in passato, quando la composizione era diversa.

!!! warning "La matrice è una stima, e eredita la sua finestra"

    Le covarianze sono stimate da un campione finito su un unico calendario comune. Una finestra breve, un periodo turbolento o un asset con una serie storica dei prezzi rada producono una stima che una finestra diversa non riprodurrebbe, e ogni contributo deriva da quella stima. In particolare, le correlazioni si muovono quando i mercati sono sotto stress.

    Ogni risultato pubblica il conteggio delle osservazioni e la finestra usata — vedi [Qualità dei dati](data-quality/index.md).

!!! warning "Volatilità zero restituisce zeri, non un risultato assente"

    Se la volatilità di portafoglio è indistinguibile da zero, tutti e tre i valori di contributo sono restituiti esattamente come zero. Questa è la risposta, non un segnaposto: senza rischio da attribuire, ogni sua quota è nulla.

    Su [Beta e rendimento attivo](beta-active-return.md), invece, un benchmark senza varianza non produce **alcun valore**: lì la quantità sarebbe una divisione per zero; qui esiste ed è pari a zero.

---

## 🔗 Correlati {: #related }

- 🔗 **[Correlazione](correlation.md)** — quali posizioni si muovono insieme, prima di tenere conto degli importi
- 📊 **[Volatilità](volatility.md)** — il totale che viene scomposto
- 🎯 **[Concentrazione](concentration.md)** — quanto del portafoglio risiede in quante poche posizioni
- 🗓️ **[Annualizzazione osservata](observed-annualization.md)** — il fattore applicato alla matrice di covarianza
- 🧪 **[Qualità dei dati](data-quality/index.md)** — la finestra e le osservazioni su cui è stata stimata la matrice
