# <img src="https://avanza.se/favicon.ico" alt=""> Avanza

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da Avanza e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Un **Courtage (SEK)** su una riga in SEK è una riga **Commissione** [collegata alla sua operazione](../form.md#linked-charges). L'importo
  dell'operazione non la include: insieme alla commissione dà il `Belopp` del file.
- Una riga in un'altra valuta mantiene l'importo del file, senza riga Commissione.
- **Ränta** è un **Interesse**; l'interesse addebitato a te (importo negativo) diventa una **Commissione**.
- Una commissione che Avanza restituisce (una riga **Övrigt** «Återbetalning … avgift» con importo positivo) è un **Interesse**, con descrizione *Fee refund*, e una nota le elenca. Ogni altra riga **Övrigt** viene lasciata fuori, con un avviso.
- Una riga con un importo e senza valuta viene lasciata fuori, con un avviso: la valuta non viene mai indovinata.
- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- Una riga il cui importo ha il segno sbagliato per il suo tipo (una vendita o un dividendo che tolgono denaro, un acquisto che ne porta) viene lasciata fuori, con un avviso: il segno non viene mai girato. Inseriscila a mano.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!

??? info "Dati di una versione precedente"

    Un acquisto o una vendita può contenere il suo courtage dentro l'importo, senza riga **Commissione**. La liquidità è corretta. Per avere le righe separate, elimina quelle transazioni e importa di nuovo il file:
    importare lo stesso periodo senza eliminarle aggiunge quelle operazioni una seconda volta.

    L'interesse addebitato a te può essere stato salvato come **Interesse** ricevuto: elimina anche quelle transazioni prima di importare
    di nuovo il file. Lo stesso vale per una vendita che è costata più di quanto ha reso, che può avere un importo sbagliato.
