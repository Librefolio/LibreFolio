# 🔐 Configuración: secretos y configuración de plugins

Qué debe permanecer privado en una instalación de LibreFolio: las opciones que son **secretos** (claves, contraseñas y tokens), que también se leen de archivos como los secretos de Docker; la **clave de instancia**, que protege lo que LibreFolio almacena; la **configuración de los plugins**, incluidas las claves de API.

¿Es la primera vez que usas el archivo `.env`? Cómo crearlo, las opciones principales y qué valor tiene prioridad: [Configuración](configuration.md).

---

## 🔐 Secretos {: #secrets }

**Dónde**: en el `.env` de LibreFolio o en el entorno del contenedor (bloque `environment:` de `docker-compose.yml`). Cada secreto también se puede leer desde un archivo, con su variable `_FILE` ([Secretos en archivos](#secret-files)). Trátalos con la misma privacidad que la base de datos.

| Secreto | Desde un archivo | Qué es |
| --- | --- | --- |
| `JWT_SECRET` | `JWT_SECRET_FILE` | La clave que firma las sesiones de inicio de sesión, en las [opciones principales](configuration.md). |
| `LIBREFOLIO_INSTANCE_KEY` | `LIBREFOLIO_INSTANCE_KEY_FILE` | La [clave de instancia](#instance-key). Sin definir: LibreFolio crea una en el directorio de datos. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | La clave de un servicio de búsqueda de pago, para el motor `apikey` de la [búsqueda web](configuration_accounts.md#optional-web-search-for-new-assets). |
| `LIBREFOLIO_SMTP_PASSWORD` | `LIBREFOLIO_SMTP_PASSWORD_FILE` | La contraseña del servidor SMTP que envía los correos de LibreFolio: [Correo electrónico](email.md). |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | El token del enlace de configuración del administrador inicial: [El administrador inicial](configuration_accounts.md#initial-admin). |

Un plugin puede tener secretos propios, como la clave de API de una fuente de datos de pago: [Configuración de los plugins](#plugin-settings).

### 📄 Secretos en archivos {: #secret-files }

Añade `_FILE` al nombre del secreto y proporciona la ruta de un archivo que lo contenga, por ejemplo `/run/secrets/jwt_secret`. Así entregan sus secretos Docker y Kubernetes: el secreto queda fuera de `.env` y fuera del entorno del contenedor.

Reglas del archivo:

- El secreto es el texto del archivo, sin los saltos de línea del final y sin la marca de orden de bytes que algunos editores de Windows ponen al principio. Cualquier otro espacio cuenta, también al principio y al final.
- Una ruta relativa parte de la carpeta del proyecto.
- Si un secreto o su variable `_FILE` están vacíos o contienen solo espacios, se consideran no definidos: un espacio suelto nunca se usa como clave.
- Define una de las dos. Si ambas están definidas, prevalece la variable en sí, se ignora el archivo y el registro de inicio muestra una [advertencia](configuration_security.md#startup-checks).
- `.env` funciona tanto con `./dev.py` como con Docker Compose (`env_file: .env`): ambos ponen sus valores en el entorno, donde los lee LibreFolio.

Si el archivo no proporciona el secreto:

| Variable | Cuándo se lee | Si el archivo no proporciona el secreto |
| --- | --- | --- |
| `JWT_SECRET_FILE`, `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | al inicio | **El servidor se detiene al inicio.** El error indica el nombre de la variable y la ruta, nunca el secreto. Esto cubre un archivo que falta, no se puede leer, está vacío o en blanco (solo espacios y saltos de línea), no es texto UTF-8 o es mayor de 64 KiB. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | solo cuando una búsqueda usa el motor `apikey` | El servidor no se detiene: la búsqueda continúa sin la búsqueda web, con una advertencia en el registro (`web_link_finder: …; disabling`); la búsqueda propia de los proveedores sigue funcionando. |
| `LIBREFOLIO_SMTP_PASSWORD_FILE` | solo cuando `LIBREFOLIO_SMTP_HOST` está definido | El servidor no se detiene: el correo electrónico permanece desactivado, con un error en el registro (`Email configuration cannot be used: email stays off`). |

??? example "🐳 Un secreto de Docker con Docker Compose"

    1. **Desde un terminal, en la carpeta de `docker-compose.yml`**, guarda una nueva clave en un archivo:

        ```bash
        python3 -c "import secrets; print(secrets.token_urlsafe(64))" > jwt_secret.txt
        ```

        Obtienes `jwt_secret.txt` junto a `docker-compose.yml`.

    2. **Desde un terminal**, haz que el usuario de la imagen pueda leer el archivo, `1000:1000` para la oficial ([Docker avanzado](docker_advanced.md)):

        ```bash
        sudo chown 1000:1000 jwt_secret.txt
        sudo chmod 600 jwt_secret.txt
        ```

        Compose monta el archivo en el contenedor tal como está en el host, incluidos el propietario y los permisos: si el usuario de la imagen no puede leerlo, el servidor se detiene al inicio con el mensaje `cannot be read` referido al archivo.

    3. **En `docker-compose.yml`**, añade las líneas marcadas y deja el resto del servicio tal como está:

        ```yaml
        services:
          librefolio:
            environment:
              - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker
              - HOST=0.0.0.0
              - JWT_SECRET_FILE=/run/secrets/jwt_secret  # added
            secrets:                                     # added
              - jwt_secret                               # added
        secrets:                                         # added
          jwt_secret:                                    # added
            file: ./jwt_secret.txt                       # added
        ```

    4. **En `.env`**, si alguna línea da un valor a `JWT_SECRET`, elimínala: prevalecería sobre el archivo. Una línea `JWT_SECRET=` vacía no hace daño.

    5. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

    Los archivos de `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` y `LIBREFOLIO_SMTP_PASSWORD_FILE` se montan de la misma manera; qué hace cada variable cuando el archivo no proporciona el secreto: la tabla de [Secretos en archivos](#secret-files).

### 🗝️ La clave de instancia {: #instance-key }

Un secreto por instalación: LibreFolio deriva de él sus propias claves de cifrado. No hay nada que configurar. LibreFolio usa la primera clave que encuentra:

1. `LIBREFOLIO_INSTANCE_KEY`, la clave en sí;
2. `LIBREFOLIO_INSTANCE_KEY_FILE`, un archivo que la contiene, como un secreto de Docker;
3. `secrets/instance.key` en el directorio de datos, que LibreFolio crea la primera vez que la necesita: 43 caracteres aleatorios, en una carpeta y un archivo que solo el usuario que ejecuta LibreFolio puede abrir (`0700` y `0600`).

**Para proporcionar una clave propia**, por ejemplo en la nube, desde el entorno o desde un secreto de Docker en lugar del directorio de datos. Cada instancia tiene su propia clave: nunca compartas una clave entre varias instancias.

1. **Desde un terminal**, genera la clave:

    ```bash
    python3 -c "import secrets; print(secrets.token_urlsafe(32))"
    ```

    Obtienes una clave aleatoria de al menos 32 caracteres, el mínimo. Nunca uses una frase de contraseña: las claves que LibreFolio deriva de ella son solo tan fuertes como la frase de contraseña. Si LibreFolio ya ha creado `secrets/instance.key`, no generes nada: usa su contenido como valor, porque definir `LIBREFOLIO_INSTANCE_KEY` cuando `secrets/instance.key` ya existe cambia la clave.

2. **En `.env` o en el entorno del contenedor**, define la clave, o guárdala en un archivo y proporciona la ruta, como en el [ejemplo de Docker](#secret-files):

    ```env
    LIBREFOLIO_INSTANCE_KEY=<key>
    # or
    LIBREFOLIO_INSTANCE_KEY_FILE=/run/secrets/instance_key
    ```

3. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

!!! warning "🔑 Nunca cambies ni elimines la clave una vez en uso"

    Solo la misma clave puede volver a leer lo que se cifró con ella.

    - Haz una copia de seguridad de `secrets/` junto con el resto del directorio de datos y mantén las copias con la misma privacidad que la base de datos: [Copia de seguridad](filesystem.md#backup).
    - Una vez que existe la clave, LibreFolio no puede distinguir un `instance.key` perdido de un primer uso: crea una clave nueva y lo que cifró la antigua ya no se puede leer. Cuando restaures los datos, vuelve a poner `secrets/` junto con ellos antes de iniciar LibreFolio de nuevo. Nunca inicies LibreFolio con datos restaurados sin su `secrets/`.
    - Si LibreFolio ya ha creado una clave nueva: detenlo, pon tu copia de `instance.key` en lugar de la nueva e inícialo de nuevo, antes de que alguien vuelva a introducir un [secreto de plugin](#plugin-secrets): un secreto introducido con la clave nueva quedaría ilegible una vez que vuelva la antigua.
    - `instance.key` presente pero dañado o inaccesible: LibreFolio registra un error y nunca lo reemplaza. Qué hacer: [Comprobaciones de inicio](configuration_security.md#startup-checks).

### 🔏 La comprobación de la clave {: #instance-key-check }

Junto a la clave, LibreFolio guarda un **valor de comprobación**: `secrets/instance.key.check` en el directorio de datos (carpeta `0700`, archivo `0600`), una huella corta de la clave a partir de la cual no se puede deducir la clave. En cada inicio compara la huella de la clave que tiene ahora con la almacenada: difieren cuando se inicia con **una clave distinta de aquella con la que se escribieron los datos** (una máquina que recibió la clave equivocada, un archivo de clave reemplazado por uno nuevo).

- **El primer inicio** escribe el archivo. No lo escribe si ya existen secretos de plugin guardados y la clave actual no lee ninguno: tomaría la clave equivocada por la correcta. Entonces la comprobación indica que la clave no coincide hasta que vuelvas a poner la correcta.
- **Con una clave que no coincide**: un error en el registro al inicio, y la pestaña **Seguridad** de Configuración › Administración lo indica (la comprobación es `platform.instance_key_check`). **La instancia sigue dando servicio**: tus datos no dependen de esta clave, solo lo hacen los secretos de plugin guardados.

**La solución es la clave correcta.**

1. **En `.env` o en el entorno del contenedor** (`LIBREFOLIO_INSTANCE_KEY` o su `_FILE`), o **en el directorio de datos** (`secrets/instance.key`), vuelve a poner la clave con la que se escribieron los datos.
2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`. La siguiente respuesta es `ok`, sin nada más que hacer.

**Para cambiar realmente la clave**, por ejemplo cuando decides que los secretos antiguos se han perdido y se vuelven a introducir los secretos de plugin:

1. **En `.env` o en el entorno del contenedor**, añade, **solo para un inicio**:

    ```env
    LIBREFOLIO_INSTANCE_KEY_ACCEPT=1
    ```

    Valores: `1` o `0`, `true` o `false`, `yes` o `no`, `on` o `off`; cualquier otro valor detiene el inicio, indicando el nombre de la variable.

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`. Ese inicio reemplaza el valor de comprobación almacenado por el de la clave que tiene y registra una advertencia.

3. **Elimina la variable y vuelve a reiniciar.** Mientras esté definida, cada inicio acepta cualquier clave que tenga y la protección no hace nada; la advertencia se registra en cada inicio, a modo de recordatorio.

!!! note "📏 Lo que la comprobación no puede ver"

    - Sin un valor de comprobación almacenado y sin ningún secreto de plugin guardado no hay nada que comparar: la respuesta es `ok`. El primer inicio de una instancia cuya clave ya era incorrecta no se puede detectar; a partir de entonces, el valor almacenado la protege.
    - Si los datos vuelven sin su carpeta `secrets/`, el valor se vuelve a escribir en el siguiente inicio; mientras falte, deciden los secretos de plugin.
    - Un valor de comprobación que no se puede leer (un permiso, un archivo dañado) nunca detiene el inicio: la respuesta es `ok` y el registro muestra una advertencia, una sola vez.

---

## 🧩 Configuración de los plugins {: #plugin-settings }

Un plugin puede solicitar su propia configuración: la clave de API de una fuente de datos de pago, una región, una preferencia. Varios de los plugins incluidos con LibreFolio tienen configuraciones. Algunas son preferencias personales, como la preferencia de búsqueda de justETF y Borsa Italiana. Otras son para toda la instancia y un administrador debe definirlas: los proveedores de tipos de cambio Banxico (el token de API) y BoK (la clave de API de ECOS) no pueden funcionar sin una de ellas, y CoinGecko acepta una clave de API compartida y un intervalo de actualización de precios. Dos tipos:

| Tipo | Quién la guarda | Quién la lee | Desde una variable de entorno |
| --- | --- | --- | --- |
| **Para toda la instancia** | solo un administrador | cada usuario lee un valor no secreto; de una configuración secreta, como una clave de API, solo sabe si está definida | sí: [Las variables](#plugin-variables) |
| **Personal** | solo ese usuario | solo ese usuario; los administradores nunca la ven | no |

**Dónde cambiarlas**: en **Configuración › Plugins**, una pestaña que tiene cada usuario: las personales, cada usuario las suyas; las de toda la instancia, solo los administradores (los demás usuarios las ven en solo lectura). En el diálogo del activo, **Configurar**, junto al proveedor de precios elegido, abre el mismo formulario solo para ese proveedor. Lo que muestra la pestaña, opción por opción: [Configuración de los plugins](../user/settings/plugins.md) en el manual de usuario.

Los plugins que tienen configuración, con las claves de su configuración, se enumeran mediante `GET /api/v1/settings/plugins` para cualquier usuario que haya iniciado sesión.

### 🏷️ Las variables {: #plugin-variables }

**Dónde**: en `.env` o en el entorno del contenedor, como las demás opciones; solo para configuraciones de toda la instancia. El nombre de la variable:

```text
LIBREFOLIO_PLUGIN_<KIND>_<PLUGIN CODE>_<SETTING KEY>
```

- `<KIND>` es la familia del plugin: `ASSET` para un proveedor de precios, `FX` para un proveedor de tipos de cambio, `BRIM` para un plugin de importación de bróker, `ENRICHER` para un enriquecedor. Solo las configuraciones para toda la instancia tienen variable, así que una familia que solo tiene configuraciones personales (una herramienta) no tiene ninguna. Un *grupo compartido* de configuraciones, leído por más de un plugin, usa `GROUP` como tipo y el nombre del grupo como código: la clave de CoinGecko, compartida por el proveedor de precios y el enriquecedor, es `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`.
- Todo en mayúsculas; cada carácter que no sea una letra o un dígito se convierte en `_`. La configuración `api_key` del proveedor de precios `my_provider`:

    ```env
    LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_API_KEY=<value>
    ```

- Cada variable también tiene una forma `_FILE`: la ruta de un archivo que contiene el valor, como un secreto de Docker, que se lee como en [Secretos en archivos](#secret-files). Un archivo que no se puede leer nunca detiene el servidor: consulta [más abajo](#plugin-variable-lock).
- Para una configuración secreta, un plugin también puede aceptar la variable que leía antes de tener configuración, para que una instalación existente siga funcionando. Si ambas están definidas, prevalece el nombre indicado arriba.

Después, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

### 🔒 Una variable bloquea la configuración {: #plugin-variable-lock }

Mientras su variable esté definida, una configuración toma su valor de ahí y nadie puede cambiarla desde dentro de LibreFolio: se rechaza el guardado (`LOCKED_BY_ENV`), y un valor guardado antes se ignora hasta que elimines la variable y reinicies. **Configuración › Plugins** muestra la configuración en solo lectura; una configuración secreta, solo como *Definida*: *Definida por la variable del servidor* y el nombre de la variable para los administradores, *Definida por el servidor* para los demás usuarios.

**Un valor incorrecto**, uno que la configuración no acepta, o un `_FILE` que no se puede leer, sigue bloqueando la configuración, y entonces el plugin no queda configurado: LibreFolio rechaza todas las solicitudes dirigidas a él, incluso cuando la configuración es opcional, hasta que corrijas la variable. Nunca recurre al valor guardado ni al valor predeterminado del plugin.

- En el registro, una advertencia una vez por proceso del servidor: `Plugin setting variable invalid: the plugin is not configured until it is fixed`, con la variable y el motivo, nunca el valor.
- En **Configuración › Plugins**, la insignia del plugin muestra **Para configurar** y la configuración indica que su variable no es válida.

Corrige el valor **en `.env` o en el entorno del contenedor** y, después, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

### 🔐 Secretos guardados y la clave de instancia {: #plugin-secrets }

Una configuración guardada dentro de LibreFolio se conserva en la base de datos. Una configuración secreta se cifra primero (AES-256-GCM) con una clave derivada de la [clave de instancia](#instance-key), y nunca se vuelve a mostrar, ni siquiera a quien la guardó: **Configuración › Plugins** solo indica si está definida, *Definida el* y la fecha en que se guardó. Un valor proporcionado por una variable, sea secreto o no, nunca se guarda en la base de datos.

**Si la clave de instancia cambia**, los secretos guardados ya no se pueden leer. LibreFolio los conserva, los informa como ilegibles y nunca usa un valor incorrecto. La pestaña lo indica bajo cada uno: *Guardado, pero la clave de esta instancia no puede leerlo. Si un administrador puede volver a poner la clave antigua, eso tiene prioridad; de lo contrario, vuelve a introducirlo.* Desde el primer inicio después del cambio, y en cada inicio hasta que se vuelvan a introducir o vuelva la clave antigua, el registro muestra un error que cuenta los secretos de toda la instancia que no se pueden leer, si hay alguno: [Comprobaciones de inicio](configuration_security.md#startup-checks).

| Situación | Qué hacer |
| --- | --- |
| Aún tienes la clave antigua | Vuelve a ponerla, antes de que alguien introduzca los secretos de nuevo ([La clave de instancia](#instance-key) explica por qué). |
| Ya no la tienes | Vuelve a introducir cada secreto en **Configuración › Plugins**. |
| Quieres llevarlos a otra instalación, que mantiene su propia clave | **Desde un terminal, en esa instalación**, restaura una copia de seguridad con la clave antigua: `backup restore` con `--instance-key-file` los vuelve a cifrar con la clave de esa instalación ([La clave de instancia de otra instalación](cli_backup/instance_key.md#backup-restore-instance-key)). |

**Si `secrets/instance.key` está dañado o es inaccesible**, LibreFolio se inicia de todos modos, con un error de las [comprobaciones de inicio](configuration_security.md#startup-checks); en cambio, una clave que hayas definido tú y que no se pueda usar detiene el inicio. Hasta que lo corrijas:

- todos los secretos guardados se informan como ilegibles, y los plugins funcionan sin ellos: un plugin que necesita uno responde que no está configurado;
- los secretos proporcionados por variables siguen funcionando;
- un secreto nuevo no se puede guardar: la pestaña responde *No se pueden guardar secretos: la clave de esta instancia no se puede usar (consulta las comprobaciones de configuración).*, y no se escribe nada de ese guardado;
- el registro muestra un error más, la primera vez que cada proceso del servidor necesita un secreto guardado: `Plugin secrets unreadable: the instance key cannot be used (see the configuration checks)`.

Corrige el archivo **en el directorio de datos** o restáuralo desde una copia de seguridad: los secretos guardados vuelven. Una clave nueva no los recupera: habría que introducirlos de nuevo.

!!! warning "🗄️ La base de datos y la clave en la misma carpeta"

    La base de datos (`sqlite/app.db`) y la clave de instancia que genera LibreFolio (`secrets/instance.key`) están en el mismo [directorio de datos](filesystem.md): quien obtenga ambas cosas, la carpeta en sí o una copia de ella, puede leer todos los secretos guardados.

    - Mantén privado el directorio de datos y todas sus copias.
    - Mejor aún, proporciona la clave de instancia desde un almacén de secretos, con `LIBREFOLIO_INSTANCE_KEY_FILE` (un secreto de Docker) o `LIBREFOLIO_INSTANCE_KEY`: así LibreFolio nunca la escribe en el directorio de datos. Si `secrets/instance.key` ya existe, usa su contenido como valor ([La clave de instancia](#instance-key)): otra clave haría ilegibles los secretos guardados.

---

## 🔗 Relacionado

- 📄 **[Configuración](configuration.md)** — Crear el archivo `.env`, opciones principales, parámetros definidos por las herramientas, …
- 📄 **[Configuración: comprobaciones y protecciones](configuration_security.md)** — Comprobaciones de inicio, protecciones del navegador, detener el servidor
- 📄 **[Configuración: cuentas y búsqueda de activos](configuration_accounts.md)** — Cuentas y registros, el orden de los proveedores de precios en la búsqueda, opcional: búsqueda web para nuevos activos
