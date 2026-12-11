# 👑 Conceder o retirar derechos de administrador {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Una degradación desconecta la cuenta de todos los dispositivos.

- 👑 `demote` rechaza al último administrador activo: `User '<username>' is the last active administrator: promote another user first`, salida `1`.
- 🏁 `demote` también rechaza al [administrador inicial](../../configuration_accounts/initial_admin.md#initial-admin) que aún espera su enlace de configuración, que conserva su rol hasta entonces: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, salida `1`, sin cambiar nada. Para cancelar su enlace: `user deactivate` ([Restablecer una contraseña o bloquear una cuenta](reset_lock.md#reset-a-password-or-lock-an-account)). Para eliminar la cuenta: elimínala en [Usuarios e invitaciones](../delete.md#delete), sin degradarla antes. La línea de comandos no elimina ninguna cuenta.
