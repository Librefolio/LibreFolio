# 🔐 Secretos {: #secrets }

Algunas opciones de configuración son secretas, como una clave de API. Un secreto es de solo escritura:

- **Escríbelo y luego guarda.** Lo que escribiste se envía una vez y después se elimina de la página: a partir de entonces, el ajuste solo muestra *Establecido el* con la fecha y la hora en que se guardó, nunca el secreto en sí, ni siquiera para ti.
- El campo está marcado como una contraseña nueva, de modo que el navegador no lo rellena con una de tus contraseñas guardadas.
- **Reemplazar** abre el campo para un nuevo valor; **Cancelar** conserva el guardado.
- **Borrar** elimina el secreto cuando haces clic en **Guardar** (*Se eliminará cuando guardes.*); **Deshacer** lo conserva.

Los usuarios que no son administradores ven un secreto de toda la instancia como *Establecido el …* (*Establecido* cuando lo [establece el servidor](personal-and-instance.md#set-by-the-server)) o *No establecido*, y nada más. LibreFolio mantiene cifrado un secreto guardado: consulta [Secretos guardados y la clave de la instancia](../../../admin/configuration_secrets/plugin_settings.md#plugin-secrets).

---

## 🔗 Relacionado {: #related }

- 🚦 **[Cuando un ajuste tiene un problema](status.md#problems)** — Un secreto guardado que la clave de la instancia no puede leer
- 🔑 **[Obtener y establecer la clave de CoinGecko](../coingecko-key.md)** — Un ejemplo: la clave de una cuenta compartida
