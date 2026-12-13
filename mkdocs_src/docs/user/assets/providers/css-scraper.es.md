# <img src="../../../../../static/cssscraper.png" alt=""> CSS Scraper

El CSS Scraper lee el precio de un activo desde cualquier página web pública, usando un selector CSS que apunta al número. Úsalo cuando ningún otro proveedor cubra el instrumento. En la lista **Proveedor**, se llama **CSS Web Scraper**.

## 🔍 Qué ofrece

- ✅ **Precio actual**: se lee de la página en cada sincronización, en la divisa que elijas.
- ❌ **Historial**: ninguno. Cada sincronización guarda el precio del día, así que el historial crece desde el día en que empiezas.
- ❌ **Búsqueda** y **detalles**: no hay — introduces tú mismo la dirección de la página y la configuración.

## 🧩 Configúralo

### 1️⃣ Copia el selector CSS del precio

El selector indica a LibreFolio qué elemento de la página contiene el precio.

=== "Chrome"

    1. Abre la página y haz clic derecho sobre el precio.
    2. Elige **Inspeccionar** (o pulsa `F12`): DevTools resalta el elemento del precio.
    3. Haz clic derecho sobre el elemento resaltado y luego **Copiar** → **Copiar selector**.

=== "Firefox"

    1. Abre la página y haz clic derecho sobre el precio.
    2. Elige **Inspeccionar** (o pulsa `F12`): el Inspector resalta el elemento del precio.
    3. Haz clic derecho sobre el elemento resaltado y luego **Copiar** → **Selector CSS**.

### 2️⃣ Rellena la configuración del proveedor

En **Asignación de proveedor**, elige **CSS Web Scraper** y pega la dirección de la página en **URL**. La configuración aparece bajo estas etiquetas:

| Ajuste | Obligatorio | Qué introducir |
|---|:---:|---|
| **Selector CSS del precio** | ✅ | El selector que copiaste, p. ej. `.summary-value strong` |
| **Divisa** | ✅ | La divisa del precio, p. ej. `EUR` |
| **Formato numérico** | — | `us` para `1,234.56` (el predeterminado) o `eu` para `1.234,56` |
| **Tiempo de espera (segundos)** | — | Segundos de espera para la página (predeterminado `30`) |
| **User-Agent** | — | Cómo se presenta LibreFolio al sitio (predeterminado `LibreFolio/1.0`) |

### 3️⃣ Pruébalo

Haz clic en **Probar configuración**: **Precio actual** debe mostrar el número que ves en la página. La ⚠️ en **Historial** es de esperar, ya que este proveedor no tiene historial.

!!! example "Un BTP en Borsa Italiana"

    - **URL**: `https://www.borsaitaliana.it/borsa/obbligazioni/mot/btp/scheda/IT0005634800.html?lang=en`
    - **Selector CSS del precio**: `.summary-value strong`
    - **Divisa**: `EUR`
    - **Formato numérico**: `us` — la página en inglés muestra `100.39`. La página en italiano (`lang=it`)
      muestra `100,39`, así que allí usa `eu`.

    Para los instrumentos cotizados en Borsa Italiana, el proveedor [Borsa Italiana](borsa-italiana.md)
    también proporciona su historial.

## 🛠️ Solución de problemas

**Probar la configuración** muestra qué ha fallado:

| Lo que ves | Qué hacer |
|---|---|
| **Instrumento no encontrado en el proveedor.** | Puede que el diseño de la página haya cambiado: vuelve a copiar el selector. |
| **No se pudo interpretar la respuesta del proveedor.** | Comprueba el **Formato numérico**. El elemento debe contener solo el número: los espacios, €, $, £, ¥ y % se ignoran, pero las letras como `EUR` no se ignoran. |
| **Error HTTP** o **Solicitud fallida** | Comprueba la URL; aumenta el **Tiempo de espera (segundos)** para un sitio lento. El error 403 significa que el sitio rechaza las visitas automatizadas. |
| **En pausa por demasiadas solicitudes hasta …** | El sitio rechazó la visita porque LibreFolio lo visitó con demasiada frecuencia: LibreFolio no volverá a visitarlo hasta entonces. Tus otros sitios no se ven afectados. |
| Un número incorrecto | El selector coincide con otro elemento (LibreFolio usa la primera coincidencia): hazlo más específico. |

## ⚠️ Límites

- LibreFolio lee la página tal como la envía el sitio, sin ejecutar sus scripts: un precio rellenado por JavaScript no se puede leer, ni tampoco las páginas que hay detrás de un inicio de sesión.
- Cuando el sitio cambia su diseño, el selector puede dejar de coincidir: vuelve a probar y copia uno nuevo.

## 🔗 Relacionado

- ✏️ **[Editor de datos](../detail/data-editor.md)** — Introduce o corrige precios a mano
- 🛠️ **Para desarrolladores: [Proveedor CSS Scraper](../../../developer/backend/assets/provider_cssscraper.md)** — Solicitud, análisis y códigos de error
