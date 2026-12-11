# 🧩 Contributo al rischio

Il contributo al rischio attribuisce il rischio totale di portafoglio alle singole posizioni, e ciò che ciascuna posizione contribuisce generalmente non coincide con la quota di portafoglio che essa rappresenta.

Conoscere i pesi non aggiunge nulla di nuovo — sono visibili nel portafoglio stesso. Sapere da dove proviene il **rischio**, invece, di solito aggiunge qualcosa di nuovo, perché il contributo di una posizione dipende da quanto è volatile e da come si muove insieme a tutto ciò con cui è detenuta.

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

Il contributo marginale è la derivata $\partial \sigma_p / \partial w_i$: descrive la **prossima** unità della posizione, non quella detenuta. Il contributo di componente è quello che descrive la posizione così com'è.

!!! info "L'annualizzazione è applicata alla matrice di covarianza"

    Ogni voce di $\Sigma$ è moltiplicata per il fattore di annualizzazione osservato $f$ prima che venga eseguita la scomposizione, così la volatilità di portafoglio e tutti e tre i valori di contributo risultano su base annua. Scalare una covarianza per $f$ è la forma matriciale di moltiplicare una deviazione standard per $\sqrt{f}$ — la stessa operazione, e lo stesso fattore misurato, usati da [Volatilità](volatility.md). Vedi [Annualizzazione osservata](observed-annualization.md) per l'origine di $f$.

---

## ➗ Perché le parti si sommano {: #why-the-parts-add-up }

I contributi di componente sommano **esattamente** alla volatilità di portafoglio, e quindi i contributi percentuali sommano a $1$:

$$
\sum_i CCTR_i = \sum_i w_i \frac{(\Sigma w)_i}{\sigma_p} = \frac{w^{\top} \Sigma\, w}{\sigma_p} = \frac{\sigma_p^{2}}{\sigma_p} = \sigma_p
\qquad\Longrightarrow\qquad
\sum_i PCTR_i = 1
$$

Non è un'approssimazione che per caso risulta vicina, né una normalizzazione applicata a posteriori per costringere i numeri a un totale tondo. È la scomposizione di Eulero, e vale perché $\sigma_p$ è **omogenea di grado 1** nei pesi: raddoppiare ogni peso raddoppia la volatilità di portafoglio. Qualsiasi funzione di questo tipo è ricostruita esattamente dalla somma di ciascun argomento moltiplicato per la propria derivata parziale, che è precisamente la somma qui sopra.

La conseguenza pratica è il motivo stesso per cui la metrica viene pubblicata: poiché le quote sono esatte e sommano a uno, **un contributo percentuale può essere confrontato direttamente con un peso**. Una posizione al 10% del portafoglio che porta il 30% del rischio è un'affermazione in cui non c'è alcuna scalatura nascosta.

---

## ⚖️ Il contributo non è il peso {: #contribution-is-not-weight }

I due numeri rispondono a domande diverse e si separano per due ragioni che si combinano:

- **Volatilità.** Una posizione che si muove il doppio rispetto al resto apporta più rischio per unità di capitale.
- **Correlazione.** Una posizione che si muove *con* le altre aggiunge la propria volatilità a quella delle altre; una che si muove in senso opposto annulla in parte ciò che fanno le altre. La stessa posizione, allo stesso peso, contribuisce in modo diverso a seconda delle altre posizioni che ha accanto.

È per questa seconda ragione che il contributo non può essere letto da una singola posizione isolata: $(\Sigma w)_i$ contiene ogni covarianza tra l'asset $i$ e il resto del portafoglio, quindi modificare una posizione *non correlata* cambia il contributo di questa.

!!! tip "Dove la metrica guadagna il suo posto"

    Una piccola posizione in qualcosa di volatile e strettamente legato al resto del portafoglio può portare una quota di rischio parecchie volte superiore alla sua quota di capitale — e la vista d'insieme del portafoglio non lo mostrerà mai, perché mostra i pesi. Al contrario, una grande posizione che si muove fuori passo rispetto a tutto il resto può contribuire con molto meno rischio di quanto suggerisca la sua dimensione. La diversificazione è visibile qui in un modo in cui non è visibile nella sola [Correlazione](correlation.md): la correlazione dice quali coppie si muovono insieme, questa dice quanto ciò costa una volta tenuti conto gli importi detenuti.

---

## 🧾 Cosa devono soddisfare gli input {: #what-the-inputs-must-satisfy }

La scomposizione rifiuta gli input che non può scomporre onestamente. Questi sono **confini dichiarati della prima ondata**, non lacune lasciate per omissione:

