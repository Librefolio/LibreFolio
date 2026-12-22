# 💻 Utenti dalla riga di comando {: #manage-users }

I comandi `user` di `dev.py` gestiscono account e inviti sul server: per un server senza browser, o per superare il
[limite utenti](../../configuration_accounts/user_limit.md#user-limit). Nell'app, lo stesso lavoro è in
**Impostazioni › Amministrazione › Utenti** ([Utenti e inviti](../index.md)).

**Dove:** sull'host, o in Docker con il server in esecuzione: la prima o la seconda forma di
[Dove eseguire i comandi](../../cli_tools/index.md). Questi comandi scrivono direttamente nel database, quindi funzionano anche mentre
il server è in esecuzione.

| Comando | Cosa fa |
|---|---|
| `user create`, `user list` | [Creare un account, elencare gli account](create.md#create-and-list-users) |
| `user invite` | [Stampare un link di invito](invite.md#invite) |
| `user reset`, `user deactivate`, `user activate` | [Impostare una password, bloccare un account o farlo rientrare](reset_lock.md#reset-a-password-or-lock-an-account) |
| `user reset-link` | [Stampare un link di reimpostazione password](reset_link.md#reset-link) |
| `user setup-link` | [Un nuovo link di configurazione per l'amministratore iniziale](setup_link.md#setup-link) |
| `user owner-link` | [Inviare di nuovo il link al proprietario di un'istanza gestita](owner_link.md#owner-link) |
| `user set-email` | [Cambiare l'indirizzo email di un account](set_email.md#set-email) |
| `user reassign-owner` | [Restituire un'istanza gestita al suo proprietario](reassign_owner.md#reassign-owner) |
| `user promote`, `user demote` | [Concedere o revocare i diritti di amministratore](admin_rights.md#grant-or-remove-administrator-rights) |
| `user reset-onboarding` | [Riavviare le guide di un utente](reset_onboarding.md#reset-onboarding) |

La riga di comando non elimina alcun account e non revoca alcun invito: entrambe le operazioni sono nell'app
([Elimina un account](../delete.md), [Link degli account](../account_links.md#revoke-link)).
