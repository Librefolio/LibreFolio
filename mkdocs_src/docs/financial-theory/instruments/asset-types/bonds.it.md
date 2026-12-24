# ![](../../../static/icons/asset-types/bond.png){: width="32" style="vertical-align: middle;" } Obbligazioni

Un'**obbligazione** è un titolo a reddito fisso che rappresenta un prestito da un investitore a un debitore (governo o società). Il debitore paga interessi periodici (**cedole**) e restituisce il capitale (**valore nominale**) alla scadenza.

---

## 🔑 Caratteristiche principali

| Proprietà | Dettaglio |
|----------|--------|
| **Codice in LibreFolio** | `BOND` |
| **Quotazione** | Prezzo di mercato quotato per 100 di valore nominale (es. 98,50 = 98,5% del valore nominale). In LibreFolio questo è il campo **Unità per singolo prezzo** dell'asset (`quote_base_quantity`): per un'obbligazione il valore predefinito è 100 (per ogni altro tipo è 1) e puoi modificarlo. Il valore di una posizione è `quantity / Units per single price × price` |
| **Valuta** | Denominata nella valuta di emissione |
| **Cedole** | Tasso fisso o variabile, con pagamenti semestrali o annuali |
| **Scadenza** | Data fissa in cui viene restituito il capitale |
| **Provider tipici** | Yahoo Finance, Borsa Italiana, Investimento programmato, oppure prezzi inseriti manualmente nell'[Editor dati](../../../user/assets/detail/data-editor.md) |

---

## 📊 Concetti di prezzo delle obbligazioni

### 💵 Valore nominale (alla pari)

L'importo che l'emittente restituirà alla scadenza — tipicamente 1.000 $ o 1.000 € per obbligazione.

### 📈 Tasso cedolare

Il tasso di interesse annuo pagato sul valore nominale:

$$
\text{Cedola annuale} = \text{Valore nominale} \times \text{Tasso cedolare}
$$

### 📊 Rendimento a scadenza (YTM)

Il rendimento totale atteso se l'obbligazione viene detenuta fino alla scadenza, tenendo conto del prezzo di acquisto, dei pagamenti delle cedole e del valore nominale a scadenza. La formula dello YTM è un'**approssimazione matematica** ampiamente utilizzata del modo in cui il mercato prezza le obbligazioni in risposta alle variazioni dei tassi di interesse, e costituisce la base di molte altre metriche del reddito fisso:

$$
P = \sum_{t=1}^{n} \frac{C}{(1 + y)^t} + \frac{F}{(1 + y)^n}
$$

dove $P$ = prezzo, $C$ = cedola, $F$ = valore nominale, $y$ = YTM, $n$ = periodi.

### 📉 Prezzo tel quel vs prezzo secco

- **Prezzo secco**: il prezzo quotato, al netto degli interessi maturati
- **Prezzo tel quel**: prezzo secco + interessi maturati (quello che effettivamente paghi)

$$
\text{Prezzo tel quel} = \text{Prezzo secco} + \text{Interessi maturati}
$$

Gli interessi maturati dipendono dalla [Convenzione di conteggio dei giorni](../../fundamentals/day-count.md).

---

## 📈 Relazione prezzo–rendimento

I prezzi delle obbligazioni si muovono **in modo inverso** rispetto ai rendimenti:

- Quando i tassi di interesse salgono → i prezzi delle obbligazioni scendono
- Quando i tassi di interesse scendono → i prezzi delle obbligazioni salgono

Questo perché le obbligazioni esistenti con cedole più basse diventano meno attraenti rispetto alle nuove obbligazioni emesse a tassi più elevati.

---

## 🔗 Correlati

- 📈 **[Eventi di interesse](../asset-events/interest.md)** — Pagamenti delle cedole e maturazione
- 🏁 **[Regolamento a scadenza](../asset-events/maturity-settlement.md)** — Restituzione del capitale a fine vita
- 📊 **[Rettifica prezzo](../asset-events/price-adjustment.md)** — Mark-to-market e svalutazioni
- 📅 **[Convenzioni di conteggio dei giorni](../../fundamentals/day-count.md)** — Come vengono calcolati gli interessi maturati
