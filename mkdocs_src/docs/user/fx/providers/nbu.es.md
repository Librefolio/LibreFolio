# <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" alt=""> Banco Nacional de Ucrania (NBU)

El proveedor **Banco Nacional de Ucrania (NBU)** obtiene los tipos de cambio oficiales diarios del Banco Nacional de Ucrania, cotizados frente a la grivna ucraniana (UAH). Además de las principales divisas, cubre varias divisas de Asia Central, el Cáucaso, Europa del Este, Oriente Medio y África del Norte que el BCE no publica.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio oficial actualizado a diario
- ✅ **Historial**: desde el 2 de septiembre de 1996, el primer día de la grivna
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio FX)

## 🔧 Especificaciones

- **Divisa base**: UAH 🇺🇦
- **Frecuencia de actualización**: todos los días, fines de semana y festivos incluidos (ver más abajo)
- **Clave de API**: no requerida (datos abiertos públicos)

## 💰 Divisas admitidas

El Banco Nacional de Ucrania publica tipos de cambio de unas 41 divisas. LibreFolio lee la lista del banco, por lo que sigue lo que publica el banco. Entre ellas:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Europeas/Regionales**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, PLN 🇵🇱, CZK 🇨🇿, HUF 🇭🇺, RON 🇷🇴, TRY 🇹🇷
- **Globales / Emergentes**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, ILS 🇮🇱, MYR 🇲🇾, THB 🇹🇭, MXN 🇲🇽, ZAR 🇿🇦, DZD 🇩🇿
- **No publicadas por el BCE**: KZT 🇰🇿 (tenge kazajo), GEL 🇬🇪 (lari georgiano), AZN 🇦🇿 (manat azerbaiyano), MDL 🇲🇩 (leu moldavo), RSD 🇷🇸 (dinar serbio), EGP 🇪🇬 (libra egipcia), LBP 🇱🇧 (libra libanesa), TND 🇹🇳 (dinar tunecino), SAR 🇸🇦 (riyal saudí), AED 🇦🇪 (dírham emiratí), BDT 🇧🇩 (taka bangladesí), VND 🇻🇳 (dong vietnamita)

El SDR (XDR) del FMI, la unidad de cuenta del FMI (una cesta de USD, EUR, CNY, JPY y GBP), se ofrece como cualquier otra divisa. El oro, la plata, el platino y el paladio, que el banco también incluye en su lista, no se ofrecen: no son divisas.

## 📅 Un tipo de cambio para cada día

El banco fija sus tipos de cambio en días hábiles, y cada tipo de cambio es válido **a partir del día siguiente**. Así, el tipo de cambio que LibreFolio muestra para un lunes es el que el banco fijó el viernes anterior. LibreFolio almacena cada tipo de cambio asociado al día en que es válido, igual que hace el banco.

Los fines de semana y los días festivos, el banco no fija un nuevo tipo de cambio: repite el último. Por lo tanto, el tipo de cambio fijado el viernes es válido el sábado, el domingo y el lunes:

| Día en que el tipo de cambio es válido | Día en que el banco lo fijó |
|-----------------------|---------------------|
| Viernes | Jueves |
| Sábado | Viernes |
| Domingo | Viernes |
| Lunes | Viernes |
| Martes | Lunes |

El banco ya publica por la tarde el tipo de cambio de mañana. LibreFolio todavía no lo almacena: una sincronización ese mismo día o posterior lo lee del banco.

## 📝 Notas importantes

- **Formato de cotizaciones**: los tipos de cambio se expresan en UAH por unidad de la divisa extranjera. Para algunas divisas, el banco cotiza más de una unidad (p. ej., 10 JPY = 2.84 UAH): LibreFolio convierte esas cotizaciones a una unidad y normaliza el tipo de cambio internamente.
- **Día de validez**: las rutas que usan NBU muestran la regla del día descrita arriba como una nota ℹ️.
- **Fuente**: las condiciones de uso del banco solicitan indicar la fuente de sus datos. La descripción del proveedor lo hace: «Fuente: Banco Nacional de Ucrania (bank.gov.ua)».
- **Historial**: los tipos de cambio comienzan el 2 de septiembre de 1996. Los valores anteriores estaban en karbovanets, la moneda anterior a la grivna, y no se descargan.
