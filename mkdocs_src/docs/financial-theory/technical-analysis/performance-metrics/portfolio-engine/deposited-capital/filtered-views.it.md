# 🔍 Viste filtrate

In una vista con solo alcuni broker, una gamba di TRASFERIMENTO la cui altra gamba è fuori da $S$ — o mancante, o mai collegata — non può formare una coppia interna. È capitale in natura al valore di mercato alla propria data: $+\mathrm{MV}$ per i titoli ricevuti, $-\mathrm{MV}$ per i titoli inviati, alla quota di quel broker — al costo per un titolo senza alcun prezzo, come sopra — e nulla se il titolo non può essere valorizzato quel giorno. A differenza di un flusso interno, sposta il CapitalBaseline della vista, quindi il P&L totale, il ROI, il TWRR e il MWRR della vista lo trattano come capitale, come una RETTIFICA in natura. Una gamba di GIROCONTO o CONVERSIONE FX nella stessa situazione è liquidità esterna per il suo importo, come un deposito o un prelievo, e sposta i [pool di liquidità](../cash-pools.md#three-pool-cash-model) come farebbe quel deposito o prelievo: la ripartizione della liquidità della vista tra capitale conferito e rendimenti generati, e il finanziamento dei suoi acquisti successivi, ne derivano.

Quando il broker che detiene l'altra gamba viene eliminato, la gamba rimanente diventa ciò che resta quando la coppia viene separata, e le gambe lasciate dalle versioni precedenti vengono convertite allo stesso modo all'avvio: i titoli diventano una RETTIFICA — una gamba ricevuta è capitale in natura al costo quando porta un costo di carico (tabella sopra), non più al valore di mercato; una gamba inviata è una RETTIFICA in uscita senza valore, che realizza come perdita il costo delle sue unità ([Rettifiche in uscita](outgoing-adjustments.md#outgoing-adjustments)) — e la liquidità un DEPOSITO o un PRELIEVO. Le righe convertite seguono le stesse regole in ogni vista, inclusa quella completa.

Confrontando la vista propria di un broker con la vista combinata:

- **Il destinatario da solo coincide con la sua linea combinata.** Nella vista propria di $B$, i titoli ricevuti sono capitale al loro valore di mercato a $t_{arr}$, che è la $X$ della vista combinata. Questo vale con quote uguali e un prezzo che entrambe le viste possono vedere: un prezzo che deriva solo da scambi presso $A$ non è visibile nella vista propria di $B$.
- **Il mittente da solo perde i movimenti in transito.** Nella vista propria di $A$, il suo capitale diminuisce il giorno di partenza di $s_A \cdot V(t_{dep})$, mentre nella vista combinata il valore resta con $A$ fino all'arrivo.

Scrivendo $\mathrm{PnL}_A^{(S)}$ per la linea di $A$ nella vista del perimetro $S$, dal giorno di partenza in poi:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$
