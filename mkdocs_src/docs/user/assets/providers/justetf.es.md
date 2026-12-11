# <img src="https://www.justetf.com/android-chrome-144x144.png?v2" alt=""> justETF

justETF proporciona los precios de los ETF europeos por su ISIN, en euros, dólares estadounidenses, francos suizos o libras esterlinas.
La descripción de un fondo y sus desgloses por país y sector provienen de sus
[datos de perfil](../detail/profile/index.md), que lee el enriquecedor de justETF.

## 🔍 Qué ofrece

- **Precio actual**: en EUR, el precio en vivo de la bolsa gettex; cuando no lo hay —y
  siempre en USD, CHF y GBP— el último precio diario.
- **Historial**: precios de cierre diarios en la divisa que elijas.
- **Dividendos**: las distribuciones que se muestran en el gráfico del fondo se convierten en eventos de dividendo.
- **Búsqueda**: por nombre, ticker, WKN o ISIN, entre los ETF listados en justETF.
- **Detalles**: el tipo, el ISIN y el ticker.

## ✏️ Configúralo

**Búsqueda en línea** te lo configura. De forma manual, en **Asignación de proveedor**:

1. Elige **JustETF** como **Proveedor**.
2. Escribe el **ISIN** del fondo, por ejemplo `IE00B4L5Y983` (iShares Core MSCI World).
3. En **Divisa del precio**, elige `EUR` (el valor por defecto), `USD`, `CHF` o `GBP`: todos los precios del activo se
   almacenan en esa divisa.

### 💱 Elige la divisa en la búsqueda {: #search-currency }

Cada ETF aparece cuatro veces en los resultados, una por divisa: 🇪🇺 EUR, 🇺🇸 USD, 🇨🇭 CHF y
🇬🇧 GBP — salvo que hayas elegido una [divisa preferida](#preferred-currency). 👑 marca la divisa
propia del fondo, en la que se calcula su NAV —no necesariamente la que usas para operar. Una línea al
pie de los resultados lo indica siempre que un resultado muestra 👑.

justETF convierte los precios en USD, CHF y GBP con sus propios tipos de cambio. ¿Tu divisa de
referencia es otra? Elige cualquiera de las cuatro: LibreFolio convierte con sus propios
[tipos de cambio](../../fx/index.md).

### ⭐ Tu divisa preferida {: #preferred-currency }

¿Siempre eliges la misma divisa? Elígela una vez como **Divisa preferida**, en **JustETF** dentro de
**Configuración › Plugins**, o con **Configurar** junto al proveedor en el diálogo del activo. Tus
búsquedas mostrarán entonces cada ETF una sola vez, en esa divisa, con 👑 solo en los fondos cuyo NAV se calcula en ella.
**Todas las divisas**, el valor por defecto, muestra las cuatro.

Es un ajuste personal: solo cambia tus propias búsquedas, nunca un precio ni un activo que ya
tengas. Consulta [Configuración de plugins](../../settings/plugins/search-preferences.md#search-preferences).

## ⚠️ Limitaciones

- Solo ISIN: para un ticker, usa [Yahoo Finance](yahoo-finance.md).
- Solo el precio en EUR está en vivo.
- LibreFolio lee el sitio web de justETF: un cambio en su sitio web puede hacer que los precios dejen de actualizarse hasta que se actualice LibreFolio.

## 🔗 Relacionado

- 🔌 **[Proveedores de activos](index.md)** — Compara los proveedores
- 🧩 **[Configuración de plugins](../../settings/plugins/index.md)** — Tu divisa preferida en la búsqueda
- 🛠️ **Para desarrolladores: [Proveedor JustETF](../../../developer/backend/assets/provider_justetf.md)** — Cotizaciones en vivo, gráficos y caché
