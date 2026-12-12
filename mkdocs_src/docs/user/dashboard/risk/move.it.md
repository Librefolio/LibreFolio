# 📈 Come si muove? {: #how-does-it-move }

L'altro lato di *Quanto può fare male?*: i momenti migliori del periodo e com'erano le giornate. Ogni scheda è il gemello verde di una scheda rossa di [Quanto può fare male?](hurt.md), misurata sugli stessi giorni.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="Il blocco Come si muove?: le schede Il giorno migliore con la sua data e il giorno medio in rialzo e in ribasso, Trenta giorni buoni con le sue date, Il rialzo più ampio con le sue date, la durata e la sequenza positiva, e Com'erano le giornate con guadagni contro perdite, giorni positivi, semi-deviazione, sotto il picco in media e giorni estremi" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Il giorno migliore** — il singolo giorno migliore del periodo, e quando è avvenuto; sotto, il **Giorno medio**: il giorno medio in rialzo e il giorno medio in ribasso → [Giorno migliore](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day), [Giorno medio](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Trenta giorni buoni** — i migliori 30 giorni che il portafoglio ha realmente attraversato, da un giorno a un altro, e quando: il gemello di *I 30 giorni peggiori*. Può essere negativo: un portafoglio che è solo sceso ha comunque un periodo migliore → [Migliori 30 giorni](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Il rialzo più ampio** — il rialzo più ampio da un minimo a un massimo successivo, quando è iniziato e finito e quanto è durato: il gemello di *La caduta peggiore* → [Rialzo più ampio](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally). Sotto:
    - **Sequenza positiva** — la più lunga serie di giorni consecutivi con un guadagno → [Sequenza positiva](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Com'erano le giornate** — **guadagni contro perdite** (Omega): *1,25×* significa 1,25 guadagnati nei giorni positivi per ogni 1 perso in quelli negativi. Un giorno negativo è uno sotto il tuo [tasso privo di rischio](index.md#risk-free-rate), 0% finché non ne imposti uno → [Guadagni contro perdite (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md). Sotto:
    - **Giorni positivi** — la quota di giorni con un guadagno; un giorno esattamente a zero non conta → [Giorni positivi](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
    - **Semi-deviazione** — quanto oscilla il portafoglio nella fase discendente, su base annua, accanto all'oscillazione complessiva: *9,8% al ribasso · su un'oscillazione del 13,9% nel periodo* significa che le cadute pesano meno dei rialzi → [Deviazione al ribasso](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)
    - **Sotto il picco, in media** — quanto sotto il proprio livello massimo si trovava il portafoglio in un giorno medio: tutto il tempo trascorso sotto un picco, non solo la caduta peggiore → [Sotto il picco, in media](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
    - **Giorni estremi** — quanto più spesso si sono verificati giorni molto ampi, in rialzo o in ribasso, rispetto a quanto prevedrebbe una curva a campana: *1×* è la curva a campana; sopra, le code sono più spesse → [Giorni estremi](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Come leggerlo**

- **L'importo** accanto al giorno migliore, ai trenta giorni buoni e al rialzo più ampio è quel guadagno applicato al tuo patrimonio netto di oggi; il rialzo più ampio lo dice, come fa la caduta peggiore.
- **Un trattino dice perché**: un periodo senza giorni in guadagno non ha giorno migliore, né giorno medio in rialzo, né sequenza; uno senza giorni in perdita non ha giorno medio in ribasso; uno senza giorni sotto il tuo tasso privo di rischio non ha guadagni contro perdite; la riga sotto il valore ne indica il motivo.
- **Un rialzo dello 0,0%**, senza date, significa che il portafoglio non è mai risalito da un minimo nel periodo: uno zero misurato, non un valore mancante.
- **Volatilità, rendimento annuo, Sharpe e Sortino** sono nella tabella di [Mi pagano per questo rischio?](paid.md), misurati sul portafoglio come lo detieni oggi. Questo blocco legge il periodo come l'hai vissuto.
- **L'oscillazione accanto alla semi-deviazione** può quindi differire dalla volatilità di quella tabella, e il suo tooltip lo dice. Nella pagina di un asset le due sono la stessa serie.

---

*[⬅️ Torna alla scheda Rischio](index.md)*
