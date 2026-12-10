# 🗃️ Copias de seguridad conservadas en el servidor {: #kept-backups }

Una copia de seguridad creada desde la aplicación o la línea de comandos permanece en el servidor hasta que la elimines tú o hasta que la [limpieza automática](#backup-cleanup) la borre. Cada una tiene su propia carpeta en `backups/` del directorio de datos: momento de creación (UTC), origen (`ui` aplicación, `cli` línea de comandos, `panel` panel de alojamiento) y un código corto que distingue dos copias de seguridad del mismo segundo. El archivo de dentro conserva su nombre habitual, `.zip`, `.lfbk` o `.tar`:

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` solo contiene una copia de seguridad en curso o una que falló, eliminada después de una hora.

**Dónde verlas**: en **Configuración › Administración › Copia de seguridad**, bajo *Copias de seguridad en este servidor*, o en **Archivos › Copias de seguridad**, la misma lista; solo para administradores. **Actualizar**, en la parte superior de la lista, vuelve a leerla: una copia de seguridad creada desde la línea de comandos solo aparece entonces. Para cada copia de seguridad:

- 📅 fecha y hora de creación, y origen (**Hecha desde**): **Aplicación**, **Línea de comandos** o, en una instancia gestionada por un proveedor de alojamiento, **Panel de alojamiento**;
- 🔐 tipo: sin cifrar, con contraseña ([segura](secure.md#secure)) o [sellada](../backup_sealed.md#sealed);
- 📏 tamaño y SHA-256: haz clic para copiar la suma de comprobación completa y compararla con la del archivo descargado;
- 📦 **Una vez restaurada**: el espacio que ocupan sus contenidos una vez restaurados, sin comprimir, que es lo que ocupará una restauración; pasa el puntero por encima para ver sus partes: la base de datos, los archivos subidos, los informes del bróker y los demás archivos. Una copia de seguridad sin este dato muestra «—»;
- ⬇️ **Descargar** y 🗑️ **Eliminar**, que borra la copia de seguridad del servidor de inmediato.

!!! warning "💽 Descárgala y guárdala en otro lugar"

    Una copia de seguridad que se queda en el mismo disco que tus datos no es una copia de seguridad real: cuando se pierde el disco, los datos y sus copias se van juntos. Descarga el archivo y guárdalo en otro disco, un NAS o fuera de las instalaciones ([Mantener copias fuera del servidor](off_server.md#keep-copies)).

??? info "Datos de una versión anterior"

    Los archivos sueltos `librefolio-backup-*.zip` en `backups/`, dejados por una versión anterior, no aparecen en la lista y LibreFolio nunca los elimina: bórralos tú mismo cuando ya no los necesites.

## 🧹 Limpieza automática {: #backup-cleanup }

**En el panel cerrado Limpieza automática**, en la sección **Copias de seguridad en este servidor** de **Configuración › Administración › Copia de seguridad** o de **Archivos › Copias de seguridad**, estableces dos límites, ambos opcionales:

| Límite | Qué hace | Desactivado |
| --- | --- | --- |
| **Límite de espacio total (MB)** | Cuando las copias conservadas pesan más, se eliminan las más antiguas hasta que el resto quepa | `0` |
| **Conservar las copias (días)** | Se elimina una copia de seguridad más antigua | `0` |

- 🛡️ **La última copia de seguridad siempre se conserva**, digan lo que digan los límites.
- ⏰ La limpieza se ejecuta después de cada copia de seguridad y cuando LibreFolio se inicia, como máximo una vez por hora: un cambio guardado se aplica en el plazo de una hora.
- 🏠 **Autoalojado:** ambos límites están desactivados hasta que los establezcas.
- 🔍 Solo se limpian las copias de seguridad de la lista: nunca los archivos sueltos antiguos de `backups/`, una copia en curso o una que falló.
- ⌨️ Las copias de seguridad de la línea de comandos se quedan en el mismo lugar y siguen los mismos límites: [Dónde se guardan las copias de seguridad](../cli_backup/create.md#backup-kept).
