# 📊 Rettifica prezzo

Un evento di **rettifica prezzo** rappresenta una variazione non monetaria del valore equo di un asset — come una svalutazione, una correzione mark-to-market, un haircut o un re-rating.

---

## 📖 Definizione

Le rettifiche prezzo registrano variazioni di valore che **non sono causate dalla negoziazione di mercato** e che **non comportano flussi di cassa** per l'investitore. Sono modifiche algebriche (positive o negative) al valore equo calcolato dell'asset.

Questi eventi sono particolarmente rilevanti per gli asset che non dispongono di una quotazione continua di mercato — come debito privato, strumenti illiquidi o asset tracciati tramite il provider di investimento programmato.

### Scenari comuni

| Scenario | Importo | Descrizione |
|----------|--------|-------------|
| **Svalutazione** | Negativo | Riduzione del valore contabile dovuta a una perdita di valore |
| **Mark-to-market** | +/− | Rivalutazione periodica per riflettere il valore equo corrente |
| **Haircut** | Negativo | Riduzione forzata (ad es. durante la ristrutturazione del debito) |
| **Re-rating** | Positivo | Revisione al rialzo del valore equo dopo eventi positivi |
| **Rettifica NAV** | +/− | Correzione del valore netto per i fondi chiusi |

---

## 📉 Impatto sul prezzo di mercato

Per gli **asset prezzati dal mercato** (azioni, ETF), le rettifiche prezzo sono rare e tipicamente informative — il prezzo di mercato riflette già l'evento.

Per gli **asset prezzati tramite modello**, la rettifica modifica direttamente il prezzo calcolato. Oggi solo il provider di **investimento programmato** applica eventi `PRICE_ADJUSTMENT` a un prezzo; un asset prezzato manualmente non li utilizza per modificarne il prezzo. Tra due cedole pagate, le rettifiche prezzo si accumulano:

$$
\text{price}(d) = \text{base{\_}value}(d) + \sum_{i : d_i \leq d} \text{PRICE{\_}ADJUSTMENT}_i
$$

Quando un periodo paga interessi automaticamente (`generate_interest`), ciascuna cedola automatica azzera la rettifica progressiva, quindi contano solo le rettifiche datate dopo l'ultima cedola pagata.

!!! example "Esempio: Svalutazione di un'obbligazione"

    Un'obbligazione societaria originariamente valutata 1.000 € viene parzialmente svalutata dopo che l'emittente comunica difficoltà finanziarie.

    - **Prima della rettifica**: valore calcolato = 1.000 €
    - **Evento di rettifica prezzo**: importo = −200
    - **Dopo la rettifica**: valore calcolato = 800 €

    Questa non è una transazione di mercato — è una correzione al modello del valore equo.

!!! example "Esempio: Haircut su un prestito P2P"

    A un prestito peer-to-peer di 5.000 € viene applicato un haircut del 20% durante la ristrutturazione del debito.

    - **Evento di rettifica prezzo**: importo = −1.000
    - **Nuovo valore equo**: 4.000 €

---

## 📊 Quando usare le rettifiche prezzo

Usa `PRICE_ADJUSTMENT` quando:

- ✅ Il valore equo dell'asset cambia senza una transazione di mercato
- ✅ Devi registrare una svalutazione o una perdita di valore
- ✅ L'asset è prezzato tramite modello (investimento programmato) e richiede una correzione manuale
- ✅ Una ristrutturazione del debito influisce sul valore del capitale

**Non** usarlo per:

- ❌ Normali variazioni del prezzo di mercato (vengono acquisite dai punti dati di prezzo)
- ❌ Pagamenti in contanti (usa invece `DIVIDEND` o `INTEREST`)
- ❌ Variazioni del numero di azioni (usa invece `SPLIT`)

---

## 🧮 Come LibreFolio gestisce le rettifiche prezzo

In LibreFolio, un evento `PRICE_ADJUSTMENT` viene registrato con:

- **Data**: la data di efficacia della rettifica
- **Importo**: la variazione algebrica (positiva per aumenti, negativa per diminuzioni)
- **Valuta**: la valuta della rettifica
- **Note**: descrizione del motivo (ad es. «Svalutazione parziale dovuta a default dell'emittente»)

Per il provider di **investimento programmato**, le rettifiche prezzo fanno parte della formula principale, valida a partire dall'ultima cedola pagata (o dall'inizio se non ne è stata pagata nessuna):

$$
\text{price}(d) = \text{initial{\_}value} + \text{accrued{\_}interest}(d) - \sum \text{INTEREST} + \sum \text{PRICE{\_}ADJUSTMENT}
$$

Qui le somme sono calcolate sugli eventi manuali `INTEREST` e `PRICE_ADJUSTMENT` della pianificazione. Una cedola generata automaticamente non è un termine separato: azzera sia gli interessi maturati sia le rettifiche, e il giorno successivo riparte dal valore iniziale.

---

## 🔗 Vedi anche

- 📅 **[Panoramica degli eventi sugli asset](index.md)** — Tutti i tipi di evento
- 📈 **[Interesse](interest.md)** — Pagamenti periodici di interessi
- 🏁 **[Regolamento a scadenza](maturity-settlement.md)** — Restituzione finale del capitale
