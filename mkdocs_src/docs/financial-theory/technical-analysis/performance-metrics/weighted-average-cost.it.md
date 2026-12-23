# 📊 Prezzo Medio di Carico (PMC)

## 💡 Cos'è il PMC?

Il **Prezzo Medio di Carico** (PMC) è il costo unitario medio di un asset in un portafoglio, ponderato per la quantità acquisita a ciascun prezzo.

Risponde alla domanda: _"In media, quanto ho pagato per unità per questo asset?"_

!!! info "Altri nomi"

    - **PMC** — Prezzo Medio di Carico (Italia)
    - **ACB** — Adjusted Cost Base (Canada), Average Cost Basis (Stati Uniti)
    - **CMP** — Coût Moyen Pondéré (Francia)

## 🧮 Formula

Il PMC viene calcolato **iterativamente** man mano che ogni transazione viene elaborata in ordine cronologico:

$$
PMC_{new} = \frac{PMC_{current} \times Q_{pool} + Cost_{unit} \times Q_{tx}}{Q_{pool} + Q_{tx}}
$$

Dove:

- $PMC_{current}$ = prezzo medio di carico corrente prima di questa transazione
- $Q_{pool}$ = quantità totale detenuta nel pool prima di questa transazione
- $Cost_{unit}$ = costo di acquisizione per unità della nuova transazione — ciò che è stato effettivamente pagato, nella valuta in cui è mantenuto il PMC, convertito al tasso di cambio della data della transazione stessa (vedi [Gestione multi-valuta](#multi-currency-handling))
- $Q_{tx}$ = quantità aggiunta dalla nuova transazione

In modo equivalente, LibreFolio mantiene il costo totale del pool $C_{pool}$ accanto alla sua quantità, con $PMC = C_{pool} / Q_{pool}$: un'acquisizione aggiunge il proprio costo, una riduzione di $q$ unità rimuove $C_{pool} \cdot q / Q_{pool}$.

## ⚙️ Come LibreFolio calcola il PMC

LibreFolio usa un **algoritmo iterativo che tiene conto dell'inventario** che elabora tutte le transazioni rilevanti per una data coppia (broker, asset) in ordine cronologico. Lo stesso algoritmo serve ogni schermata che mostra un prezzo medio di carico: la dashboard, la tabella Posizioni, l'analisi dei lotti e l'anteprima della transazione.

### 🏷️ Effetti delle transazioni

Ogni transazione contribuisce al calcolo del PMC in uno di questi modi:

| Effetto | Condizione | Impatto sul PMC |
|--------|-----------|---------------|
| **Ponderato** | `qty > 0` con un costo noto maggiore di zero | Il PMC si sposta verso il nuovo costo di acquisizione |
| **Quantità ridotta** | `qty < 0` | Esce al PMC corrente — PMC invariato, il pool si riduce |
| **Diluizione** | `qty > 0` a costo zero | Il pool cresce, il numeratore resta invariato → il PMC **diminuisce** |
| **Split** | Rettifica collegata a un evento di split | Quantità ridimensionata, costo totale invariato → PMC diviso per il rapporto di split |
| **Costo sconosciuto** | `qty > 0` senza costo noto: un trasferimento o una rettifica senza override del costo di carico | Il pool cresce senza costo — il PMC è **incompleto** (vedi [Override del costo di carico](#cost-basis-override)) |

### 📅 Ordinamento nello stesso giorno

Quando più transazioni avvengono nella stessa data:

1. **Prima le aggiunte** (qty > 0) — elaborate prima delle riduzioni
2. **Poi le riduzioni** (qty < 0) — assicura che il pool non diventi temporaneamente negativo

### 🔻 Esaurimento del pool

- Quando la quantità raggiunge 0, l'ultima riduzione prende l'**intero** costo rimanente, così il costo totale è conservato esattamente; il pool riparte da zero e un acquisto successivo apre un nuovo pool completo
- Le unità vendute oltre quelle possedute aprono uno **scoperto**: quantità e costo diventano negativi, e il costo è quanto quella vendita ha fatto incassare. Un acquisto successivo chiude prima lo scoperto, e solo le unità che restano entrano nel pool

## 📝 Esempi pratici

??? example "Esempio 1: Due acquisti — il PMC sale"

    | Data | Tipo | Q.tà | Costo unitario | Q.tà pool | PMC |
    |------|------|-----|-----------|----------|-----|
    | 1 apr | ACQUISTO | 10 | $150 | 10 | $150.00 |
    | 15 apr | ACQUISTO | 5 | $180 | 15 | $160.00 |

    $$
    PMC = \frac{150 \times 10 + 180 \times 5}{10 + 5} = \frac{2400}{15} = 160.00
    $$

    Il secondo acquisto a un prezzo più alto **fa salire il PMC**.

??? example "Esempio 2: Acquisto poi vendita — PMC invariato"

    | Data | Tipo | Q.tà | Costo unitario | Q.tà pool | PMC |
    |------|------|-----|-----------|----------|-----|
    | 1 apr | ACQUISTO | 10 | $150 | 10 | $150.00 |
    | 15 apr | VENDITA | -5 | (al PMC) | 5 | $150.00 |

    La vendita rimuove unità al PMC corrente ($150). Il PMC resta **invariato** — si riduce solo il pool.

??? example "Esempio 3: Acquisizione a costo zero — Diluizione"

    | Data | Tipo | Q.tà | Costo unitario | Q.tà pool | PMC |
    |------|------|-----|-----------|----------|-----|
    | 1 apr | ACQUISTO | 10 | $150 | 10 | $150.00 |
    | 1 mag | RETTIFICA | +5 | $0 | 15 | $100.00 |

    $$
    PMC = \frac{150 \times 10 + 0 \times 5}{10 + 5} = \frac{1500}{15} = 100.00
    $$

    Il PMC viene **diluito** perché 5 unità sono entrate a costo zero: una rettifica il cui override del costo di carico è zero, un'aggiunta gratuita registrata a mano. Un airdrop non è questo caso: è un [premio](../../instruments/transaction-types/reward.md), valorizzato al momento della ricezione.

    Uno split 3 a 2 collegato al relativo evento di split raggiunge gli stessi $100.00 senza alcuna acquisizione: il pool conserva i suoi $1,500 e li distribuisce su 15 unità.

## 🔄 Override del costo di carico {: #cost-basis-override }

Per i trasferimenti e le rettifiche, LibreFolio supporta un **override del costo di carico**: un costo unitario, in una valuta a tua scelta, che rappresenta il costo storico delle unità in entrata. Un trasferimento o una rettifica che aggiunge quantità ne richiede uno: il modulo della transazione lo impone.

Un [premio](../../instruments/transaction-types/reward.md) (reddito in natura, come lo staking o un airdrop) porta sempre un costo di carico dichiarato, il suo valore al momento della ricezione. Entra nel PMC come una normale acquisizione ponderata a quel costo e non può usare la modalità Auto.

**Quando impostato (modalità manuale):**

- La transazione entra nel calcolo del PMC come una normale acquisizione ponderata che costa $\text{override} \times Q_{tx}$, convertita alla data della transazione come qualsiasi acquisto
- Questo preserva la continuità del costo tra broker (ad es., quando si trasferisce dal broker A al broker B)
- Un override pari a **zero** è un'acquisizione gratuita: la diluizione dell'Esempio 3

**Quando manca:**

- Il costo di quelle unità è **sconosciuto**, non zero: entrano nel pool senza alcun costo e il PMC resta incompleto finché la posizione non viene chiusa
- La dashboard mostra il prezzo medio di carico e il P&L latente di quella posizione come non disponibili e avvisa del costo di carico mancante; l'anteprima della transazione conta le unità a zero (diluizione)

**Quando è attiva la modalità auto (`cost_basis_mode = "auto"`):**

- LibreFolio calcola il PMC della posizione di origine — per un trasferimento, la posizione del broker mittente quando le unità sono uscite (la data del trasferimento in uscita), prima dell'operazione in uscita; per una rettifica, la posizione stessa alla data della transazione, senza questa transazione — e lo memorizza come override
- Da quel momento la transazione è un'ordinaria acquisizione ponderata a quel costo unitario. Per una rettifica sulla stessa posizione, il PMC resta quindi algebricamente invariato, nella valuta in cui è stato calcolato:

$$
PMC_{new} = \frac{PMC \times Q_{pool} + PMC \times Q_{tx}}{Q_{pool} + Q_{tx}} = PMC
$$

!!! tip "Modalità Auto nell'interfaccia"

    Nel modulo della transazione, l'interruttore **Auto** calcola il valore quando confermi: l'anteprima mostra il PMC suggerito e le transazioni da cui deriva, ciascuna con il proprio effetto.

??? example "Esempio 4: Trasferimento in modalità Auto — il costo segue le unità"

    Il broker A detiene il pool dell'Esempio 1 e invia 3 unità al broker B, che non ne deteneva nessuna:

    | Broker | Data | Tipo | Q.tà | Costo unitario | Q.tà pool | PMC |
    |--------|------|------|-----|-----------|----------|-----|
    | A | 1 apr | ACQUISTO | 10 | $150 | 10 | $150.00 |
    | A | 15 apr | ACQUISTO | 5 | $180 | 15 | $160.00 |
    | A | 1 mag | TRASFERIMENTO in uscita | −3 | (al PMC) | 12 | $160.00 |
    | B | 1 mag | TRASFERIMENTO in entrata (auto) | +3 | $160 (PMC di A) | 3 | $160.00 |

    In **modalità auto** il lato ricevente prende il PMC del mittente come proprio override del costo di carico: il broker B parte dalla media del broker A e i $480 di costo si spostano con le 3 unità.

## 🌍 Gestione multi-valuta {: #multi-currency-handling }

Il PMC è mantenuto in un'unica valuta, la **valuta di destinazione** $T$, e ogni acquisizione vi entra al proprio **costo storico**: l'importo effettivamente pagato, convertito al tasso di cambio della data dell'acquisizione stessa $d_i$:

$$
c_i^{T} = P_i \cdot \mathrm{fx}\bigl(\mathrm{ccy}(P_i),\, T,\, d_i\bigr), \qquad \mathrm{fx}(T, T, d) = 1
$$

Qui $P_i$ è la liquidità pagata per un acquisto, nella valuta del pagamento, oppure $\text{override} \times Q_{tx}$ nella valuta dell'override per un trasferimento o una rettifica. Un importo già in $T$ non richiede alcun tasso di cambio; altrimenti, quando non esiste un tasso di cambio per la data esatta, si usa il tasso di cambio più recente precedente.

Il costo di carico di una posizione è quindi

$$
\mathrm{CB}(a,b,t) = q(a,b,t) \times \mathrm{PMC}^{T}(a,b,t)
$$

con **nessun tasso di cambio a $t$**: è ciò che è stato pagato e non si muove quando si muovono i tassi di cambio.

Per un asset quotato in un'altra valuta, l'effetto del tasso di cambio risiede quindi nella plusvalenza/minusvalenza latente — valore di mercato al tasso di cambio del giorno meno costo storico — dove la dashboard lo separa ([P&L periodo](portfolio-engine/period-pnl/by-currency.md#unrealized-change-by-currency)).

La valuta di destinazione dipende da dove viene mostrato il PMC:

| Dove | Valuta di destinazione $T$ |
|-------|---------------------|
| dashboard, tabella Posizioni, vendite realizzate, Rendimento sul costo | La valuta di visualizzazione (report) |
| Righe PMC dell'analisi dei lotti | La valuta dell'analisi |
| Anteprima della transazione, costo di carico automatico | La valuta scelta nell'anteprima, altrimenti la valuta della **più recente acquisizione** |
| Pianificatore PAC | La valuta del pianificatore |

La valuta dell'ultima acquisizione è la valuta pagata dalla transazione più recente che ha aggiunto quantità — una regola deterministica; in caso di parità, prevale la prima registrata. Uno split, o un'acquisizione a costo sconosciuto, ricade sulla valuta dell'asset stesso.

??? example "Esempio 5: Un asset in dollari acquistato con euro, valuta di visualizzazione EUR"

    | Data | Tipo | Q.tà | Pagato | Tasso di cambio USD→EUR | Costo in EUR |
    |------|------|-----|------|--------------|-------------|
    | 1 apr | ACQUISTO | 10 | €400 | — (pagato in EUR) | €400.00 |
    | 1 mag | ACQUISTO | 5 | 300 USD | 0.90 | €270.00 |

    $$
    PMC^{EUR} = \frac{400 + 270}{10 + 5} = \frac{670}{15} \approx 44.67 \text{ EUR}
    $$

    Il primo acquisto non richiede alcun tasso di cambio: il suo costo è esattamente pari ai €400 pagati. Il costo di carico della posizione resta €670 qualunque cosa faccia il dollaro in seguito; un dollaro più debole abbassa il valore di mercato in euro e si manifesta come perdita latente.

!!! warning "Disponibilità dei tassi di cambio"

    Quando non esiste alcun tasso di cambio alla data di acquisizione o prima, LibreFolio non conta mai quel costo come zero. Le unità entrano nel pool senza il loro costo e il PMC viene contrassegnato come incompleto:

    - l'anteprima della transazione non mostra alcun PMC ed elenca la coppia mancante con le relative date;
    - la dashboard mostra il prezzo medio di carico e il P&L latente della posizione come non disponibili;
    - l'analisi dei lotti esclude quei giorni dalle proprie righe PMC.

    L'interfaccia avvisa delle coppie FX mancanti e offre azioni rapide per aggiungerle o sincronizzarle.

## 🎯 Dove viene usato il PMC in LibreFolio

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Grafico PMC / Prezzo di Mercato — una bolla per lotto, colorata in base al broker di apertura, dimensionata in base al valore di apertura, tracciata rispetto alla linea del prezzo di mercato">
</div>

Il pannello dei lotti disegna il PMC di ciascun broker, e di tutti i broker insieme, rispetto alla linea del prezzo di mercato, con una bolla per lotto: il costo medio e i lotti che fonde, in un unico grafico.

- **Costo di carico**: $\text{CB}(a,b,t) = q(a,b,t) \times \text{PMC}^{T}(a,b,t)$, storico, senza conversione a $t$
- **P&L realizzato sulla vendita**: $\text{realizzato} = P_{\text{vendita}} - q_{\text{vendute}} \times \text{PMC}^{T}_{\text{pre-vendita}}$, con il ricavato $P_{\text{vendita}}$ convertito alla data di vendita e le unità vendute che escono al loro costo storico
    - Una rettifica in uscita si realizza allo stesso modo con ricavato zero, poiché non ha valore: meno il costo storico delle sue unità ([Rettifiche in uscita](../../instruments/transaction-types/adjustment.md#outgoing-adjustments))
- **Scomposizione del pool di cassa**: la vendita restituisce $C = q_{\text{vendute}} \times \text{PMC}^{T}_{\text{pre-vendita}}$ al Pool di Capitale
- **Rendimento sul costo**: il prezzo medio di acquisto del denominatore del [Rendimento sul costo](portfolio-engine/yield-on-cost.md)
- **Modulo di trasferimento**: suggerisce automaticamente il cost_basis_override del lato ricevente a partire dal PMC della posizione mittente

!!! warning "Il PMC non è mai un prezzo"

    Il PMC è un costrutto contabile per il costo di carico. Il valore di mercato usa i livelli unificati del resolver: `MARKET → TRADE_AVG → CARRIED → MISSING`, esposti alle righe di portafoglio come `MARKET_PRICE` o `LAST_TRADE_PRICE` ([Risoluzione dei prezzi](portfolio-engine/price-resolution.md)).

    Solo una posizione il cui asset non ha alcun prezzo di riferimento — nessuna quotazione, nessun acquisto o vendita, ancora nessuna [stima del costo di trasferimento](portfolio-engine/price-resolution.md#transfer-cost-estimate) — viene conteggiata al proprio costo di carico $q \times \text{PMC}^{T}$, come stima dichiarata senza prezzo e senza P&L latente (`ESTIMATED_AT_COST`), oppure lasciata non valorizzata (`MISSING`) quando quel costo è incompleto.

## ⚙️ Implementazione: ambito a livello di posizione

Il PMC è mantenuto **per posizione** $(a, b)$ — cioè per coppia (asset, broker). Lo stesso asset detenuto presso due broker ha due pool PMC indipendenti.

$$
\text{PMC}(a, b_1, t) \neq \text{PMC}(a, b_2, t) \quad \text{in generale}
$$

Il prezzo medio di carico di ogni posizione in un report viene calcolato **una sola volta, prima del replay giornaliero**, con tutte le conversioni necessarie raggruppate in un'unica richiesta al servizio FX; il replay giornaliero segue poi passo passo il pool di ciascuna posizione invece di ricalcolarlo, e non converte mai un costo da solo.

### 📅 Ordinamento delle transazioni nello stesso giorno

All'interno della stessa data, **le aggiunte vengono elaborate prima delle riduzioni**:

$$
\text{ACQUISTO}_1, \text{ACQUISTO}_2, \ldots \quad \text{poi} \quad \text{VENDITA}_1, \text{VENDITA}_2, \ldots
$$

Questo impedisce quantità temporaneamente negative e assicura che la vendita legga sempre il PMC corretto che include gli acquisti dello stesso giorno.

## 🔗 Correlati

- 🔬 **[Analisi dei lotti FIFO](fifo-engine/fifo-lot-analysis/index.md)** — Complemento per lotto: traccia individualmente ogni lotto di acquisizione invece di fonderli in un'unica media
- 🔁 **[Acquisto e vendita](../../instruments/transaction-types/buy-sell.md)** — Transazioni che alimentano il pool PMC
- 📈 **[NAV / Patrimonio netto](portfolio-engine/nav.md)** — In che modo il valore contabile basato sul PMC differisce dal NAV a prezzi di mercato
- 📖 **[Valore contabile](portfolio-engine/book-value.md)** — Costo di carico delle posizioni aperte: la somma dei costi storici
- ⚖️ **[PMC e costo di carico (Manuale per sviluppatori)](../../../developer/backend/transactions/wac/index.md)** — L'unica implementazione del prezzo medio di carico e i suoi chiamanti
