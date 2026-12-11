# 🗑️ Elimina un account {: #delete }

Un'eliminazione rimuove l'account e i broker di cui è l'unico proprietario, con le loro transazioni. Prima di confermare, la finestra di dialogo mostra cosa verrebbe eliminato e offre di disattivare invece l'account.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-delete-dialog" alt="La finestra Elimina di un account: i broker che verrebbero eliminati e quelli che restano, con Disattiva come alternativa"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗑️ Eliminalo {: #delete-steps }

**Dove:** la riga dell'account, pulsante **Elimina**. Per un amministratore, prima **Rimuovi amministratore**; non per l'amministratore iniziale [in attesa del suo link di configurazione](waiting.md#cancel-setup), che elimini direttamente. La riga di comando non elimina account.

L'eliminazione segue la stessa regola dell'eliminazione del proprio account ([Profilo](../../user/settings/profile/index.md)):

1. Per un account attivo, la finestra di dialogo offre prima **Disattiva** come alternativa.

    La disattivazione conserva ogni broker e transazione e può essere annullata; l'account semplicemente non accede più.

2. La finestra di dialogo mostra cosa comporterebbe l'eliminazione:

    - **Eliminati, con tutte le loro transazioni e i loro file**: i broker di cui l'account è l'unico proprietario, ciascuno con il suo numero di transazioni. Vengono eliminati anche per gli utenti con cui li ha condivisi. Se non ce ne sono: *Nessun broker viene eliminato*;
    - **Broker condivisi che restano (se ne va solo l'accesso)**: gli altri broker che l'account può aprire, con il suo ruolo su ciascuno;
    - un avviso quando le transazioni su altri broker sono metà di trasferimenti con i broker eliminati: restano, senza l'altra metà.

      Un trasferimento ricevuto diventa una rettifica al suo costo; un trasferimento inviato a uno di quei broker diventa una rettifica che preleva gli asset dal broker che li ha inviati, senza un valore: il loro costo conta come perdita realizzata su quel broker ([Modifica o elimina un broker](../../user/brokers/index.md)).

3. Digita il nome utente dell'account, poi fai clic su **Elimina definitivamente**.

    L'account, le sue impostazioni e i broker elencati vengono rimossi subito.

!!! danger "L'eliminazione di un account non può essere annullata"

    Chiunque sia connesso con quell'account viene disconnesso alla richiesta successiva. Se l'eliminazione fallisce per un motivo tecnico, non viene eliminato nulla. Se la finestra di dialogo non riesce a caricare cosa comporterebbe l'eliminazione, non ti permette di eliminare: chiudila e riprova.

Come funziona la regola: [Eliminazione di un account](../../developer/architecture/access_control/account_deletion.md#admin-account-deletion), per gli sviluppatori.
