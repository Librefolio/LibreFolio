# 🧩 Diagnóstico de plugins

La sección plegable **Diagnóstico de plugins** informa del estado de los registros de plugins — **Activos**
(proveedores de precios), **Enriquecedores**, **FX** (proveedores de tipos de cambio), **BRIM** (importadores de brókers), **Señales**
(indicadores) y **Riesgo** (análisis de riesgos) — y, debajo de ellos, del estado de las **Herramientas**.

Cada registro aparece marcado como **Todo cargado** (verde) o enumera los **plugins que no se pudieron importar** (rojo), con el nombre del archivo y el error subyacente. Si un proveedor, enriquecedor, importador, indicador o análisis de riesgos que esperabas encontrar falta en el resto de la aplicación, este panel te dice por qué: un plugin que no se carga al iniciar simplemente no queda registrado.
<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-plugin-diagnostics" alt="Sección plegable de diagnóstico de plugins en la pestaña Acerca de">
</div>

---

## 🧰 Herramientas y diagnóstico de herramientas {: #tool-diagnostics }

Debajo de los registros, el panel **Herramientas** muestra el catálogo de [Herramientas](../../tools/index.md). Es
de solo lectura —no se ejecuta ningún cálculo, sondeo ni reparación— y solo se carga cuando abres
**Diagnóstico de plugins**; **Recargar** lo vuelve a leer. Para cada herramienta ves su nombre y descripción,
un enlace a la **Documentación**, su código y `Version: <contract_version>`, y si se incluye una interfaz
compatible en el frontend que estás ejecutando. La versión de implementación no se muestra
aquí, y el par de versiones `Backend/API · UI` aparece solo en las tarjetas de la página de Herramientas y en la
cabecera de una herramienta abierta.

Abre **Diagnóstico de herramientas** para cargar una instantánea del proceso del servidor que respondió:

- el **Ámbito de la instantánea** y el **identificador del proceso de la API**;
- la **Instantánea del pool de ejecución**: si el pool está disponible, los trabajos activos, en cola, pendientes,
  completados y fallidos, y los carriles degradados;
- las **Herramientas cargadas en este proceso de la API**, cada una con su nombre, código y versión de contrato, y
  los **fallos de descubrimiento** que haya;
- los **Límites efectivos de la plataforma**, en su propia sección plegable.

La instantánea describe un único proceso del servidor, no toda la instancia, y no se actualiza por sí sola:
vuelve a cargarla para leerla de nuevo.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-tool-diagnostics" alt="Panel Herramientas en Diagnóstico de plugins, con el asignador PAC y Diagnóstico de herramientas abiertos">
</div>
