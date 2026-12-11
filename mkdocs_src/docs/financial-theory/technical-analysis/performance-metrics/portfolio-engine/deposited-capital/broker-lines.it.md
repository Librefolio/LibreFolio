# 🔀 Trasferimenti interni nelle linee dei broker {: #internal-transfers-broker-lines }

Con due o più broker nel perimetro, il [grafico P&L](../../../../../user/dashboard/charts/pnl.md#pnl-line) disegna una linea per broker. Ogni broker $b \in S$ ha il proprio NAV, capitale e P&L:

$$
\mathrm{PnL}_b(t) = \mathrm{NAV}_b(t) - C_b(t)
$$

$$
\mathrm{NAV}_b(t) = \mathrm{MV}_b(t) + \mathrm{Cash}_b(t) + \mathrm{InTransit}_b(t)
$$

$$
C_b(t) = \sum_{\tau \leq t}\mathrm{ExternalCashFlow}_b(\tau) + \sum_{\tau \leq t}\mathrm{InKindCapital}_b(\tau) + \sum_{\tau \leq t}\mathrm{Internal}_b(\tau)
$$

$\mathrm{InTransit}_b$ è il valore in transito che ha lasciato $b$, e $\mathrm{Internal}_b$ è il lato di $b$ dei trasferimenti interni descritti di seguito. Poiché $\sum_b \mathrm{NAV}_b = \mathrm{NAV}$ e i flussi interni si annullano ogni giorno, le linee si sommano alle cifre del perimetro:

$$
\sum_{b \in S}\mathrm{Internal}_b(t) = 0
\quad\Rightarrow\quad
\sum_{b \in S} C_b(t) = \mathrm{CapitalBaseline}(t),
\qquad
\sum_{b \in S}\mathrm{PnL}_b(t) = \mathrm{TotalPnL}(t)
$$

La linea di un broker è quindi il P&L guadagnato mentre il valore era presso quel broker, o in viaggio da esso. Non è la plusvalenza latente delle posizioni detenute dal broker.

## 📐 Il flusso interno

Una **coppia interna** è costituita da un GIROCONTO, CONVERSIONE FX o TRASFERIMENTO collegato le cui due gambe sono entrambe in $S$, su due broker diversi: il mittente $A$ (la gamba in uscita) e il destinatario $B$ (la gamba in entrata). Produce un flusso, nel **giorno di arrivo** $t_{arr}$, alla data della gamba successiva:

$$
\mathrm{Internal}_A(t_{arr}) = -X,
\qquad
\mathrm{Internal}_B(t_{arr}) = +X,
\qquad
X = s_A \cdot V(t_{arr})
$$

$s_A$ è la [quota di proprietà](../../../../../user/brokers/sharing.md) del mittente e $V(t_{arr})$ il valore completo che l'arrivo porta a $B$ quel giorno, valorizzato esattamente come lo valuta il NAV:

| Coppia | $V(t_{arr})$ |
|------|--------------|
| GIROCONTO | L'importo ricevuto, convertito a $\mathrm{fx}(c, C^*, t_{arr})$ |
| CONVERSIONE FX tra broker | La gamba ricevuta, convertita allo stesso modo: $-1{,}000$ USD presso $A$ → $+900$ EUR presso $B$ dà $V = 900$ EUR, e il costo di conversione resta nella linea di $A$ |
| TRASFERIMENTO di titoli | $\mathrm{MV}$ della quantità ricevuta al [prezzo di valorizzazione](../position-state.md#2-valuation-price) di $t_{arr}$, l'ultimo prezzo noto mantenuto se non ce n'è uno quel giorno. In assenza di qualsiasi prezzo alla data $t_{arr}$ o prima, il costo di carico che le unità aggiungono alla posizione di $B$ — il costo registrato sulla gamba di $B$, convertito alla data di quella gamba —, poiché il NAV valuta al costo una posizione senza prezzo ([§3](../position-state.md#3-position-state)) |

Con quote uguali, $X$ è esattamente ciò che l'arrivo aggiunge a $\mathrm{NAV}_B$, quindi nessuna delle due linee salta. Il $\mathrm{CapitalBaseline}$ del perimetro resta intatto, perché uno spostamento interno non è capitale esterno: NAV, CapitalBaseline, P&L totale e le sue candele, ROI, TWRR, MWRR e liquidità sono gli stessi di senza il flusso. Cambia solo la ripartizione della base di capitale tra i broker.

## ✈️ Valore in transito

Quando le gambe cadono in giorni diversi, il valore viaggia dal giorno di partenza $t_{dep}$ al giorno prima di $t_{arr}$. Nel frattempo fa parte di $\mathrm{InTransit}_A$, alla quota del mittente $s_A$, valorizzato ogni giorno: la liquidità al tasso di cambio di quel giorno, i titoli al prezzo di valorizzazione di quel giorno (al costo registrato sul trasferimento se il titolo non ha alcun prezzo). Nessun flusso avviene mentre il valore viaggia, quindi le sue variazioni di prezzo e di tasso di cambio restano nella linea di $A$, inclusa la variazione del giorno di arrivo; la linea di $B$ parte dal valore ricevuto.

Ad esempio, $A$ riceve un deposito di 1,000 USD il giorno 0 a 0.90 EUR per USD ($C_A = 900$) e invia i dollari il giorno 1; $B$ li riceve il giorno 4. Con il tasso a 0.90, 0.91, 0.92, 0.93 nei giorni 1–4, la linea di $A$ segna 0, +10, +20, +30 e quella di $B$ resta a 0. Il giorno 4, $X = 930$ e $C_A = 900 - 930 = -30$. Una volta arrivati, i dollari sono liquidità di $B$, rivalutata ogni giorno, quindi dal giorno 5 la linea di $B$ si muove con il tasso: a 0.94, segna +10.

## 🧩 Casi speciali

- **Quote di proprietà diverse.** $X$ usa $s_A$, come il valore in transito, mentre l'arrivo aggiunge $s_B \cdot V(t_{arr})$ a $\mathrm{NAV}_B$. La linea di $B$ mantiene un salto residuo di $(s_B - s_A)\,V(t_{arr})$ il giorno di arrivo, e il P&L totale mostra lo stesso salto, con o senza il flusso.
- **Valore sconosciuto nel giorno di arrivo.** Se $V(t_{arr})$ non può essere calcolato — manca un tasso di cambio, oppure il titolo non ha osservazioni alla data $t_{arr}$ o prima ($\operatorname{mark} = \varnothing$) e il costo sulla gamba di $B$ è sconosciuto (nessun costo di carico, o uno senza tasso di cambio), così che l'arrivo non aggiunge nulla al costo della posizione di $B$ — allora $X = 0$. Non si indovina nulla: il salto resta, e il valore del titolo compare nella linea del broker che lo detiene a partire dal suo primo prezzo.
- **Nessun prezzo.** Un titolo senza osservazioni alla data $t_{arr}$ o prima si muove al costo che il suo arrivo aggiunge alla posizione di $B$ — il costo registrato sulla gamba di $B$, il PMC del mittente quando il trasferimento viene salvato con un costo di carico automatico — indipendentemente dal fatto che il costo di $B$ sia completo. Con il costo di $B$ completo, quello è il valore a cui il $\mathrm{NAV}_B$ prende le unità, quindi con quote uguali la linea di $B$ non salta. Il costo non deve coincidere con il valore che le unità avevano presso $A$ prima di partire (il costo di carico proprio di $A$, o nulla quando quel costo era incompleto); la differenza finisce nella linea di $A$, e il P&L totale la mostra anch'esso. Con il costo di $B$ incompleto — $B$ deteneva già unità di costo sconosciuto — la posizione di $B$ non ha valore nel NAV, che è incompleto: la linea di $B$ assorbe il divario, il proprio costo sconosciuto, e la linea di $A$ è la stessa di con un costo completo presso $B$.
- **Commissioni.** Non fanno parte di $X$. Una riga COMMISSIONE di 5 registrata presso il mittente, o gli stessi 5 come divario tra le gambe ($-1{,}000$ inviati, $+995$ ricevuti, quindi $X = 995$), restano nella linea di $A$ come una perdita di 5.
- **Coppie sullo stesso broker.** Due gambe sullo stesso broker, come una conversione di valuta all'interno di un singolo conto, non richiedono alcun flusso: il valore non lascia mai la linea.
- **Coppie di RETTIFICHE.** Non sono coppie interne: ogni gamba segue la propria regola (vedi la tabella sopra). Il capitale del destinatario aumenta del costo che la sua gamba aggiunge; la gamba del mittente non ha valore, quindi il suo capitale non si muove e realizza come perdita il proprio PMC ([Rettifiche in uscita](outgoing-adjustments.md#outgoing-adjustments)). Con la configurazione dell'esempio sotto ed entrambe le gambe il giorno 2, la gamba ricevente a un costo di 10: la linea di $A$ scende a $-100$ e quella di $B$ segna $+20$, quindi il P&L totale scende da $+20$ a $-80$. Per spostare unità tra due broker senza quella perdita, collega le due rettifiche come coppia TRASFERIMENTO.

## 🔍 Viste filtrate

In una vista con solo alcuni broker, una gamba di TRASFERIMENTO la cui altra gamba è fuori da $S$ — o mancante, o mai collegata — non può formare una coppia interna. È capitale in natura al valore di mercato alla propria data: $+\mathrm{MV}$ per i titoli ricevuti, $-\mathrm{MV}$ per i titoli inviati, alla quota di quel broker — al costo per un titolo senza alcun prezzo, come sopra — e nulla se il titolo non può essere valorizzato quel giorno. A differenza di un flusso interno, sposta il CapitalBaseline della vista, quindi il P&L totale, il ROI, il TWRR e il MWRR della vista lo trattano come capitale, come una RETTIFICA in natura. Una gamba di GIROCONTO o CONVERSIONE FX nella stessa situazione è liquidità esterna per il suo importo, come un deposito o un prelievo, e sposta i [pool di liquidità](../cash-pools.md#three-pool-cash-model) come farebbe quel deposito o prelievo: la ripartizione della liquidità della vista tra capitale conferito e rendimenti generati, e il finanziamento dei suoi acquisti successivi, ne derivano.

Quando il broker che detiene l'altra gamba viene eliminato, la gamba rimanente diventa ciò che resta quando la coppia viene separata, e le gambe lasciate dalle versioni precedenti vengono convertite allo stesso modo all'avvio: i titoli diventano una RETTIFICA — una gamba ricevuta è capitale in natura al costo quando porta un costo di carico (tabella sopra), non più al valore di mercato; una gamba inviata è una RETTIFICA in uscita senza valore, che realizza come perdita il costo delle sue unità ([Rettifiche in uscita](outgoing-adjustments.md#outgoing-adjustments)) — e la liquidità un DEPOSITO o un PRELIEVO. Le righe convertite seguono le stesse regole in ogni vista, inclusa quella completa.

Confrontando la vista propria di un broker con la vista combinata:

- **Il destinatario da solo coincide con la sua linea combinata.** Nella vista propria di $B$, i titoli ricevuti sono capitale al loro valore di mercato a $t_{arr}$, che è la $X$ della vista combinata. Questo vale con quote uguali e un prezzo che entrambe le viste possono vedere: un prezzo che deriva solo da scambi presso $A$ non è visibile nella vista propria di $B$.
- **Il mittente da solo perde i movimenti in transito.** Nella vista propria di $A$, il suo capitale diminuisce il giorno di partenza di $s_A \cdot V(t_{dep})$, mentre nella vista combinata il valore resta con $A$ fino all'arrivo.

Scrivendo $\mathrm{PnL}_A^{(S)}$ per la linea di $A$ nella vista del perimetro $S$, dal giorno di partenza in poi:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

## 📦 Esempio — Titoli in transito

Tutti gli importi in EUR, quote 100%. $A$ riceve un deposito di 100 e acquista 10 unità a 10 il giorno 0. Il prezzo è 10, 11, 12, 13, 14, 15 nei giorni 0–5. $A$ invia le 10 unità il giorno 1, e $B$ le riceve il giorno 3.

**Vista combinata** (entrambi i broker in $S$):

| Giorno | Prezzo | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | P&L totale |
|-----|-------|------------------|-------|------------------|------------------|-------|------------------|----------|
| 0 | 10 | 100 | 100 | 0 | 0 | 0 | 0 | 0 |
| 1 | 11 | 110 (in transito) | 100 | +10 | 0 | 0 | 0 | +10 |
| 2 | 12 | 120 (in transito) | 100 | +20 | 0 | 0 | 0 | +20 |
| 3 | 13 | 0 | −30 | +30 | 130 | 130 | 0 | +30 |
| 4 | 14 | 0 | −30 | +30 | 140 | 130 | +10 | +40 |
| 5 | 15 | 0 | −30 | +30 | 150 | 130 | +20 | +50 |

Il giorno 3 il flusso $X = 10 \times 13 = 130$ sposta capitale da $A$ a $B$. $A$ mantiene i +30 guadagnati mentre le unità erano presso $A$ o in viaggio (10 → 13), e $B$ guadagna da 13 in poi. $C_A$ diventa negativo perché $A$ ha trasferito più valore (130) del capitale che ha ricevuto (100): la differenza è il suo guadagno. Il P&L totale è lo stesso con o senza il flusso; senza di esso, il giorno 3 la linea di $A$ scenderebbe a $0 - 100 = -100$ e quella di $B$ salterebbe a $130 - 0 = +130$.

**Viste di singoli broker**:

| Giorno | $B$ da solo: $C_B$ | $B$ da solo: $\mathrm{PnL}_B$ | $A$ da solo: $C_A$ | $A$ da solo: $\mathrm{PnL}_A$ |
|-----|------------------|-----------------------------|------------------|-----------------------------|
| 0 | — | — | 100 | 0 |
| 1 | — | — | −10 | +10 |
| 2 | — | — | −10 | +10 |
| 3 | 130 | 0 | −10 | +10 |
| 4 | 130 | +10 | −10 | +10 |
| 5 | 130 | +20 | −10 | +10 |

La vista propria di $B$ inizia dalla sua prima transazione e coincide con $B$ nella vista combinata. Nella vista propria di $A$, le unità escono il giorno 1 a $10 \times 11 = 110$, quindi $C_A = 100 - 110 = -10$ e la linea resta a +10: il movimento da 11 a 13 durante il viaggio non è incluso, e $+30 - (130 - 110) = +10$. Conteggiato come guadagno o perdita invece che come capitale, lo stesso trasferimento porterebbe $A$ da solo a −100 dal giorno 1 e $B$ da solo a +130 il giorno 3.

## 💶 Esempio — Giroconto tra due broker

$A$ riceve un deposito di 5,000. Successivamente, $A$ invia 1,000 a $B$, entrambe le gambe nello stesso giorno.

| Caso | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | P&L totale |
|------|------------------|-------|------------------|------------------|-------|------------------|----------|
| Dopo il deposito | 5,000 | 5,000 | 0 | 0 | 0 | 0 | 0 |
| Dopo il giroconto | 4,000 | 4,000 | 0 | 1,000 | 1,000 | 0 | 0 |
| $B$ riceve 995 (commissione 5) | 4,000 | 4,005 | −5 | 995 | 995 | 0 | −5 |
| $B$ con quota al 50% | 4,000 | 4,000 | 0 | 500 | 1,000 | −500 | −500 |
| Senza il flusso | 4,000 | 5,000 | −1,000 | 1,000 | 0 | +1,000 | 0 |

L'ultima riga è lo stesso trasferimento interpretato senza il flusso interno: lo spostamento appare come una perdita per $A$ e un guadagno per $B$. Con una quota del 50% in $B$, il salto di −500 è il residuo $(s_B - s_A)\,V = (0.5 - 1) \times 1{,}000$, e il P&L totale lo mostra anch'esso.

