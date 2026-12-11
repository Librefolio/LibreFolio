# <img src="https://www.cbn.gov.ng/favicon.ico" alt="" width="32"> Central Bank of Nigeria (CBN)

El proveedor **Central Bank of Nigeria (CBN)** obtiene los tipos de cambio centrales publicados por el banco central de Nigeria, cotizados frente al naira (NGN), con un histórico que se remonta a 2001. Ofrece el tipo oficial del naira respecto del dólar estadounidense, de las principales divisas y del franco CFA de África Occidental.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio central diario, publicado en días hábiles nigerianos
- ✅ **Histórico**: desde el 10 de diciembre de 2001
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: NGN 🇳🇬
- **Frecuencia de actualización**: cada día hábil nigeriano
- **Clave de API**: no requerida

## 💰 Divisas admitidas

Una lista fija de 12 divisas, todas frente al NGN:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, DKK 🇩🇰
- **Otras**: CNY 🇨🇳, ZAR 🇿🇦, SAR 🇸🇦, AED 🇦🇪 (desde enero de 2026), XOF (franco CFA de África Occidental), XDR (el derecho especial de giro del FMI, que el banco llama SDR: una unidad de cuenta basada en una cesta de USD, EUR, CNY, JPY y GBP)

## 📝 Notas importantes

- **Formato de cotización**: los tipos se expresan en naira por cada unidad de la divisa extranjera (p. ej., 1 USD = 1353.4741 NGN el 13 de noviembre de 2026). LibreFolio normaliza el tipo en segundo plano.
- **Qué tipo se usa**: el tipo central, entre los tipos de compra y venta del banco.
- **Fuente no documentada**: los tipos provienen de los datos que hay detrás de la página web del banco, que no están documentados y pueden cambiar sin previo aviso. Si cambian, la actualización falla con un error claro en lugar de almacenar valores incorrectos. Las rutas que usan CBN lo muestran como una nota ⚠️.
- **Datos irregulares**: algunos días el banco incluye una divisa dos veces con dos tipos diferentes. LibreFolio omite ese día para esa divisa en lugar de adivinar.
- **Fuente y condiciones**: no se encontraron condiciones de uso en el sitio del banco. LibreFolio descarga los tipos solo para tu propia instancia. La descripción del proveedor indica la fuente: «Fuente: Central Bank of Nigeria».
