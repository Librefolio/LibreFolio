# 💾 Copia de seguridad, restauración y traslado de tu instancia

Una copia de seguridad es un único archivo que contiene todo tu LibreFolio: la base de datos y los archivos de todos los usuarios. Es un zip sin cifrar o, para una [copia de seguridad segura](secure.md#secure), un `.lfbk` cifrado con una contraseña que elijas.

**La creas desde la aplicación, en unos pocos clics, y también la restauras desde la aplicación**: no hace falta un terminal. La línea de comandos está para los casos que la aplicación no cubre, como las copias de seguridad programadas.

Aquí encontrarás:

- el [inicio rápido desde la aplicación](#quick-start), con los botones que hay que pulsar;
- [qué contiene el archivo](#contents) y [qué hay que tener en cuenta](#what-follows);
- cómo [crear una](#create), desde la aplicación o desde la línea de comandos, y cómo [mantener copias fuera del servidor](off_server.md#keep-copies);
- cómo [comprobarla](check.md#check) y cómo [restaurarla](#restore), desde la aplicación o desde la línea de comandos.

Todas las opciones y mensajes de los comandos: [Herramientas de administración de la CLI: copias de seguridad](../cli_backup/index.md#backup).

!!! tip "🗓️ Haz una antes de cada actualización"

    LibreFolio nunca hace retroceder una base de datos a una versión anterior. Una copia de seguridad hecha antes de una actualización es tu forma de volver a la versión que tenías: consulta [Actualizar LibreFolio](../../user/installation.md#updating).

!!! info "📚 Esta guía está en varias páginas"

    Además de esta página: [Copias de seguridad: copias selladas](../backup_sealed.md), [Copias de seguridad: traslado y solución de problemas](../backup_moving.md).

## 🖱️ Inicio rápido: hacer una copia de seguridad desde la aplicación {: #quick-start }

La copia de seguridad es una herramienta de **administrador**: contiene los datos de todos los usuarios, así que solo los administradores ven la pestaña **Copia de seguridad**. En tres pasos:

1. Abre **Configuración** y, en el grupo **Administración** de la barra de pestañas, elige **Copia de seguridad**.
2. En **Hacer una copia de seguridad de la instancia**, elige **Sin cifrar** (un `.zip` sin cifrar) o **Segura** (un `.lfbk` cerrado con una contraseña que elijas, escrita dos veces) y luego pulsa **Crear copia de seguridad**.
3. Cuando aparezca **Copia de seguridad lista**, pulsa **Descargar**: el archivo va a tu ordenador. LibreFolio también guarda una copia en el servidor, en **Copias de seguridad en este servidor**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Configuración, Administración, pestaña Copia de seguridad: la tarjeta Hacer una copia de seguridad de la instancia con los tipos Sin cifrar y Segura y el botón Crear copia de seguridad" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La misma lista de copias conservadas en el servidor está en **Archivos › Copias de seguridad**, donde puedes **Descargar** o **Eliminar** cada una:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Archivos, pestaña Copias de seguridad: las copias de seguridad conservadas en el servidor con su fecha, origen, tipo y tamaño, y los botones Descargar y Eliminar" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Todos los detalles a continuación: [qué tipo elegir](secure.md#secure), [dónde se guardan las copias](kept.md#kept-backups) y [cómo restaurar](#restore), todo desde la misma pestaña. Lo que hay que recordar ahora:

- 💽 una copia que se queda en el disco del servidor no es una copia de seguridad real: descárgala y guárdala en otro lugar ([Mantener copias fuera del servidor](off_server.md#keep-copies));
- 🔑 la contraseña de una copia de seguridad segura no se puede recuperar: guárdala aparte del archivo;
- 🗓️ haz una antes de cada actualización.

---

## 📦 Qué contiene una copia de seguridad {: #contents }

El archivo es un zip con la estructura del [directorio de datos](../filesystem.md): descomprimido en un directorio de datos vacío, vuelve a ser tu instancia. Una [copia de seguridad segura](secure.md#secure) es el mismo zip, cifrado con una contraseña, en un archivo `.lfbk`. Una [copia de seguridad sellada](../backup_sealed.md#sealed) es una copia de seguridad segura cuya contraseña solo se descifra con una clave privada tuya; se guarda en un `.tar`.

| En el archivo | Qué es |
| --- | --- |
| `sqlite/app.db` | La base de datos: usuarios, brókers, transacciones, activos, precios, tipos de cambio y ajustes. Una copia coherente, tomada mientras LibreFolio sigue en funcionamiento |
| `custom-uploads/` | Los archivos subidos en la aplicación |
| `broker_reports/` | Los informes del bróker |
| `scenario_catalog/` | Tus escenarios de estrés, si has añadido alguno |
| `secrets/instance.key` | Solo en una [copia de seguridad segura](secure.md#secure), y solo si LibreFolio generó la clave de instancia: la clave que cifra las claves guardadas de los proveedores de datos. Una restauración solo la lee: la instalación que recibe la copia de seguridad conserva la suya |
| `manifest.json` | La descripción del archivo: versión de LibreFolio y fecha de creación, revisión de migración de la base de datos, filas por tabla, totales de control del libro mayor (el efectivo de cada bróker por divisa y la cantidad de cada posición), tamaño y suma de comprobación SHA-256 de cada archivo, y si el archivo incluye la clave de instancia |

Nunca en el archivo:

- 🔑 `secrets/`: una [copia de seguridad segura](secure.md#secure) solo incluye la clave que generó LibreFolio, `secrets/instance.key`, nunca una clave que hayas establecido tú con `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE` («La clave de instancia» en [Variables de entorno](../configuration/index.md));
- 📝 `logs/` y `scheduler_state.json` (la última ejecución de las sincronizaciones programadas);
- 💾 `backups/`, donde LibreFolio [guarda las copias de seguridad que crea](kept.md#kept-backups), y `.restore/`, la carpeta de trabajo de una restauración;
- ⚙️ la configuración: `.env` y las variables de entorno, incluidos los ajustes de [correo electrónico](../email/index.md), que solo existen en el entorno.

### 🧭 Qué hay que tener en cuenta {: #what-follows }

- 🔒 **Mantenla privada.** Un archivo sin cifrar contiene los datos de todos los usuarios, no cifrados: guárdalo, junto con todas sus copias, con la misma privacidad que el servidor. Uno [seguro](secure.md#secure) solo se abre con su contraseña: mantén la contraseña aparte del archivo.
- ⚙️ **Lleva tu configuración contigo.** Guarda una copia de tu `.env` junto con los archivos: en otra instalación, vuelve a establecer las opciones que necesites, incluidas las de correo electrónico ([Dónde vive la configuración](../email/index.md#where-it-lives)).
- 🏠 **Cualquier instalación puede aceptarla**, desde Configuración o desde la línea de comandos, si ejecuta la misma versión de LibreFolio o una más reciente, sea quien sea que haya creado el archivo.

---

## ⬇️ Crear una copia de seguridad {: #create }

Dos formas producen el mismo archivo:

| Dónde | Qué obtienes |
| --- | --- |
| **Configuración › Administración › Copia de seguridad**, en la aplicación (administradores) | El archivo descargado en tu ordenador y una copia [conservada en el servidor](kept.md#kept-backups) |
| **Terminal en el servidor**: `backup create` | El archivo en el servidor, o donde indiques con `--output` |

Desde ambas, la copia de seguridad puede ser [segura](secure.md#secure): el mismo zip, cifrado con una contraseña que elijas. Solo desde la línea de comandos puede ser [sellada](../backup_sealed.md#sealed): cifrada con una contraseña aleatoria que solo abre una clave privada tuya, para copias de seguridad hechas sin nadie delante del teclado.

LibreFolio sigue funcionando durante la copia de seguridad. Solo se ejecuta una copia a la vez, sea quien sea que la haya iniciado.

---

## ♻️ Restaurar en esta instalación {: #restore }

Una restauración sustituye los datos de la instalación por los del archivo: base de datos y archivos, de todos los usuarios. Hay dos formas, que primero comprueban el archivo sobre una copia y no cambian nada hasta que confirmes; el siguiente inicio de LibreFolio aplica la restauración:

| Dónde | Quién | Después de confirmar |
| --- | --- | --- |
| **Configuración › Administración › Copia de seguridad**, en la aplicación | Administradores | LibreFolio se detiene de inmediato, para ese inicio |
| **Terminal en el servidor**: `backup restore` | Quien tenga acceso al servidor | Tú lo reinicias cuando te convenga |

En una instancia que alguien aloja para ti, la línea de comandos está en su servidor: usa Configuración › Administración › Copia de seguridad o pídeles que lo hagan.

---

## 🔗 Relacionado

- 📄 **[Copias de seguridad: copias selladas](../backup_sealed.md)** — Copias de seguridad selladas: una clave en lugar de una contraseña
- 📄 **[Copias de seguridad: traslado y solución de problemas](../backup_moving.md)** — Lleva tu LibreFolio a casa, cuando algo va mal
- 🛠️ **[Herramientas de administración de la CLI: copias de seguridad](../cli_backup/index.md)** — «Hacer una copia de seguridad de la instancia»: todas las opciones y mensajes de `backup create`, `inspect`, `restore`, `decrypt` y `pending`, y «Hacer una copia de seguridad con Docker»
- 📂 **[Estructura del sistema de archivos](../filesystem.md)** — El directorio de datos, `secrets/` y una copia hecha a mano
- 🐳 **[Instalación con Docker](../../user/installation.md)** — Instalar LibreFolio y actualizarlo
- 👥 **[Usuarios e invitaciones](../users/index.md)** — Reactivar o eliminar cuentas y enviar nuevos enlaces
- 📧 **[Correo electrónico](../email/index.md)** — Las variables de correo electrónico, que ningún archivo contiene
- 📝 **[Variables de entorno](../configuration/index.md)** — «La clave de instancia» y todas las opciones de `.env`
- 🧑‍💻 Para desarrolladores: **[Restaurar una copia de seguridad](../../developer/architecture/security/backup-restore.md#backup-restore)** — El intercambio, el diario, la reversión y el reinicio
- 🧑‍💻 Para desarrolladores: **[Copias de seguridad seguras (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups)** — El sobre, la contraseña y la clave de instancia que incluye una copia de seguridad segura
- 🧑‍💻 Para desarrolladores: **[Copias de seguridad selladas (`.tar`)](../../developer/architecture/security/sealed-backups.md#sealed-backups)** — Los tres miembros, age mediante `pyrage` y el lector estricto
