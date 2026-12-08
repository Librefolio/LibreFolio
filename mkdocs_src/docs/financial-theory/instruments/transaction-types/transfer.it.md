# 🔄 ![](../../../static/icons/transactions/transfer.png){: width="32" style="vertical-align: middle;" } Trasferimento asset

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-transfer" alt="Modulo transazione — TRANSFER">
</div>

I **trasferimenti asset** spostano titoli tra conti broker **senza una vendita**. La posizione esce da un broker e arriva a un altro — nessun movimento di liquidità, e nella maggior parte delle giurisdizioni non si tratta di un evento imponibile.

---

## 🔑 Proprietà principali

| Proprietà | Da (origine) | A (destinazione) |
|----------|---------------|-------------------|
| **Codice** | `TRANSFER` | `TRANSFER` |
| **Effetto sulla liquidità** | — | — |
| **Effetto sull'asset** | ⬇️ Diminuisce | ⬆️ Aumenta |
| **Broker** | Broker di origine | Broker di destinazione |
| **Evento fiscale** | Varia in base alla giurisdizione | Varia |

---

## 📊 Come funziona

Un trasferimento asset registra **due voci**: un addebito presso il broker di origine e un accredito presso il broker di destinazione. Entrambe fanno riferimento allo **stesso asset** con quantità speculari.

Scenari comuni:

- Spostare azioni da un broker a un altro
- Ereditare asset
- Conferimenti in natura verso un tipo di conto diverso (ad es. ISA, 401k)

!!! info "Preservazione del costo di carico"

    Quando si trasferiscono asset, il **costo di carico originale** dovrebbe essere preservato. Il trasferimento in sé non è un evento imponibile nella maggior parte delle giurisdizioni (sebbene le regole varino). In LibreFolio la gamba ricevente (quantità > 0) deve riportare un costo di carico, e un Trasferimento privo di esso viene rifiutato (`costBasisRequired`). Per impostazione predefinita è il costo automatico (il prezzo medio di carico del cedente), e puoi sostituirlo con un **override manuale del costo di carico**. La gamba cedente non ne riporta alcuno.

    Vedi **[📊 Prezzo Medio di Carico (PMC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** per come viene calcolato il costo di carico automatico.

---

## 🔀 Relazione con le Rettifiche

Un Trasferimento è memorizzato come due righe `TRANSFER`, una per broker, ciascuna collegata all'altra tramite `related_transaction_id`. Lo split della coppia trasforma le due righe in `ADJUSTMENT` indipendenti, mentre la promozione di due Rettifiche le riconverte in un Trasferimento:

| Operazione | Risultato |
|-----------|-------------|
| **Split** (scollega) | Trasferimento → due Rettifiche indipendenti |
| **Promozione** (collega) | Due Rettifiche → Trasferimento |

**Costo di carico in caso di split e promozione**: in caso di split, la Rettifica in entrata mantiene il proprio costo di carico, mentre quella in uscita non ne ha alcuno: non ha valore, quindi presso il broker cedente le sue unità diminuiscono solo la quantità e il loro costo viene conteggiato come perdita realizzata (vedi [Rettifiche in uscita](adjustment.md#outgoing-adjustments)). In caso di promozione, qualsiasi costo di carico memorizzato sulla Rettifica in uscita viene scartato, poiché il lato cedente di un Trasferimento non ne riporta alcuno.

**Vincoli della promozione**: stesso asset, broker diversi, quantità opposte, e nessuna delle due righe deve essere collegata a un evento dell'asset (ad esempio uno split), poiché un trasferimento non può riportare tale collegamento.

---

## 👵 Successioni e broker di origine non tracciati

Un vero `TRANSFER` richiede due broker in LibreFolio: origine e destinazione. Se il dossier di origine è esterno a LibreFolio, è meglio modellare la gamba in entrata come una `ADJUSTMENT` positiva senza movimenti di cassa, con un `cost_basis_override` per unità, anziché come trasferimento accoppiato. Le righe di successione di Crédit Agricole (`GIRO ALTRO DOSSIER`, `VERS.TITOLI`) seguono questo schema: i titoli ereditati entrano come capitale in natura, non viene creato alcun `DEPOSIT` in contanti, e la causale di origine resta nella descrizione a fini di verificabilità.

---

## 🔗 Correlati

- 📊 **[Prezzo Medio di Carico (PMC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Come viene calcolato il costo di carico sui trasferimenti
- 🏦 **[Giroconto](cash-transfer.md)** — Bonifici bancari (liquidità, non asset)
- 💱 **[Conversione FX](fx-conversion.md)** — Cambio valuta
- 📊 **[Rettifica](adjustment.md)** — Correzioni manuali
