# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Beta — il feedback della comunità è benvenuto"

    Questo plugin è stato realizzato a partire da **file di esportazione di esempio** ed è attualmente in **beta**. Siamo lieti di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'esportazione.

## 📥 Come esportare

Esporta la cronologia delle transazioni come **CSV** da Delta e caricala su LibreFolio. Per la procedura di importazione passo passo, consulta la **[Guida all'importazione](how-to/index.md)**.

## 📝 Note

- Realizzato a partire da esportazioni di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- Una commissione pagata in denaro (EUR, USD…) è una **Commissione** [collegata](../form.md#linked-charges) all'acquisto, alla vendita, al deposito,
  al prelievo o al dividendo della relativa riga. In uno scambio di una moneta con un'altra, o in un trasferimento di una moneta, rimane una **Commissione**
  a sé stante, non collegata. Una commissione pagata in una moneta viene importata come una **Rettifica** che sottrae quella moneta.
- Uno scambio di una moneta con un'altra viene importato come un'unica **Rettifica** sulla moneta acquistata o venduta; l'altro lato dello scambio
  **non viene importato**, e un avviso lo segnala. Controlla queste righe dopo l'importazione.
- Le righe con modalità **TRANSFER** vengono saltate. Anche le righe con data, importo o asset non validi, o con una modalità sconosciuta,
  vengono saltate. Ogni riga saltata viene segnalata negli avvisi di importazione.
- Hai trovato un problema o vuoi documentare i passaggi di esportazione? [Apri una segnalazione](../../../community/contribute.md) — i contributi sono benvenuti!
