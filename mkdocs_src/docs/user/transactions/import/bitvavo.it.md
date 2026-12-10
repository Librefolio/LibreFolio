# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da Bitvavo e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- **Le ricompense di staking** (stato `Distributed`) vengono importate come transazioni **Premio**: le unità che hai ricevuto, senza denaro.
  Il file non ne dà il valore: nell'area di lavoro bulk, **Riempi dallo storico prezzi** scrive la chiusura dell'asset in
  quello stesso giorno, per unità, nella valuta del prezzo. Un giorno senza prezzo salvato resta da compilare a te; i valori
  si possono sempre modificare.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!

## ⚠️ Limiti {: #limits }

- **Una commissione in euro conta due volte.** L'importo di un acquisto o di una vendita (`Received / Paid Amount`) include già la commissione, e la commissione (`Fee amount`) viene importata anche come riga **Commissione** separata. Finché LibreFolio non collega le due, la tua liquidità risulta più bassa di quella di Bitvavo della somma di queste commissioni. Dopo l'importazione, elimina le righe **Commissione**, oppure togli la commissione dall'importo di ogni operazione e tienila, [collegata all'operazione](../form.md).
