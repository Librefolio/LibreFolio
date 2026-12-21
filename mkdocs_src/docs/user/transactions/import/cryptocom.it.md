# <img src="https://crypto.com/favicon.ico" alt=""> Crypto.com

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da Crypto.com e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- Le **ricompense pagate in un asset cripto** (staking, interessi Crypto Earn, cashback della carta) vengono importate come transazioni **Premio**:
  le unità che hai ricevuto, senza liquidità, al valore nella colonna `Native Amount`, nella `Native Currency`.
  Quel valore è sia il loro costo di acquisto sia il tuo reddito. Una ricompensa pagata in valuta fiat viene importata come interesse.
- Vengono importati solo acquisti, vendite e ricompense. Un trasferimento tra il tuo App wallet e l'Exchange, e un lockup, spostano
  le tue monete all'interno di Crypto.com: vengono tralasciati senza avviso. Ogni altra riga (swap, scambi, depositi,
  ricariche della carta…) non viene importata ed è elencata in un avviso con un link per aprire una issue su GitHub.
- Una ricompensa che indica un valore ma nessuna quantità di cripto da accreditare **non viene importata**: un avviso nomina la sua riga, la data e il valore,
  così puoi aggiungerla a mano se l'hai ricevuta.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!

??? info "Dati di una versione precedente"

    Le ricompense in cripto importate da una versione precedente sono transazioni **Rettifica**. Importando di nuovo il loro file, ogni
    ricompensa viene segnata come probabile duplicato di quella riga e resta deselezionata: nulla viene contato due volte.
