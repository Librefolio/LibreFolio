# <img src="https://www.rabobank.com/static/msp/global-sites/rds/favicons/favicon-svg.svg" alt=""> Rabobank

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da Rabobank e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- **Rente** è un **Interesse**; gli interessi addebitati (importo negativo) diventano una **Commissione**.
- **Dividendbelasting** (l'imposta trattenuta su un dividendo) è un'**Imposta** [collegata](../form.md#linked-charges) al dividendo dello stesso giorno e dello stesso ISIN. Se quel dividendo non c'è, o ce n'è più di uno, resta un'**Imposta** a sé.
- Una riga il cui importo ha il segno sbagliato per il suo tipo (una vendita o un dividendo che tolgono denaro, un acquisto o una commissione che ne portano) viene lasciata fuori, con un avviso: il segno non viene mai girato. Inseriscila a mano.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!
