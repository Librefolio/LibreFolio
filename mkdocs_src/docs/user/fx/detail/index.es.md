# 🔍 Página de detalle del par

Haz clic en un par en la [lista de FX](../index.md) para abrir su página: un gráfico grande de sus tipos de cambio, con herramientas
para analizar, editar y configurar el par.

---

## 🗺️ La página de un vistazo

- **Encabezado** — ⇄ intercambia la dirección del par y la tarjeta de la lista se actualiza en consecuencia (con cambios sin guardar en el
  editor de tipos de cambio, LibreFolio pregunta primero); ← vuelve a la lista.
- **Barra de herramientas** — el periodo, el último tipo de cambio con su variación, y los botones **Exportación IA**, **Proveedores**,
  **Sincronizar** y **Recargar**. **Recargar** vuelve a leer los tipos de cambio almacenados; **Sincronizar** descarga nuevos,
  consulta [Sincronización](../sync.md).
- **Debajo** — el panel **Señales** plegado, el gráfico, luego el panel **Medidas** plegado.

---

## 🧭 Características

### 📈 [Gráfico interactivo](chart.md)

El historial de tipos de cambio, con zoom, desplazamiento, una vista **Abs** / **%** y preajustes de periodo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-chart" alt="Gráfico de detalle FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Señales](signals.md)

Indicadores, comparaciones y curvas de índices de referencia dibujadas en el gráfico; diez indicadores funcionan con tipos de cambio de pares FX.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-signals" alt="Panel de señales FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📐 [Medidas](measures.md)

La variación, la variación en % y la tasa anual entre dos puntos del gráfico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-measures" alt="Panel de medidas FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ✏️ [Editor de datos](data-editor.md)

Añade, edita o elimina tipos de cambio individuales, o importa muchos tipos de cambio a la vez desde un archivo CSV.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-editor" alt="Editor de datos FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚙️ [Configuración del proveedor](provider.md)

**Proveedores** cambia el origen de los tipos de cambio: el proveedor, las rutas de respaldo y las cadenas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="provider-config" alt="Configuración del proveedor" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧠 Exportación IA

**Exportación IA** prepara una instantánea del par, o una solicitud de **Análisis del par de divisas** o de **Impacto de la exposición FX**,
para pegar en un asistente de IA. Impacto de exposición a FX solo cuenta el efectivo y las posiciones
mantenidas directamente en las monedas del par: no analiza el contenido de los fondos. Consulta
[Exportación IA de FX](../../ai-export/fx.md).

---

## 🔗 Relacionado

- ⚙️ **[Ajustes del gráfico](../chart-settings.md)** — Aspecto del gráfico y señales superpuestas
- 📋 **[Resumen de FX](../index.md)** — Volver a la página de la lista de FX
