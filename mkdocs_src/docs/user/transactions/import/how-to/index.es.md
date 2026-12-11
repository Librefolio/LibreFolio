# 🧙 Cómo importar transacciones

El **Asistente de importación** convierte los informes que descargas de tu bróker en transacciones. Revisas lo que ha leído y resuelves sus dudas; no se guarda nada hasta que pulses **Guardar todo**.

---

## 🚀 Guía paso a paso

1. Exporta un informe de transacciones de tu bróker: su página en **[Brókers compatibles](../index.md)** indica qué archivo usar.
2. En la página **[Transacciones](../../index.md)**, haz clic en **Importar** (:material-file-upload:).
3. Arrastra el informe al asistente, asígnalo a su bróker y sigue los pasos que se indican a continuación.
4. Haz clic en **Importar N transacciones**: las filas se abren en el espacio de trabajo masivo, todavía sin guardar.
5. Échales un último vistazo y haz clic en **Guardar todo**.

---

## 🧙 Los pasos del asistente de importación

Cuatro pasos están siempre presentes; los demás aparecen solo cuando tus archivos los necesitan, y la barra de progreso muestra únicamente los pasos de la importación actual. Cada página de paso termina con una barra hacia el paso anterior y el siguiente.

### 📤 1 · Subir {: #wrong-broker }

Suelta tus informes y asigna cada uno a su bróker; un informe subido antes puede reutilizarse sin este paso.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1"
         alt="Importar transacciones en el paso Subir, el primero de Subir, Seleccionar archivos, Procesar y Revisar: la zona de arrastre para los informes del bróker y Siguiente: Seleccionar archivos">
</div>

→ **[Paso 1: Subir](upload.md)**

### 🗂️ 2 · Seleccionar archivos

Marca los informes que quieres importar, agrupados por bróker, y comprueba el plugin que lee cada uno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2"
         alt="El paso Seleccionar archivos: un panel por bróker, cada uno con su informe subido, las columnas Plugin, Fecha y Estado, y el botón Procesar">
</div>

→ **[Paso 2: Seleccionar archivos](select-files.md)**

### 🧠 3 · Procesar

LibreFolio lee cada fila y resume lo que ha encontrado: transacciones, activos, incidencias y probables duplicados.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3"
         alt="El paso Procesar tras un archivo: la barra de progreso, la fila del archivo con sus recuentos y el resumen de transacciones, activos por resolver, incidencias, campos por rellenar y probables duplicados">
</div>

→ **[Paso 3: Procesar](parse.md)**

### 🧩 Pasos solo cuando hacen falta {: #only-when-needed }

**Unificar activos** cuando el mismo valor aparece con más de un nombre o código, **Correcciones** cuando el importador registró filas que no pudo entender por completo, **Duplicados** cuando el mismo movimiento está en dos de los archivos que importas juntos.

<div class="lf-screenshot-carousel" data-carousel="import-extra-steps" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="import-wizard-assets-step" data-title="Unificar activos"
         alt="Asistente de importación — paso Unificar activos con un grupo propuesto">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-fix-step" data-title="Correcciones"
         alt="Asistente de importación — paso Correcciones con filas marcadas">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-duplicates-step" data-title="Duplicados"
         alt="Asistente de importación — paso Duplicados con un par entre archivos">
</div>

→ **[Pasos que aparecen solo cuando hacen falta](extra-steps.md)**

### 📦 4 · Revisar {: #review }

Asocia cada valor a tu biblioteca de activos, marca las filas que quieres importar y pulsa **Importar N transacciones**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution"
         alt="El paso Revisar con Resolver activos abierto, 1 activo sin resolver: una tarjeta por valor leído del informe, AAPL, TSLA y NVDA asociados a un activo de la biblioteca, UNETF con el campo de búsqueda vacío">
</div>

→ **[Paso 4: Revisar](review.md)**

### ⚖️ Alinear con el banco, cuando haga falta

Para un banco cuyos archivos indican sus saldos, LibreFolio los compara con lo que tendrá y propone las correcciones.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step"
         alt="Alinear con el banco para un conjunto de Danske Bank: las tarjetas Punto de partida, Tras el desfase y Comprobación de fin de periodo sobre dos correcciones gap_fix, un Depósito y una Retirada">
</div>

→ **[Alinear con el banco](align-with-the-bank.md)**

---

## 🧭 Primera importación guiada {: #guided-first-import }

La primera vez que abres el asistente, una burbuja de guía te acompaña:

- su **Paso N de M** cuenta solo los pasos que ves; los consejos de los pasos opcionales esperan a una importación que los necesite;
- solo señala: nunca hace clic, sube ni edita por ti;
- termina resaltando **Guardar todo**, sin pulsarlo;
- **X** omite solo el consejo actual.

Para volver a verla, elige **Repetir en el próximo desencadenante** para la **Guía de importación** en **[Configuración → Preferencias → Introducción y guías](../../../settings/preferences.md#onboarding-and-guides)**: se inicia con tu próxima importación.

---

## 🔗 Relacionados

- 🏦 **[Brókers compatibles](../index.md)** — qué archivo exportar
- 🛠️ **[Funcionamiento interno del asistente de importación](../../../../developer/frontend/components/features/import-wizard.md)** — para desarrolladores
