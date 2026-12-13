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
| **Copias de seguridad** | Todo en `backups/`: las [copias de seguridad conservadas en el servidor](kept.md#kept-backups), una copia de seguridad en curso, una fallida y una copia de seguridad de un panel de alojamiento todavía no eliminada |
| **Restauración en curso** | Una [restauración](index.md#restore) aún no terminada o abandonada: el archivo subido y su versión descomprimida |
| **Otros archivos de LibreFolio** | El resto del directorio de datos: registros, estado y similares |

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
