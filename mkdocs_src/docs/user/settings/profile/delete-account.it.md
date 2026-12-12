# 🗑️ Elimina account

Il pulsante **Elimina account** della scheda [Profilo](index.md) rimuove definitivamente il tuo account e le sue impostazioni.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="delete-account-modal"
         alt="La finestra di dialogo Elimina account sopra la scheda Profilo: l'elenco dei broker eliminati con tutte le loro transazioni e i relativi file, ognuno con il proprio numero di transazioni, l'elenco dei broker condivisi che restano, con il tuo ruolo su ciascuno, il campo per digitare il tuo nome utente e i pulsanti Annulla e Elimina definitivamente">
</div>

1. Clicca **Elimina account**. La finestra di dialogo mostra cosa comporta l'eliminazione.
2. Digita il tuo **nome utente**.
3. Clicca **Elimina definitivamente**: l'azione è immediata e vieni disconnesso e reindirizzato alla pagina di accesso.

!!! warning "Irreversibile"

    L'eliminazione del tuo account non può essere annullata. Se sei l'**unico amministratore attivo** dell'istanza,
    l'eliminazione viene rifiutata: prima rendi amministratore un altro account, dalla scheda
    [Utenti](../../../admin/users/index.md).

---

## 🏦 Cosa succede ai tuoi broker {: #brokers }

I tuoi broker seguono la stessa regola dell'[uscita da un broker condiviso](../../brokers/sharing.md). La finestra di dialogo li elenca prima
che tu confermi:

- **Eliminati, con tutte le loro transazioni e i relativi file**: i broker di cui sei l'**unico Proprietario**, ognuno con il proprio numero
  di transazioni. Vengono eliminati anche i loro report importati e i broker scompaiono per gli utenti con cui li avevi condivisi. Se non ce n'è nessuno,
  la finestra di dialogo indica *Nessun broker viene eliminato.*
- **Broker condivisi che restano (se ne va solo l'accesso)**: ogni altro broker che puoi aprire, con il tuo ruolo su quel broker.
- **Un avviso** quando le transazioni su altri broker sono la metà di trasferimenti con i broker che vengono eliminati: restano,
  senza la loro altra metà.

??? info "Un trasferimento che perde l'altra metà"

    Un trasferimento ricevuto diventa una rettifica al suo costo. Un trasferimento inviato a un broker eliminato diventa una rettifica
    che sottrae gli asset al broker che li ha inviati, senza valore: il loro costo viene conteggiato come minusvalenza realizzata
    lì (vedi [Modificare o eliminare un broker](../../brokers/index.md)).

Se la finestra di dialogo non riesce a caricare quell'elenco, non ti consente di eliminare: chiudila e riprova. Se l'eliminazione non riesce per un
motivo tecnico, non viene eliminato nulla.

---

## 🔗 Correlati

- 🤝 **[Condivisione dei broker](../../brokers/sharing.md)** — Proprietari, ruoli e uscita da un broker condiviso
