# 🧠 Paso 3: Procesar

LibreFolio lee cada archivo, lo comprueba y lo resume en una tabla:

| Columna | Qué cuenta |
| :--- | :--- |
| 📊 | Transacciones leídas |
| 🏦 | Valores encontrados |
| ✗ | Valores aún no emparejados con tus activos — los emparejas en **Revisar** |
| 🔴 | Problemas de validación: filas que no pudieron convertirse en transacciones |
| 🔧 | Campos que rellenar antes de guardar (en rojo cuando uno bloquea el guardado) |
| ⚠️ ℹ️ | Dos números: las advertencias (en ámbar) requieren revisión, como las filas omitidas; las notas (en azul) explican una elección del importador, sin nada que corregir |

Los recuadros debajo de la tabla cuentan lo que se importará realmente; **Ver todo**, o **Ver detalle** en el menú **⋮** de una fila, abre los detalles, con las advertencias y las notas listadas por separado.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Paso 3 del asistente: Análisis" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Advertencias y notas**: **Continuar** lista primero las advertencias y luego las notas; léelas y después haz clic en **Continuar de todos modos**. Una advertencia sobre filas que el importador dejó fuera, porque no las conoce o no puede leerlas, incluye un enlace para abrir una incidencia en GitHub.
- **Un archivo ha fallado**: un aviso indica por qué. Corrige su plugin en **Seleccionar archivos** y vuelve a procesar. **Volver a procesar todo** aparece en el análisis solo una vez que se ha leído al menos un archivo; si no se ha leído ninguno, vuelve a **Seleccionar archivos** y haz clic en **Procesar (N)**.

<nav class="lf-step-nav" markdown>
[← Paso 2: Seleccionar archivos](select-files.md){ .lf-step-nav__prev }
[Pasos que solo aparecen cuando hacen falta →](extra-steps.md){ .lf-step-nav__next }
</nav>
