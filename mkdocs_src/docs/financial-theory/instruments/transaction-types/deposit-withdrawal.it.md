# 💶 ![](../../../static/icons/transactions/deposit.png){: width="32" style="vertical-align: middle;" } Deposito e Prelievo ![](../../../static/icons/transactions/withdrawal.png){: width="32" style="vertical-align: middle;" }

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-deposit" alt="Modulo transazione — DEPOSIT">
</div>

I **depositi** e i **prelievi** registrano il movimento di liquidità in entrata e in uscita da un conto broker. Non coinvolgono alcun asset — cambia solo il saldo di cassa.

---

## 🔑 Proprietà chiave

| Proprietà | Deposito | Prelievo |
|----------|---------|------------|
| **Codice** | `DEPOSIT` | `WITHDRAWAL` |
| **Effetto sulla liquidità** | ⬆️ Aumenta il saldo | ⬇️ Riduce il saldo |
| **Effetto sugli asset** | — | — |
| **Evento fiscale** | No | No |

---

## 💡 Perché sono importanti

I depositi e i prelievi non modificano il valore di mercato del tuo portafoglio, ma sono fondamentali per la **misurazione della performance**:

- **Money-Weighted Return (MWR)**: tiene conto della tempistica e dell'entità dei flussi di cassa — è direttamente influenzato da depositi e prelievi
- **Time-Weighted Return (TWR)**: elimina l'effetto dei flussi di cassa per misurare la performance "pura" del portafoglio

Senza una registrazione accurata di depositi e prelievi, è impossibile distinguere tra i rendimenti *generati* dal portafoglio e i rendimenti *causati* dall'aggiunta o dalla rimozione di liquidità.

Dettaglio sull'importazione da broker: un export relativo solo ai titoli può omettere le gambe di liquidità del conto bancario che hanno finanziato le operazioni o ricevuto i proventi. In tal caso un plugin può generare automaticamente le contropartite di liquidità per mantenere neutrale la liquidità del broker importata: `DEPOSIT + BUY` per un acquisto con liquidità, oppure `SELL + WITHDRAWAL` per una vendita/rimborso. Crédit Agricole non funziona più in questo modo. Il suo plugin importa un set di report: l'export dei titoli ("Lista Movimenti Deposito Titoli") e l'export del conto ("Lista Movimenti Conto") caricati insieme. Le cedole, gli acquisti, i rimborsi e le scadenze vengono importati una sola volta e abbinati alla liquidità indicata dall'export del conto, quindi non vengono generati né `DEPOSIT` né `WITHDRAWAL` di bilanciamento per le gambe abbinate. Il saldo di apertura dell'export Excel del conto inizializza la liquidità, e un periodo senza export del conto diventa una proposta di rettifica della liquidità.

!!! tip "Scopri di più"

    Vedi **[📈 Rendimenti e tassi di crescita](../../fundamentals/returns.md)** per le formule e la metodologia.

---

## 🔗 Correlati

- 📈 **[Rendimenti e tassi di crescita](../../fundamentals/returns.md)** — calcolo TWR vs MWR
- 🛒 **[Acquisto e vendita](buy-sell.md)** — Transazioni che utilizzano la liquidità depositata
