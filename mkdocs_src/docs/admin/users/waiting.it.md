# ⏳ Account in attesa

Due tipi di account attendono prima di poter accedere: un nuovo account in attesa della verifica della sua email e l'amministratore iniziale in attesa del suo link di configurazione. Entrambi mostrano un badge al posto di **Disattivato**, ed entrambi occupano già il loro posto.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-waiting" alt="La scheda Utenti con un account in attesa della sua email e l'amministratore iniziale in attesa del suo link di configurazione, ciascuno con il proprio badge"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⏳ Account in attesa della loro email {: #waiting }

Con **Richiedi verifica email** attivo ([Impostazioni globali](../settings/index.md)), un nuovo account resta in attesa finché il suo proprietario non conferma l'indirizzo con il link che LibreFolio gli invia via email. Fino ad allora:

- 🏷️ la riga mostra **In attesa di verifica** invece di **Disattivato**, anche dopo la scadenza del link. Passa il mouse sull'icona di informazioni accanto al badge, o fai clic su di essa, per il suggerimento: *Il suo proprietario non ha ancora aperto il link di verifica: l'accesso propone di inviarne uno nuovo. Riattiva lascia entrare subito l'account, senza l'email*;
- 📏 occupa un posto finché il suo link è attivo, cioè per 24 ore dall'invio dell'ultimo link;
- ✅ **Riattiva** lo lascia entrare subito: può accedere e i link già inviati smettono di funzionare.

  Con il link ancora attivo, non serve un posto libero (il suo è già conteggiato): funziona anche su un'istanza piena, come fa `user activate` sulla [riga di comando](command_line/index.md), senza avviso di limite. Con il link scaduto, serve un posto libero, come per qualsiasi account disattivato;
- 🗑️ **Elimina** lo rimuove, come qualsiasi account;
- ⛔ la scheda non offre **Disattiva** per un account che non è attivo. Sul server, `user deactivate` lo mantiene ma termina l'attesa: i suoi link smettono di funzionare, il suo posto è libero, la riga mostra di nuovo **Disattivato** e può accedere solo dopo essere stato riattivato.

