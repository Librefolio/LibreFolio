# 🔄 Cosa fa l'avvio successivo {: #next-start }

- 🔀 **Lo scambio.** Il database e le tre cartelle di file cambiano posto con la copia verificata, in un istante qualunque sia la dimensione. `secrets/`, `logs/`, `scheduler_state.json` e `backups/` restano come sono: l'installazione mantiene la propria chiave dell'istanza. La chiave che un backup protetto contiene non viene mai messa al suo posto: la verifica ha già ricifrato le chiavi dei provider di dati sulla copia, con la chiave di questa installazione.
- 🚪 **Ogni sessione termina.** Tutti accedono di nuovo, su ogni dispositivo, con un account del backup e la password che aveva allora.
- 🔗 **I link monouso vengono revocati.** Nessun link di invito, reimpostazione password o verifica email inviato prima funziona più, nemmeno quelli nel backup: inviane di nuovi. Un account ancora in attesa della verifica email smette di attendere: quando il suo proprietario chiede alla pagina di accesso un nuovo link, la pagina risponde che l'account è disabilitato. Un amministratore lo riattiva con **Riattiva** ([Cosa fa ogni azione](../users/accounts.md#actions)) o lo elimina ([Eliminare un account](../users/delete.md#delete)) così che il suo proprietario si registri di nuovo.
- ✅ **Il primo avvio deve completarsi.** Solo allora il ripristino viene conservato e i dati precedenti rimossi. Se fallisce (migrazione fallita, file danneggiato), l'avvio successivo rimette da solo i dati precedenti, e `backup pending`, come la scheda in Impostazioni › Amministrazione › Backup, dice che il rollback è stato eseguito, con il motivo.

## 🔌 Chi riavvia LibreFolio {: #supervisors }

Avvii tu il ripristino: con il riavvio della riga di comando, o con **Ripristina e riavvia** in Impostazioni › Amministrazione › Backup, che arresta LibreFolio. Nulla in LibreFolio riavvia il server: lo fa ciò che lo supervisiona, dopo quell'arresto e dopo un primo avvio fallito, così che l'avvio successivo riporti i dati indietro.

| Supervisore | Riavvia LibreFolio da solo |
| --- | --- |
| Docker Compose | Con `restart: unless-stopped`, in entrambi i file compose forniti con LibreFolio |
| systemd | Con `Restart=always` |
| Nessuno | No: avvia LibreFolio tu stesso, e il ripristino, o il ritorno allo stato precedente, avviene a quell'avvio |

**Ripristina e riavvia** arresta LibreFolio in modo pulito: una policy che riavvia solo dopo un errore, come `on-failure`, non lo avvia dopo quell'arresto.
