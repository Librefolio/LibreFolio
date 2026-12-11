# 👑 Concedere o revocare i diritti di amministratore {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Una retrocessione disconnette l'account da ogni dispositivo.

- 👑 `demote` rifiuta l'ultimo amministratore attivo: `User '<username>' is the last active administrator: promote another user first`, uscita `1`.
- 🏁 `demote` rifiuta anche l'[amministratore iniziale](../../configuration_accounts/initial_admin.md#initial-admin) ancora in attesa del suo link di configurazione, che fino a quel momento mantiene il suo ruolo: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, uscita `1`, senza cambiare nulla. Per annullare il suo link: `user deactivate` ([Reimpostare una password o bloccare un account](reset_lock.md#reset-a-password-or-lock-an-account)). Per rimuovere l'account: eliminalo in [Utenti e inviti](../delete.md#delete), senza prima revocare il ruolo. La riga di comando non elimina nessun account.
