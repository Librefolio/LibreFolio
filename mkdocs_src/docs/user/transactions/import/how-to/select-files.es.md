# 🗂️ Paso 2: Seleccionar archivos

El panel de cada bróker enumera sus informes almacenados, con los archivos que acabas de subir ya marcados. Marca los archivos que quieras leer y haz clic en **Procesar (N)**.

El importador de cada archivo se detecta automáticamente: cámbialo en la columna **Plugin** si es incorrecto, y para un CSV que hayas creado tú mismo elige **[CSV genérico](../generic-csv.md)**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2" alt="Paso 2 del asistente: Configuración del analizador" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Los **conjuntos de informes** son una tarjeta, marcada en conjunto. **Leer como**, en su encabezado, cambia cómo se lee el conjunto, y el menú **⋮** de cada archivo puede sacarlo del conjunto (**Leer por separado con ‹plugin›**, **Quitar del conjunto**) — [detalles](../danske-bank/index.md#how-the-set-is-read).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Tarjeta de conjunto de informes en Seleccionar archivos con la lista Leer como abierta: Danske Bank (detectado) y Leer los archivos uno por uno" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="Menú ⋮ de un archivo de efectivo en un conjunto de informes: Vista previa, Quitar del conjunto y Eliminar" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**¿Procesar está deshabilitado?** Un archivo marcado no tiene plugin, o un conjunto marcado está incompleto o solo parcialmente marcado (un guion en su casilla): elige el plugin, usa **Subir el archivo que falta**, o marca o desmarca el conjunto entero.

<nav class="lf-step-nav" markdown>
[← Paso 1: Subir](upload.md){ .lf-step-nav__prev }
[Paso 3: Procesar →](parse.md){ .lf-step-nav__next }
</nav>
