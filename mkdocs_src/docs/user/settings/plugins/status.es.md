# 🚦 Configurado o por configurar {: #configured }

La insignia junto al nombre de cada plugin indica si puede funcionar:

- **Configurado**: cada ajuste obligatorio tiene un valor que LibreFolio puede usar.
- **Por configurar**: un ajuste obligatorio no tiene un valor utilizable —nunca se estableció, o es un secreto que ya no se puede leer— o una variable del servidor que establece una de sus opciones de configuración no es válida.

LibreFolio no llama a un plugin que está **Por configurar**: sus precios o tipos de cambio no se actualizan, una búsqueda indica que debe configurarse y **Probar configuración** falla con ❌ *Este proveedor debe configurarse antes de usarse*. Algunos plugins incluidos con LibreFolio no necesitan ningún ajuste para funcionar: **JustETF** y **Borsa Italiana** siempre están **Configurados**. Otros permanecen **Por configurar** hasta que se establece una clave obligatoria: **CoinGecko** (la clave de API de la cuenta), **Banxico** (el token) y **BOK** (la clave de API).

---

## ⚠️ Cuando un ajuste tiene un problema {: #problems }

| El ajuste dice | Qué ocurrió | Qué hacer |
|---|---|---|
| *La variable del servidor … no es válida: el plugin permanece sin configurar hasta que se corrija.* | La variable que lo establece contiene un valor que el ajuste rechaza, o nombra un archivo que no se puede leer. LibreFolio nunca recurre a un valor guardado ni al valor predeterminado. Los administradores ven el nombre de la variable | Un administrador corrige la variable y reinicia LibreFolio |
| *El valor guardado ya no es válido: se aplica el valor predeterminado.* | El plugin ya no acepta el valor guardado anteriormente, por ejemplo, después de una actualización | Elige de nuevo un valor y guárdalo, o déjalo: mientras tanto, se aplica el valor predeterminado |
| *Guardado, pero la clave de esta instancia no puede leerlo. Si un administrador puede restaurar la clave anterior, eso tiene prioridad; de lo contrario, vuelve a introducirlo.* | Un secreto guardado ya no se puede leer porque la clave de cifrado de la instancia ha cambiado. LibreFolio lo conserva, pero nunca lo usa | Si un administrador todavía puede restaurar la clave anterior de la instancia, eso tiene prioridad: un secreto guardado con la clave nueva quedaría ilegible una vez restaurada la clave anterior (consulta [Secretos guardados y la clave de la instancia](../../../admin/configuration_secrets/plugin_settings.md#plugin-secrets)). De lo contrario, vuelve a escribir el secreto y guárdalo; para un secreto de toda la instancia, lo hace un administrador |
