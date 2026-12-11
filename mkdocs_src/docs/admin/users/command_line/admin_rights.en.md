# 👑 Grant or Remove Administrator Rights {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

A demotion signs the account out of every device.

- 👑 `demote` refuses the last active administrator: `User '<username>' is the last active administrator: promote another user first`, exit `1`.
- 🏁 `demote` also refuses the [initial administrator](../../configuration_accounts/initial_admin.md#initial-admin) still waiting for its setup link, which keeps its role until then: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, exit `1`, changing nothing.
    - To cancel its link: `user deactivate` ([Reset a Password or Lock an Account](reset_lock.md#reset-a-password-or-lock-an-account)).
    - To remove the account: [delete it in the app](../delete.md#delete), with no demotion first.
