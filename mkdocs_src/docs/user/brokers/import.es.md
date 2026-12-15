# 📥 Transacciones del bróker

La pestaña **Transacciones** de un bróker enumera sus transacciones, de la más reciente a la más antigua, para el intervalo de fechas elegido en la barra de herramientas. Para ver todo el historial, elige **Todo** allí.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="transactions-tab" alt="Pestaña de transacciones del bróker">
</div>

Encima de la lista encontrarás **Informes subidos**, **Ver en Transacciones** y el selector de columnas. Los propietarios y editores también disponen de **Importar**, **Añadir transacción** y, una vez que marcas filas, la barra situada encima de la tabla para editarlas, clonarlas o eliminarlas. Un lector ve la tabla sin casillas de verificación, los informes subidos y **Ver en Transacciones**.

---

## ➕ Añadir una transacción

1. Haz clic en **Añadir transacción**. El espacio de trabajo de transacciones se abre en el formulario **Nueva transacción**, con este bróker ya seleccionado.
2. Elige el **Tipo** y completa los campos obligatorios — consulta [Formulario de transacción](../transactions/form.md).
3. Haz clic en **Aplicar** para colocar la fila en el espacio de trabajo y, después, en **Guardar todo** para registrarla.

No se guarda nada antes de **Guardar todo**: hasta entonces puedes añadir más filas, cambiarlas o cancelar (consulta [El espacio de trabajo masivo](../transactions/bulk-workspace.md)).

---

## 🔎 Abrir, editar o eliminar transacciones

- **Haz doble clic** en una fila para abrirla en modo de solo lectura (en un teléfono, mantén pulsada la fila y elige **Ver**).
- Los propietarios y editores pueden editar, clonar o eliminar filas aquí: usa las acciones de una fila, o marca filas y usa la barra situada encima de la tabla.
- **Ver en Transacciones** abre la página [Transacciones](../transactions/index.md), filtrada por este bróker, por el periodo de la barra de herramientas y por los filtros de columna que establezcas aquí.

---

## 🧙 Importar un extracto

**Importar** abre el espacio de trabajo junto con el **Asistente de importación** (BRIM, el módulo de importación de informes del bróker). El asistente lee los archivos exportados por tu bróker, te permite comprobar cada fila y entrega el resultado al espacio de trabajo: no se guarda nada hasta **Guardar todo**.

- 📥 **[Importar desde el bróker](../transactions/import/index.md)** — brókers y formatos compatibles.
- 🧙 **[Cómo importar transacciones](../transactions/import/how-to/index.md)** — el asistente, paso a paso.

El mismo asistente se abre desde **Importar** en la página [Transacciones](../transactions/index.md).

??? tip "🧩 Tu bróker aún no es compatible — qué puedes hacer"

    - **Solicita un plugin**: abre una [solicitud de plugin](https://github.com/Librefolio/LibreFolio/issues/new?template=plugin_request.yml) en GitHub y envía por correo una muestra enmascarada de la exportación del bróker, como explica el formulario (sin adjuntarla nunca en público).
    - **Escribe un plugin**: la [Guía de plugins de BRIM](../../developer/architecture/patterns/brim_plugin_guide/index.md) explica el contrato del plugin, y [Contribuir](../../community/contribute.md) explica el flujo de trabajo.
    - Si las filas importadas siguen pareciendo incorrectas, el paso **Correcciones** del asistente enlaza a GitHub para que puedas informar de un posible error del importador.

---

## 🗂️ Informes subidos

**Informes subidos** abre los archivos de informes almacenados para este bróker:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-modal" alt="La ventana Archivos de Importación de un bróker: un informe subido con quien lo subió, su estado, su tamaño y su fecha de subida, y los botones Recargar y Subir" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Subir** archivos CSV o Excel: se asignan a este bróker y aparecen en el paso **Seleccionar archivos** del asistente. Los archivos que subas juntos forman un conjunto — así es como se importan los bancos que reparten una cuenta entre varias exportaciones, como Danske Bank.
- **Previsualizar** o **Eliminar** un archivo. Eliminar un informe nunca elimina las transacciones importadas de él.
- Marca varios archivos para **Descargar** o **Eliminar** de forma conjunta: la barra situada encima de la tabla muestra cada acción con el
  número de archivos que abarca. La acción **Eliminar** tiene en cuenta solo los archivos que puedes eliminar y no se muestra cuando no puedes eliminar ninguno.
- Comprueba las insignias **Estado** y **Conjunto de informes** de cada archivo — consulta [Conjuntos de informes](../files/index.md#report-sets).
- **Gestionar todos los archivos** abre la página [Archivos y subidas](../files/index.md#broker-reports), filtrada por este bróker.

Subir y eliminar informes requiere acceso de propietario o editor al bróker.

??? info "Datos de una versión anterior"

    Un informe que una versión anterior de LibreFolio almacenó sin un bróker no aparece en esta lista: la persona que lo subió y los administradores lo encuentran en la página [Archivos y subidas](../files/index.md#broker-reports).
