# 👤 Account {: #accounts }

Una riga per account, dal più vecchio. Fai clic su una riga per aprirne le azioni, di nuovo per chiuderle; i badge accanto al nome utente dicono in che stato si trova l'account.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La riga di un account aperta, con le sue azioni"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

L'avatar è l'immagine scelta dall'utente nel suo [Profilo](../../user/settings/profile/index.md); senza avatar, la prima lettera del nome utente. La tua riga non ha azioni: rimanda a **Profilo**, dove modifichi i tuoi dati o [elimini il tuo account](../../user/settings/profile/index.md).

---

## 🏷️ I badge {: #badges }

| Badge | Significato |
|---|---|
| **Tu** | Il tuo account |
| **Admin** | Un amministratore: gestisce l'istanza, le sue impostazioni, i suoi utenti e i suoi inviti |
| **Disattivato** | L'account non può accedere e non occupa alcun posto |
| **Protetto** | Il proprietario pagante di un'istanza gestita: nessuno può disattivarlo, rimuoverne i privilegi di amministratore o eliminarlo, reimpostarne la password o disconnetterlo. Mostrato accanto agli altri badge |
| **In attesa della configurazione** | L'[amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin), non ancora attivo: nessuno ha usato il suo link di configurazione, né lo ha configurato in altro modo. Al posto di **Disattivato**: vedi [In attesa del suo link di configurazione](waiting.md#pending-setup) |
| **In attesa di verifica** | Un account che non ha ancora aperto il link di verifica inviato al suo indirizzo, anche dopo la scadenza del link. Non può accedere e occupa un posto finché il link è attivo. Al posto di **Disattivato**: vedi [Account in attesa della loro email](waiting.md#waiting) |
| **Cambio email in sospeso** | L'account ha richiesto un nuovo indirizzo dal suo [Profilo](../../user/settings/profile/email-change.md#email-change-verified) e attende il link inviato: l'email mostrata nella riga è ancora quella vecchia. Aggiunto accanto agli altri badge, qualunque sia lo stato dell'account. Il suo link è in [Link degli account](account_links.md#account-links), dove puoi revocarlo; non puoi confermare al posto dell'utente |
| **Senza accesso** | Con un [provider di accesso](../configuration_accounts/sso.md#sso): l'account non può **entrare**: non ha né una password che può usare né un collegamento al provider. Può essere ancora dentro, con una sessione aperta prima. Crea un [link per rientrare](reset_links.md#way-back), oppure usa **Disconnetti ovunque** |

---

## 🚪 Come entra un account {: #ways-in }

Con un [provider di accesso](../configuration_accounts/sso.md#sso) impostato, la riga aperta dice come entra la persona: con la password, dal provider, con entrambi o in nessun modo. **Ultimo accesso SSO** è l'ultima volta dal provider.

Per tenere fuori qualcuno, **Disattiva** l'account: toglierlo solo dal provider non basta ([Quando una persona se ne va](../configuration_accounts/sso_people.md#person-leaves)).

---

## ⚙️ Cosa fa ogni azione {: #actions }

| Azione | Cosa fa | Chiede conferma |
|---|---|---|
| **Disattiva** | L'account non può più accedere e viene disconnesso da ogni dispositivo. Broker e transazioni restano; il suo posto viene liberato. Solo per un account attivo | ✅ |
| **Riattiva** | L'account accede di nuovo, con i suoi dati; le vecchie sessioni non tornano. Occupa di nuovo un posto, quindi ne serve uno libero, a meno che non sia [in attesa della sua email](waiting.md#waiting) con un link attivo (il posto è già conteggiato). Per un account disattivato, incluso uno in attesa della sua email, ma non per l'amministratore iniziale [in attesa del suo link di configurazione](waiting.md#pending-setup) | — |
| **Annulla link di configurazione** | Il link di configurazione dell'amministratore iniziale [in attesa della sua configurazione](waiting.md#pending-setup) smette di funzionare, incluso quello già consegnato; l'account continua ad attendere un nuovo link. Solo per quell'account, al posto di **Riattiva**: vedi [Annulla il suo link di configurazione](waiting.md#cancel-setup) | ✅ |
| **Rendi amministratore** | L'account gestisce anch'esso l'istanza: impostazioni, utenti e inviti | ✅ |
| **Rimuovi amministratore** | L'account resta, come utente normale, e viene disconnesso da ogni dispositivo | ✅ |
| **Link di reimpostazione password** | Un link per scegliere una nuova password: vedi [Link di reimpostazione password](reset_links.md#reset-links) | La sua finestra di dialogo |
| **Disconnetti ovunque** | L'account viene disconnesso da ogni dispositivo e accede di nuovo su ciascuno. Resta attivo | ✅ |
| **Riavvia le guide** | Alla successiva apertura di LibreFolio, la [Configurazione iniziale](../../user/getting-started/welcome.md#welcome-setup) e ogni guida ricominciano, come per un nuovo account. Dati e preferenze restano | ✅ |
| **Elimina** | Rimuove definitivamente l'account: vedi [Elimina un account](delete.md#delete) | La sua finestra di dialogo |

---

## 🔒 Quando un'azione è disattivata {: #action-off }

LibreFolio disattiva le azioni che il server rifiuterebbe e ne spiega il motivo sotto i pulsanti:

| Il pannello dice | Disattivata | Cosa puoi fare |
|---|---|---|
| *È l'unico amministratore attivo: non può essere disattivato né rimosso come amministratore.* | **Disattiva**, **Rimuovi amministratore** | Rendi prima amministratore un altro account |
| *L'istanza è piena: libera un posto per riattivarlo.* | **Riattiva** | Disattiva o elimina un altro account, oppure revoca un invito; `user activate` della riga di comando supera il limite |
| *Un amministratore deve essere rimosso come amministratore prima di poter essere eliminato.* | **Elimina** | Prima **Rimuovi amministratore**, poi **Elimina** |
| *Attende la sua configurazione: mantiene il ruolo fino ad allora.* | **Rimuovi amministratore**, per l'amministratore iniziale [in attesa del suo link di configurazione](waiting.md#pending-setup) | [Annulla il suo link di configurazione](waiting.md#cancel-setup), oppure **Elimina** l'account, senza prima **Rimuovi amministratore** |
| *Questo account amministratore si attiva tramite il suo link di configurazione. Se il link è perso, esegui «dev.py user setup-link» sul server, o chiedi al tuo provider di hosting.* | Nessun **Riattiva**: al suo posto **Annulla link di configurazione** | Fai usare il suo link di configurazione, oppure forniscine uno nuovo: vedi [In attesa del suo link di configurazione](waiting.md#pending-setup) |
| *Questo account è protetto: nessuno può disattivarlo, rimuoverne i privilegi di amministratore o eliminarlo.* | **Disattiva**, **Annulla link di configurazione**, **Rimuovi amministratore**, **Elimina**, **Link di reimpostazione password**, **Disconnetti ovunque** | Nulla: il server le rifiuta per l'account **Protetto** |

- 👑 L'istanza mantiene sempre un amministratore attivo. La tua riga non ha azioni: per dimetterti, rendi amministratore un altro account, poi chiedigli di rimuoverti i privilegi.

---

## 🔤 Nomi utente con una @ {: #usernames-with-at }

Un nuovo nome utente non può contenere `@`: all'accesso, LibreFolio interpreta qualsiasi cosa con una `@` come indirizzo email. La registrazione, un cambio di nome utente nel Profilo e `user create` sulla [riga di comando](command_line/index.md) lo rifiutano; un `LIBREFOLIO_ADMIN_USERNAME` con una `@` blocca il server all'avvio ([L'amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin)).

Spazi, lettere accentate e segni come `.`, `_`, `-` o `+` vanno bene.

??? info "Dati da una versione precedente"

    Un account creato da una versione precedente può avere una `@` nel nome utente, per esempio `anna@example.com`:

    - 🏷️ il nome utente resta com'è: nulla lo rinomina. L'utente può cambiarlo nel proprio [Profilo](../../user/settings/profile/index.md), con un nome senza `@`;
    - 🔑 l'account accede con il proprio indirizzo email. Il nome utente funziona all'accesso solo finché nessun account lo ha come indirizzo email: un indirizzo digitato indica l'account che lo possiede;
    - 📧 nessun altro account può prendere quel nome utente come indirizzo email, con qualsiasi combinazione di maiuscole: la registrazione, il Profilo, `user create` e `user set-email` lo rifiutano con *Email già registrata*. L'account stesso può prenderlo come proprio indirizzo.
