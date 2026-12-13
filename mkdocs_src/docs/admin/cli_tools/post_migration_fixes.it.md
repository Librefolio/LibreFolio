# 🩹 Correzioni post-migrazione {: #post-migration-fixes }

Subito dopo le migrazioni, ogni avvio esegue le **correzioni post-migrazione**: riparazioni che una migrazione non può fare. Di solito non c'è nulla da fare. Nel log (l'output del server, salvato anche in `logs/`) potresti leggere:

| Riga di log | Significato |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | È stata eseguita una riparazione. Su un database grande quell'avvio è più lento, una volta sola. |
| ⚠️ `Post-migration fix failed` | Database lasciato com'era, server avviato normalmente. L'avviso riporta l'errore e la copia del database conservata accanto all'originale finché non la elimini (`app.db.pre-autoincrement-20261008T101500Z.bak`). La correzione viene ritentata al prossimo avvio. |
| 🩺 `Post-migration fixes skipped` | Non è stato possibile creare la copia, oppure il database non supera il controllo di integrità di SQLite. Nulla è cambiato. |
| 🔗 `Foreign key violations already in the database, left as they are` | Il database contiene riferimenti a righe che non esistono più, elencati nell'avviso. Le correzioni li lasciano come sono e vengono comunque eseguite: una correzione fallisce solo su un riferimento rotto che aggiungerebbe essa stessa. |

Il file vuoto `app.db.post-migration.lock`, accanto al database, fa alternare le esecuzioni quando più worker si avviano insieme: lascialo al suo posto.

Le correzioni:

- **`autoincrement`**: l'id di un utente, broker, asset, transazione, percorso di conversione FX o evento di asset eliminato non viene mai più riassegnato. Durante la conversione, elimina le cartelle dei report dei broker che non esistono più, così che un nuovo broker non le erediti.
- **`orphan_pair_halves`**, una volta: ripara i trasferimenti che l'eliminazione di un broker ha lasciato senza la loro altra metà sui broker rimanenti.
    - 📈 Titoli ricevuti dal broker eliminato → posizione di apertura al costo del trasferimento, dalla data del trasferimento. Il capitale di quel broker li conta a quel costo, non al loro valore di mercato all'arrivo, quindi la sua plusvalenza include anche quella maturata prima del trasferimento.

        Senza un costo registrato restano senza, e l'app segnala un'acquisizione senza valore di acquisto: inserisci il costo nella transazione.
    - 💶 Giroconti con il broker eliminato → depositi o prelievi: capitale e plusvalenza non cambiano.
    - 📤 Titoli inviati **al** broker eliminato: subito dopo le correzioni, allo stesso avvio, ogni trasferimento diventa una rettifica che toglie i titoli dal broker mittente, senza un valore: scende solo la quantità, e il costo di carico viene conteggiato come minusvalenza realizzata su quel broker.

        Una riga di log per ciascuno (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Se il database non supera il controllo rapido di SQLite, restano com'erano (`Lone transfer legs left as they are: the database failed its quick check`).

        Se l'intero passaggio fallisce (`Lone transfer legs could not be converted; starting normally`), nulla viene modificato e il server si avvia comunque.
- **`event_types`**, una volta: ripara gli eventi degli asset con un tipo che LibreFolio non conosce, come `dividend` o `dividendo` scritti a mano in un CSV. Finora un evento di questo tipo faceva fallire il caricamento dell'intero elenco degli eventi dell'asset, quindi non ne veniva mostrato nessuno.
    - ✅ Un tipo che differisce solo per maiuscole/minuscole o spazi (`dividend`, ` Split `) viene corretto.
    - 🗑️ Un evento il cui tipo è ancora sconosciuto viene eliminato. Una transazione collegata resta, senza il suo evento: ricollegala all'evento giusto se ti serve.

??? tip "⌨️ Eseguire le correzioni a mano — per visualizzarle in anteprima o ritentare una fallita"

    **Sull'host**, nel terminale del server, cartella di LibreFolio, **con il server fermo** (lo script non lo controlla). In Docker: [Correzioni post-migrazione con il server fermo](../docker_advanced/post_migration.md#post-migration-fixes).

    ```bash
    # Anteprima: segnala cosa verrebbe corretto, non cambia nulla
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Applica le correzioni
    pipenv run python -m backend.app.db.post_migration
    ```

    Lo script stampa ogni correzione come `clean` (nulla da fare), `would_apply` (dry run), `applied` o `failed`, con le cartelle dei broker orfani, una copia conservata e qualsiasi errore, poi una riga per ogni trasferimento di titoli inviati a un broker eliminato (`Lone transfer leg …`); esce con `1` quando qualcosa è fallito.

    `--db PATH` e `--data-dir PATH` lo indirizzano a un altro database o a un'altra directory dati.

    Per vedere cosa farà `orphan_pair_halves` sul tuo database, esegui `--dry-run` prima del primo avvio della nuova versione: stampa `Fix orphan_pair_halves: would_apply` quando c'è qualcosa da riparare.

    Un avviso elenca le transazioni per id, raggruppate per conversione (`TRANSFER->ADJUSTMENT`), con quelle che resteranno senza un costo e i trasferimenti di titoli inviati a un broker eliminato; questi ricevono una riga per ciascuno dopo le correzioni (`would become an ADJUSTMENT-out without a value`).

    Lo script stampa sulla console ciò che il server scriverebbe nel log: l'avviso e, in un'esecuzione reale, una riga per ogni transazione modificata (con `LOG_LEVEL` a `INFO`, il valore predefinito). Non scrive nessun file di log: conserva il suo output se vuoi una traccia della riparazione.

🔗 Come funzionano le correzioni all'interno: [Schema del database — Correzioni post-migrazione](../../developer/architecture/database/post_migration.md#post-migration-fixes).
