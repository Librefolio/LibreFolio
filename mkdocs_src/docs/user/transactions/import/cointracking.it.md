# <img src="https://cointracking.info/favicon.ico" alt=""> CoinTracking

!!! warning "Beta — feedback della comunità gradito"

    Questo plugin è stato creato a partire da **file di esportazione di esempio** ed è attualmente in **beta**. Saremo lieti di ricevere qualsiasi segnalazione per migliorarlo o per aggiornare la documentazione su come ottenere l'esportazione.

## 📥 Come esportare

Esporta la cronologia delle transazioni come **CSV** da CoinTracking e caricala in LibreFolio. Per la procedura dettagliata di importazione, consulta la **[Guida all'importazione](how-to/index.md)**.

## 📝 Note

- Basato su esportazioni di esempio — alcuni casi limite potrebbero non essere ancora coperti.
- **Le ricompense di staking in criptovalute** vengono importate come transazioni **Premio**: le unità ricevute, senza liquidità.
  Il file non ne fornisce il valore: nel workspace bulk, **Riempi dallo storico prezzi** scrive il prezzo di chiusura dell'asset in
  quello stesso giorno, per unità, nella valuta del prezzo. Un giorno senza un prezzo memorizzato resta da compilare manualmente; i valori
  possono sempre essere modificati.
- Una commissione pagata in denaro (EUR, USD…) è una **Commissione** [collegata](../form.md#linked-charges) all'acquisto, alla vendita, al deposito,
  al prelievo o all'interesse della relativa riga. In caso di deposito o prelievo di criptovaluta, e in caso di ricompensa di staking in criptovalute, rimane una
  **Commissione** a sé stante, non collegata. Una commissione pagata in una criptovaluta viene importata come **Rettifica** che rimuove quella criptovaluta.
- **Gli scambi di una criptovaluta con un'altra** (o di una valuta con un'altra) non vengono importati: un avviso li elenca. Aggiungili
  manualmente.
- Hai trovato un problema o vuoi documentare i passaggi dell'esportazione? [Apri una segnalazione](../../../community/contribute.md) — i contributi sono benvenuti!
