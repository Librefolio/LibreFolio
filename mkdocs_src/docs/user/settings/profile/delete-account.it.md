# 🗑️ Elimina account

Il pulsante **Elimina account** rimuove definitivamente il tuo account e le sue impostazioni. La sua finestra mostra prima cosa porterebbe via la tua eliminazione, poi ti chiede di digitare il tuo **nome utente**. **Elimina definitivamente** agisce subito: vieni disconnesso e riportato alla pagina di accesso.

I tuoi broker seguono la stessa regola di [lasciare un broker condiviso](../../brokers/sharing.md), e la finestra li elenca prima che tu confermi:

- **Eliminati, con tutte le loro transazioni e i loro file**: i broker di cui sei l'**unico proprietario**, ciascuno con il suo numero di transazioni. Anche i loro file di report importati vengono eliminati, e scompaiono anche per gli utenti con cui li avevi condivisi. Se non ce ne sono, la finestra dice *Nessun broker viene eliminato*;
- **Broker condivisi che restano (se ne va solo l'accesso)**: ogni altro broker che puoi aprire, con il tuo ruolo su di esso. Resta per i suoi altri utenti: viene rimosso solo il tuo accesso;
- un avviso quando le transazioni su altri broker sono metà di trasferimenti con i broker che se ne vanno: restano, senza la loro altra metà. Un trasferimento ricevuto diventa una rettifica al suo costo, e un trasferimento inviato a uno di quei broker diventa una rettifica che toglie gli asset dal broker che li ha inviati, senza un valore: il costo degli asset conta lì come una perdita realizzata (vedi [Modificare o eliminare un broker](../../brokers/index.md)).

Se la finestra non riesce a caricare quell'elenco, non ti permette di eliminare: chiudila e riprova. Se l'eliminazione fallisce per un motivo tecnico, non viene eliminato nulla.

!!! warning "Irreversibile"

    L'eliminazione del tuo account non può essere annullata. Se sei l'**unico amministratore attivo** dell'istanza, l'eliminazione viene rifiutata: rendi prima amministratore un altro account, dalla scheda [Utenti](../../../admin/users/index.md).
