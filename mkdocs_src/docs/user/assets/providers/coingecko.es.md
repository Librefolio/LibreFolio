# <img src="https://www.coingecko.com/favicon.ico" alt=""> CoinGecko

CoinGecko pone precio a las criptomonedas: bitcoin, ether, stablecoins y miles de tokens, en tu propia divisa. También es
una fuente de su [perfil](#profile): qué es la moneda, su sitio web, su capitalización de mercado. Ambas cosas necesitan una
cuenta gratuita de CoinGecko y su clave de API, que un administrador configura una sola vez para toda la instancia.

**[Powered by CoinGecko](https://www.coingecko.com/)**

## 🔍 Qué ofrece

- **Precio actual**: el precio más reciente de la moneda, en la divisa que elegiste para el activo. LibreFolio vuelve a
  preguntar cada 30 minutos por defecto.
- **Historial**: un precio de cierre por día. Las criptomonedas cotizan todo el día: el cierre de cada día es el precio a
  medianoche UTC.
- **Búsqueda**: por nombre o símbolo («bitcoin», «BTC»), primero las monedas más grandes.
- **Detalles**: el nombre, el tipo (Cripto), el logotipo y el símbolo como ticker.
- **Perfil**: la descripción, el sitio web y los demás datos de la pestaña **Perfil** ([más abajo](#profile)).

## 🔑 Qué necesitas

- **Una cuenta gratuita de CoinGecko** con una clave de API **Demo** ([cómo obtenerla y configurarla](../../settings/coingecko-key.md)). No
  requiere tarjeta de crédito. El plan Demo permite 10 000 llamadas al mes y 100 por minuto ([planes de
  CoinGecko](https://www.coingecko.com/en/api/pricing)): más que suficiente para una cartera personal (ver [Créditos](#credits)).
- **Un administrador** introduce la clave en **Configuración › Plugins**, en la tarjeta **CoinGecko**, bajo **Ajustes compartidos**: **Clave API** y **Plan** «Demo (gratuito)». Como alternativa, puede configurarla el entorno del servidor
  (`LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`). La clave es un [secreto](../../settings/plugins/secrets.md#secrets): una vez guardada,
  nadie puede volver a leerla.
- **Un LibreFolio autoalojado.** CoinGecko está pensado para instancias que ejecutas tú mismo ([por qué](#self-hosted)); un servicio
  alojado puede desactivarlo.

Hasta que se configure la clave, CoinGecko está [por configurar](../../settings/plugins/status.md#configured): su chip en **Buscar en línea**
está desactivado, no puedes asignarlo a un activo y no se lee ningún perfil de CoinGecko.

## ✏️ Configúralo

**Buscar en línea** lo configura por ti: busca «bitcoin» y elige el resultado de CoinGecko. LibreFolio rellena el nombre,
el tipo y la divisa, y el símbolo de la moneda como ticker. El CoinGecko ID (`coingecko:bitcoin`) se suma a los demás
identificadores del activo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="coingecko-search" alt="La ventana Añadir activo: Buscar en línea «bitcoin» con tres resultados de CoinGecko — Bitcoin, Wrapped Bitcoin y Bitcoin Cash —, cada uno con su CoinGecko ID, su divisa y su tipo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

A mano, en **Asignación de proveedor**:

1. Elige **CoinGecko** como **Proveedor**.
2. Escribe el **ID de CoinGecko** de la moneda: el nombre propio que CoinGecko le da, como `bitcoin`, `ethereum` o `usd-coin`. Es la
   última parte de la dirección de la moneda en coingecko.com (`coingecko.com/en/coins/bitcoin`).
3. En **Moneda del precio**, elige la divisa propia del activo (EUR por defecto). Debe ser la divisa del activo: un
   precio en otra no se guarda.

### ⭐ Tu divisa preferida {: #preferred-currency }

La búsqueda muestra cada moneda en una sola divisa. Elígela como **Moneda preferida** en la tarjeta **CoinGecko**, bajo
**Precios**, en **Configuración › Plugins**, o con **Configurar** junto al proveedor en el diálogo del activo (EUR por defecto). Es un
ajuste personal: cambia solo tus propias búsquedas, nunca un precio ni un activo que ya tengas.

## 👤 El perfil {: #profile }

CoinGecko es también un [enriquecedor](../detail/profile/enrichers.md): una fuente que rellena la pestaña **Perfil** de la página del activo,
**solo para criptomonedas**. Lee:

| Elemento | Qué obtienes |
|---|---|
| **Descripción** | El texto propio de CoinGecko, en inglés |
| **Sitio web** | La página de inicio de la moneda, como enlace |
| **Fecha de lanzamiento** | El día de lanzamiento de la moneda: el día de su primer bloque. Muchos tokens no tienen fecha de lanzamiento |
| **Capitalización de mercado** | En la divisa que elijas ([más abajo](#market-cap-currency)), con la fecha del día que da CoinGecko. Se actualiza con la lectura semanal, no con el precio. CoinGecko escribe 0 cuando no la conoce: entonces LibreFolio no muestra nada |
| **Categorías** | Las palabras propias de CoinGecko, todas ellas, como un solo texto. Mezclan cosas distintas: tipos de moneda, los ecosistemas en los que vive, los índices que la contienen |

Nunca rellena la **forma jurídica** ni la oferta de la moneda: CoinGecko no indica la primera, y el perfil no tiene espacio
para la segunda. Lo que CoinGecko no proporciona se queda vacío.

### 🔎 Vincúlalo a una moneda

Abre la ventana **Enriquecedores** desde el formulario del activo ([Elegir los enriquecedores](../detail/profile/enrichers.md#choose-enrichers)):

- **Una moneda de la que CoinGecko ya tiene precio** se reconoce al instante, cuando se abre la ventana. CoinGecko aparece en
  **Enriquecedores elegidos** ya vinculado, con la divisa de sus precios; en un activo que ya tiene otros enriquecedores,
  espera en **Fuera de la lista**, con **+**.
- **Cualquier otra moneda** (con precio de otro proveedor, o a mano): usa **Buscar en línea** y escribe su nombre o su símbolo. Muchas
  monedas comparten símbolo: comprueba el nombre antes de añadir una.
- **A mano**: el identificador es el **ID de CoinGecko**, el mismo que para los precios (`bitcoin`). **Probar el vínculo** indica
  qué moneda encuentra.

Después pulsa **Usar estos enriquecedores** y guarda el activo. A partir de ahí, el perfil se lee una vez a la semana y cuando pulsas
**[Realinear](../detail/profile/realign.md)**.

### 💶 Divisa de la capitalización de mercado {: #market-cap-currency }

Abre la fila de CoinGecko en la ventana **Enriquecedores** (✏️, **Cambiar el vínculo**) y elige **Moneda de la capitalización**. Es EUR por defecto, o la divisa de los precios cuando CoinGecko pone precio a la moneda. Cambia solo la capitalización
de mercado, nunca un precio.

## 📅 Un año de historial {: #one-year }

El plan Demo gratuito ofrece los **últimos 365 días** de precios, no más. Cuando pides un inicio más antiguo (un activo nuevo pide
todo su historial), LibreFolio guarda el año que obtiene y el resultado de la sincronización indica desde qué día empiezan los precios.

Los precios que guarda LibreFolio se conservan: el historial crece un día cada día. Para los años anteriores:

1. Busca los precios diarios antiguos en otro sitio, por ejemplo en la web de un exchange o en una hoja de cálculo que mantengas.
2. Abre el activo y después el [Editor de datos](../detail/data-editor.md).
3. Cárgalos con **Importar CSV** ([cómo](../detail/data-editor.md#import-from-csv)).

Un plan de pago de CoinGecko ofrece más historial: dos años en Basic, hasta 2013 desde Analyst en adelante. Configura su clave y elige
el plan «Pro (de pago)».

## 🪙 Créditos {: #credits }

Cada llamada a CoinGecko gasta un crédito de la cuenta. LibreFolio pide el precio actual de **todos tus
activos de CoinGecko en una sola llamada**, así que el coste depende poco de cuántos tengas. Con la actualización predeterminada de
30 minutos, un mes de precios cuesta aproximadamente:

| Activos de CoinGecko | 5 | 20 | 50 |
|---|---|---|---|
| Créditos al mes | ~1 800 | ~2 700 | ~4 400 |

Para gastar menos, un administrador puede configurar una **Actualización del precio** más larga (60, 120 o 240 minutos) en la tarjeta
**CoinGecko**, bajo **Precios**, en **Configuración › Plugins**. El [Panel para desarrolladores](https://www.coingecko.com/en/developers/dashboard) de CoinGecko muestra
el uso exacto de la cuenta.

LibreFolio lleva su propio recuento: el bloque **Llamadas** de la tarjeta **CoinGecko**, bajo **Ajustes compartidos**, muestra las llamadas
de esta instancia, y un administrador puede poner un tope a cada ventana, por ejemplo, fijar el límite del mes por debajo de los créditos del plan
(ver **Llamadas y sus límites** en [Configuración de plugins](../../settings/plugins/index.md)). El mes de CoinGecko puede empezar de nuevo en un día distinto al de
LibreFolio, así que los dos recuentos pueden no coincidir.

El [perfil](#profile) gasta los mismos créditos, aparte de la tabla:

- **La lectura semanal: un crédito por moneda**, unos 4–5 al mes por cada moneda vinculada al perfil de CoinGecko. Una lectura que pides
  tú (**Realinear**, **Consultar**) cuesta lo mismo, salvo que los mismos datos ya se hayan leído en la última hora.
- **Un crédito cada vez que LibreFolio pregunta a CoinGecko qué es una moneda**: cuando la ventana **Enriquecedores** la reconoce, por cada
  búsqueda y por cada **Probar el vínculo**.

Los precios y el perfil se suman en ese bloque **Llamadas**. Cuando uno de esos límites se agota, LibreFolio no hace más llamadas a
CoinGecko, ni para precios ni para el perfil, hasta que la ventana del límite vuelva a empezar: las búsquedas y las pruebas también se rechazan,
y puedes volver a intentarlo más tarde. Lo que ya está guardado se conserva.

## 🏷️ Términos y atribución {: #attribution }

Los precios y los datos del perfil son de CoinGecko, bajo los [términos de la API de CoinGecko](https://www.coingecko.com/en/api_terms): quien crea
la clave los acepta. Léelos. Entre otras cosas, desaconsejan conservar los datos de CoinGecko, mientras que LibreFolio guarda
cada precio que obtiene y cada valor de perfil que lee, sea cual sea la fuente. También piden que los datos se muestren con
**«Powered by CoinGecko»** y un enlace a su sitio. LibreFolio lo muestra en las propias páginas de CoinGecko: en la parte superior de esta página
y en la tarjeta de CoinGecko, bajo **Precios**, en **Configuración › Plugins**. Las páginas del activo, incluida su pestaña **Perfil**, no
lo repiten: un activo de CoinGecko lleva el icono de CoinGecko, y su página enlaza a la moneda en coingecko.com.

### 🏠 Instancias autoalojadas {: #self-hosted }

Los precios y el perfil de CoinGecko están pensados para instancias autoalojadas, las que ejecutas tú mismo. Nada en el código de LibreFolio
los bloquea fuera de ellas. El administrador que activa CoinGecko para un servicio de pago o alojado, o que usa un plan de pago
de CoinGecko, es el responsable de respetar los términos de CoinGecko.

## ⚠️ Límites

- **Un año de historial** en el plan gratuito ([más arriba](#one-year)).
- **Sin volumen**: el volumen de CoinGecko suma todos los exchanges, así que LibreFolio no lo usa.
- **Precios muy pequeños** conservan sus primeras 15 cifras significativas, sin importar cuántos ceros sigan a la coma: una moneda que vale 0,0000000000001234 se guarda tal cual.
- **El perfil es solo para cripto**: CoinGecko no se ofrece como enriquecedor para ningún otro tipo de activo.
- **La clave es de la instancia**: los activos de CoinGecko, los precios y el perfil de todos los usuarios gastan los créditos de la misma cuenta.

## 🔗 Relacionado

- 🔌 **[Proveedores de activos](index.md)** — Compara los proveedores
- 👤 **[Perfil](../detail/profile/index.md)** — La pestaña Perfil, sus enriquecedores y cuándo leen
- 🔑 **[Obtener y configurar la clave de CoinGecko](../../settings/coingecko-key.md)** — De no tener cuenta al primer precio
- 🧩 **[Configuración de plugins](../../settings/plugins/index.md)** — La clave, el plan y tu divisa preferida
- ✏️ **[Editor de datos](../detail/data-editor.md)** — Importa los precios más antiguos
- 🛠️ **Para desarrolladores: [Proveedor de CoinGecko](../../../developer/backend/assets/provider_coingecko.md)** — El SDK, los
  cierres diarios y los errores
- 🛠️ **Para desarrolladores: [el enriquecedor de CoinGecko](../../../developer/architecture/patterns/enricher_plugin_guide/core.md#coingecko)** —
  El perfil, en la misma cuenta
