# 🗃️ Copias de seguridad en el servidor {: #kept-backups }

Una copia de seguridad hecha desde la aplicación o desde la línea de comandos permanece en el servidor hasta que la elimines, o hasta que la [limpieza automática](#backup-cleanup) la quite. Los administradores ven la lista en **Configuración › Administración › Copia de seguridad**, en *Copias de seguridad en este servidor*, y la misma lista en **Archivos › Copias**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Archivos, pestaña Copias de seguridad: las copias de seguridad conservadas en el servidor con su fecha, origen, tipo y tamaño, y los botones Descargar y Eliminar" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "💽 Descárgala y guárdala en otro lugar"

    Una copia de seguridad que permanece en el mismo disco que tus datos no es una copia de seguridad real: cuando se pierde el disco, los datos y sus copias de seguridad se pierden juntos. Descarga el archivo y guárdalo en otro disco, un NAS o fuera de las instalaciones ([Copias fuera del servidor](off_server.md#keep-copies)).

---

## 📋 Consulta la lista {: #list }

Cada fila es una copia de seguridad, con **Descargar** y **Eliminar**; **Eliminar** la quita del servidor al instante. Lo que conviene aclarar:

- 🧭 **Hecha desde**: **Aplicación** o **Línea de comandos** (para **Panel de alojamiento**, consulta «Datos de una versión anterior» en [En el disco](#on-disk)).
- 🔐 El tipo: simple, con contraseña ([segura](secure.md#secure)) o [sellada](../backup_sealed.md#sealed).
- 📏 Haz clic en el SHA-256 para copiar la suma de comprobación completa y compárala con la del archivo descargado.
- 📦 **Una vez restaurada**: el espacio que ocupa el contenido sin comprimir, que es lo que necesitará una restauración; pasa el cursor por encima para consultar el espacio correspondiente a la base de datos, los archivos subidos, los informes del bróker y los demás archivos. Una copia de seguridad sin esta cifra muestra «—».
- 🔄 **Actualizar**, en la parte superior de la lista, vuelve a leer la lista: una copia de seguridad creada desde la línea de comandos solo aparece entonces.

---

## 📁 En el disco {: #on-disk }

Cada copia de seguridad tiene su propia carpeta en `backups/` del directorio de datos: el momento de creación (UTC), el origen (aplicación `ui`, línea de comandos `cli`) y un código corto que permite distinguir dos copias de seguridad del mismo segundo. El archivo que hay dentro conserva su nombre habitual, `.zip`, `.lfbk` o `.tar`:

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` contiene una copia de seguridad en curso, una que falló (se elimina al cabo de una hora) y una copia de seguridad solicitada por el panel de alojamiento. El panel descarga su copia de seguridad y la elimina; la que no haya eliminado se elimina aproximadamente una hora después de que haya terminado.

La copia de seguridad de un panel de alojamiento nunca aparece en esta lista, y la limpieza automática nunca la tiene en cuenta. Las copias de seguridad de la línea de comandos permanecen en el mismo lugar: [Dónde se guardan las copias de seguridad](../cli_backup/create.md#backup-kept).

??? info "Datos de una versión anterior"

    En una instancia gestionada por un proveedor de alojamiento, una copia de seguridad del panel de alojamiento conservada por una versión anterior muestra **Panel de alojamiento** en **Hecha desde**, y su carpeta tiene el origen `panel`.

    Los archivos sueltos `librefolio-backup-*.zip` en `backups/`, dejados por una versión anterior, no están en la lista y LibreFolio nunca los elimina: bórralos tú mismo cuando ya no los necesites.

---

## 🧹 Limpieza automática {: #backup-cleanup }

**En el panel cerrado de Limpieza automática**, en la sección **Copias de seguridad en este servidor**, estableces dos límites, ambos opcionales:

| Límite | Qué hace | Desactivado |
| --- | --- | --- |
| **Límite de espacio total (MB)** | Cuando las copias de seguridad conservadas pesan más, se eliminan las más antiguas hasta que el resto quepa | `0` |
| **Conservar las copias (días)** | Se eliminan las copias de seguridad más antiguas | `0` |

- 🛡️ **La copia de seguridad más reciente siempre se conserva**, independientemente de lo que digan los límites.
- ⏰ La limpieza se ejecuta después de cada copia de seguridad y al iniciar LibreFolio, como máximo una vez por hora: un cambio guardado se aplica en el plazo de una hora.
- 🏠 **Autoalojado:** ambos límites están desactivados hasta que los establezcas.
- 🔍 Solo se limpian las copias de seguridad de la lista: nunca los archivos sueltos en `backups/`, una copia de seguridad en curso, una fallida ni la copia de seguridad de un panel de alojamiento, que se elimina por sí sola aproximadamente una hora después de haber terminado. Las copias de seguridad de la línea de comandos siguen los mismos límites.

!!! example "Un límite de 7 días"

    Haces una copia de seguridad cada noche y estableces **Conservar las copias (días)** en *7*. Después de la siguiente copia de seguridad, se eliminan las que tengan más de siete días; si las copias de seguridad se detienen durante un mes, la última se conserva.
