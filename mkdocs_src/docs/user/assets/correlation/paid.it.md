# ⚖️ Quanto ha pagato ciascuno di questi per il suo rischio? {: #what-did-each-pay }

Questa sezione mette il rischio contro la ricompensa — quanto ha oscillato ogni asset e quanto ha reso in media all'anno — in una tabella e in un grafico. Con un benchmark scelto sotto *Confrontato con*, mostra anche come si è mosso ogni asset rispetto a esso.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Quanto ha pagato ciascuno di questi per il suo rischio? con S&P 500 come benchmark: la sua riga colorata che apre la tabella, la riga del periodo e il grafico con i cerchi degli asset, il rombo del benchmark e la linea tratteggiata" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Volatilità** — quanto hanno oscillato i rendimenti, su base annua → [Volatilità](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rend. ann.** — il *rendimento medio annuo*: il rendimento medio del periodo, rapportato all'anno → [Annualizzazione osservata](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — il rendimento guadagnato per unità di oscillazione al ribasso → [Indice di Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — il rendimento guadagnato per unità di volatilità → [Indice di Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — con un benchmark: quanto si è mosso l'asset quando si è mosso il benchmark → [Beta e rendimento attivo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Correlazione** — con un benchmark: quanto strettamente si sono mossi insieme → [Scelta del benchmark](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#interpretation)
- **Differenza**, **Tracking error** e **Information ratio** — con un benchmark: di quanto ogni asset ha chiuso sopra o sotto di esso nel periodo, in punti percentuali; quanto i due si sono allontanati, su un anno; e quanto è stato regolare quello scarto → [Beta e rendimento attivo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Linea rischio/rendimento** — con un benchmark: la linea tratteggiata che attraversa il benchmark sul grafico → [La linea rischio/rendimento](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Come leggerlo**

- **Non è una classifica**: la tabella si apre con la riga del benchmark, poi la tua selezione nel proprio ordine. Clicca il titolo di una colonna per ordinarla.
- **La riga sotto la tabella** indica il periodo esatto alla base dei valori e segnala quando è più breve del tuo — di solito a causa di un asset con una storia più breve.
- **Sul grafico**, più a destra significa più oscillazione e più in alto significa più rendimento medio; il benchmark è il rombo. Un cerchio sopra la linea tratteggiata è stato ricompensato meglio per il suo rischio rispetto al benchmark. Clicca una riga o un cerchio per evidenziare quell'asset sia nella tabella sia nel grafico.

!!! warning "Il rendimento medio annuo non è il rendimento che hai vissuto"

    Su un asset molto volatile, il rendimento effettivamente vissuto è inferiore: non leggere l'altezza di un punto come ciò che l'asset ha guadagnato. Inoltre deriva solo dai prezzi — cedole e dividendi non sono ancora inclusi.

## 🎯 Scelta del benchmark {: #choosing-the-benchmark }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-benchmark-picker" alt="Il selettore Confrontato con aperto: ricerca, filtri Tipo e Valuta, gli asset utilizzabili, poi, in sola lettura, quelli non utilizzabili in questo periodo, ciascuno con il suo motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Un solo benchmark per ogni pagina di rischio**: la tua scelta sotto *Confrontato con* vale anche per la dashboard e per le pagine di rischio di broker e asset, così restano confrontabili.
- **La sua riga apre la tabella**, con un trattino sotto **Beta** e **Correlazione**: il benchmark non viene confrontato con se stesso. Può anche essere uno degli asset selezionati.
- **Gli asset che non possono essere misurati nel periodo** sono elencati a parte nel selettore, in sola lettura. Un benchmark tra questi resta scelto ma non viene usato finché non scegli un periodo adatto a esso.

---

*[⬅️ Torna alla scheda Correlazione](index.md)*
