# <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" alt=""> Banco de Canadá (BOC)

El proveedor **Banco de Canadá (BOC)** obtiene los tipos de cambio promedio diarios del Banco de Canadá, cotizados frente al dólar canadiense (CAD). Además de las principales divisas, es una útil segunda fuente para divisas latinoamericanas y asiáticas como el peso mexicano, el real brasileño, la rupia india y el nuevo dólar taiwanés, y cubre el sol peruano, que el BCE no publica.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio promedio diario, actualizado cada día hábil canadiense
- ✅ **Historial**: desde el 3 de enero de 2017
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: CAD 🇨🇦
- **Frecuencia de actualización**: cada día hábil canadiense, como muy tarde a las 16:30 ET
- **Clave de API**: no requerida (datos abiertos públicos)

## 💰 Divisas admitidas

El Banco de Canadá publica tipos de cambio para unas 24 divisas. LibreFolio lee la lista del banco, por lo que sigue lo que el banco publica. Entre ellas:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, NZD 🇳🇿
- **Europeas/Regionales**: SEK 🇸🇪, NOK 🇳🇴, PLN 🇵🇱, TRY 🇹🇷
- **Globales / Emergentes**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, TWD 🇹🇼, MYR 🇲🇾, THB 🇹🇭, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **No publicadas por el BCE**: PEN 🇵🇪 (sol peruano)

No se ofrecen las divisas que el banco ya no publica (como el dong vietnamita, el rublo ruso y el riyal saudí).

## 📝 Notas importantes

- **Formato de cotización**: los tipos se expresan en CAD por cada unidad de la divisa extranjera (p. ej., 1 USD = 1.4257 CAD el 13 de noviembre de 2026). LibreFolio normaliza el tipo de cambio internamente.
- **Tipos indicativos**: el Banco de Canadá publica promedios diarios a modo indicativo, no como índice de referencia para transacciones. Las rutas que usan BOC lo muestran con una nota ⚠️, junto con el redondeo de IDR y KRW que se describe más abajo.
- **Pocos dígitos en algunas divisas**: el banco publica la rupia indonesia y el won surcoreano con pocos dígitos (1 IDR = 0.000078 CAD). Por tanto, sus tipos de cambio del BOC están redondeados, lo que puede suponer un error de hasta aproximadamente un 1 % en el caso de la rupia.
- **Días festivos**: no se publican tipos de cambio los fines de semana ni en los días festivos canadienses (por ejemplo, el 11 de noviembre, Día del Recuerdo).
- **Historial**: los tipos de cambio comienzan el 3 de enero de 2017. Los antiguos tipos de cambio de mediodía del banco son otra serie, calculada de otra forma, y no se descargan.
- **Fuente**: las condiciones de uso del banco piden citar al Banco de Canadá como fuente de sus datos. La descripción del proveedor lo hace: «Fuente: Banco de Canadá».
