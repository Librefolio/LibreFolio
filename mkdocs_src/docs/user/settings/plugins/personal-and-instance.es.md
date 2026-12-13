# 👥 Configuración personal y de toda la instancia {: #personal-and-instance }

Junto a su nombre, cada ajuste indica de quién es:

| | **Personal** | **Toda la instancia** |
|---|---|---|
| **Su valor** | El tuyo: cada usuario tiene el suyo | Uno para todos en este LibreFolio |
| **Quién lo cambia** | Tú | Un administrador |
| **Quién lo ve** | Solo tú: ni siquiera un administrador | Todos; los usuarios que no son administradores lo ven en solo lectura, con *Solo un administrador puede cambiarlo.* De un secreto, solo ven si está establecido |
| **Qué cambia** | Lo que LibreFolio hace solo para ti: tus búsquedas y las comprobaciones de proveedor del diálogo de activos, como **Probar configuración** | Todo lo que hace el plugin, incluidos los precios y los tipos de cambio |

Los precios, los historiales de precios y los tipos de cambio los comparte todo el mundo, así que nunca dependen de la elección de un usuario: para ellos, un ajuste personal siempre toma el valor predeterminado del plugin.

!!! info "🛡️ Para administradores"

    Aquí cambias la configuración de toda la instancia, igual que los demás cambian la suya personal. Una opción de configuración de toda la instancia también puede venir dada por la configuración del servidor: consulta [Establecido por el servidor](#set-by-the-server) y [Configuración de plugins](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings) en el manual de administradores para las variables.

---

## 🔒 Establecido por el servidor {: #set-by-the-server }

Un administrador también puede proporcionar un ajuste de toda la instancia mediante la configuración del servidor, con una variable de entorno. Nadie puede entonces cambiarlo aquí, ni siquiera un administrador.

El ajuste muestra su valor en solo lectura; un secreto, solo como *Establecido*, con :material-lock-outline: *Establecido por el servidor*. Los administradores también ven el nombre de la variable, *Establecido por la variable del servidor*, seguido de dicho nombre.

Para cambiar un ajuste así, un administrador cambia la variable y reinicia LibreFolio: consulta [Una variable bloquea el ajuste](../../../admin/configuration_secrets/plugin_settings.md#plugin-variable-lock).

---

## 🔗 Relacionado {: #related }

- 🔐 **[Secretos](secrets.md)** — Lo que ve un usuario que no es administrador de un secreto de toda la instancia
- 🛠️ **[Configuración de plugins para administradores](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Las variables del servidor
