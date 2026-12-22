# ⚖️ Mi pagano per questo rischio? {: #being-paid }

Il rischio vale la pena solo se ripaga. Questo blocco confronta il rendimento del tuo portafoglio e di ciascuna posizione con le sue oscillazioni — in una tabella e in un grafico — e, se ne scegli uno, con un benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Il blocco Mi pagano per questo rischio?, con Confronta con impostato su MSCI World Index: la tabella aperta dalle righe Portafoglio e benchmark, con Peso, Volatilità, Rend. ann., Sortino, Sharpe, Beta e Correlazione; il grafico rischio/rendimento con i punti delle posizioni e del portafoglio dimensionati in base al peso, il rombo del benchmark e la linea tratteggiata dal tasso privo di rischio; e le note sotto il grafico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Volatilità** — quanto oscillano i rendimenti nell'arco di un anno → [Volatilità](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rend. ann.** — il rendimento medio, rapportato a un anno → [Annualizzazione osservata](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — il rendimento ottenuto per ogni unità di oscillazione al ribasso → [Indice di Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — il rendimento ottenuto per ogni unità di oscillazione, in rialzo o in ribasso → [Indice di Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — quanto si muove una posizione quando si muove il benchmark → [Beta e rendimento attivo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Correlazione** — quanto strettamente una posizione si muove con il benchmark → [Correlazione](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Differenza**, **Tracking error** e **Information ratio** — con un benchmark, nei tre riquadri sotto **Confrontato con**, ognuno con una frase che lo legge e il periodo che copre: di quanto il tuo portafoglio ha chiuso sopra o sotto di esso nel periodo, in punti percentuali; quanto i due si sono allontanati, su un anno; e quanto è stato regolare quello scarto. Se una posizione ha il suo primo prezzo dentro il periodo, i riquadri lo coprono comunque tutto, mentre **Beta** e **Correlazione** di ogni posizione partono dal giorno in cui tutte hanno un prezzo. → [Beta e rendimento attivo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Rendimento per anno** — con un benchmark, le barre sotto la tabella: il rendimento del tuo portafoglio in ogni anno solare accanto a quello del benchmark e degli altri asset marcati come benchmark. I primi tre sono accesi, un badge sopra il grafico accende o spegne una serie, e un anno segnato \* non è intero → [Beta e rendimento attivo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Confrontato con** e la linea tratteggiata — il tuo benchmark e la linea che separa chi è pagato meglio da chi è pagato peggio → [Selezione del benchmark](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Come leggerlo**

- **Scegli un benchmark** in **Confronta con** — un tracker di un ampio indice mondiale è il più significativo. Si applica a ogni pagina Rischio e aggiunge le colonne **Beta** e **Correlazione**.
- **Il tasso privo di rischio** accanto a **Confronta con** disegna l'inizio della linea tratteggiata ed entra in Sharpe e Sortino → [Il tasso privo di rischio](index.md#risk-free-rate)
- **Sopra la linea tratteggiata**, un punto è stato pagato meglio per il suo rischio rispetto al benchmark — o, senza benchmark, rispetto al tuo portafoglio.
- **Fai clic** sul titolo di una colonna per ordinare la tabella, o su una riga per trovare il suo punto nel grafico. Passa il mouse su un titolo (su un telefono, tieni premuto) per sapere cosa misura.
- **La riga Portafoglio** segue il portafoglio come l'hai avuto davvero, giorno per giorno, con i tuoi acquisti e le tue vendite: i suoi numeri sono *sullo storico reale*. Dividendi e interessi vi sono compresi.
- **La riga di una posizione** legge il prezzo di quell'asset nel periodo: dividendi e cedole non sono ancora contati.

??? info "Beta e correlazione del portafoglio vicini a zero"

    Un portafoglio con molta liquidità si muove poco con il mercato. Lo stesso vale per uno con molti movimenti che non sono movimenti di mercato: trasferimenti fra broker che possiedi in quote diverse, rettifiche, acquisti lontani dal prezzo di mercato. Beta e correlazione restano allora vicini a zero, ed è il numero giusto.

---

*[⬅️ Torna alla scheda Rischio](index.md)*
