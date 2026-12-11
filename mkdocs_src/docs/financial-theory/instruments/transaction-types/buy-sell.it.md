# ![](../../../static/icons/transactions/buy.png){: width="32" style="vertical-align: middle;" } Acquisto & Vendita ![](../../../static/icons/transactions/sell.png){: width="32" style="vertical-align: middle;" }

<div class="lf-screenshot-carousel" data-carousel="buy-sell" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> ACQUISTO' alt="Acquisto">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> VENDITA' alt="Vendita">
</div>

I tipi di transazione più fondamentali: **l'acquisto** aumenta le tue posizioni e diminuisce la liquidità; **la vendita** fa l'opposto e realizza un profitto o una perdita.

---

## 🔑 Proprietà chiave

| Proprietà | Acquisto | Vendita |
|----------|-----|------|
| **Codice** | `BUY` | `SELL` |
| **Effetto sulla liquidità** | ⬇️ Diminuisce | ⬆️ Aumenta |
| **Effetto sull'asset** | ⬆️ Aumenta le posizioni detenute | ⬇️ Diminuisce le posizioni detenute |
| **Evento fiscale** | No | Sì (realizza plusvalenza/minusvalenza) |

---

## 📊 Come funziona

### 🛒 Acquisto

Quando acquisti un asset, viene creato un **lotto** con:

- **Data**: quando è avvenuto l'acquisto
- **Quantità**: numero di azioni/unità acquistate
- **Prezzo unitario**: il prezzo del lotto, ossia l'importo della transazione diviso per la sua quantità (le commissioni non sono incluse)

Una transazione di acquisto (BUY) memorizza solo una **quantità** e un **importo**; il prezzo unitario è soltanto un modo comodo di digitare l'importo. I due seguono un'unica convenzione, quella della quotazione di mercato:

$$
\text{amount} = \frac{\text{quantity}}{\text{quote base quantity}} \times \text{unit price}
$$

Un'obbligazione quotata per 100 non è quindi semplicemente `quantity × unit_price`. Il valore calcolato viene arrotondato half-even alla scala della colonna che lo conserva (6 decimali per l'importo, 12 per il prezzo).

Le **commissioni** non fanno parte dell'acquisto né del lotto. Una commissione è una transazione `FEE` separata: puoi collegarla all'operazione, altrimenti LibreFolio l'abbina (transazioni dello stesso giorno, poi quelle del giorno precedente, poi le posizioni, altrimenti resta orfana). Il motore FIFO l'assegna quindi ai lotti come *commissioni allocate*, riportate separatamente dal prezzo del lotto.

### 💰 Vendita

Quando vendi, LibreFolio abbina la vendita ai lotti esistenti usando il **FIFO** (First In, First Out) per determinare:

$$
\text{Realized P}\&\text{L} = Q_{matched} \times (P_{sell} - P_{buy})
$$

Le commissioni **non** vengono sottratte in questa cifra: sono allocate ai lotti e riportate separatamente. Per una posizione short il segno è invertito, e quando le valute di acquisto e di vendita differiscono il P&L realizzato non viene calcolato (resta vuoto).

<div id="fifo-matching"></div>

!!! info "Abbinamento FIFO"

    LibreFolio calcola l'abbinamento dei lotti **a runtime** — non è memorizzato nel database. Questo consente analisi what-if flessibili e un potenziale supporto futuro per altri metodi di abbinamento (LIFO, identificazione specifica).

---

## 🔗 Correlati

- 📊 **[Prezzo medio di carico (PMC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Costo medio per unità su più acquisti
- 🔬 **[Analisi dei lotti FIFO](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)** — Approfondimento per singolo lotto sull'abbinamento FIFO introdotto sopra
- 💰 **[Tassazione](../../fundamentals/taxation.md)** — Plusvalenze, metodi di abbinamento, riporto delle perdite
- 📈 **[Rendimenti](../../fundamentals/returns.md)** — Misurare la performance degli investimenti
