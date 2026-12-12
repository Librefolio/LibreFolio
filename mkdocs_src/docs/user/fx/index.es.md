# 💱 Tipos de cambio (Cambio de divisas)

LibreFolio convierte tus importes entre divisas con los tipos de cambio que se guardan aquí. Cada par de divisas
descarga sus tipos de cambio de un banco central (el ECB, el FED y [muchos más](providers/index.md)), o mantiene los tipos de cambio que introduzcas tú mismo.

---

## 📋 La página de lista de tipos de cambio

Abre **Tipos de cambio** desde la barra lateral para ver tus pares de divisas:

<div class="lf-screenshot-carousel" data-carousel="carousel-fx-list" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="fx" data-name="list" data-title="🔲 Vista de cuadrícula de tarjetas" alt="Página de lista de tipos de cambio (cuadrícula)">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="fx" data-name="list-table" data-title="📋 Vista de tabla de datos" alt="Página de lista de tipos de cambio (tabla)">
</div>

Cada par muestra sus banderas (p. ej. 🇪🇺 EUR → 🇺🇸 USD), su **último tipo de cambio**, la variación durante el periodo seleccionado
y un minigráfico. Cuando el gráfico agrupa los tipos de cambio por semana o por mes porque el trazado es demasiado
estrecho para tantos días, una insignia **Semanal** o **Mensual** en su esquina superior izquierda lo indica, como en la
[página de detalle](detail/chart.md). Una insignia ✏️ **Manual** marca los pares sin proveedor. Haz clic en un par para abrir
su [página de detalle](detail/index.md).

### 🔀 Tarjetas o tabla

- El interruptor de vista junto a **Añadir par** alterna entre tarjetas y tabla; LibreFolio recuerda tu
  elección.
- En la tabla, las columnas **Δ** muestran la variación durante el último día, durante el periodo y, en periodos
  largos, de 1 semana a 5 años. **Columnas** añade columnas ocultas, como los **Proveedores** de cada par.
- Selecciona filas para actuar sobre varios pares a la vez, desde la barra situada encima de la tabla (se mueve a la parte inferior al desplazarte), o haz clic con el botón derecho en una fila (en el móvil, mantén pulsado). Cada acción muestra sobre cuántos pares actúa: **Sincronizar** solo se aplica a los pares con proveedor.

### 🔍 Filtrar por divisa

Elige una divisa en **Filtrar por divisa** para mostrar solo sus pares, y una **Segunda divisa** para reducir
la lista a un solo par; ✕ borra ambas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="list-filtered" alt="Lista de tipos de cambio filtrada" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧰 Acciones de página y de pares

- El selector de **periodo** de la parte superior establece el rango de todos los gráficos y de las variaciones; en la vista de tarjetas,
  el icono de gráfico de líneas (información emergente **Mostrar absoluto**), **%** y el icono de calendario (**Rentabilidad móvil**) muestran todas las tarjetas como tipos de cambio, como variación porcentual o como rentabilidad móvil. La
  lista se abre en **Abs**; una vez que eliges una vista, se recuerda en este navegador.
- El botón de vista de una tarjeta alterna **%** → **Rentabilidad móvil** → **Abs** y muestra la vista a la que pasa. La
  tarjeta conserva su propia elección entre recargas hasta que cambias la barra de herramientas, lo que restablece la vista de todas las tarjetas.
  En **Rentabilidad móvil**, una tarjeta representa la rentabilidad móvil del tipo de cambio tal como la tarjeta muestra el par
  (invertido con ⇄: la rentabilidad del tipo invertido) y, por encima, representa las rentabilidades móviles de los pares FX
  comparados en esa tarjeta. El tipo de cambio y su variación en la parte superior permanecen tal cual, y con muy poco
  historial la tarjeta muestra un mensaje breve en lugar del gráfico. La ventana móvil es la definida en
  [Ajustes del gráfico](chart-settings.md).
- Una tarjeta representa las comparaciones guardadas en sus [Ajustes del gráfico](chart-settings.md), con otro par FX
  o con un activo. La línea de un activo es su precio en la propia divisa del activo, así que compárala en
  la vista **%**; los precios se cargan una vez para todas las tarjetas que comparan un activo.
- **Sincronizar todo** descarga nuevos tipos de cambio ([Sincronización](sync.md)); **Recargar todo** vuelve a leer los tipos de cambio
  almacenados. **Configuración** establece la apariencia de cada tarjeta ([Ajustes del gráfico](chart-settings.md)). Pasa
  el cursor sobre cualquiera de los tres durante medio segundo para leer qué hace.
- En una tarjeta, ⇄ invierte la dirección mostrada (USD → EUR en lugar de EUR → USD); los botones de la parte inferior
  permiten abrir sus propios ajustes del gráfico, **Sincronizar** o **Recargar** el par, o eliminarlo.

!!! warning "Eliminar un par elimina sus tipos de cambio"

    Eliminar un par elimina su configuración de proveedores **y todos sus tipos de cambio almacenados**, una vez que lo confirmes.

---

## 🔮 ¿Qué viene después?

### ➕ [Añadir un par](add-pair.md)

Crea un par con una ruta directa o en cadena.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="add-pair-routes" alt="Añadir par — rutas directas" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔄 [Sincronización](sync.md)

Descarga tipos de cambio, manualmente o de forma programada.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="sync-progress" alt="Progreso de la sincronización" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Página de detalle del par](detail/index.md)

Gráfico, señales, medidas, editor de tipos de cambio y proveedores.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-chart" alt="Gráfico de detalle FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚙️ [Ajustes del gráfico](chart-settings.md)

Apariencia del gráfico y señales superpuestas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="chart-settings" alt="Ventana de ajustes del gráfico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔌 [Proveedores](providers/index.md)

Los bancos centrales que lee LibreFolio, una página cada uno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="provider-config" alt="Configuración del proveedor" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>
