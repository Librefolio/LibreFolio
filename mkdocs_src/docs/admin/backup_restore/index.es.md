# 💾 Copia de seguridad, restauración y traslado de tu instancia

Una copia de seguridad es un único archivo que contiene todo tu LibreFolio: la base de datos y los archivos de todos los usuarios. La creas y la restauras desde la aplicación, en unos pocos clics; la línea de comandos cubre lo que la aplicación no hace, como las copias de seguridad programadas.

!!! tip "🗓️ Haz una antes de cada actualización"

    LibreFolio nunca hace retroceder una base de datos a una versión anterior. Una copia de seguridad hecha antes de una actualización es tu forma de volver a la versión que tenías: consulta [Actualizar LibreFolio](../../user/installation.md#updating).

---

## 🖱️ Inicio rápido: hacer una copia de seguridad desde la aplicación {: #quick-start }

La copia de seguridad es una herramienta de **administrador**: contiene los datos de todos los usuarios, así que solo los administradores ven la pestaña **Copia de seguridad**.

1. Abre **Configuración** y, en el grupo **Administración** de la barra de pestañas, elige **Copia de seguridad**.
2. En **Hacer una copia de seguridad de la instancia**, elige **Sin cifrar** (un `.zip` sin cifrar) o **Segura** (un `.lfbk` cerrado con una contraseña que elijas, escrita dos veces) y luego pulsa **Crear copia de seguridad**.
3. Cuando aparezca **Copia de seguridad lista**, pulsa **Descargar**: el archivo va a tu ordenador. LibreFolio también guarda una copia en el servidor, en **Copias de seguridad en este servidor**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Configuración, Administración, pestaña Copia de seguridad: la tarjeta Hacer una copia de seguridad de la instancia con los tipos Sin cifrar y Segura y el botón Crear copia de seguridad" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Lo que hay que recordar ahora:

- 💽 una copia que se queda en el disco del servidor no es una copia de seguridad real: descárgala y guárdala en otro lugar ([Mantener copias fuera del servidor](off_server.md#keep-copies));
- 🔑 la contraseña de una copia de seguridad segura no se puede recuperar: guárdala aparte del archivo;
- 🗓️ haz una antes de cada actualización.

---

## ⬇️ 1. Hacer una copia de seguridad {: #create }

Dos formas producen el mismo archivo. LibreFolio sigue funcionando durante la copia de seguridad; solo se ejecuta una copia a la vez, sea quien sea que la haya iniciado.

| Dónde | Qué obtienes | Página |
| --- | --- | --- |
| **Configuración › Administración › Copia de seguridad**, en la aplicación (administradores) | El archivo descargado en tu ordenador y una copia conservada en el servidor | [Copia de seguridad desde la aplicación](create_app.md#settings-backup) |
| **Terminal en el servidor**: `backup create` | El archivo en el servidor, o donde indiques con `--output` | [Copia de seguridad desde la línea de comandos](create_cli.md#command-line) |

- 🔐 Desde ambas, la copia de seguridad puede ser [segura](secure.md#secure): el mismo zip, cifrado con una contraseña que elijas.
- 🔏 Solo desde la línea de comandos puede ser [sellada](../backup_sealed.md#sealed): solo una clave privada tuya la abre, para copias de seguridad hechas sin nadie delante del teclado.

---

## 🔎 2. Comprobar una copia de seguridad {: #check-step }

Dos comandos comprueban un archivo y no cambian nada: `backup inspect` dice si está íntegro, `backup restore --dry-run` si esta instalación puede restaurarlo. Comprueba de vez en cuando las copias que conserves, y un archivo antes de un traslado: [Comprobar una copia de seguridad](check.md#check).

---

## ♻️ 3. Restaurar en esta instalación {: #restore }

Una restauración sustituye los datos de la instalación por los del archivo: base de datos y archivos, de todos los usuarios. Ambas formas comprueban primero el archivo sobre una copia y no cambian nada hasta que confirmes; el siguiente inicio de LibreFolio aplica la restauración.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-card" alt="La tarjeta Restaurar un archivo de Configuración › Administración › Copia de seguridad, antes de elegir un archivo"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Dónde | Quién | Después de confirmar | Página |
| --- | --- | --- | --- |
| **Configuración › Administración › Copia de seguridad**, en la aplicación | Administradores | LibreFolio se reinicia de inmediato, y ese inicio la aplica | [Restaurar desde la aplicación](restore_app.md#restore-settings) |
| **Terminal en el servidor**: `backup restore` | Quien tenga acceso al servidor | Tú lo reinicias cuando te convenga | [Restaurar desde la línea de comandos](restore_cli.md#restore-command) |

En una instancia que alguien aloja para ti, la línea de comandos está en su servidor: usa Configuración › Administración › Copia de seguridad o pídeles que lo hagan.

- 📏 Archivos más grandes de lo que acepta la instalación: [Límites de tamaño de una restauración](restore_limits.md#restore-upload-limit).
- 🔄 Qué hace el inicio tras la confirmación y quién vuelve a iniciar LibreFolio: [El inicio tras una restauración](next_start.md#next-start).
- 🩺 La base de datos de esta instalación está dañada: [Una base de datos dañada](damaged_database.md#damaged-database).
- 🏠 Trasladarse a otra instalación y qué significa cada rechazo: [Traslado y solución de problemas](../backup_moving.md).

---

## 🗃️ Conservar copias de seguridad {: #keep }

Las copias de seguridad hechas desde la aplicación o la línea de comandos se quedan en el servidor, listadas en **Archivos › Copias de seguridad**, hasta que las elimines o la limpieza las borre.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Archivos, pestaña Copias de seguridad: las copias de seguridad conservadas en el servidor con su fecha, origen, tipo y tamaño, y los botones Descargar y Eliminar" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🗃️ Las copias que conserva el servidor y la limpieza que elimina las antiguas: [Copias de seguridad conservadas en el servidor](kept.md#kept-backups).
- 📊 Cuánto espacio ocupan y el límite que puedes fijar: [Espacio usado](space.md#space-used).
- 🗄️ Copias en otro disco, un NAS o fuera de las instalaciones, también con restic: [Mantener copias fuera del servidor](off_server.md#keep-copies).

---

## 📦 Qué contiene una copia de seguridad {: #contents }

El archivo es un zip con la estructura del [directorio de datos](../filesystem.md): descomprimido en un directorio de datos vacío, vuelve a ser tu instancia.

Una [copia de seguridad segura](secure.md#secure) es el mismo zip, cifrado con una contraseña, en un archivo `.lfbk`. Una [copia de seguridad sellada](../backup_sealed.md#sealed) es una copia de seguridad segura cuya contraseña solo se descifra con una clave privada tuya; se guarda en un `.tar`.

| En el archivo | Qué es |
| --- | --- |
| `sqlite/app.db` | La base de datos: usuarios, brókers, transacciones, activos, precios, tipos de cambio y ajustes. Una copia coherente, tomada mientras LibreFolio sigue en funcionamiento |
| `custom-uploads/` | Los archivos subidos en la aplicación |
| `broker_reports/` | Los informes del bróker |
| `scenario_catalog/` | Tus escenarios de estrés, si has añadido alguno |
| `secrets/instance.key` | Solo en una [copia de seguridad segura](secure.md#secure), y solo si LibreFolio generó la clave de instancia ([La clave de instancia](instance_key.md#instance-key)) |
| `manifest.json` | La descripción del archivo: versión de LibreFolio y fecha de creación, revisión de migración de la base de datos, filas por tabla, totales de control del libro mayor (el efectivo de cada bróker por divisa y la cantidad de cada posición), tamaño y suma de comprobación SHA-256 de cada archivo, y si el archivo incluye la clave de instancia |

Nunca en el archivo:

- 🔑 `secrets/`, aparte de la clave generada de una copia de seguridad segura: nunca una clave que hayas establecido tú con `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`;
- 📝 `logs/` y `scheduler_state.json` (la última ejecución de las sincronizaciones programadas);
- 💾 `backups/`, donde LibreFolio [guarda las copias de seguridad que crea](kept.md#kept-backups), `.restore/`, que guarda el estado de una restauración, y `.sqlite-tmp/`, los archivos temporales de SQLite;
- ⚙️ la configuración: `.env` y las variables de entorno, incluidos los ajustes de [correo electrónico](../email/index.md).

### 🧭 Qué hay que tener en cuenta {: #what-follows }

- 🔒 **Mantenla privada.** Un archivo sin cifrar contiene los datos de todos los usuarios, no cifrados: guárdalo, junto con todas sus copias, con la misma privacidad que el servidor. Uno [seguro](secure.md#secure) solo se abre con su contraseña: mantén la contraseña aparte del archivo.
- ⚙️ **Lleva tu configuración contigo.** Guarda una copia de tu `.env` junto con los archivos: en otra instalación, vuelve a establecer las opciones que necesites, incluidas las de correo electrónico ([Dónde vive la configuración](../email/index.md#where-it-lives)).
- 🏠 **Cualquier instalación puede aceptarla**, desde Configuración o desde la línea de comandos, si ejecuta la misma versión de LibreFolio o una más reciente, sea quien sea que haya creado el archivo.
- 🗝️ **Los secretos guardados necesitan la clave de instancia.** Las claves de API de los proveedores de datos guardadas en la aplicación solo se abren con la clave que las cifró: [La clave de instancia](instance_key.md#instance-key).

---

## 🔗 Relacionado

- 🛠️ **[Herramientas de administración de la CLI: copias de seguridad](../cli_backup/index.md)** — todas las opciones y mensajes de `backup create`, `inspect`, `restore`, `decrypt` y `pending`
- 📂 **[Estructura del sistema de archivos](../filesystem.md)** — El directorio de datos, `secrets/` y una copia hecha a mano
- 🐳 **[Instalación con Docker](../../user/installation.md)** — Instalar LibreFolio y actualizarlo
- 📝 **[Variables de entorno](../configuration/index.md)** — «La clave de instancia» y todas las opciones de `.env`
- 🧑‍💻 Para desarrolladores: **[Restaurar una copia de seguridad](../../developer/architecture/security/backup-restore.md#backup-restore)** — La copia de seguridad previa, el diario, la reversión y el reinicio
- 🧑‍💻 Para desarrolladores: **[Copias de seguridad seguras (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups)** — El sobre, la contraseña y la clave de instancia que incluye una copia de seguridad segura
- 🧑‍💻 Para desarrolladores: **[Copias de seguridad selladas (`.tar`)](../../developer/architecture/security/sealed-backups.md#sealed-backups)** — Los tres miembros, age mediante `pyrage` y el lector estricto
