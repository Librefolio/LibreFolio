# <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" alt="" width="32"> Bank of Ghana (BOG)

El proveedor **Bank of Ghana (BOG)** obtiene los tipos de cambio interbancarios diarios publicados por el banco central de Ghana, cotizados frente al cedi (GHS). Además de las principales divisas, ofrece las divisas de los países vecinos de Ghana en África Occidental: la naira, el franco CFA de África Occidental, el dalasi y el leone.

## 📊 Capacidades

- ✅ **Precio actual**: tipo medio diario, en días hábiles de Ghana
- ✅ **Historial**: desde enero de 2020
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: GHS 🇬🇭
- **Frecuencia de actualización**: cada día hábil de Ghana
- **Clave de API**: no requerida

## 💰 Divisas admitidas

Una lista fija de 17 divisas, todas frente al GHS:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Nórdicas**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Otras**: CNY 🇨🇳, ZAR 🇿🇦
- **África Occidental**: NGN 🇳🇬, XOF (franco CFA de África Occidental), GMD 🇬🇲, SLE 🇸🇱

## 📝 Notas importantes

- **Formato de las cotizaciones**: la mayoría de los tipos se expresan en cedis por una unidad de la divisa extranjera (p. ej., 1 USD = 11,77 GHS el 19 de noviembre de 2026); la naira, el franco CFA, el dalasi y el leone se cotizan al revés, en unidades por un cedi (1 GHS = 117,50 NGN). LibreFolio normaliza el tipo de cambio de forma interna.
- **Qué tipo se usa**: el tipo medio, entre los tipos de compra y de venta del banco.
- **Historial desde 2020**: la tabla del banco se remonta a 1996, pero sus primeros años contienen cedis antiguos (anteriores a la redenominación de 2007) y muchos días con el valor de otra divisa. LibreFolio comienza en enero de 2020. Aun así puede aparecer algún día erróneo aislado (CNY el 28 de febrero de 2025).
- **El leone**: hasta el 10 de septiembre de 2026 el banco cotiza leones antiguos; LibreFolio los convierte a nuevos leones (SLE, 1 SLE = 1 000 leones antiguos).
- **El yen** tiene cuatro decimales (0,0736 GHS), por lo que su tipo varía en pasos de aproximadamente el 0,14 %.
- **No ofrecidos**: la uguiya mauritana, cuyo tipo en la tabla del banco es una paridad fija en lugar de un tipo de mercado, y la unidad de cuenta de la CEDEAO.
- **Fuente no documentada**: los tipos proceden de los datos que hay detrás de la página web del banco, que no están documentados y pueden cambiar sin aviso. Si cambian, la actualización falla con un error claro en lugar de almacenar valores incorrectos. Las rutas que usan BOG lo muestran como una nota ⚠️.
- **Fuente y condiciones**: el banco proporciona la información a modo de referencia general. LibreFolio descarga los tipos únicamente para tu propia instancia. La descripción del proveedor indica la fuente: «Fuente: Bank of Ghana».
