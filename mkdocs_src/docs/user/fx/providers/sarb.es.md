# <img src="https://www.resbank.co.za/favicon.ico" alt="" width="32"> Banco de la Reserva de Sudáfrica (SARB)

El proveedor **Banco de la Reserva de Sudáfrica (SARB)** obtiene los tipos de cambio diarios del banco central de Sudáfrica, cotizados frente al rand sudafricano (ZAR). Además de las divisas principales, es una fuente diaria para las divisas del sur y del este de África, como el pula botsuano, el chelín keniano, el kwacha malauí, el kwacha zambiano y el metical mozambiqueño.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio diario, actualizado cada día hábil sudafricano
- ✅ **Historial**: desde 2010
- ❌ **Búsqueda**: No hay búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: ZAR 🇿🇦
- **Frecuencia de actualización**: cada día hábil sudafricano, aproximadamente a partir de las 10:30, hora de Sudáfrica
- **Clave de API**: No requerida

## 💰 Divisas admitidas

Una lista fija de 25 divisas, todas frente al ZAR:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, CAD 🇨🇦, NZD 🇳🇿
- **Europeas**: DKK 🇩🇰, NOK 🇳🇴, SEK 🇸🇪
- **Asia y Oriente Medio**: CNY 🇨🇳, HKD 🇭🇰, INR 🇮🇳, ILS 🇮🇱, KRW 🇰🇷, TWD 🇹🇼, THB 🇹🇭
- **África y América Latina**: BWP 🇧🇼, KES 🇰🇪, MWK 🇲🇼, MZN 🇲🇿, ZMW 🇿🇲, BRL 🇧🇷
- **Otras**: RUB 🇷🇺 (el tipo de cambio que publica el SARB, rublos por rand)

## 📝 Notas importantes

- **Formato de cotización**: el banco publica USD, GBP y EUR como rands por una unidad (1 USD = 17,2532 ZAR el 19 de noviembre de 2026), y las demás divisas como unidades por un rand (1 ZAR = 0,0488 CHF). LibreFolio normaliza el tipo de cambio de forma interna.
- **Redondeo**: el banco publica cuatro decimales, por lo que los valores pequeños «por rand» se redondean hasta aproximadamente un 0,1 % en el caso del franco suizo. Las rutas que utilizan SARB lo muestran como una nota ⚠️.
- **Naturaleza del tipo de cambio**: la media ponderada de los tipos de cambio de los bancos, aproximadamente a las 10:30, hora de Sudáfrica, con un tipo de cambio por día hábil. No se publica ningún tipo de cambio durante los fines de semana ni en los días festivos de Sudáfrica.
- **Historial**: LibreFolio descarga los tipos de cambio desde 2010, para que una primera actualización de muchas divisas se mantenga dentro de su límite de tiempo. El historial más antiguo del rand está disponible a través de los proveedores ECB y Banca d'Italia.
- **Fuente y condiciones**: las condiciones del banco no permiten copiar ni redistribuir su material sin su consentimiento por escrito. LibreFolio descarga los tipos de cambio únicamente para tu propia instancia. La descripción del proveedor indica la fuente: «Fuente: South African Reserve Bank».
