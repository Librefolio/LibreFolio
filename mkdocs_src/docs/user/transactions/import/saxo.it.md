# <img src="https://home.saxo/favicon.ico" alt=""> Saxo

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da Saxo e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- Una compravendita con il prezzo in una valuta diversa da quella dello strumento viene lasciata fuori, con un avviso: la valuta non viene mai indovinata.
- Una riga il cui importo ha il segno sbagliato per il suo tipo (una vendita o un dividendo che tolgono denaro, un acquisto o una commissione che ne portano) viene lasciata fuori, con un avviso: il segno non viene mai girato. Inseriscila a mano.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!
