# 💻 Usuarios desde la línea de comandos {: #manage-users }

Los comandos `user` de `dev.py` gestionan las cuentas y las invitaciones en el servidor: para un servidor sin navegador, o para
superar el [límite de usuarios](../../configuration_accounts/user_limit.md#user-limit). En la aplicación, el mismo trabajo está en
**Configuración › Administración › Usuarios** ([Usuarios e invitaciones](../index.md)).

**Dónde:** en el host, o en Docker con el servidor en ejecución: la primera o la segunda forma de
[Dónde ejecutar los comandos](../../cli_tools/index.md). Estos comandos escriben directamente en la base de datos, por lo que también funcionan con
el servidor en marcha.

| Comando | Qué hace |
|---|---|
| `user create`, `user list` | [Crear una cuenta, listar las cuentas](create.md#create-and-list-users) |
| `user invite` | [Imprimir un enlace de invitación](invite.md#invite) |
| `user reset`, `user deactivate`, `user activate` | [Fijar una contraseña, bloquear una cuenta o dejarla volver a entrar](reset_lock.md#reset-a-password-or-lock-an-account) |
| `user reset-link` | [Imprimir un enlace de restablecimiento de contraseña](reset_link.md#reset-link) |
| `user setup-link` | [Un nuevo enlace de configuración para el administrador inicial](setup_link.md#setup-link) |
| `user owner-link` | [Enviar de nuevo su enlace al propietario de una instancia gestionada](owner_link.md#owner-link) |
| `user set-email` | [Cambiar la dirección de email de una cuenta](set_email.md#set-email) |
| `user reassign-owner` | [Devolver una instancia gestionada a su propietario](reassign_owner.md#reassign-owner) |
| `user promote`, `user demote` | [Conceder o retirar derechos de administrador](admin_rights.md#grant-or-remove-administrator-rights) |
| `user reset-onboarding` | [Reiniciar las guías de un usuario](reset_onboarding.md#reset-onboarding) |

La línea de comandos no elimina ninguna cuenta ni revoca ninguna invitación: ambas cosas están en la aplicación
([Eliminar una cuenta](../delete.md), [Enlaces de cuenta](../account_links.md#revoke-link)).
