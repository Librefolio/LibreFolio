# ⚖️ Mi pagano per questo rischio? {: #being-paid }

Il rischio vale la pena solo se ripaga. Questo blocco confronta il rendimento del tuo portafoglio e di ciascuna posizione con le sue oscillazioni — in una tabella e in un grafico — e, se ne scegli uno, con un benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Il blocco Mi pagano per questo rischio?, confrontato con MSCI World Index: la tabella aperta dalle righe Portafoglio e benchmark, con Peso, Volatilità, Rend. ann., Sortino, Sharpe, Beta e Correlazione; il grafico rischio/rendimento con i punti delle posizioni e del portafoglio dimensionati in base al peso, il rombo del benchmark e la linea tratteggiata dal tasso privo di rischio; e le note sotto il grafico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Volatilità** — quanto oscillano i rendimenti nell'arco di un anno → [Volatilità](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rend. ann.** — il rendimento medio, rapportato a un anno. Misurato su meno di un anno è una proiezione, non quanto è stato reso davvero, e può scendere sotto −100 %: in quel caso lo dice anche l'aiuto della colonna. → [Annualizzazione osservata](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — il rendimento ottenuto per ogni unità di oscillazione al ribasso → [Indice di Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — il rendimento ottenuto per ogni unità di oscillazione, in rialzo o in ribasso → [Indice di Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — quanto si muove una posizione quando si muove il benchmark → [Beta e rendimento attivo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Correlazione** — quanto strettamente una posizione si muove con il benchmark → [Correlazione](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Differenza**, **Tracking error** e **Information ratio** — con un benchmark, nei tre riquadri sotto **Confrontato con**, ognuno con una frase che lo legge e il periodo che copre: di quanto il tuo portafoglio ha chiuso sopra o sotto di esso nel periodo, in punti percentuali; quanto i due si sono allontanati, su un anno; e quanto è stato regolare quello scarto. Se una posizione ha il suo primo prezzo dentro il periodo, i riquadri lo coprono comunque tutto, mentre **Beta** e **Correlazione** di ogni posizione partono dal giorno in cui tutte hanno un prezzo. → [Beta e rendimento attivo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Rendimento per anno** — le barre accanto al grafico di rischio e rendimento: il rendimento del tuo portafoglio in ogni anno solare accanto a quello dei benchmark → [Rendimento per anno](#by-year)
- **Confrontato con** e la linea tratteggiata — il tuo benchmark e la linea che separa chi è pagato meglio da chi è pagato peggio → [Selezione del benchmark](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Come leggerlo**

- **Scegli un benchmark** in **Confrontato con** — un tracker di un ampio indice mondiale è il più significativo. Si applica a ogni pagina Rischio e aggiunge le colonne **Beta** e **Correlazione**.
- **Il tasso privo di rischio** accanto a **Confrontato con** disegna l'inizio della linea tratteggiata ed entra in Sharpe e Sortino → [Il tasso privo di rischio](index.md#risk-free-rate)
- **Sopra la linea tratteggiata**, un punto è stato pagato meglio per il suo rischio rispetto al benchmark — o, senza benchmark, rispetto al tuo portafoglio.
- **Fai clic** sul titolo di una colonna per ordinare la tabella, o su una riga per trovare il suo punto nel grafico. Passa il mouse su un titolo (su un telefono, tieni premuto) per sapere cosa misura.
- **La riga Portafoglio** segue il portafoglio come l'hai avuto davvero, giorno per giorno, con i tuoi acquisti e le tue vendite. Dividendi e interessi vi sono compresi.
- **La riga di una posizione** legge il prezzo di quell'asset nel periodo: dividendi e cedole non sono ancora contati.

---

## 📊 Rendimento per anno {: #by-year }

Le barre rispondono a «com'è andato ogni anno?», da quando esiste il tuo portafoglio. **Non seguono il periodo** scelto in cima alla pagina. Su uno schermo largo stanno accanto al grafico di rischio e rendimento; su uno più stretto vengono prima, sopra il grafico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-bars" alt="Le barre del Rendimento per anno: un gruppo per ogni anno solare, il portafoglio accanto ai benchmark, un badge sopra il grafico per ogni serie e un asterisco sull'anno non intero" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Accendi o spegni una serie con il suo badge. I benchmark sono gli asset marcati «benchmark»; quello in **Confrontato con** viene per primo, e i primi tre partono accesi.
2. Quando gli anni non ci stanno tutti, il grafico si apre sugli ultimi: trascinalo, o usa due dita sul telefono, per vedere quelli precedenti.
3. Passa il mouse su un anno per leggere i valori. Un anno segnato \* non è intero: il tooltip dice da quando a quando.

Se a un benchmark manca la barra negli anni a video, sotto il grafico compare un pulsante **Sincronizza**: scarica i prezzi di quel benchmark per quegli anni, poi le barre si ridisegnano. Nessuno scaricamento parte da solo.

Aiuta se l'asset esisteva già in quegli anni e a LibreFolio mancano i suoi prezzi. Un asset più giovane resta senza barre in quegli anni.

!!! example "Un portafoglio aperto a maggio 2022"

    Il suo gruppo del 2022 è segnato \*, perché inizia a maggio. Un benchmark non ha la barra in un anno in cui non aveva prezzi: non è uno zero.

---

## ⏳ Lo stesso grafico nel tempo {: #through-time }

La tabella e il grafico si possono leggere in qualsiasi giorno del tuo periodo. Ogni punto è allora misurato sulla **finestra**: i giorni che terminano in quella data.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-time" alt="Il grafico rischio/rendimento con sotto la barra del tempo: i punti delle posizioni, del portafoglio e del benchmark, ognuno con le sue due barrette di errore, i quadranti e la linea tratteggiata con la sua copia più chiara di tre mesi prima" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Scegli la **Finestra**: 3 mesi, 6 mesi, 1 anno, tutto il **Periodo** della pagina, oppure una durata a tua scelta, da 3 mesi a 3 anni.
2. Trascina la barra del tempo, o premi ▶ per vedere i punti muoversi. Tutto a destra c'è l'ultimo giorno.
3. Con un benchmark, sotto **Centro quadranti** scegli che cosa divide il grafico in quattro: il benchmark, il tuo portafoglio, oppure il benchmark di oggi tenuto fermo.

**Cosa vedi**

- **Misurato al** dice a quale giorno e a quale finestra si riferiscono i valori. La scritta **non è oggi** ti avvisa che la barra è nel passato.
- **Le due barrette di errore** di un punto dicono quanto sono incerti i suoi due valori. Con una finestra corta il rendimento è in gran parte caso.
- **La linea tratteggiata più chiara** è la linea di tre mesi prima.
- **I pesi** sono quelli di oggi nell'ultimo giorno, e quelli di quel giorno negli altri.

!!! example "Un punto al 1° marzo"

    Con una finestra di 1 anno, il punto di un fondo al 1° marzo 2025 è misurato da marzo 2024 a marzo 2025. Il suo tooltip aggiunge quanto ha reso il fondo in quei giorni.

??? info "Una posizione manca dal grafico"

    - Non ha ancora una finestra intera di prezzi. Una nota dice da che giorno compare.
    - Uno dei suoi prezzi nella finestra è salvato a zero: correggilo nella pagina dell'asset.
    - La sua riga resta nella tabella, sbiadita. Il Portafoglio la conta comunque per i giorni in cui l'avevi.
    - Una posizione che quel giorno non avevi non manca: il suo punto è vuoto, misurato sul suo prezzo, e il suo nome è in corsivo.

??? info "Beta e correlazione del portafoglio vicini a zero"

    Un portafoglio con molta liquidità si muove poco con il mercato. Lo stesso vale per uno con molti movimenti che non sono movimenti di mercato: trasferimenti fra broker che possiedi in quote diverse, rettifiche, acquisti lontani dal prezzo di mercato. Beta e correlazione restano allora vicini a zero, ed è il numero giusto.

---

*[⬅️ Torna alla scheda Rischio](index.md)*
