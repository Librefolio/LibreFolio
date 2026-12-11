# 🔍 Viste filtrate {: #filtered-views }

In una vista che contiene solo alcuni broker, una gamba di TRANSFER la cui altra gamba è fuori da $S$ — o mancante, o mai collegata — non può formare una coppia interna.

- **Titoli.** La gamba è capitale in natura al valore di mercato alla propria data, secondo la quota di quel broker: $+\mathrm{MV}$ per i titoli ricevuti, $-\mathrm{MV}$ per i titoli inviati. Un titolo privo di qualsiasi prezzo conta al costo, come in [Casi speciali](broker-lines.md#special-cases); uno che non può essere valorizzato in quella data non conta nulla.
- **Capitale, non risultato.** A differenza di un flusso interno, la gamba sposta la CapitalBaseline della vista, quindi TotalPnL, ROI, TWRR e MWRR della vista la trattano come capitale, al pari di una rettifica in natura.
- **Liquidità.** Una gamba di giroconto o di conversione FX nella stessa posizione è liquidità esterna per il suo importo, come un deposito o un prelievo. Sposta i [pool di liquidità](../cash-pools.md#three-pool-cash-model) come farebbero quel deposito o quel prelievo, perciò la ripartizione della liquidità della vista, e il finanziamento dei suoi acquisti successivi, la seguono.

Quando il broker che detiene l'altra gamba viene eliminato, la gamba rimanente diventa ciò che resta dopo la separazione della coppia. I titoli diventano una rettifica.

- Una gamba ricevuta è capitale in natura al costo quando riporta un costo di carico ([Cosa conta](index.md#what-counts)).
- Una gamba inviata è una rettifica in uscita senza valore, che realizza il costo delle sue unità come perdita ([Rettifiche in uscita](outgoing-adjustments.md#outgoing-adjustments)).
- La liquidità diventa un deposito o un prelievo.

Le righe convertite seguono le stesse regole in ogni vista, compresa quella completa.

??? info "Dati di una versione precedente"

    Un broker eliminato da una versione precedente potrebbe lasciare l'altra gamba di una coppia senza il suo partner. LibreFolio converte tale gamba all'avvio, allo stesso modo in cui oggi lo fa un'eliminazione.

Confrontando la vista propria di un broker con la vista combinata:

- **Il solo ricevente coincide con la sua riga combinata.** Nella vista propria di $B$ i titoli ricevuti sono capitale al loro valore di mercato a $t_{arr}$, che è la $X$ della vista combinata.
    - Questo vale con quote uguali e un prezzo che entrambe le viste possono vedere: un prezzo che proviene solo da scambi presso $A$ non è visibile nella vista propria di $B$.
- **Il solo mittente perde i movimenti in transito.** Nella vista propria di $A$ il suo capitale cala il giorno della partenza di $s_A \cdot V(t_{dep})$, mentre nella vista combinata il valore resta con $A$ finché non arriva.

Indicando con $\mathrm{PnL}_A^{(S)}$ la riga di $A$ nella vista di ambito $S$, dal giorno della partenza in poi:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

---

## 🔗 Correlati

- 🔀 [Trasferimenti nelle righe dei broker](broker-lines.md) — un trasferimento tra due broker selezionati sposta capitale, non profitto
- 💸 [Capitale versato e P&L totale](index.md) — cosa conta come capitale
- 📊 [Modello di liquidità a tre pool](../cash-pools.md) — dove finisce la liquidità esterna