Come funziona la verifica e quali sono i suoi limiti: [Verifica email](../email_flows/verification.md#verification).

---

## 👑 In attesa del suo link di configurazione {: #pending-setup }

Quando LibreFolio crea l'amministratore di `LIBREFOLIO_ADMIN_EMAIL` al primo avvio, l'account resta in attesa, non attivo, finché qualcuno non apre il suo link di configurazione e sceglie la password, oppure lo configura in altro modo (di seguito): [L'amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin). Fino ad allora:

- 🏷️ la riga mostra **In attesa della configurazione** invece di **Disattivato**, anche dopo la scadenza del link o dopo che è stato [annullato](#cancel-setup);
- 📏 occupa un posto, come un account attivo;
- ⛔ il pannello non ha **Riattiva**: nessuno conosce la sua password, e attivarlo farebbe smettere di funzionare anche il link di configurazione. Al suo posto c'è **Annulla link di configurazione** ([di seguito](#cancel-setup)), con il motivo, come in [Quando un'azione è disattivata](accounts.md#action-off);
- 🔒 **Rimuovi amministratore** è disattivato, con il suo motivo ([Quando un'azione è disattivata](accounts.md#action-off)). Per bloccare il link già consegnato, annullalo; per fermare del tutto l'account, eliminalo;
- 🗑️ **Elimina** non richiede prima **Rimuovi amministratore**, a differenza di ogni altro amministratore;
- le altre azioni sono quelle di qualsiasi account disattivato.

Il server rifiuta di attivarlo o di rimuoverne i privilegi di amministratore. Se una tale modifica raggiunge comunque il server, per esempio da un elenco caricato prima, la scheda dice *Questo amministratore attende la sua configurazione: non può essere né riattivato né rimosso come amministratore qui.* e non cambia nulla ([API amministratore](../../developer/architecture/access_control/admin_api.md#admin-user-api), per gli sviluppatori).

Le vie d'uscita dall'attesa:

```mermaid
flowchart LR
    W["⏳ In attesa della configurazione<br>occupa un posto"] -- "link di configurazione usato,<br>o user activate" --> A["✅ Attivo"]
    W -- "user reset,<br>o link di reimpostazione usato" --> D["Disattivato<br>nessun posto occupato"]
    D -- "Riattiva<br>richiede un posto libero" --> A
    W -- "Annulla link di configurazione:<br>ancora in attesa" --> W
    W -- Elimina --> X["🗑️ Eliminato"]
```

Solo il link di configurazione fa entrare subito l'amministratore. `user activate` rende attivo l'account, ma con una password che nessuno conosce finché `user reset` o un link di reimpostazione non gliene assegna una. Una password impostata in qualunque altro modo lascia un account disattivato, che ha bisogno di un posto libero per tornare.

### 🔁 Un nuovo link di configurazione {: #new-setup-link }

La scheda non ha un pulsante per crearne uno. **Dove:** sul server, nella cartella di LibreFolio:

```bash
pipenv run ./dev.py user setup-link
```

Il comando stampa il link: [Un nuovo link di configurazione per l'amministratore iniziale](command_line/setup_link.md#setup-link). Una volta usato, l'account è attivo come qualsiasi altro.

### 🛠️ Configurarlo in altro modo {: #setup-another-way }

Anche senza il suo link l'account smette di attendere:

| Dove | Come | Risultato |
|---|---|---|
| Sul server | `user activate` | La riga di comando non lo rifiuta, a differenza della scheda, e non stampa alcun avviso di limite: l'account ha già il suo posto. La sua password resta quella che nessuno conosce, finché `user reset` o un link di reimpostazione non gliene assegna una |
| Sul server | `user reset` | Viene assegnata una password. L'account resta inattivo finché non viene attivato |
| Nel suo pannello, o sul server | Un [link di reimpostazione password](reset_links.md#reset-links) usato: da **Link di reimpostazione password**, o stampato da `user reset-link` | Come sopra: inattivo finché non viene attivato |

Da quel momento ogni link di configurazione smette di funzionare: la pagina di configurazione dice *Questo link è stato ritirato.*, e `user setup-link` non trova alcun amministratore in attesa.

La scheda lo mostra come qualsiasi altro account: **Disattivato** finché non è attivo, con **Riattiva**. Non occupa più un posto, quindi **Riattiva** ne richiede uno libero. Un link di reimpostazione che nessuno usa lo lascia in attesa, come fa [l'annullamento del suo link di configurazione](#cancel-setup).

---

## 🚫 Annulla il suo link di configurazione {: #cancel-setup }

Quando il link è finito alla persona sbagliata, o qualcun altro potrebbe averlo visto (un'email inoltrata, il log del server).

**Dove:** la riga dell'account **In attesa della configurazione**, pulsante **Annulla link di configurazione**. Sul server, `user deactivate` su questo account annulla il link allo stesso modo.

1. Apri la riga e fai clic su **Annulla link di configurazione**.

    La finestra di dialogo chiede *Annullare il link di configurazione di {username}?* e spiega: *Il link già consegnato smette di funzionare. L'account continua ad attendere la sua configurazione: un nuovo link arriva da «dev.py user setup-link» sul server, o dal tuo provider di hosting.*

2. Fai clic su **Annulla il link**.

    Un messaggio conferma: *Il link di configurazione di {username} non funziona più.*

Cosa succede:

- 🔗 ogni link di configurazione dell'account smette di funzionare, incluso quello consegnato: chi lo apre legge *Questo link è stato ritirato.* e non può configurare l'account;
- ⏳ l'account continua ad attendere: la riga mostra ancora **In attesa della configurazione**, mantiene il suo posto e non può essere riattivato qui;
- 🔁 per far entrare l'amministratore, fornisci un nuovo link con `user setup-link` sul server (sopra). Riavviare il server con lo stesso `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` non produce un nuovo link: l'istanza ha già visto quel token.

  Ogni avvio registra un avviso che il link di configurazione è stato ritirato e chiede di eseguire `dev.py user setup-link` o di impostare un nuovo token.

??? info "Casi particolari"

    | Caso | Cosa succede |
    |---|---|
    | L'amministratore ha completato la configurazione dopo il caricamento del tuo elenco | Non c'è nulla da annullare: LibreFolio non cambia nulla e dice *Questo amministratore ha completato la sua configurazione nel frattempo: non è stato modificato nulla.* La scheda si ricarica: la riga mostra un amministratore attivo, con **Disattiva** al posto di **Annulla link di configurazione**; il suo proprietario ha effettuato l'accesso |
    | Vuoi rimuovere l'account | **Elimina** ([Elimina un account](delete.md#delete)), senza prima **Rimuovi amministratore**. L'account viene eliminato con i suoi link di configurazione, il posto viene liberato e nessuno attende più una configurazione: `user setup-link` non trova nessuno, e le variabili `LIBREFOLIO_ADMIN_*` non creano nulla agli avvii successivi, poiché l'istanza ha degli account |
    | Vuoi rimuoverlo, ma nel frattempo la configurazione è stata completata | Non viene eliminato nulla: la finestra di dialogo dice *Un amministratore deve essere rimosso come amministratore prima di poter essere eliminato.*, poiché ora è un amministratore attivo |
