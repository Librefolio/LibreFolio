# 📁 Archivos y subidas

La página **Archivos** conserva todo lo que se sube a LibreFolio, en dos pestañas:

- **Recursos estáticos** — avatares, iconos de brókeres y otras imágenes o documentos, cada uno **compartido** con todos los usuarios o **personal para quien lo subió**;
- **Informes del bróker** — los archivos de extractos desde los que importas transacciones, visibles solo para las personas con acceso a su bróker.

Los administradores también ven una tercera pestaña, [Copias de seguridad](#backups-tab), y una barra con el [espacio que ocupa la instancia](#space-used).

---

## 🖼️ Recursos estáticos

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="static-tab" alt="Pestaña de archivos estáticos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Aquí encuentras los **avatares** de los usuarios, los **iconos** de los brókeres y las **imágenes y documentos** subidos por los usuarios: los compartidos, que pueden ver todas las personas con una cuenta de LibreFolio, y los tuyos personales, que solo pueden ver tú y los administradores (consulta [Compartido o personal](#visibility)).

- Cambia entre la vista de **lista** y la de **cuadrícula**: la cuadrícula muestra vistas previas de las imágenes.
- En la lista, haz clic derecho en un archivo (en un teléfono, mantenlo pulsado) para **abrir la Vista previa**, **Copiar enlace**, **Descargar** o **Eliminar**. Solo puedes eliminar los archivos que has subido, por lo que **Eliminar** aparece solo en ellos; un administrador puede eliminar cualquiera. Marca varios archivos para descargarlos o eliminarlos juntos: **Descargar** y **Eliminar** aparecen encima de la lista con el número de archivos sobre los que actúa cada uno (**Eliminar** cuenta solo aquellos que puedes eliminar). Ambos te piden confirmación primero, enumerando los archivos, porque un archivo eliminado desaparece para siempre: no se inicia nada hasta que lo confirmes, y **Cancelar** deja todo como estaba. Al desplazar la lista hacia abajo, esos botones pasan a la barra inferior. Al eliminar, los archivos de otros usuarios permanecen en su sitio, y un aviso te lo indica.
- **Vista previa** muestra un PDF en un visor de solo lectura: puedes leerlo, buscar en él y copiar su texto, pero no editarlo, anotarlo ni imprimirlo; para conservar el archivo, usa **Descargar**. Un PDF protegido con contraseña solicita su contraseña, que permanece en tu navegador: nunca se envía al servidor ni se guarda, y desaparece cuando se cierra la vista previa.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="static-grid" alt="Vista de cuadrícula de archivos estáticos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⬆️ Subir un archivo

1. Haz clic en **Subir**, luego arrastra archivos al área o haz clic en ella para examinar.
2. Antes de subir, puedes hacer clic en ✏️ **Editar** sobre una imagen para recortarla con la herramienta [Recorte de imagen](../misc/image-crop.md), y luego confirmar con **Recortar**; en cualquier otro archivo, ✏️ **Renombrar** cambia su nombre. **Restaurar original** devuelve un archivo al estado en que lo seleccionaste.
3. Haz clic en **Subir**. Los archivos son **personales**: solo tú y los administradores pueden verlos, hasta que los [compartas](#visibility).

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="media" data-name="file-uploader-empty" alt="Zona para soltar archivos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 👥 Compartido o personal {: #visibility }

Cada recurso estático es **Compartido** o **Personal**, como muestra su insignia en la columna **Visibilidad** de la lista:

- **Compartido** — todo usuario que haya iniciado sesión puede verlo;
- **Personal** — solo la persona que lo subió y los administradores pueden verlo. Los demás usuarios no lo encuentran en su lista y no pueden abrirlo, previsualizarlo ni descargarlo.

Un archivo que subes es:

- **personal** cuando lo subes desde esta página;
- **compartido** cuando lo subes desde un selector de imágenes (tu foto de perfil, en **Perfil** o en la página de bienvenida; un icono de bróker; un icono de activo), porque los demás usuarios ven la imagen donde la usas.

Puedes cambiar la visibilidad de los archivos que has subido; un administrador, la de cualquier archivo:

- en la lista, haz clic derecho en el archivo (en un teléfono, mantenlo pulsado): un archivo personal ofrece **Compartir con todos**, uno compartido ofrece **Hacer personal**;
- en la cuadrícula, usa el mismo interruptor en la tarjeta del archivo: 👥 lo comparte, 🔒 lo hace personal.

Compartir es inmediato. **Hacer personal** te pide confirmación primero: los demás usuarios pierden el archivo, también allí donde aparece como icono o foto.

El filtro **Visibilidad**, en el encabezado de la columna, conserva solo los archivos compartidos o solo los personales. Al igual que el filtro [Subido por](#uploaded-by), también se aplica a la vista de cuadrícula y se guarda en la dirección de la página.

La pestaña **Existentes** de un selector de imágenes enumera las imágenes compartidas y tus propias imágenes personales, incluso para un administrador. Elegir allí una de tus imágenes personales la hace compartida, y un aviso te lo indica: los demás usuarios podrán verla donde la uses.

??? info "Datos de una versión anterior"

    Un archivo subido con una versión anterior de LibreFolio es compartido si es una imagen, y personal en caso contrario.

---

## 📊 Informes del bróker {: #broker-reports }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="brim-tab" alt="Pestaña Informes del bróker" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Estos son los extractos exportados por tus brókeres, pendientes de importar o ya importados. Ves los informes de todos los brókeres a los que puedes acceder, como Propietario, Editor o Lector.

La columna **Estado** te indica en qué situación está cada archivo:

- **Subido** — almacenado, aún no analizado;
- **Analizado** — el Asistente de importación lo leyó correctamente;
- **Fallido** — el análisis falló; el archivo permanece aquí para que puedas revisarlo o informar de ello.

??? info "Datos de una versión anterior"

    Un informe que una versión anterior de LibreFolio almacenó sin un bróker aparece solo aquí: para los administradores y para la persona que lo subió, cuando LibreFolio registró quién lo hizo.

### 📤 Subir un informe del bróker

1. En **Informes del bróker**, haz clic en **Subir** y selecciona archivos CSV o Excel.
2. En **Asignar brókeres**, elige el bróker de cada archivo, o uno para todos con **Asignar todos a**. **Crear nuevo** añade un bróker al momento; si solo puedes editar un bróker, ya está elegido.
3. Haz clic en **Subir**. Los archivos se almacenan, pero **todavía no se importa nada**.

Para importarlos, abre el [Asistente de importación](../transactions/import/index.md) (**Transacciones** → **Importar**): su paso **Seleccionar archivos** enumera los informes que has subido.

El bróker que elijas solo decide qué cuenta recibe las transacciones. El importador reconoce el formato del archivo por sí mismo, y un plugin de importación puede leer las exportaciones de varios brókeres.

### ⚙️ Gestionar informes

Haz clic derecho en un informe para **abrir la Vista previa**, **Descargar** o **Eliminar**, o marca varios para descargarlos o eliminarlos juntos, desde la barra situada encima de la lista. **Eliminar** aparece solo en los informes que puedes eliminar, y al eliminar varios los demás permanecen en su sitio, con un aviso. Eliminar un informe nunca elimina las transacciones ya importadas de él.

### 🧩 Conjuntos de informes {: #report-sets }

Algunos bancos dividen una cuenta en varias exportaciones: [Danske Bank](../transactions/import/danske-bank/index.md), por ejemplo, necesita una exportación de valores y un extracto de la cuenta de efectivo. Las exportaciones de un banco de este tipo que subes **juntas** forman un **conjunto de informes**, y LibreFolio las importa como uno solo, mediante un **archivo combinado** que crea a partir de ellas. La columna **Conjunto de informes** te indica en qué situación está cada archivo (la misma columna aparece en los **Informes subidos** de un bróker):

| Insignia | Significado |
|:--|:--|
| **Conjunto de ‹fecha›** | El archivo pertenece al conjunto subido en esa fecha, junto con las demás exportaciones del conjunto. |
| **Incompleto** | Al conjunto aún le falta una exportación requerida: pasa el cursor sobre la insignia para ver cuál. Añádela desde la tarjeta del conjunto en el Asistente de importación, con **Subir el archivo que falta**. |
| **Combinado** | El archivo que LibreFolio creó a partir de las exportaciones de un conjunto — el que realmente lee la importación. Pasa el cursor sobre la insignia para ver los archivos con los que se creó y cuáles de ellos se han eliminado desde entonces. |
| **Usado en un archivo combinado** | Esta exportación se incluyó en un archivo combinado de su conjunto. |
| **Pendiente de recombinar** | El importador ha cambiado desde que se creó el archivo combinado: volver a analizar el conjunto lo reconstruye. |

Puedes previsualizar, descargar y eliminar estos archivos como cualquier otro informe. Eliminar una exportación de un conjunto deja su archivo combinado en su sitio, pero para volver a importar el conjunto primero debes subir esa exportación de nuevo a él.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="brim-report-sets" alt="Pestaña Informes del bróker con archivos de Danske Bank, sus insignias de Conjunto de informes y el filtro Subido por abierto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 👤 Quién subió cada archivo {: #uploaded-by }

Ambas pestañas muestran quién subió cada archivo en la columna **Subido por**, con el avatar y el nombre de la persona:

- haz clic en el encabezado de la columna para ordenar por quien lo subió;
- abre su filtro para conservar solo los archivos de una o varias personas: márcalas en la lista o búscalas por nombre;
- un archivo sin autor registrado muestra *No se registró quién lo subió*.

El filtro también se aplica a la vista de cuadrícula de **Recursos estáticos**. Se guarda en la dirección de la página, por lo que un marcador o un enlace compartido se abre con el mismo filtro.

---

## 🛠️ Para administradores {: #admin-files }

Solo los administradores ven lo que sigue; los demás usuarios no encuentran ninguna de las dos cosas en la página.

### 📊 El espacio utilizado {: #space-used }

Encima de las pestañas, una barra muestra cuánto espacio ocupa la instancia, desglosado en la **base de datos**, los **archivos subidos**, los **informes del bróker**, las **copias de seguridad** y los **demás archivos de LibreFolio**. Si no se ha establecido un límite, se dibuja respecto al disco, con los demás archivos del disco en gris; si hay un límite, respecto a ese límite. Debajo de la barra, en el panel **Avanzado** cerrado, estableces **Espacio total de LibreFolio (MB)**, `0` para no tener límite; el mismo campo está en la [Configuración global](../../admin/settings/index.md) de un administrador. Al superar el límite, la barra te avisa y LibreFolio rechaza un nuevo archivo o informe que lo aumentaría, indicando cuánto hay que ampliar el espacio total; no se elimina nada. La barra se vuelve a cargar con el botón **Recargar** (el icono de flechas circulares) del encabezado de la página. Cómo interpretarla y qué establece el límite: [La barra de espacio](../../admin/backup_restore/space.md#space-used).

### 🗃️ La pestaña Copias de seguridad {: #backups-tab }

La pestaña **Copias de seguridad** enumera las copias de seguridad que LibreFolio guarda en el servidor, con su fecha, origen, tipo y tamaño. Para cada una puedes usar **Descargar** o **Eliminar**. La misma lista está en **Configuración › Administración › Copia de seguridad**, donde también configuras la limpieza automática: consulta [Copias de seguridad guardadas en el servidor](../../admin/backup_restore/kept.md#kept-backups).

---

## 🔒 Acceso y límites

- 🌐 **Recursos estáticos** — todo usuario que haya iniciado sesión puede ver los compartidos; un archivo personal, solo la persona que lo subió y los administradores (consulta [Compartido o personal](#visibility)). Eliminar un archivo y cambiar su visibilidad corresponde a quien lo subió y a un administrador.
- 🔐 **Informes del bróker** — solo los usuarios con acceso al bróker pueden verlos; subir y eliminar requiere acceso de Propietario o Editor. Un administrador puede ver y eliminar todos los informes.
- 📏 **Tamaño** — hasta el límite que el administrador establece en la [Configuración global](../../admin/settings/index.md): 10 MB salvo que se cambie.
- 🚫 **Tipos de archivo** — los programas y scripts (como archivos `.exe`, `.sh` o `.py`) se rechazan como recursos estáticos; los informes del bróker deben ser archivos CSV o Excel.

El lugar donde se alojan los archivos en el servidor se describe en [Estructura del sistema de archivos](../../admin/filesystem.md).
