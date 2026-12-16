# 🧩 Diagnóstico de plugins

Un plugin que no se carga al iniciar no queda registrado y simplemente falta en el resto de la aplicación. La sección
plegable **Diagnóstico de plugins** de la pestaña [Acerca de](index.md) te dice por qué.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-plugin-diagnostics" alt="Sección plegable de diagnóstico de plugins en la pestaña Acerca de">
</div>

Informa del estado de cada registro de plugins: **Activos** (proveedores de precios), **Enriquecedores**, **FX**
(proveedores de tipos de cambio), **BRIM** (importadores de brókers), **Señales** (indicadores) y **Riesgo** (análisis
de riesgos), y después las **Herramientas**. Cada registro aparece marcado como **Todo cargado** (verde) o enumera los
**plugins que no se pudieron importar** (rojo), con el nombre del archivo y el error.

---

## 🧰 Herramientas y diagnóstico de herramientas {: #tool-diagnostics }

Debajo de los registros, el panel **Herramientas** muestra el catálogo de [Herramientas](../../tools/index.md). Es de
solo lectura: no ejecuta ningún cálculo, sondeo ni reparación. Se carga cuando abres **Diagnóstico de plugins**;
**Recargar** lo vuelve a leer.

Para cada herramienta: su nombre y descripción, un enlace a la **Documentación**, su código y `Version: <contract_version>`,
y si el frontend que estás ejecutando incluye una interfaz compatible. El par de versiones `Backend/API · UI` no está
aquí: aparece en las tarjetas de la página de Herramientas y en la cabecera de una herramienta abierta.

Abre **Diagnóstico de herramientas** para cargar una instantánea del proceso del servidor que respondió:

- el **Ámbito de la instantánea** y el **identificador del proceso de la API**;
- la **Instantánea del pool de ejecución**: si el pool está disponible, los trabajos activos, en cola, pendientes,
  completados y fallidos, y los carriles degradados;
- las **Herramientas cargadas en este proceso de la API**, cada una con su nombre, código y versión de contrato y, en un bloque plegable **Operaciones**, cada operación: si es determinista, su tiempo máximo del motor y su memoria máxima, en las unidades de los límites de la plataforma; y
  los **fallos de descubrimiento** que haya;
- los **Límites efectivos de la plataforma**, en su propia sección plegable.

La instantánea describe un único proceso del servidor, no toda la instancia, y no se actualiza por sí sola:
vuelve a cargarla para leerla de nuevo.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-tool-diagnostics" alt="Panel Herramientas en Diagnóstico de plugins, con el asignador PAC y Diagnóstico de herramientas abiertos">
</div>

---

## 🔗 Relacionado

- ℹ️ **[Acerca de](index.md)** — Versión, licencia e información del sistema
- 🧰 **[Herramientas](../../tools/index.md)** — Las propias herramientas
