# 🏦 4. Importa tu primer extracto (crea brókers y activos sobre la marcha)

Tu panel sigue vacío, tanto si llegas directamente a él como si vienes de las pantallas de bienvenida.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="empty-state" alt="El Panel de una cuenta nueva, todavía sin transacciones" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La forma más rápida de llenarlo es importar tu historial de transacciones. No necesitas configurar brókers ni activos primero: el asistente de importación los crea sobre la marcha.

---

## 📋 Pasos

1. **Abre el asistente de importación**: en la página **[Transacciones](../transactions/index.md)**, haz clic en **Importar** (:material-file-upload:). La página de detalles de un bróker tiene el mismo botón, con ese bróker ya seleccionado.

2. **Sube tu extracto**: arrastra el informe de tu bróker (`.csv`, `.xlsx` o `.xls`) al asistente y asígnalo a su bróker; **Crear nuevo** si el bróker aún no existe. Todos los informes que subes se conservan, en **[Archivos y subidas](../files/index.md#broker-reports)**: la próxima vez, omite este paso y marca el informe en el siguiente.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1" alt="Paso de subida del asistente" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

3. **Selecciona archivos y analiza**: marca los informes que quieres importar. Cada uno recibe el analizador de su bróker; cámbialo por archivo si es necesario, **CSV genérico** para un formato desconocido. LibreFolio lee cada fila y resume lo que ha encontrado: transacciones, valores, incidencias y posibles duplicados.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Paso de análisis del asistente" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

4. **Revisa e importa**: asocia cada valor con tu biblioteca de activos o créalo **sobre la marcha** con los detalles leídos del extracto. Los posibles duplicados llegan desmarcados; las filas con fecha anterior a la fecha de apertura del bróker se omiten. Más información en **[Asignación de activos](../transactions/import/index.md#asset-mapping)**.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Paso de revisión del asistente: resolución de activos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

5. **Guarda desde el editor masivo**: **Importar N transacciones** traslada las filas marcadas al editor masivo, todavía sin guardar. Dales un último vistazo y haz clic en **Guardar todo**.

??? note "🧩 Pasos adicionales — solo cuando tus archivos los necesitan"

    El asistente añade un paso solo cuando tus archivos lo requieren; un informe limpio de un solo archivo los omite todos:

    - **Unificar activos** — el mismo valor aparece con nombres o códigos diferentes.
    - **Correcciones** — algunas filas no se pudieron leer por completo.
    - **Duplicados** — el mismo movimiento está en dos archivos que importas juntos.
    - **[Alinear con el banco](../transactions/import/how-to/align-with-the-bank.md)** — después de **Revisión**, para un banco cuyos archivos indican sus saldos, como Danske Bank o Crédit Agricole, cuando difieren de los de LibreFolio.

    Consulta **[Pasos que solo aparecen cuando son necesarios](../transactions/import/how-to/extra-steps.md)**.

La primera vez que abres el asistente, una guía te acompaña por los pasos que necesitan tus archivos; nunca hace clic ni guarda por ti (consulta **[Primera importación guiada](../transactions/import/how-to/index.md#guided-first-import)**).

Para ver el recorrido completo, consulta **[Cómo importar transacciones](../transactions/import/how-to/index.md)**; para conocer los brókers y formatos de archivo admitidos, consulta **[Importar desde el bróker](../transactions/import/index.md)**.

---

## 📈 Vuelve al panel {: #5-back-to-the-dashboard }

Vuelve al **Panel**: el valor de tu cartera, tu asignación (por tipo, sector y geografía) y el historial de rendimiento ya están completados.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="El Panel con una cartera: las tarjetas del período arriba, los Saldos de efectivo, el gráfico Crecimiento de la cartera y el anillo de Asignación de activos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Relacionado

- 🧙 **[Cómo importar transacciones](../transactions/import/how-to/index.md)** — Cada paso del asistente

<nav class="lf-step-nav" markdown>
[← 3. Configuración de bienvenida y recorrido rápido](welcome.md){ .lf-step-nav__prev }
[¿Qué viene después? →](index.md#6-whats-next){ .lf-step-nav__next }
</nav>
