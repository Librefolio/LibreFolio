# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da Delta e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- Una commissione pagata in denaro (EUR, USD…) è una **Commissione** [collegata](../form.md) all'acquisto, alla
  vendita, al deposito, al prelievo o al dividendo della sua riga. In uno scambio di una moneta con un'altra, o in un trasferimento di moneta, resta una
  **Commissione** a sé, non collegata. Una commissione pagata in una moneta viene importata come una **Rettifica** che toglie quella moneta.
- Uno scambio di una moneta con un'altra viene importato come un'unica **Rettifica** sulla moneta comprata o venduta; l'altra gamba
  dello scambio **non viene importata**, e un avviso te lo dice. Controlla queste righe dopo l'importazione.
- Le righe con un verso **TRANSFER** vengono saltate. Vengono saltate anche le righe con una data, un importo o un asset non validi, o con un verso
  sconosciuto. Ogni riga saltata è segnalata negli avvisi di importazione.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!
