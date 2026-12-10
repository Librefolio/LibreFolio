# 📊 La barra de espacio {: #space-used }

**En Archivos**, encima de las pestañas, los administradores ven la barra **Espacio utilizado**: cuánto espacio ocupa tu instancia. Se actualiza con **Actualizar** y cada vez que cambia la lista de copias de seguridad conservadas. La leyenda indica el tamaño de cada parte:

| Parte | Qué cuenta |
| --- | --- |
| **Base de datos** | La base de datos y los archivos que guarda junto a ella |
| **Archivos subidos** | Los archivos subidos en la aplicación, como los de la página **Archivos** |
| **Informes del bróker** | Los extractos subidos para importar transacciones |
| **Copias de seguridad** | Todo lo que hay en `backups/`: las [copias de seguridad conservadas en el servidor](kept.md#kept-backups), una copia en curso y una que falló |
| **Restauración en curso** | Una [restauración](index.md#restore) aún no terminada ni descartada: el archivo subido y su versión descomprimida |
| **Otros archivos de LibreFolio** | El resto del directorio de datos: registros, estado y similares |

Tres aspectos de la barra:

| Situación | La barra | La línea debajo |
| --- | --- | --- |
| 💽 **Sin límite** (predeterminado en autoalojado) | Todo el disco de los datos: las partes de LibreFolio en color, **Otros en el disco** en gris, **Libre** vacío | Cuánto usa LibreFolio del disco |
| 📏 **Con un límite** | El límite, rellenado hasta donde llegan los datos | *usado del límite* |
| 📁 **Sin límite y disco desconocido** (LibreFolio no puede consultarlo) | Solo la carpeta de LibreFolio, dividida en sus partes, sin espacio libre | — |

**Establece el límite** en **Archivos › Avanzado** (panel cerrado bajo la barra), campo **Espacio total de LibreFolio (MB)**: un número entero de megabytes, `0` para no poner límite, y luego **Guardar**; un aviso verde lo confirma. Es el máximo espacio que LibreFolio puede ocupar en total. El mismo campo está en **Configuración › Administración › [Configuración global](../settings/index.md)**, categoría **Memoria**: cambiarlo en cualquiera de los dos sitios lo modifica.

- 🚧 **Superado el límite**, LibreFolio rechaza lo que añadiría datos: un archivo subido, un informe del bróker, una copia de seguridad iniciada a mano (después de intentar la [limpieza automática](kept.md#backup-cleanup)) y una [restauración](index.md#restore) cuyo resultado lo superaría. El mensaje indica a cuánto hay que subir el espacio total y, si al disco le falta sitio, cuánto más necesita libre. Nunca se detienen: las transacciones, los precios y la base de datos, las copias de seguridad de un panel de alojamiento y de la línea de comandos (la limpieza las sigue) y una restauración ya confirmada. El límite no borra nada por sí mismo.
- ⚠️ La barra avisa de que se ha superado el límite y sugiere eliminar copias de seguridad o archivos, o subir el límite. Entonces pasa a mostrar tus datos, para que no quede ninguna parte fuera: una marca *Límite 20 MB* muestra dónde cae el límite, y las líneas rojas posteriores, cuánto lo superas.
- 💬 **Un rechazo se comunica donde estás**: en la ventana de subida o importación, o en la tarjeta de copia de seguridad. Un administrador encuentra **Abrir la configuración**, que abre **Configuración › Administración › Configuración global** con la fila **Espacio total de LibreFolio (MB)** a la vista y resaltada: desbloquea la pestaña para cambiarla; un usuario lee cuánto espacio debe liberar o que debe pedírselo a un administrador. Con un límite establecido por quien aloja la instancia, el mensaje indica que se lo pida a esa persona.
- 🔒 **Establecido en la configuración del servidor**: con `LIBREFOLIO_STORAGE_LIMIT_MB` en el entorno, su valor es el límite, el campo es de solo lectura, aquí y en Configuración global, y una nota indica que lo establece quien aloja la instancia ([Variables de entorno](../configuration/index.md)). Un valor que no sea un número entero se ignora y el campo funciona como se ha descrito.
- 🧹 **La limpieza y la barra trabajan juntas.** Normalmente las copias de seguridad crecen: la [limpieza automática](kept.md#backup-cleanup) las mantiene a raya, y cada copia de seguridad eliminada en **Configuración › Administración › Copia de seguridad** o en **Archivos › Copias de seguridad** acorta **Copias de seguridad** en la barra. Cerca del límite, empieza por ahí.
