# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Beta — il feedback della community è benvenuto"

    Questo plugin è stato realizzato a partire da **file di export di esempio** ed è attualmente in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come esportare

Esporta lo storico delle tue transazioni in **CSV** da Bitvavo e caricalo in LibreFolio. Per la procedura di importazione passo passo, consulta la **[Guida all'importazione](how-to/index.md)**.

## 📝 Note

- Realizzato a partire da export di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- I **premi di staking** (stato `Distributed`) vengono importati come transazioni **Premio**: le unità ricevute, senza movimenti di cassa.
  Il file non ne fornisce il valore: nel workspace bulk, **Riempi dallo storico prezzi** scrive, per unità, il prezzo di chiusura
  dell'asset in quello stesso giorno, nella valuta del prezzo. Un giorno per cui non è memorizzato alcun prezzo resta da compilare; i valori
  possono sempre essere modificati.
- Una riga il cui importo ha il segno sbagliato per il suo tipo (una vendita o un dividendo che tolgono denaro, un acquisto che ne porta) viene lasciata fuori, con un avviso: il segno non viene mai girato. Inseriscila a mano.
- Hai trovato un problema o vuoi documentare i passaggi dell'export? [Apri una segnalazione](../../../community/contribute.md) — i contributi sono benvenuti!

## ⚠️ Limiti {: #limits }

- **Una commissione in euro viene conteggiata due volte.** L'importo di un acquisto o di una vendita (`Received / Paid Amount`) include già la commissione, e la commissione (`Fee amount`) viene importata anche come riga **Commissione** separata. Finché LibreFolio non collega le due voci, la tua liquidità risulta inferiore a quella di Bitvavo per un importo pari alla somma di tali commissioni. Dopo l'importazione, elimina le righe **Commissione**, oppure sottrai la commissione dall'importo di ciascuna operazione e conservala, [collegata all'operazione](../form.md#linked-charges).
