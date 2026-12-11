# 📈 Come si è mosso ciascuno? {: #how-did-each-move }

Questa sezione è l'altro lato di quella sopra: per ogni asset selezionato, i suoi momenti migliori nel periodo e com'erano le sue giornate.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="La tabella Come si è mosso ciascuno?: una riga per asset con Giornata migliore, Migliori 30 giorni e Rialzo maggiore con le loro date, Guadagni / perdite, Giornate positive e Semi-dev." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Giornata migliore** — la miglior singola giornata del periodo, con la data sotto il valore → [Giornata migliore](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day)
- **Migliori 30 giorni** — i migliori 30 giorni che l'asset ha davvero attraversato, da un giorno a un altro, con le date: il gemello di **Mese brutto**, letto sugli stessi periodi sovrapposti di un mese. Può essere negativo: un asset che è solo calato ha comunque un periodo migliore → [Migliori 30 giorni](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Rialzo maggiore** — il maggiore rialzo da un minimo a un massimo successivo, con le sue date e quanto è durato: il gemello di **Peggior calo** → [Rialzo maggiore](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally)
- **Guadagni / perdite** — per ogni euro perso nelle giornate brutte, quanti se ne sono guadagnati in quelle buone: *1,22×* significa 1,22 guadagnati per ogni 1 perso. Una giornata brutta è una sotto il tuo tasso privo di rischio, 0% finché non ne imposti uno → [Guadagni contro perdite (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md)
- **Giornate positive** — la quota di giornate con un guadagno; una giornata esattamente a zero non conta → [Giornate positive](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
- **Semi-dev.** — la semi-deviazione: quanto oscilla l'asset nella fase di discesa, su base annua, nella stessa unità della volatilità → [Deviazione al ribasso](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)

Altre quattro colonne sono nascoste all'inizio: apri l'interruttore delle colonne nell'intestazione della sezione, accanto all'icona del manuale, per mostrarle.

- **Giornata media ±** — la giornata media in rialzo e la giornata media in ribasso → [Giornata media](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Serie positiva** — la più lunga sequenza di giorni consecutivi con un guadagno, con le sue date → [Serie positiva](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Sotto il picco, in media** — quanto sotto il suo livello più alto stava l'asset in una giornata media del periodo: tutto il tempo passato sotto un picco, non solo il peggior calo. Un asset che non è mai calato mostra 0,0% → [Sotto il picco, in media](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
- **Giornate estreme** — quanto più spesso sono arrivate giornate molto grandi, in rialzo o in ribasso, rispetto a quanto darebbe una curva a campana: *1×* è la curva a campana, *2,4×* significa code più pesanti → [Giornate estreme](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Come leggerlo**

- **Confronta gli asset lungo una colonna**, non sommare mai le colonne: un giorno, 30 giorni e l'intero periodo sono orizzonti diversi.
- **Non è una classifica**: la tabella si apre nell'ordine della tua selezione. Clicca il titolo di una colonna per ordinarla, o passaci sopra il mouse (su un telefono, tieni premuto) per sapere cosa misura.
- **Un trattino dice perché.** Passaci sopra il mouse o toccalo: un asset che non ha mai guadagnato nel periodo non ha una giornata migliore, né una giornata media in rialzo, né una serie; uno senza giornate in perdita non ha una giornata media in ribasso; uno senza giornate sotto il tuo tasso privo di rischio non ha **Guadagni / perdite**; uno il cui prezzo non si è mai mosso non ha **Giornate estreme**.
- **Un asset che non è mai salito** mostra **0,0%** sotto **Rialzo maggiore**, senza date: uno zero misurato, non un dato mancante.
- **Su un periodo breve**, **Rialzo maggiore** e **Sotto il picco, in media** possono essere gli unici valori compilati: le altre colonne richiedono più storia.
- **Gli stessi giorni della tabella sopra.** Ogni valore è misurato sullo stesso periodo di *Quanto ha perso ciascuno di questi?*, e scegliere un benchmark sotto *Confrontato con* non cambia mai questa tabella.

---

*[⬅️ Torna alla scheda Correlazione](index.md)*
