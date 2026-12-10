# 🧙 Cómo importar transacciones

El **Asistente de importación** convierte los informes que descargas de tu bróker en transacciones. Revisas lo que ha leído y resuelves sus dudas; no se guarda nada hasta que pulses **Guardar todo**.

---

## 🚀 Guía paso a paso

1. Exporta un informe de transacciones de tu bróker: su página en **[Brókers compatibles](../index.md)** indica qué archivo usar.
2. En la página **[Transacciones](../../index.md)**, haz clic en **Importar** (:material-file-upload:).
3. Arrastra el informe al asistente, asígnalo a su bróker y sigue los pasos que se indican a continuación.
4. Haz clic en **Importar N transacciones**: las filas se abren en el espacio de trabajo masivo, todavía sin guardar.
5. Échales un último vistazo y haz clic en **Guardar todo**.

<div class="lf-screenshot-carousel" data-carousel="carousel-import-wizard" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="import-modal" data-title="📥 Modal de importación rápida" alt="Modal de importación rápida">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step1" data-title="🧙 Paso 1: Subir archivo de informe" alt="Paso 1 del asistente">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step2" data-title="⚙️ Paso 2: Seleccionar archivos y analizador" alt="Paso 2 del asistente">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step3" data-title="🧠 Paso 3: Análisis y procesamiento" alt="Paso 3 del asistente">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step4-resolution" data-title="🗂️ Resolución de activos" alt="Resolución de activos">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-duplicate" data-title="⚠️ Detección de duplicados" alt="Detección de duplicados">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-bulk-staging" data-title="📦 Paso 4: Revisar e importar" alt="Revisar e importar">
</div>

---

## 🧙 Los pasos del asistente de importación

Cuatro pasos están siempre presentes; los demás aparecen solo cuando tus archivos los necesitan, y la barra de progreso muestra únicamente los pasos de la importación actual.

| Paso | Cuándo lo ves |
| :--- | :--- |
| 1 · **[Subir](upload.md){: #wrong-broker }** | Siempre |
| 2 · **[Seleccionar archivos](select-files.md)** | Siempre |
| 3 · **[Procesar](parse.md)** | Siempre |
| 🧬 **[Unificar activos](extra-steps.md){: #only-when-needed }** | El mismo valor aparece con más de un nombre o código |
| 🔧 **[Correcciones](extra-steps.md)** | El importador registró filas que no pudo entender por completo |
| 🧹 **[Duplicados](extra-steps.md)** | El mismo movimiento está en dos de los archivos que importas juntos |
| 4 · **[Revisar](review.md){: #review }** | Siempre |
| ⚖️ **[Alinear con el banco](review.md)** | Solo conjuntos de informes, cuando las cifras del banco difieren de las de LibreFolio |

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