| Requisito | Comportamento in caso di violazione |
|---|---|
| I pesi devono essere non negativi | Rifiutato — le posizioni short sono fuori dal contratto della prima ondata |
| La composizione non deve essere a leva | Rifiutato a monte — pesi degli asset superiori al 100% del valore dell'ambito sono fuori dal contratto |
| La matrice di covarianza deve essere simmetrica | Rifiutato, applicando una tolleranza numerica per il rumore in virgola mobile |
| Le dimensioni della matrice devono corrispondere ai pesi | Rifiutato |
| Tutte le serie di rendimenti devono condividere un unico calendario comune | Rifiutato — la matrice di covarianza è costruita su un unico calendario di osservazione |

I pesi negativi sono rifiutati (`risk_contributions_from_covariance` solleva un'eccezione su di essi), quindi ogni posizione vista dalla scomposizione è long. Ciò **non** rende positivo ogni contributo. Il segno di un contributo di componente è il segno di $(\Sigma w)_i = \sum_j \sigma_{ij} w_j$, la covarianza dell'asset $i$ con il portafoglio nel suo complesso: una posizione long che tende a muoversi **contro** il resto del portafoglio — una copertura, o qualsiasi asset correlato negativamente con il portafoglio — ha $(\Sigma w)_i < 0$, e quindi un contributo marginale, di componente e percentuale negativo, pur in presenza di un peso positivo.

Tale quota negativa è pubblicata così come calcolata: non viene limitata a zero. Non è un difetto dell'aritmetica ma la sua affermazione più chiara — la posizione **rimuove** volatilità dal portafoglio — e le quote sommano comunque esattamente a $1$, mentre le altre insieme sommano a più di $1$.

La liquidità è gestita senza comparire affatto nella matrice. I pesi degli asset sommano a uno meno la quota di liquidità, quindi la volatilità calcolata è già quella dell'**intero** portafoglio, liquidità inclusa — e la liquidità non figura mai come voce di contributo, perché una posizione che non si muove ha un contributo marginale pari a zero. La quota di liquidità è pubblicata accanto ai contributi così che il lettore possa vedere quale sia il resto.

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

    Ogni valore in questa pagina è una quota della **volatilità di portafoglio**. La volatilità conta i movimenti in entrambe le direzioni, quindi una posizione che contribuisce al 30% del rischio non per questo ci si aspetta che produca il 30% di una qualsiasi perdita. I contributi a una misura di downside sono una scomposizione diversa, e questa non lo è. Per ciò che la fluttuazione cattura e ciò che non cattura, vedi [Volatilità](volatility.md).

!!! warning "È un'istantanea della composizione attuale"

    I pesi sono quelli detenuti ora, e la matrice di covarianza è stimata sulla finestra analizzata. Il risultato descrive il portafoglio di oggi misurato rispetto a quella storia — non è un'affermazione su come il rischio fosse distribuito in passato, quando la composizione era diversa.

!!! warning "La matrice è una stima, e eredita la sua finestra"

    Le covarianze sono stimate da un campione finito su un unico calendario comune. Una finestra breve, un periodo turbolento o un asset con una serie storica dei prezzi rada producono una stima che una finestra diversa non riprodurrebbe, e ogni contributo deriva da quella stima. In particolare, è noto che le correlazioni si muovono quando i mercati sono sotto stress. Ogni risultato pubblica il conteggio delle osservazioni e la finestra usata — vedi [Qualità dei dati](data-quality/index.md).

!!! warning "Volatilità zero restituisce zeri, non un risultato assente"

    Se la volatilità di portafoglio è indistinguibile da zero, tutti e tre i valori di contributo sono restituiti esattamente come zero. Questa è la risposta, non un segnaposto: senza rischio da attribuire, ogni sua quota è davvero nulla. Vale la pena contrastarlo con la pagina [Beta e rendimento attivo](beta-active-return.md), dove un benchmark senza varianza produce **nessun valore affatto** — lì la quantità sarebbe una divisione per zero, quindi non c'è nulla da riportare; qui la quantità esiste ed è pari a zero.

---

## 🔗 Correlati {: #related }

- 🔗 **[Correlazione](correlation.md)** — quali posizioni si muovono insieme, prima di tenere conto degli importi
- 📊 **[Volatilità](volatility.md)** — il totale che viene scomposto
- 🎯 **[Concentrazione](concentration.md)** — quanto del portafoglio risiede in quante poche posizioni
- 🗓️ **[Annualizzazione osservata](observed-annualization.md)** — il fattore applicato alla matrice di covarianza
- 🧪 **[Qualità dei dati](data-quality/index.md)** — la finestra e le osservazioni su cui è stata stimata la matrice
