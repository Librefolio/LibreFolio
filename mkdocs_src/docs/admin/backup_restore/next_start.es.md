# 🔄 Qué hace el siguiente inicio {: #next-start }

- 🔀 **El intercambio.** La base de datos y las tres carpetas de archivos se intercambian con la copia comprobada, en un instante sea cual sea el tamaño. `secrets/`, `logs/`, `scheduler_state.json` y `backups/` se quedan como están: la instalación conserva su propia clave de instancia. La clave que incluye una copia de seguridad segura nunca se coloca en su lugar: la comprobación ya volvió a cifrar las claves de los proveedores de datos en la copia, con la clave de esta instalación.
- 🚪 **Todas las sesiones terminan.** Todos vuelven a iniciar sesión, en cada dispositivo, con una cuenta de la copia de seguridad y la contraseña que tenía entonces.
- 🔗 **Los enlaces de un solo uso se revocan.** Ningún enlace de invitación, restablecimiento de contraseña o verificación de correo electrónico enviado antes funciona ya, ni siquiera los de la copia de seguridad: envía nuevos. Una cuenta que aún espera la verificación de su correo electrónico deja de esperar: cuando su propietario pide un nuevo enlace a la página de inicio de sesión, la página responde que la cuenta está desactivada. Un administrador la reactiva con **Reactivar** ([Qué hace cada acción](../users/accounts.md#actions)) o la elimina ([Eliminar una cuenta](../users/delete.md#delete)) para que su propietario se registre de nuevo.
- ✅ **El primer inicio debe completarse.** Solo entonces se conserva la restauración y se eliminan los datos anteriores. Si falla (migración fallida, archivo dañado), el siguiente inicio devuelve los datos anteriores por sí mismo, y `backup pending`, como la tarjeta en Configuración › Administración › Copia de seguridad, indica que se hizo la reversión, con el motivo.

## 🔌 Quién vuelve a iniciar LibreFolio {: #supervisors }

Tú inicias la restauración: con el reinicio de la línea de comandos, o con **Restaurar y reiniciar** en Configuración › Administración › Copia de seguridad, que detiene LibreFolio. Nada dentro de LibreFolio reinicia el servidor: lo hace lo que lo supervise, después de esa parada y después de un primer inicio que falle, para que el siguiente inicio recupere los datos.

| Supervisor | Reinicia LibreFolio por sí mismo |
| --- | --- |
| Docker Compose | Con `restart: unless-stopped`, en ambos archivos compose que incluye LibreFolio |
| systemd | Con `Restart=always` |
| Ninguno | No: inicia LibreFolio tú mismo, y la restauración, o la vuelta atrás, ocurre en ese inicio |

**Restaurar y reiniciar** detiene LibreFolio de forma limpia: una política que solo reinicia tras un fallo, como `on-failure`, no lo inicia después de esa parada.
