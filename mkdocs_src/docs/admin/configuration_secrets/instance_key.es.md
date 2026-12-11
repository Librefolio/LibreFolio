# 🗝️ La clave de instancia {: #instance-key }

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

2. **En `.env` o en el entorno del contenedor**, define la clave, o guárdala en un archivo y proporciona la ruta, como en el [ejemplo de Docker](secrets.md#secret-files):

    ```env
    LIBREFOLIO_INSTANCE_KEY=<key>
    # or
    LIBREFOLIO_INSTANCE_KEY_FILE=/run/secrets/instance_key
    ```

3. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

!!! warning "🔑 Nunca cambies ni elimines la clave una vez en uso"

    Solo la misma clave puede volver a leer lo que se cifró con ella.

    - Haz una copia de seguridad de `secrets/` junto con el resto del directorio de datos y mantén las copias con la misma privacidad que la base de datos: [Copia de seguridad](../filesystem.md#backup).
    - Una vez que existe la clave, LibreFolio no puede distinguir un `instance.key` perdido de un primer uso: crea una clave nueva y lo que cifró la antigua ya no se puede leer. Cuando restaures los datos, vuelve a poner `secrets/` junto con ellos antes de iniciar LibreFolio de nuevo. Nunca inicies LibreFolio con datos restaurados sin su `secrets/`.
    - Si LibreFolio ya ha creado una clave nueva: detenlo, pon tu copia de `instance.key` en lugar de la nueva e inícialo de nuevo, antes de que alguien vuelva a introducir un [secreto de plugin](plugin_settings.md#plugin-secrets): un secreto introducido con la clave nueva quedaría ilegible una vez que vuelva la antigua.
    - `instance.key` presente pero dañado o inaccesible: LibreFolio registra un error y nunca lo reemplaza. Qué hacer: [Comprobaciones de inicio](../configuration_security/startup_checks.md#startup-checks).

---

## 🔏 La comprobación de la clave {: #instance-key-check }

Junto a la clave, LibreFolio guarda un **valor de comprobación**: `secrets/instance.key.check` en el directorio de datos (carpeta `0700`, archivo `0600`), una huella corta de la clave a partir de la cual no se puede deducir la clave.

En cada inicio compara la huella de la clave que tiene ahora con la almacenada: difieren cuando se inicia con **una clave distinta de aquella con la que se escribieron los datos** (una máquina que recibió la clave equivocada, un archivo de clave reemplazado por uno nuevo).

```mermaid
flowchart TD
    S([LibreFolio arranca]) --> A{¿LIBREFOLIO_INSTANCE_KEY_ACCEPT definida?}
    A -- sí --> R[Valor de comprobación sustituido,<br>advertencia en el registro]
    A -- no --> F{¿Valor de comprobación almacenado?}
    F -- sí --> M{¿Misma huella?}
    M -- sí --> OK[ok]
    M -- no --> E[Error en el registro,<br>la pestaña Seguridad lo indica]
    F -- no --> P{¿Secretos de plugins guardados,<br>y la clave no lee ninguno?}
    P -- sí --> E
    P -- no --> W[Valor de comprobación escrito]
```

Una vez almacenado un valor de comprobación, solo `LIBREFOLIO_INSTANCE_KEY_ACCEPT` lo sustituye: sin ella, una clave distinta solo se notifica.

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
