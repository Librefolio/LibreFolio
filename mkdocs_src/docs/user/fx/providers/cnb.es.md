# <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" alt="" width="32"> Banco Nacional Checo (CNB)

El proveedor **Banco Nacional Checo (CNB)** obtiene el fixing de tipos de cambio del banco central checo, cotizado frente a la corona checa (CZK). Además de las principales divisas, es una fuente diaria para las divisas de Europa central, como el florín húngaro, el zloty polaco y el leu rumano, con un historial que se remonta a 1991.

## 📊 Capacidades

- ✅ **Precio actual**: fixing diario, actualizado cada día hábil checo
- ✅ **Historial**: desde 1991
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: CZK 🇨🇿
- **Frecuencia de actualización**: cada día hábil checo, alrededor de las 14:30, hora de Praga
- **Clave de API**: no se requiere (archivos públicos)

## 💰 Divisas compatibles

El CNB fija alrededor de 30 divisas. LibreFolio lee la lista del banco, por lo que sigue lo que publica el banco. Entre ellas:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, CAD 🇨🇦, NZD 🇳🇿
- **Europeas/regionales**: HUF 🇭🇺, PLN 🇵🇱, RON 🇷🇴, DKK 🇩🇰, SEK 🇸🇪, NOK 🇳🇴, ISK 🇮🇸, TRY 🇹🇷
- **Globales / emergentes**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, ILS 🇮🇱, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **Otras**: XDR (los Derechos Especiales de Giro del FMI)

Las «otras divisas» del banco, publicadas una vez al mes, no se ofrecen: Banca d'Italia (BDI) las publica todos los días.

## 📝 Notas importantes

- **Formato de cotizaciones**: los tipos se expresan en CZK por una unidad de la divisa extranjera (p. ej., 1 USD = 22,219 CZK el 19 de noviembre de 2026). El banco cotiza algunas divisas por 100 o 1000 unidades; LibreFolio las divide por ti.
- **Solo en los días de fixing**: el fixing se declara en los días hábiles checos y permanece válido hasta el siguiente. LibreFolio almacena solo los días de fixing, tal como los enumera el banco. Las rutas que utilizan el CNB muestran esto como una nota ℹ️.
- **Unidades pequeñas**: algunas divisas tienen tres decimales por cada 100 o 1000 unidades (1000 IDR = 1,218 CZK), por lo que sus tipos se mueven en incrementos de hasta aproximadamente el 0,1 %.
- **Antes de 1993**: hasta el 8 de febrero de 1993, los tipos son los de la corona checoslovaca, que la corona checa sustituyó a la par: el historial continúa sin interrupción.
- **Historial por divisa**: cada divisa comienza cuando el CNB empezó a fijarla (por ejemplo, el florín en 1997).
- **Fuente**: las condiciones de uso del banco permiten reutilizar sus datos y solicitan que se cite al CNB como fuente. La descripción del proveedor así lo hace: «Fuente: el CNB».
