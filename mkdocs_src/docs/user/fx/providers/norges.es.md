# <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" alt=""> Norges Bank (NORGES)

El proveedor **Norges Bank (NORGES)** recupera los tipos de cambio diarios de Norges Bank, el banco central de Noruega, cotizados frente a la corona noruega (NOK). Además de las principales monedas, cubre varias monedas asiáticas y de mercados emergentes que el BCE no publica.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de referencia actualizado a diario
- ✅ **Historial**: desde 1980 para las monedas más antiguas (como USD y JPY), desde 1999 para el euro y, para las demás, desde fechas más recientes
- ❌ **Búsqueda**: no hay búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Moneda base**: NOK 🇳🇴
- **Frecuencia de actualización**: cada día hábil noruego, alrededor de las 16:00 CET
- **Clave de API**: no requerida (datos abiertos públicos)

## 💰 Monedas admitidas

Norges Bank publica tipos para unas 35 monedas. LibreFolio lee la lista del banco, por lo que se ajusta a lo que publica el banco. Entre ellas:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Europeas/Regionales**: SEK 🇸🇪, DKK 🇩🇰, ISK 🇮🇸, PLN 🇵🇱, CZK 🇨🇿, HUF 🇭🇺, RON 🇷🇴, TRY 🇹🇷
- **Globales / Emergentes**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, TWD 🇹🇼, ILS 🇮🇱, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **No publicadas por el BCE**: BDT 🇧🇩 (taka bangladesí), BYN 🇧🇾 (rublo bielorruso), MMK 🇲🇲 (kyat birmano), PKR 🇵🇰 (rupia paquistaní), VND 🇻🇳 (dong vietnamita)

Las monedas que el banco ya no publica (como el rublo ruso, la kuna croata y el lev búlgaro) no se ofrecen.

## 📝 Notas importantes

- **Formato de cotización**: los tipos se expresan como NOK por unidad de la moneda extranjera. Para algunas monedas, el banco publica la cotización de 100 unidades (p. ej., 100 JPY = 5,98 NOK): LibreFolio convierte esas cotizaciones a una unidad y normaliza el tipo internamente.
- **Tipos indicativos**: Norges Bank publica los tipos medios solo como indicación. Las rutas que usan NORGES lo muestran como una nota ℹ️.
- **Licencia**: Norges Bank publica sus datos abiertos bajo la Licencia noruega para datos gubernamentales abiertos (NLOD 2.0), que permite su reutilización gratuita con atribución.
- **Días festivos**: no se publican tipos los fines de semana ni en los días festivos noruegos.
