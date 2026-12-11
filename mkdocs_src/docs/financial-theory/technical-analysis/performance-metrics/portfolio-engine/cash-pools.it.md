# 📊 Modello a tre pool di liquidità {: #three-pool-cash-model }

Il grafico di crescita scompone la liquidità corrente in due aggregati visibili più un tracker globale nascosto:

$$
\mathrm{Cash}(t) \approx \sum_b K_b(t) + \sum_b R_b(t)
$$

| Pool | Perimetro | Significato |
|------|-------|---------|
| $K_b$ | Per broker | Capitale esterno ancora presso il broker $b$ |
| $R_b$ | Per broker | Rendimenti generati ancora presso il broker $b$ |
| $W$ | Globale | Rendimenti che hanno lasciato il sistema (ripristinabili al rideposito) |

!!! info "Proprietà chiave"

    - $\mathrm{CapitalBaseline}$ = somma storica dei flussi di liquidità e capitale in natura. $\sum K_b$ = quanta liquidità corrente è capitale esterno. Divergono dopo ACQUISTO/VENDITA.
    - Un ACQUISTO sul broker $b_1$ consuma solo $R_{b_1}$, mai $R_{b_2}$.
    - I giroconti tra broker e le conversioni di valuta con entrambe le gambe nel perimetro spostano $R$ e $K$ dalla sorgente alla destinazione senza toccare $W$: la partenza lascia uscire prima i rendimenti, e l'arrivo riporta ciò che ha preso dal capitale e dai rendimenti; qualsiasi divario tra le due gambe — un'altra valuta, il tasso di un altro giorno, un'altra quota di proprietà — è un risultato.
    - Una gamba di giroconto o conversione la cui altra gamba è fuori dal perimetro, o che ha perso la sua coppia, sposta i pool come un DEPOSITO o un PRELIEVO del suo importo: in arrivo, ripristina prima i rendimenti prelevati da $W$ in $R_b$ e il resto è $K_b$; in uscita, prende prima $K_b$, poi $R_b$, che va in $W$ ([esempio E](#e-cash-from-outside-the-view)).
    - Un risultato di cambio sulla liquidità che un broker detiene in un'altra valuta va in $R_b$; una perdita maggiore di $R_b$ esce da $K_b$, come fa una COMMISSIONE. $\mathrm{CapitalBaseline}$ non si muove ([Motore del portafoglio — §6](#exchange-result-on-foreign-cash)).

🔗 Regole complete di aggiornamento per broker: **[Motore del portafoglio — §6 Modello a tre pool](#6-three-pool-cash-model-per-broker-k_b-r_b-w)**

---

## 📐 6. Modello della Liquidità a Tre Pool — Per Broker $(K_b, R_b, W)$ {: #6-three-pool-cash-model-per-broker-k_b-r_b-w }

Tre pool di accumulo tracciano la provenienza della liquidità. $K$ e $R$ sono mantenuti **per broker** $b$; $W$ è globale (esce completamente dal sistema).

| Pool | Ambito | Significato |
|------|-------|---------|
| $K_b$ | Per broker | Capitale esterno ancora presente nel broker $b$ come liquidità |
| $R_b$ | Per broker | Rendimenti generati ancora presenti nel broker $b$ come liquidità |
| $W$ | Globale | Rendimenti usciti dal sistema (nascosti, ripristinabili al nuovo deposito) |

!!! info "Proprietà chiave"

    Un acquisto sul broker $b_1$ può consumare solo $R_{b_1}$, mai $R_{b_2}$. La liquidità non si teletrasporta tra broker — solo i trasferimenti espliciti spostano i saldi dei pool.

### 🔁 Regole di aggiornamento (per transazione sul broker $b$, in ordine cronologico) {: #update-rules-per-transaction-on-broker-b-chronological }

<span id="regole-di-aggiornamento-per-transazione-sul-broker-b-in-ordine-cronologico"></span>

| Icona e Tipo | Formule di Aggiornamento | Logica e Descrizione |
|:---:|---|---|
| ![](../../../../static/icons/transactions/deposit.png){: width="24" }<br>**DEPOSITO**<br>$D > 0$ | $r = \min(D,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= D - r$ | Ripristina prima i rendimenti precedentemente prelevati dal tracker globale $W$, poi aggiunge il resto al capitale $K_b$. |
| ![](../../../../static/icons/transactions/withdrawal.png){: width="24" }<br>**PRELIEVO**<br>$X > 0$ | $k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | Consuma prima il capitale $K_b$, poi sposta i rendimenti rimanenti $\rho$ nel tracker globale $W$. |
| ![](../../../../static/icons/transactions/dividend.png){: width="24" } ![](../../../../static/icons/transactions/interest.png){: width="24" }<br>**DIVIDENDO / INTERESSE**<br>$I > 0$ | $R_b \mathrel{+}= I$ | I proventi aumentano direttamente il pool dei rendimenti $R_b$. |
| ![](../../../../static/icons/transactions/fee.png){: width="24" } ![](../../../../static/icons/transactions/tax.png){: width="24" }<br>**COMMISSIONE / IMPOSTA**<br>$F > 0$ | $R_b \mathrel{-}= F$<br>$\text{se } R_b < 0\text{: } K_b \mathrel{+}= R_b,\; R_b = 0$ | Consuma prima i rendimenti $R_b$; se $R_b$ diventa negativo, attinge dal capitale $K_b$. |
| ![](../../../../static/icons/transactions/buy.png){: width="24" }<br>**ACQUISTO**<br>$B > 0$ | $\rho = \min(B,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$K_b \mathrel{-}= (B - \rho)$ | Consuma prima i rendimenti $R_b$, poi attinge il resto dal capitale $K_b$. |
| ![](../../../../static/icons/transactions/sell.png){: width="24" }<br>**VENDITA** | $G = P - C$<br>$K_b \mathrel{+}= C$<br>$R_b \mathrel{+}= G$<br>$\text{se } R_b < 0\text{: } K_b \mathrel{+}= R_b, \quad R_b = 0$ | Il costo di carico $C = |q_s| \cdot w_{\text{pre}}$ ritorna al capitale $K_b$; la plusvalenza $G$ va ai rendimenti $R_b$ (se $G < 0$, si comporta come una commissione).<br><br>!!! warning "Ordine critico"<br><br> $C$ deve essere calcolato **prima** che il pool PMC sia ridotto (altrimenti una vendita totale darebbe $C = 0$). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**GIROCONTO / CONVERSIONE FX**<br>(Interno, $s \to d$, $X > 0$ esce, $Y > 0$ arriva) | **Gamba di partenza ($s$):**<br>$\rho = \min(X,\, R_s)$<br>$R_s \mathrel{-}= \rho$<br>$\kappa = X - \rho$<br>$K_s \mathrel{-}= \kappa$<br><br>**Gamba di arrivo ($d$):**<br>$K_d \mathrel{+}= \kappa$<br>$R_d \mathrel{+}= \rho + (Y - X)$<br>$\text{se } R_d < 0\text{: } K_d \mathrel{+}= R_d,\; R_d = 0$ | La partenza preleva prima i rendimenti $R_s$, poi il capitale $K_s$. L'arrivo riporta indietro ciò che la partenza ha preso da ciascun pool. $X$ e $Y$ sono in $C^*$ al tasso della data propria di ciascuna gamba, ciascuno ponderato per la quota di proprietà del suo broker, quindi possono differire: lo spread di conversione rispetto al tasso di riferimento, la variazione del tasso mentre la liquidità viaggia, due broker posseduti a quote diverse. Nessuna delle due gambe è un flusso esterno, quindi la baseline del capitale non si muove e il P&L totale conta già il divario $Y - X$: è un **risultato**, registrato come il [risultato di cambio sulla liquidità a riposo](#exchange-result-on-foreign-cash) — un guadagno per i rendimenti, una perdita dai rendimenti prima e poi dal capitale, come una commissione. Con $Y = X$: $K_d \mathrel{+}= \kappa$, $R_d \mathrel{+}= \rho$.<br>Una conversione FX ha entrambe le gambe presso lo stesso broker ($s = d$), in due valute.<br>Il tracker globale $W$ non viene **mai** toccato (il capitale resta all'interno del sistema). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**GIROCONTO / CONVERSIONE FX**<br>(Gamba esterna o orfana su $b$: $Y > 0$ arriva, oppure $X > 0$ esce) | **In entrata ($Y$), come un deposito:**<br>$r = \min(Y,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= Y - r$<br><br>**In uscita ($X$), come un prelievo:**<br>$k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | Una gamba la cui altra gamba si trova presso un broker fuori da $S$, oppure che ha perso la sua coppia — il collegamento cancellato, o la riga abbinata scomparsa — è un flusso esterno: la baseline del capitale la conta al suo importo, come un deposito o un prelievo. I suoi pool si muovono come farebbero quel deposito o quel prelievo: un arrivo ripristina prima i rendimenti prelevati $W$ in $R_b$, il resto è capitale $K_b$; una partenza preleva prima il capitale $K_b$, poi i rendimenti $R_b$, che vanno a $W$. A differenza di una coppia interna, questa gamba **tocca** $W$, e non registra né recepisce alcuna ripartizione. |

Ad esempio, con $C^* = \mathrm{EUR}$, un broker con $K = 1000$, $R = 300$ converte 650 EUR in 715 USD a un tasso di riferimento di 0.92 EUR per USD ($Y = 657.80$): successivamente $K = 1000$ e $R = 307.80$ — il capitale è ancora pari a quanto depositato, e lo spread di 7.80 è un risultato. Tra broker posseduti a quote diverse, $A$ al 100 % che invia 400 a $B$ al 50 % dà $X = 400$, $Y = 200$: una perdita di 200, prima dai rendimenti.

Ogni partenza registra la sua ripartizione $(\rho, X)$ finché il suo arrivo non la recepisce, una volta sola. Un arrivo la cui partenza è sconosciuta — nessuna ripartizione registrata, oppure $X = 0$ — va interamente a $K_d$. Quando entrambe le gambe cadono nello stesso giorno, l'arrivo viene applicato dopo gli altri movimenti di quel giorno, qualunque siano i loro ID di transazione, così trova sempre la ripartizione della sua partenza. Un trasferimento o una conversione la cui altra gamba è fuori da $S$, o che ha perso la sua coppia, non è interno e non segue questa regola: sposta i pool come un deposito o un prelievo (la riga sopra). In una vista del solo broker $B$, $650$ in arrivo da un broker $A$ fuori dalla vista fanno sì che un $B$ vuoto abbia $K_B = 650$, $R_B = 0$; un $B$ con $K_B = 100$, $R_B = 100$ termina con $K_B = 750$, $R_B = 100$. Se invece il $B$ con $K_B = 100$, $R_B = 100$ invia $150$ fuori dalla vista, mantiene $K_B = 0$, $R_B = 50$, e $W = 50$: il successivo afflusso — un deposito o un'altra gamba dall'esterno — ripristina prima quei $50$ in $R_B$, e un successivo acquisto spende prima $R_B$, come al solito. Nella vista di $A$ e $B$ insieme la stessa coppia è interna e segue la regola sopra.

Se le date di partenza e arrivo differiscono, il trasferimento è in transito: sottratto da $s$ il giorno della partenza, aggiunto a $d$ il giorno dell'arrivo. Tra quelle date, $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$ per l'importo in transito — la riconciliazione seguente legge quella liquidità con la composizione corrente dei pool finché l'arrivo non riporta la ripartizione della partenza.

### 💱 Risultato di Cambio sulla Liquidità Estera {: #exchange-result-on-foreign-cash }

Ogni movimento di liquidità entra nella liquidità del broker, e nei suoi pool, al tasso della propria data; il saldo detenuto in seguito segue il tasso ([§5](portfolio-aggregation.md#5-portfolio-aggregation)). In ogni giorno $t$ in cui il tasso di una valuta estera detenuta come liquidità in $S$ cambia — incluso il suo primo tasso noto — dopo i movimenti di liquidità di quel giorno e prima che le transazioni di quel giorno aggiornino i pool, ogni broker $b$ che detiene liquidità estera viene rivalutato:

$$
\varepsilon_b(t) = \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t) - \mathrm{Cash}^{\text{replay}}_b(t)
$$

$$
\mathrm{Cash}^{\text{replay}}_b \mathrel{+}= \varepsilon_b, \qquad
R_b \mathrel{+}= \varepsilon_b, \qquad
\text{se } R_b < 0\text{: } K_b \mathrel{+}= R_b,\; R_b = 0
$$

$\mathrm{Cash}^{\text{replay}}_b(t)$ è la liquidità che il replay porta per $b$: il suo valore alla rivalutazione precedente più ogni movimento successivo al tasso della propria data. Un guadagno va ai rendimenti; una perdita li consuma prima e poi il capitale, esattamente come una commissione. La baseline del capitale non si muove: un risultato di cambio è un risultato, non un contributo, quindi è in NAV, P&L totale, ROI, TWRR e MWRR, mai nel capitale versato.

### 🧮 Aggregazione per l'output

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t)
$$

$$
\mathrm{CashFromReturns}(t) = \sum_{b \in S} R_b(t)
$$

### ⚖️ Invariante di riconciliazione

$$
\mathrm{Cash}_{\text{like}}(t) \approx \sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)
$$

Entrambi i pool vengono prima bloccati a zero per broker. Se i pool non sono vuoti e lo scostamento supera ancora $0.01$, i pool **sommati** vengono riscalati a $\mathrm{Cash}_{\text{like}}$, la liquidità più la liquidità in transito — una riscalatura aggregata, non per broker, con ogni risultato limitato a zero dal basso:

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t) \cdot \frac{\mathrm{Cash}_{\text{like}}(t)}{\sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)}, \qquad
\mathrm{CashFromReturns}(t) = \mathrm{Cash}_{\text{like}}(t) - \mathrm{CashFromCapital}(t)
$$

Altrimenti $\mathrm{CashFromCapital}(t) = \min\bigl(\sum_b K_b(t),\, \mathrm{Cash}_{\text{like}}(t)\bigr)$ e $\mathrm{CashFromReturns}$ è il resto, limitato a zero dal basso. I risultati di cambio sulla liquidità a riposo vengono registrati nei pool (sopra); la riscalatura assorbe due scostamenti:

- **Liquidità in transito.** La partenza ha lasciato i pool, mentre $\mathrm{Cash}_{\text{like}}$ conta ancora la liquidità in transito — e la variazione del suo tasso di cambio durante il viaggio — quindi $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$. Fino all'arrivo, la scala legge quella liquidità con la composizione corrente dei pool. Un broker con $K = 1000$, $R = 300$ invia $650$ in $C^*$ a un broker vuoto di $S$: mantiene $K = 650$, $R = 0$, la scala è $1300 / 650 = 2$, quindi $\mathrm{CashFromCapital} = 1300$ e $\mathrm{CashFromReturns} = 0$ durante il transito. All'arrivo la ripartizione ritorna: $1000$ e $300$.
- **Liquidità negativa (scoperto).** Entrambi i pool vengono limitati a zero per broker, quindi un broker la cui liquidità scende sotto zero lascia pool che non sommano più alla sua liquidità — anche nei giorni successivi, poiché i valori limitati vengono mantenuti.

---

## 📝 Esempi svolti

### 🧾 A — Deposito → Acquisto → Vendita in plusvalenza

| Passo | Tx | $K$ | $R$ | Liquidità |
|------|----|-----|-----|------|
| 1 | DEPOSITO €1,000 | 1,000 | 0 | 1,000 |
| 2 | ACQUISTO €1,000 | 0 | 0 | 0 |
| 3 | VENDITA P=€1,200, C=€1,000 | 1,000 | 200 | 1,200 |

P&L totale = 1,200 − 1,000 = **+€200** ✓

### 💸 B — Dividendo poi prelievo

| Passo | Tx | $K$ | $R$ | $W$ | Liquidità |
|------|----|-----|-----|-----|------|
| 1 | DEPOSITO €1,000 | 1,000 | 0 | 0 | 1,000 |
| 2 | DIVIDENDO €50 | 1,000 | 50 | 0 | 1,050 |
| 3 | PRELIEVO €100 (prima K) | 900 | 50 | 0 | 950 |
| 4 | PRELIEVO €950 (K=900→0, R=50→0, W+=50) | 0 | 0 | 50 | 0 |
| 5 | RIDEPOSITO €30 (ripristina min(30,W=50)=30) | 0 | 30 | 20 | 30 |

Dopo il passo 5: Liquidità=30, K=0, R=30 ✓ (rendimenti ripristinati da W)

### 🧪 C — Regressione sulla vendita totale {: #c-full-sell-regression }

<span id="c-regressione-sulla-vendita-totale"></span>

| Passo | Tx | $K$ | $R$ | Liquidità |
|------|----|-----|-----|------|
| 1 | DEPOSITO €1,000, ACQUISTO 1@€1,000 | 0 | 0 | 0 |
| 2 | VENDITA 1@€1,005 (C=1000, G=5) | 1,000 | 5 | 1,005 |

Il capitale ritorna correttamente a $K$; solo €5 di guadagno a $R$. **Non** tutti i €1,005 a $R$.

### 💱 D — Dollari detenuti mentre il tasso si muove

Un broker, valuta di riferimento EUR, tassi in EUR per USD; $\varepsilon$ è il [risultato di cambio sulla liquidità](#exchange-result-on-foreign-cash).

| Passo | Evento | $\varepsilon$ | $K$ | $R$ | Liquidità | P&L totale |
|------|-------|---------------|-----|-----|------|----------|
| 1 | DEPOSITO 1,000 USD a 0.90 | — | 900 | 0 | 900 | 0 |
| 2 | Il tasso sale a 0.95 | +50 | 900 | 50 | 950 | +50 |
| 3 | Il tasso scende a 0.85 ($R$ = 50 − 100, $K$ assorbe −50) | −100 | 850 | 0 | 850 | −50 |
| 4 | ACQUISTO per 1,000 USD a 0.85 (€850) | — | 0 | 0 | 0 | MV − 900 |

Il CapitalBaseline resta €900 per tutto il periodo: i risultati di cambio sono utili e perdite, non capitale. Dopo il passo 4, il P&L totale è il valore di mercato MV del titolo meno i €900 depositati — −50 il giorno dell'acquisto se MV è uguale agli €850 pagati.

### 🔀 E — Liquidità dall'esterno della vista {: #e-cash-from-outside-the-view }

La vista del solo broker $B$; il broker $A$ è fuori da essa, quindi ogni giroconto tra loro è un flusso esterno della vista, come nelle Viste filtrate sopra.

| Passo | Tx presso $B$ | $K$ | $R$ | $W$ | Liquidità |
|------|-----------|-----|-----|-----|------|
| 1 | DEPOSITO €100, INTERESSE €100 | 100 | 100 | 0 | 200 |
| 2 | GIROCONTO €150 verso $A$, come PRELIEVO (K=100→0, R=100→50, W+=50) | 0 | 50 | 50 | 50 |
| 3 | GIROCONTO €100 da $A$, come DEPOSITO (ripristina min(100,W=50)=50, gli altri 50 a K) | 50 | 100 | 0 | 150 |
| 4 | ACQUISTO €100 (prima R) | 50 | 0 | 0 | 50 |

L'acquisto del passo 4 è interamente rendimento reinvestito, nessuna parte è nuovo capitale. Lo stesso vale per una gamba di trasferimento che ha perso la sua coppia, in ogni vista. Nella vista di $A$ e $B$ insieme, entrambi i trasferimenti sono invece coppie interne e spostano i pool da un broker all'altro, senza toccare $W$.

---

## ⚙️ Implementazione

Il modello a 3 pool funziona in un **unico ciclo per transazione** (guidato dagli eventi, non da delta giornalieri):

1. Prendi il passo della transazione nel pool del PMC della sua posizione, calcolato prima del replay — per una VENDITA, il costo che rimuove ($C$ = PMC pre-vendita × quantità venduta, ai tassi storici)
2. Aggiorna K/R/W secondo le regole del tipo di transazione, con quel $C$ per una VENDITA

In ogni giorno in cui cambia il tasso di cambio di una valuta estera detenuta come liquidità, anche il risultato di cambio di ciascun broker su quella liquidità viene registrato nei suoi pool, dopo i movimenti di liquidità del giorno e prima delle transazioni del giorno ([§6](#exchange-result-on-foreign-cash)).

La serie di input per ROI/TWRR/MWRR deriva dalle variazioni giorno per giorno di `cumulative_external_cash_flow`, la base di capitale. Non deriva dal campo `external_cash_flow`, che riguarda solo la liquidità.

🔗 Vedi **[Motore del portafoglio — §6](#6-three-pool-cash-model-per-broker-k_b-r_b-w)** per tutte le regole formali.

