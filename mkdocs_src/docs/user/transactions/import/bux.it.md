# <img src="https://bux.com/it/wp-content/themes/vo-theme/assets/images/favicon/favicon-32x32.png" alt=""> BUX

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da BUX e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Un dividendo la cui riga indica l'importo lordo e l'imposta, e che sommati danno l'importo netto, viene importato lordo, con
  una riga **Imposta** [collegata](../form.md#linked-charges), anche quando l'imposta ne assorbe tutto l'importo.
- Ogni altro dividendo è l'importo netto, senza riga Imposta.
- Una riga con un importo e senza valuta viene lasciata fuori, con un avviso: la valuta non viene mai indovinata.
- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- Una riga il cui importo ha il segno sbagliato per il suo tipo (una vendita o un dividendo che tolgono denaro, un acquisto che ne porta) viene lasciata fuori, con un avviso: il segno non viene mai girato. Inseriscila a mano.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!

??? info "Dati di una versione precedente"

    Un dividendo può essere l'importo netto, senza riga **Imposta**. La liquidità è corretta. Per avere le righe separate, elimina quelle transazioni e importa di nuovo il file:
    importare lo stesso periodo senza eliminarle aggiunge quelle operazioni una seconda volta.
