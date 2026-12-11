# 👑 Accorder ou retirer les droits d’administrateur {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Une rétrogradation déconnecte le compte de tous les appareils.

- 👑 `demote` refuse le dernier administrateur actif : `User '<username>' is the last active administrator: promote another user first`, code de sortie `1`.
- 🏁 `demote` refuse aussi l’[administrateur initial](../../configuration_accounts/initial_admin.md#initial-admin) encore en attente de son lien de configuration, qui conserve son rôle jusque-là : `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, code de sortie `1`, sans rien modifier. Pour annuler son lien : `user deactivate` ([Réinitialiser un mot de passe ou verrouiller un compte](reset_lock.md#reset-a-password-or-lock-an-account)). Pour supprimer le compte : supprimez-le dans [Utilisateurs et invitations](../delete.md#delete), sans rétrogradation préalable. La ligne de commande ne supprime aucun compte.
