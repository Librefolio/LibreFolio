# <img src="https://nbp.pl/favicon.ico" alt="" width="32"> Narodowy Bank Polski (NBP)

El proveedor **Narodowy Bank Polski (NBP)** obtiene los tipos de cambio medios publicados por el banco central de Polonia, cotizados frente al złoty (PLN), con un historial que se remonta a 2002. Cubre 148 monedas: 32 cada día hábil y 116 menos comunes una vez a la semana, entre ellas la mayoría de las monedas de África, Asia y América Latina.

## 📊 Capacidades

- ✅ **Precio actual**: tipo medio diario para 32 monedas, semanal para 116
- ✅ **Historial**: desde el 2 de enero de 2002
- ❌ **Búsqueda**: no hay búsqueda de activos (solo tipos de cambio FX)

## 🔧 Especificaciones

- **Moneda base**: PLN 🇵🇱
- **Frecuencia de actualización**: cada día hábil en Polonia (tabla A); una vez a la semana, normalmente los miércoles (tabla B)
- **Clave de API**: no requerida

## 💰 Monedas compatibles

- **Diarias (tabla A, 32)**: USD, EUR, GBP, CHF, JPY, CAD, AUD, NZD, SEK, NOK, DKK, ISK, CZK, HUF, RON, TRY, UAH, ILS, ZAR, BRL, MXN, CLP, CNY, HKD, SGD, INR, IDR, KRW, MYR, PHP, THB, XDR
- **Semanales (tabla B, 116)**: casi todas las demás monedas del mundo, por ejemplo NGN, KES, EGP, MAD, SAR, AED, KZT, VND, PKR, ARS, COP, PEN, RUB

## 📝 Notas importantes

- **Formato de cotización**: złoty por una unidad de la moneda extranjera (p. ej., 1 USD = 4.0176 PLN el 19 de noviembre de 2026). LibreFolio normaliza el tipo de cambio de forma interna.
- **Monedas semanales**: las 116 monedas de la tabla B tienen un tipo a la semana. Entre dos publicaciones, solo se dispone del último tipo. Algunas monedas que hoy son diarias (CNY, BRL, INR y otras) eran semanales antes de 2008 o 2011.
- **Saltos que son reales**: algunos tipos dan un salto cuando el NBP pasó de una paridad oficial a un tipo de mercado (el dólar liberiano y el dinar iraquí en 2004, el rial iraní en 2026).
- **Cambios de moneda**: el bolívar venezolano anterior a octubre de 2021 se convierte al nuevo bolívar (1 nuevo = 1 000 000 antiguos); la libra siria empieza a incluirse en enero de 2026, cuando cambió su escala.
- **Rublo ruso**: el tipo de cambio del RUB es el que publica el NBP, no el del Banco Central de Rusia.
- **El derecho especial de giro (XDR) del FMI**: se incluye entre las monedas diarias. Es la unidad de cuenta del FMI, una cesta de USD, EUR, CNY, JPY y GBP.
- **Fuente y condiciones**: la documentación de la API del NBP indica «All rights reserved». LibreFolio descarga los tipos únicamente para tu propia instancia. La descripción del proveedor señala la fuente: «Fuente: Narodowy Bank Polski».
- **El historial completo tarda unos 40 segundos** en descargarse la primera vez.
