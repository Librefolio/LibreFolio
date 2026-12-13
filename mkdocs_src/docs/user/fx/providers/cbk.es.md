# <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" alt="" width="32"> Banco Central de Kenia (CBK)

El proveedor **Banco Central de Kenia (CBK)** obtiene los tipos de cambio diarios publicados por el banco central de Kenia, cotizados frente al chelín keniano (KES), con un historial que se remonta a 2004. Además de las principales monedas, incluye los chelines de Uganda y Tanzania y los francos de Ruanda y Burundi.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio diario, en días hábiles de Kenia
- ✅ **Historial**: diario desde el 2 de noviembre de 2004
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Moneda base**: KES 🇰🇪
- **Frecuencia de actualización**: cada día hábil en Kenia
- **Clave de API**: no requerida

## 💰 Monedas admitidas

Una lista fija de 21 monedas, todas cotizadas frente al KES:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺
- **Nórdicas**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Asia y Oriente Medio**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, SAR 🇸🇦, AED 🇦🇪
- **África**: ZAR 🇿🇦, UGX 🇺🇬, TZS 🇹🇿, RWF 🇷🇼, BIF 🇧🇮

## 📝 Notas importantes

- **Formato de cotización**: la mayoría de los tipos se expresan en chelines por una unidad de la moneda extranjera (p. ej., 1 USD = 129,99 KES el 19 de noviembre de 2026); el yen se cotiza por 100 yenes; los chelines ugandeses y tanzanos y los francos ruandeses y burundeses se cotizan al revés, en unidades por un chelín keniano (1 KES = 32,27 UGX). LibreFolio normaliza el tipo de forma interna.
- **El método cambió en enero de 2024**: desde el 5 de enero de 2024, el tipo es una media ponderada de las operaciones entre bancos; antes, era la media de los tipos de compra y venta de las principales entidades en la apertura. Un gráfico que abarque esa fecha puede mostrar un pequeño salto.
- **Dos decimales**: desde 2026, el banco publica dos decimales. Para una moneda de poco valor frente al chelín, la precisión es escasa: la rupia india vale 1,39 KES, por lo que cada incremento representa aproximadamente el 0,7 %.
- **Fuente no documentada**: los tipos provienen de los datos que hay detrás de las páginas web del banco, que no están documentados y pueden cambiar sin previo aviso. Si cambian, la actualización falla con un error claro en lugar de almacenar valores incorrectos. Las rutas que usan CBK muestran esto como una nota ⚠️.
- **Datos irregulares**: algunos días el banco incluye una moneda dos veces con dos tipos diferentes. LibreFolio omite ese día para esa moneda en lugar de adivinar. Algunas filas antiguas contienen los tipos de otro día (dos filas anteriores a noviembre de 2004 y una fila en un domingo de 2015): LibreFolio también las omite.
- **Fuente y condiciones**: no se encontraron términos de uso en el sitio web del banco. LibreFolio descarga los tipos solo para tu propia instancia. La descripción del proveedor indica la fuente: «Fuente: Central Bank of Kenya».
