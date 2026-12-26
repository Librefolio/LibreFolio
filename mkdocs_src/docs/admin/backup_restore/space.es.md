# 📊 La barra de espacio ocupado {: #space-used }

**En Archivos**, encima de las pestañas, los administradores ven la barra **Espacio ocupado**: cuánto espacio ocupa tu instancia, parte por parte. Se actualiza con **Actualizar** y cada vez que cambia la lista de copias de seguridad conservadas. Normalmente son las copias de seguridad las que crecen: obsérvalas aquí.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="storage-bar" alt="Página Archivos: la barra Espacio ocupado dividida en base de datos, archivos subidos, informes de brókeres y copias de seguridad, con su leyenda" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧩 Qué cuenta cada parte {: #parts }

| Parte | Qué cuenta |
| --- | --- |
| **Base de datos** | La base de datos y los archivos que guarda junto a ella |
| **Archivos subidos** | Los archivos subidos en la aplicación, como los de la página **Archivos** |
| **Informes de brókeres** | Los extractos subidos para importar transacciones |
| **Copias de seguridad** | Todo en `backups/`: las [copias de seguridad conservadas en el servidor](kept.md#kept-backups) y el estado de las últimas copias |
| **Restauración en curso** | Una [restauración](index.md#restore) aún no terminada o abandonada: el informe de su comprobación y, mientras el inicio la aplica, una carpeta copiada desde otro disco |
| **Otros archivos de LibreFolio** | El resto del directorio de datos: registros, estado y similares |

Una copia de seguridad en construcción, la de un panel de alojamiento, un archivo subido para una restauración y su copia descomprimida están en la [carpeta de trabajo](../filesystem.md#work-folder), fuera del directorio de datos: la barra no los cuenta. La copia de seguridad previa que una restauración hace al empezar está en **Copias de seguridad** hasta que la restauración se resuelve.

Contra qué se dibuja la barra:

| Situación | La barra | La línea que hay debajo |
| --- | --- | --- |
| 💽 **Sin límite** (predeterminado en instancias autoalojadas) | Todo el disco de los datos: las partes de LibreFolio coloreadas, **Otros en el disco** en gris y **Libre** vacío | Cuánto usa LibreFolio del disco |
| 📏 **Con un límite** | El límite, rellenado hasta donde llegan los datos | *usado del límite* |
| 📁 **Sin límite y disco desconocido** (LibreFolio no puede consultarlo) | Solo la carpeta de LibreFolio, dividida en sus partes, sin espacio libre | — |

---

## 📏 Establecer un límite {: #storage-limit }

1. En **Archivos**, abre **Avanzado**, el panel cerrado que hay bajo la barra.
2. Escribe **Espacio total de LibreFolio (MB)**: un número entero de megabytes, `0` para indicar que no hay límite.
3. Haz clic en **Guardar**; un aviso verde confirma el cambio.

Es el máximo espacio que LibreFolio puede ocupar en total. El mismo campo está en **Configuración › Administración › [Configuración global](../settings/index.md)**, categoría **Memoria**: se puede cambiar desde cualquiera de los dos lugares.

!!! info "🔒 Un límite establecido en la configuración del servidor"

    Con `LIBREFOLIO_STORAGE_LIMIT_MB` en el entorno, su valor es el límite: el campo es de solo lectura, aquí y en Configuración global, y una nota indica que lo establece quien aloja la instancia ([Variables de entorno](../configuration/index.md)). Un valor que no sea un número entero se ignora, y el campo funciona como se describe arriba.

---

## 🚧 Más allá del límite {: #past-the-limit }

LibreFolio rechaza lo que añadiría datos: un archivo subido, un informe del bróker, una copia de seguridad iniciada manualmente (después de intentar la [limpieza automática](kept.md#backup-cleanup)) y una [restauración](index.md#restore) cuyo resultado superaría el límite. El límite no elimina nada por sí mismo.

- ✅ **Nunca se detienen**: las transacciones, los precios y la base de datos, las copias de seguridad de la línea de comandos (la limpieza se encarga de ellas) y de un panel de alojamiento, y una restauración ya confirmada.
- 💬 **El rechazo se indica donde estés**: en la ventana de subida o de importación, o en la tarjeta de copia de seguridad. Indica hasta qué valor hay que aumentar el espacio total y, si al disco le falta espacio, cuánto espacio libre adicional necesita.
- ⚙️ Un administrador encuentra **Abrir la configuración**, que abre **Configuración global** con la fila **Espacio total de LibreFolio (MB)** a la vista y resaltada: desbloquea la pestaña para cambiarlo. Un usuario ve cuánto espacio debe liberar o a qué administrador debe preguntar; con un límite establecido por quien aloja la instancia, el mensaje indica que debe preguntar a quien la aloja.
- ⚠️ La barra avisa de que se ha superado el límite y pasa a mostrar tus datos, para que no quede ninguna parte fuera: una marca *Límite 20 MB* muestra dónde está el límite, y las líneas rojas posteriores indican cuánto lo superas.
- 🧹 **Empieza por las copias de seguridad.** Cada copia de seguridad eliminada en **Configuración › Administración › Copia de seguridad** o en **Archivos › Copias de seguridad** acorta **Copias de seguridad** en la barra; la [limpieza automática](kept.md#backup-cleanup) las mantiene a raya a partir de entonces.

## 💽 La reserva del disco {: #disk-reserve }

LibreFolio mantiene siempre 64 MB libres en el disco de sus datos, con límite o sin él. Rechaza las mismas incorporaciones de arriba, salvo una copia de seguridad, cuando dejarían menos, incluso por debajo del límite. Una copia de seguridad se juzga por su tamaño real, una vez creada: [El espacio que necesita una copia de seguridad](#backup-space).

- 💬 El mensaje indica cuánto hay que liberar en el disco. No tiene **Abrir la configuración**: un límite más alto no ayudaría.
- 🧹 Libera espacio eliminando copias de seguridad o archivos en LibreFolio, u otros archivos del mismo disco.
- ✅ Lo que el límite nunca detiene, la reserva tampoco lo detiene.

!!! example "Un disco casi lleno"

    El disco tiene 100 MB libres y subes un archivo de 50 MB. Después quedarían 50 MB, por debajo de la reserva de 64 MB: la subida se rechaza, y el mensaje te pide liberar al menos 14 MB.

---

## 🛠️ El espacio que necesita una copia de seguridad {: #backup-space }

Una copia de seguridad se construye en la [carpeta de trabajo](../filesystem.md#work-folder), fuera del directorio de datos. Solo una copia conservada en el servidor ocupa entonces espacio en el disco de tus datos.

1. **En el disco de la carpeta de trabajo**: una copia de la base de datos y luego el zip a su lado; la copia desaparece una vez que está en el zip. La copia de seguridad empieza cuando la copia cabe con 64 MB de sobra, y se detiene si quedan menos de 64 MB libres mientras escribe el zip. Una copia segura necesita de nuevo el tamaño del zip para su `.lfbk`; una sellada, de nuevo el tamaño del `.lfbk` para su `.tar`.
2. **En el disco de los datos**, para una copia conservada en otro disco: el tamaño del archivo, y que sigan libres los 64 MB de reserva después. Si no cabe, LibreFolio mira la [limpieza automática](kept.md#backup-cleanup): cuando eliminar lo que sus límites eliminarían de todos modos deja suficiente espacio, lo hace y conserva la copia nueva.

En caso contrario, la copia de seguridad falla con *no hay suficiente espacio libre*, y el paso 2 no elimina nada.

Con un [límite](#past-the-limit) al espacio total, una copia de seguridad iniciada desde la aplicación también debe quedar dentro: se comprueba antes de empezar, sobre el tamaño de tus datos tal como están, sin comprimir.

Una copia que no se conserva, como `backup create -o` o la de un panel de alojamiento, no ocupa espacio en el disco de los datos; solo un `-o` que no puede recibir el archivo lo deja en `backups/` ([Crear un archivo](../cli_backup/create.md#create-output)).

!!! example "Una base de datos de 300 MB"

    Con 300 MB de base de datos y 100 MB de archivos, la copia de seguridad empieza con 364 MB libres en la carpeta de trabajo: 300 + 64. Continúa mientras queden 64 MB libres. El zip terminado, digamos 250 MB, pasa entonces a `backups/`: el disco de los datos necesita 314 MB libres, el zip más la reserva.

    Con 200 MB libres en el disco de los datos, el límite **Conservar las copias (días)** eliminaría dos copias de seguridad antiguas de 80 MB cada una. Sin ellas hay 360 MB libres: se eliminan y se conserva la nueva.

Cuando la carpeta de trabajo está en el mismo disco que los datos, el archivo se mueve sin copia: el paso 2 no necesita espacio adicional y no elimina nada. Si el paso 1 no encuentra espacio allí, elimina tú mismo una copia de seguridad.
