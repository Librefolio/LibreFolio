# <img src="https://s.yimg.com/cv/apiv2/myc/finance/Finance_icon_0919_250x252.png" alt=""> Yahoo Finance

Yahoo Finance abarca acciones, ETF, fondos, índices y criptomonedas de bolsas de todo el mundo, y puedes
buscarlo por nombre o por ticker.

## 🔍 Qué ofrece

- **Precio actual**: el último precio que Yahoo informa para el ticker —en algunas bolsas puede estar
  retrasado.
- **Historial**: apertura, máximo, mínimo, cierre y volumen diarios, hasta donde se remonta Yahoo. Los cierres se guardan tal
  como los da la bolsa, sin el ajuste por los dividendos pagados desde entonces (un desdoblamiento ya está incorporado en
  los cierres de Yahoo y se registra como un evento).
- **Dividendos y desdoblamientos**: se registran como eventos del activo. Para una línea de Londres cotizada en peniques, el dividendo se
  guarda en libras (1,95 peniques son 0,0195 GBP).
- **Búsqueda**: por nombre o ticker.
- **Detalles**: tipo, divisa, ticker y, cuando Yahoo lo tiene, el ISIN. La descripción, el sector
  y el desglose sectorial de un fondo son los [datos de perfil](../detail/profile/index.md) del activo, que
  lee el enriquecedor de Yahoo.

## ✏️ Configúralo

**Buscar en línea** lo configura por ti. Manualmente, en **Asignación de proveedor**, elige
**Yahoo Finance**, establece **Tipo de identificador** en **TICKER** y escribe el ticker como **Identificador**.
No hay nada más que rellenar.

| Activo | Ticker |
|-------|--------|
| Apple Inc. | `AAPL` |
| Vanguard FTSE All-World (Xetra) | `VWCE.DE` |
| iShares Core S&P 500 (Milán) | `CSSPX.MI` |
| Bitcoin en dólares estadounidenses | `BTC-USD` |

Fuera de EE. UU., añade el sufijo de la bolsa al ticker: `.DE` para Xetra, `.MI` para Milán, `.AS` para
Ámsterdam.

Muchas líneas de Londres (sufijo `.L`) cotizan en peniques, que Yahoo informa como la divisa `GBp`.
LibreFolio guarda la divisa como `GBP` y los precios tal como los da Yahoo, en peniques, así que un
activo de este tipo debe tener **Unidades por precio unitario** establecido en 100, o su valor resultará 100 veces demasiado alto. Cuando
Yahoo informa `GBp`, al seleccionar la línea en **Buscar en línea** se establece 100, con una nota bajo el campo,
y **Preguntar al proveedor** propone ese valor si el campo indica otra cosa
([Comprobar los datos del proveedor](../create-edit/provider.md#provider-data-comparison)).

## ⚠️ Límites

- **ISIN** también funciona como **Tipo de identificador**, pero solo cuando Yahoo puede emparejarlo con un ticker: prefiere
  el ticker.
- **Limitación conocida: desdoblamientos.** Después de un desdoblamiento de acciones, Yahoo reescribe los cierres históricos (y los dividendos) para
  reflejar el nuevo número de acciones. Para el desdoblamiento 4:1 de Apple del 31 de agosto de 2020, el cierre del 28 de agosto de 2020 se da como
  124,81 en lugar de los 499 que realmente fue. Así, el valor de una posición en los días anteriores a un desdoblamiento puede salir
  dividido por la ratio del desdoblamiento (10 acciones × 124,81 = 1.248 en lugar de 4.990), y la rentabilidad da un salto el
  día del desdoblamiento. LibreFolio guarda estos cierres tal como Yahoo los da.
- Yahoo puede limitar la frecuencia de las solicitudes: LibreFolio pausa entonces las solicitudes durante un tiempo y sigue mostrando los
  últimos precios guardados. Algunos tickers tienen días sin datos.

??? info "Datos de una versión anterior"

    Los cierres de un activo de Yahoo guardados por una versión anterior llevan el ajuste por dividendos del día en que se leyeron,
    y los dividendos de una línea en peniques están en peniques. Nada los reescribe por sí solo: en la página Activos, define el periodo
    en **Todo** y haz clic en el botón ⟳ (**Sincronizar precios**) de la tarjeta del activo. Un diálogo avisa antes de sustituir los
    precios guardados y después todo el historial se vuelve a leer. Esto no cambia el
    comportamiento de los desdoblamientos que se describe más arriba.

## 🔗 Relacionado

- 🔌 **[Proveedores de activos](index.md)** — Compara los proveedores
- 🛠️ **Para desarrolladores: [Proveedor de Yahoo Finance](../../../developer/backend/assets/provider_yahoo_finance.md)** — Solicitudes, caché y eventos
