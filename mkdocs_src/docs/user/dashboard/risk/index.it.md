# 🛡️ Scheda Rischio

La scheda **Rischio** della [Dashboard](../index.md) mostra quanto è rischioso il tuo portafoglio, attraverso domande semplici — da ciò che è realmente accaduto a ciò che potrebbe accadere. Si trova tra **Allocazione** e **Transazioni**, e la pagina di ogni broker ha la stessa scheda, relativa solo a quel broker.

Ogni blocco qui sotto segue uno schema: a cosa risponde, uno screenshot, i suoi strumenti e come leggerli.

- 📉 **[Quanto può fare male?](hurt.md){: #how-much-can-it-hurt }** — le perdite che il tuo portafoglio ha effettivamente subito
- 📈 **[Come si muove?](move.md){: #how-does-it-move }** — il gemello positivo del primo: i momenti migliori del periodo e com'erano le giornate
- 🧩 **[Sono diversificato quanto penso?](diversification.md){: #diversification }** — quali posizioni portano il rischio e quali si muovono insieme
- ⚖️ **[Mi pagano per questo rischio?](paid.md){: #being-paid }** — rendimento rispetto al rischio, posizione per posizione e rispetto a un benchmark
- 🔮 **[E se…?](what-if.md){: #what-if }** — una crisi passata, uno shock che scegli tu o una simulazione
- 🚩 **[Avvisi e dati mancanti](#notices)** — cosa mancava nei dati e cosa fare al riguardo

---

## 🚩 Avvisi e dati mancanti {: #notices }

Un valore di rischio è affidabile solo quanto i prezzi su cui si basa. Quando i dati mancano o sono obsoleti, la scheda lo segnala, insieme a ciò che questo ha cambiato.

**Strumenti mostrati**

- **Qualità dei dati** — prezzi e tassi mancanti o obsoleti, e le posizioni che ne restano escluse → [Qualità dei dati](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Come leggerlo**

- **Il banner in alto** elenca prezzi e tassi di cambio mancanti o obsoleti: correggili con i suoi pulsanti, oppure con **Sincronizza** in alto a destra.
- **Una coppia di valute senza un percorso per il tasso di cambio** riceve un proprio pulsante nel banner, uno per coppia (tooltip **Aggiungi coppia FX**): apre direttamente lì la finestra **Aggiungi nuova coppia di valute**, già compilata con quella coppia, e la scheda si ricalcola da sola una volta salvata la coppia e scaricati i suoi tassi → [Aggiunta di una coppia di valute](../../fx/add-pair.md)
- **L'avviso sopra i blocchi** indica quali risultati sono parziali e perché.
- **Un banner dentro un blocco** nomina un valore che non è stato possibile calcolare, con il motivo.
- **Un trattino (—)** significa che un valore non è stato misurabile: non significa mai zero.
- **Per riprovare**, premi **Aggiorna**, oppure esegui di nuovo lo strumento E se…?

---

## 🔎 Da sapere {: #good-to-know }

- **La scheda della Dashboard copre il tuo portafoglio** — ogni broker di cui possiedi una quota superiore allo 0%, nella misura della tua quota — nell'intervallo di date e nella valuta della Dashboard. Un filtro broker la restringe come restringe le altre schede: il rischio è allora quello dei broker mantenuti dal filtro, e un sottotitolo lo dice.
- **Nella pagina di un broker**, la scheda mostra gli stessi blocchi solo per quel broker.
- **Cambiare il periodo o la valuta** ricalcola ogni blocco e cancella i risultati di E se…?: rieseguili.
- **Dettagli di calcolo**, ripiegati in fondo a ogni blocco, mostrano su quanti dati si basano i valori.

---

## 📐 Tasso privo di rischio {: #risk-free-rate }

**Il tasso privo di rischio**, accanto a **Confronta con** nel blocco *Mi pagano per questo rischio?* (nella scheda di un singolo asset, sotto la riga con il periodo e la valuta), è ciò che potresti guadagnare senza assumere rischio: 0% finché non lo imposti; viene applicato quando premi Invio o esci dal campo. Sharpe e Sortino conteggiano il rendimento al di sopra di esso; **Guadagni / perdite** e la semi-deviazione conteggiano a partire da esso, e le rispettive frasi indicano il tasso utilizzato. È un unico valore per ogni pagina Rischio. L'icona ⓘ accanto suggerisce dove leggerne uno: il rendimento più recente di un titolo di Stato a breve termine → [Indice di Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)

---

## 🔗 Correlati {: #related }

- 🧪 **[Scheda Correlazione](../../assets/correlation/index.md)** — le stesse domande, applicate a una selezione di asset che scegli tu
- 📚 **[Metriche di rischio](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoria dietro ogni valore; l'icona a forma di libro di ogni blocco la apre
- 📊 **[Dashboard](../index.md)** — le altre schede, l'intervallo di date, la valuta e il filtro broker
- 🏦 **[Broker](../../brokers/index.md)** — la pagina di ogni broker, con la propria scheda Rischio
- 🛠️ **[Dettagli tecnici](../../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — per gli sviluppatori: come funziona questa scheda al suo interno
