# 🧩 Configuración de los plugins {: #plugin-settings }

Un plugin puede solicitar su propia configuración: la clave de API de una fuente de datos de pago, una región, una preferencia. Varios de los plugins incluidos con LibreFolio tienen configuraciones:

- **preferencias personales**, como la preferencia de búsqueda de justETF y Borsa Italiana;
- **configuraciones para toda la instancia** que un administrador debe definir: los proveedores de tipos de cambio Banxico (el token de API) y BoK (la clave de API de ECOS) no pueden funcionar sin una de ellas, y CoinGecko acepta una clave de API compartida y un intervalo de actualización de precios.

Dos tipos:

| Tipo | Quién la guarda | Quién la lee | Desde una variable de entorno |
| --- | --- | --- | --- |
| **Para toda la instancia** | solo un administrador | cada usuario lee un valor no secreto; de una configuración secreta, como una clave de API, solo sabe si está definida | sí: [Las variables](#plugin-variables) |
| **Personal** | solo ese usuario | solo ese usuario; los administradores nunca la ven | no |

**Dónde cambiarlas**: en **Configuración › Plugins**, una pestaña que tiene cada usuario: las personales, cada usuario las suyas; las de toda la instancia, solo los administradores (los demás usuarios las ven en solo lectura).

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Configuración › Plugins para un usuario: la configuración personal de Borsa Italiana, justETF y CSV genérico, cada una con su insignia Configurado, Descartar y Guardar"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

En el diálogo del activo, **Configurar**, junto al proveedor de precios elegido, abre el mismo formulario solo para ese proveedor. Lo que muestra la pestaña, opción por opción: [Configuración de los plugins](../../user/settings/plugins/index.md) en el manual de usuario.

Los plugins que tienen configuración, con las claves de su configuración, se enumeran mediante `GET /api/v1/settings/plugins` para cualquier usuario que haya iniciado sesión.

---

## 🏷️ Las variables {: #plugin-variables }

**Dónde**: en `.env` o en el entorno del contenedor, como las demás opciones; solo para configuraciones de toda la instancia. El nombre de la variable:

```text
LIBREFOLIO_PLUGIN_<KIND>_<PLUGIN CODE>_<SETTING KEY>
```

- `<KIND>` es la familia del plugin: `ASSET` para un proveedor de precios, `FX` para un proveedor de tipos de cambio, `BRIM` para un plugin de importación de bróker, `ENRICHER` para un enriquecedor. Solo las configuraciones para toda la instancia tienen variable, así que una familia que solo tiene configuraciones personales (una herramienta) no tiene ninguna.
- Un *grupo compartido* de configuraciones, leído por más de un plugin, usa `GROUP` como tipo y el nombre del grupo como código: la clave de CoinGecko, compartida por el proveedor de precios y el enriquecedor, es `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`.
- Todo en mayúsculas; cada carácter que no sea una letra o un dígito se convierte en `_`. La configuración `api_key` del proveedor de precios `my_provider`:

    ```env
    LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_API_KEY=<value>
    ```

- Cada variable también tiene una forma `_FILE`: la ruta de un archivo que contiene el valor, como un secreto de Docker, que se lee como en [Secretos en archivos](secrets.md#secret-files). Un archivo que no se puede leer nunca detiene el servidor: consulta [más abajo](#plugin-variable-lock).
- Para una configuración secreta, un plugin también puede aceptar otro nombre propio para la variable. Si ambas están definidas, prevalece el nombre indicado arriba.

Después, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

---

## 🔒 Una variable bloquea la configuración {: #plugin-variable-lock }

Mientras su variable esté definida, una configuración toma su valor de ahí y nadie puede cambiarla desde dentro de LibreFolio: se rechaza el guardado (`LOCKED_BY_ENV`), y un valor guardado antes se ignora hasta que elimines la variable y reinicies.

**Configuración › Plugins** muestra la configuración en solo lectura; una configuración secreta, solo como *Definida*: *Definida por la variable del servidor* y el nombre de la variable para los administradores, *Definida por el servidor* para los demás usuarios.

**Un valor incorrecto**, uno que la configuración no acepta, o un `_FILE` que no se puede leer, sigue bloqueando la configuración, y entonces el plugin no queda configurado: LibreFolio rechaza todas las solicitudes dirigidas a él, incluso cuando la configuración es opcional, hasta que corrijas la variable. Nunca recurre al valor guardado ni al valor predeterminado del plugin.

- En el registro, una advertencia una vez por proceso del servidor: `Plugin setting variable invalid: the plugin is not configured until it is fixed`, con la variable y el motivo, nunca el valor.
- En **Configuración › Plugins**, la insignia del plugin muestra **Para configurar** y la configuración indica que su variable no es válida.

Corrige el valor **en `.env` o en el entorno del contenedor** y, después, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

---

## 🔐 Secretos guardados y la clave de instancia {: #plugin-secrets }

Una configuración guardada dentro de LibreFolio se conserva en la base de datos. Una configuración secreta se cifra primero (AES-256-GCM) con una clave derivada de la [clave de instancia](instance_key.md#instance-key), y nunca se vuelve a mostrar, ni siquiera a quien la guardó: **Configuración › Plugins** solo indica si está definida, *Definida el* y la fecha en que se guardó.

Un valor proporcionado por una variable, sea secreto o no, nunca se guarda en la base de datos.

**Si la clave de instancia cambia**, los secretos guardados ya no se pueden leer. LibreFolio los conserva, los informa como ilegibles y nunca usa un valor incorrecto. La pestaña lo indica bajo cada uno: *Guardado, pero la clave de esta instancia no puede leerlo. Si un administrador puede volver a poner la clave antigua, eso tiene prioridad; de lo contrario, vuelve a introducirlo.*

Desde el primer inicio después del cambio, y en cada inicio hasta que se vuelvan a introducir o vuelva la clave antigua, el registro muestra un error que cuenta los secretos de toda la instancia que no se pueden leer, si hay alguno: [Comprobaciones de inicio](../configuration_security/startup_checks.md#startup-checks).

| Situación | Qué hacer |
| --- | --- |
| Aún tienes la clave antigua | Vuelve a ponerla, antes de que alguien introduzca los secretos de nuevo ([La clave de instancia](instance_key.md#instance-key) explica por qué). |
| Ya no la tienes | Vuelve a introducir cada secreto en **Configuración › Plugins**. |
| Quieres llevarlos a otra instalación, que mantiene su propia clave | **Desde un terminal, en esa instalación**, restaura una copia de seguridad con la clave antigua: `backup restore` con `--instance-key-file` los vuelve a cifrar con la clave de esa instalación ([La clave de instancia de otra instalación](../cli_backup/instance_key.md#backup-restore-instance-key)). |

**Si `secrets/instance.key` está dañado o es inaccesible**, LibreFolio se inicia de todos modos, con un error de las [comprobaciones de inicio](../configuration_security/startup_checks.md#startup-checks); en cambio, una clave que hayas definido tú y que no se pueda usar detiene el inicio. Hasta que lo corrijas:

- todos los secretos guardados se informan como ilegibles, y los plugins funcionan sin ellos: un plugin que necesita uno responde que no está configurado;
- los secretos proporcionados por variables siguen funcionando;
- un secreto nuevo no se puede guardar: la pestaña responde *No se pueden guardar secretos: la clave de esta instancia no se puede usar (consulta las comprobaciones de configuración).*, y no se escribe nada de ese guardado;
- el registro muestra un error más, la primera vez que cada proceso del servidor necesita un secreto guardado: `Plugin secrets unreadable: the instance key cannot be used (see the configuration checks)`.

Corrige el archivo **en el directorio de datos** o restáuralo desde una copia de seguridad: los secretos guardados vuelven. Una clave nueva no los recupera: habría que introducirlos de nuevo.

!!! warning "🗄️ La base de datos y la clave en la misma carpeta"

    La base de datos (`sqlite/app.db`) y la clave de instancia que genera LibreFolio (`secrets/instance.key`) están en el mismo [directorio de datos](../filesystem.md): quien obtenga ambas cosas, la carpeta en sí o una copia de ella, puede leer todos los secretos guardados.

    - Mantén privado el directorio de datos y todas sus copias.
    - Mejor aún, proporciona la clave de instancia desde un almacén de secretos, con `LIBREFOLIO_INSTANCE_KEY_FILE` (un secreto de Docker) o `LIBREFOLIO_INSTANCE_KEY`: así LibreFolio nunca la escribe en el directorio de datos. Si `secrets/instance.key` ya existe, usa su contenido como valor ([La clave de instancia](instance_key.md#instance-key)): otra clave haría ilegibles los secretos guardados.
