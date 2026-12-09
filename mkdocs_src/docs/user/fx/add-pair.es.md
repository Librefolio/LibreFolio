# ➕ Añadir un par de divisas

Un par indica a LibreFolio de dónde procede el tipo de cambio entre dos divisas: un proveedor de banco central,
una cadena de proveedores o tipos de cambio que introduces tú mismo.

Haz clic en **Añadir par** en la [página FX](index.md). La misma ventana se abre desde el panel, desde la
página de un activo y desde el paso Cambio del asignador PAC.

---

## 🧭 Añadir un par paso a paso

### 💱 Paso 1: Elige las dos divisas

En **Añadir nuevo par de divisas**, elige la **Divisa base** y la **Divisa cotizada**. Cada lista
oculta las divisas que ya forman par con la otra, así que un par no se puede añadir dos veces.

### 🛤️ Paso 2: Elige una ruta

Haz clic en **Añadir ruta de conversión** para ver todas las formas en que los proveedores pueden generar este tipo de cambio:

- 🔗 **Conversión directa (1 paso)** — un proveedor publica el par;
- 🔀 **Conversión en cadena** — pasos a través de otras divisas, agrupados por número de pasos; un grupo grande muestra sus
  primeras 200 rutas y un botón **Mostrar más** para las demás. La ventana ofrece las rutas más cortas disponibles y las de la longitud
  inmediatamente superior: con una ruta directa, las cadenas de 2 pasos; cuando la mejor opción disponible sean cadenas de 2 pasos, las de 3; y así
  sucesivamente, hasta 4 pasos. Cada paso adicional es una conversión más y una fuente más que debe publicar el mismo día;
- 🚫 **No utilizable** — proveedores que no pueden llegar a este par.

Filtra con el cuadro de búsqueda (proveedor, divisa o país) y luego haz clic en una ruta para añadirla.

<div class="lf-screenshot-carousel" data-carousel="carousel-fx-routes" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="fx" data-name="add-pair-routes" data-title="🔗 Rutas directas" alt="Añadir par — Rutas directas">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="fx" data-name="add-pair-chain" data-title="🔀 Rutas en cadena (múltiples saltos)" alt="Añadir par — Rutas en cadena">
</div>

??? tip "🛟 Rutas de respaldo — cuando añades más de una"

    LibreFolio usa la ruta **#1** primero e intenta la **#2** si falla durante una sincronización, y así sucesivamente. Arrastra
    las rutas para reordenarlas; 🗑️ elimina una y ⚠️ muestra una nota de su proveedor.

??? note "🔀 Crear también pares intermedios — cuando eliges una ruta en cadena"

    Marca **Crear también pares intermedios** para guardar cada paso como un par propio. Después puedes
    sincronizar cada paso por separado y convertir también a la divisa intermedia: una cadena solo almacena
    el tipo de cambio de su propio par.

??? note "✏️ Sin ruta — solo tipos de cambio manuales"

    Puedes guardar sin una ruta y luego introducir tú mismo los tipos de cambio en el
    [Editor de datos](detail/data-editor.md) del par.

### 💾 Paso 3: Guardar

Haz clic en **Guardar configuración**; la ventana se cierra de inmediato.

- **Con un proveedor**, LibreFolio descarga el **historial completo** del par hasta hoy, independientemente del
  periodo que muestre la página, incluidos los pares intermedios. Un mensaje informa del resultado, en verde solo
  si todo funcionó.
- **Sin un proveedor**, un mensaje confirma que se ha creado el par.

Haz clic en el nombre del par en el mensaje para abrir su página.

---

## 🛤️ Rutas directas y en cadena

Una **ruta directa** usa un único proveedor que publica ambas divisas, como el ECB para
EUR 🇪🇺 / USD 🇺🇸. Cuando ningún proveedor publica el par, una **ruta en cadena** multiplica los tipos de cambio de
sus pasos. Un par X / Y, por ejemplo, puede seguir X → EUR → Y, con cada paso a cargo de un proveedor que lo publique:

$$
r_{X\to Y} = r_{X\to\text{EUR}} \times r_{\text{EUR}\to Y}
$$

- Una cadena tiene un tipo de cambio solo en los días en que **cada paso** tiene uno.
- Si un paso falla durante una sincronización, falla toda la cadena: las cadenas más cortas son más fiables.
- El tipo de cambio de una cadena puede diferir ligeramente de una cotización directa del mercado.

---

## 🔗 Relacionado

- 🔄 **[Sincronización](sync.md)** — Volver a descargar los tipos de cambio más tarde
- 🔌 **[Configuración del proveedor](detail/provider.md)** — Cambiar las rutas de un par después de crearlo
- 🧑‍💻 Para desarrolladores: **[Configuración y rutas FX](../../developer/backend/fx/configuration/index.md)** y **[Algoritmo de la cadena FX](../../developer/frontend/fx-chain-algorithm.md)**
