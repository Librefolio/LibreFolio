# <img src="https://cointracking.info/favicon.ico" alt=""> CoinTracking

!!! warning "Beta — feedback benvenuto"

    Questo plugin è stato scritto basandosi sui **file di esempio** e attualmente è in **beta**. Siamo felici di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'export.

## 📥 Come Esportare

Esporta lo storico delle transazioni in formato **CSV** da CoinTracking e caricalo in LibreFolio. Per la procedura guidata passo-passo, consulta la **[Guida all'Importazione](how-to/index.md)**.

## 📝 Note

- Scritto sui file di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- Lo **staking in cripto** viene importato come transazioni **Premio**: le unità che hai ricevuto, senza liquidità.
  Il file non dà un valore per esse: nel workspace bulk, **Riempi dallo storico prezzi** scrive la chiusura dell'asset di quel
  giorno, per unità, nella valuta del prezzo. Un giorno senza prezzo salvato resta da compilare a te; i valori
  si possono sempre modificare.
- Una commissione pagata in denaro (EUR, USD…) è una **Commissione** [collegata](../form.md) all'acquisto, alla vendita, al
  deposito, al prelievo o all'interesse della sua riga. Su un deposito o prelievo di coin, e su un premio di staking in cripto, resta una
  **Commissione** a sé, non collegata. Una commissione pagata in una coin viene importata come una **Rettifica** che toglie quella coin.
- Gli **scambi di una coin con un'altra** (o di una valuta con un'altra) non vengono importati: un avviso li elenca. Aggiungili
  a mano.
- Hai trovato un problema o vuoi documentare i passaggi di export? [Apri una segnalazione](../../../community/contribute.md) — ogni contributo è benvenuto!
