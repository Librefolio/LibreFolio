# <img src="https://www.bcb.gov.br/favicon.ico" alt=""> Banco Central do Brasil (BCB)

El proveedor **Banco Central do Brasil (BCB)** obtiene el boletín de cierre PTAX que el Banco Central do Brasil publica cada día hábil en Brasil: alrededor de 150 divisas cotizadas frente al dólar estadounidense (USD), así como el real brasileño (BRL). Al igual que la Banca d'Italia, cubre casi todas las divisas del mundo, por lo que una divisa como el naira nigeriano o el chelín keniano llega al dólar en un solo paso.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio de cierre diario, cada día hábil en Brasil
- ✅ **Historial**: desde el 1 de febrero de 1999
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: USD 🇺🇸
- **Frecuencia de actualización**: cada día hábil en Brasil; el boletín de cierre se publica alrededor de las 13:10, hora de Brasilia
- **Clave de API**: no requerida (datos abiertos públicos)

## 💰 Divisas compatibles

LibreFolio ofrece 152 divisas del boletín del BCB, además del dólar estadounidense y el real brasileño. Entre ellas:

- **Principales**: EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳
- **América Latina y el Caribe**: BRL 🇧🇷 (real brasileño), ARS 🇦🇷, CLP 🇨🇱, COP 🇨🇴, PEN 🇵🇪, MXN 🇲🇽, DOP 🇩🇴 (peso dominicano), VES 🇻🇪 (bolívar venezolano)
- **África**: NGN 🇳🇬 (naira nigeriano), KES 🇰🇪 (chelín keniano), UGX 🇺🇬 (chelín ugandés), GHS 🇬🇭 (cedi ghanés), EGP 🇪🇬 (libra egipcia), MAD 🇲🇦, ZAR 🇿🇦, XOF y XAF (francos CFA)
- **Asia y Oriente Medio**: VND 🇻🇳 (dong vietnamita), PKR 🇵🇰 (rupia pakistaní), BDT 🇧🇩, LKR 🇱🇰, AED 🇦🇪, SAR 🇸🇦, INR 🇮🇳, IDR 🇮🇩

El naira, los chelines, el cedi, el dong, la rupia pakistaní y el peso dominicano, entre muchos otros, no son publicados por el BCE.

## 📝 Notas importantes

- **Formato de cotizaciones**: el banco cotiza la mayoría de las divisas como unidades por cada dólar estadounidense (p. ej., 1 USD = 1348.365 NGN el 16 de noviembre de 2026), y unas pocas, como el euro y la libra, en dólares por cada unidad (1 EUR = 1.1007 USD). LibreFolio interpreta cada cotización correctamente y normaliza el tipo de cambio internamente.
- **Compra y venta**: el banco publica un tipo de compra y un tipo de venta; LibreFolio almacena su media.
- **A través del dólar**: todos los tipos de cambio del BCB se cotizan frente al dólar estadounidense, por lo que toda ruta que use BCB pasa por USD. El real brasileño procede del tipo de cambio del dólar que publica el propio banco.
- **El leone de Sierra Leona**: el banco lo publica en leones antiguos (SLL). LibreFolio lo almacena como el leone actual, SLE, dividido por 1000.
- **Nota en las rutas**: las rutas que usan BCB muestran estos datos como una nota ℹ️.
- **Días festivos**: no se publican tipos de cambio los fines de semana ni en los días festivos en Brasil.
- **Historial**: los tipos de cambio comienzan el 1 de febrero de 1999; para el bolívar venezolano (VES), desde el 4 de octubre de 2021, tras su redenominación. Una primera sincronización de todo el historial tarda unos tres segundos por divisa. Si sincronizas por primera vez muchas divisas del BCB al mismo tiempo (más de unas 35), es posible que algunas rutas no terminen a tiempo: vuelve a sincronizar unos minutos después y se reutilizarán los tipos de cambio ya descargados.
- **Fuente y licencia**: los tipos de cambio proceden del conjunto de datos PTAX del banco, publicado bajo la [Open Data Commons Open Database License (ODbL)](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios). La descripción del proveedor, que se muestra en el selector de rutas, indica la fuente: «Fuente: Banco Central do Brasil, PTAX, ODbL». Las paridades distintas de USD/BRL proceden de Refinitiv y no están garantizadas por el banco.
