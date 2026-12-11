# <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" alt="" width="32"> Banco Central de la República Argentina (BCRA)

El proveedor **Banco Central de la República Argentina (BCRA)** obtiene los tipos de cambio diarios publicados por el banco central de Argentina, cotizados frente al peso argentino (ARS), con un historial que se remonta a 2002. Para el dólar estadounidense utiliza el tipo de cambio de referencia oficial de la «Comunicación A 3500».

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio diario, en días hábiles argentinos
- ✅ **Historial**: desde el 4 de marzo de 2002 (algunas divisas comienzan más tarde)
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: ARS 🇦🇷
- **Frecuencia de actualización**: cada día hábil argentino
- **Clave de API**: no se requiere

## 💰 Divisas compatibles

Una lista fija de 33 divisas, todas frente al ARS:

- **Américas**: USD 🇺🇸, BRL 🇧🇷, CLP 🇨🇱, UYU 🇺🇾, PYG 🇵🇾, BOB 🇧🇴, PEN 🇵🇪, COP 🇨🇴, MXN 🇲🇽, CAD 🇨🇦, NIO 🇳🇮, AWG 🇦🇼
- **Europa**: EUR 🇪🇺, GBP 🇬🇧, CHF 🇨🇭, SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, CZK 🇨🇿, RSD 🇷🇸, RUB 🇷🇺, TRY 🇹🇷
- **Asia y Oceanía**: JPY 🇯🇵, CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, VND 🇻🇳, ILS 🇮🇱, AUD 🇦🇺, NZD 🇳🇿
- **África**: ZAR 🇿🇦
- **Internacional**: XDR, el derecho especial de giro (DEG) del FMI, una unidad de cuenta construida sobre una cesta de USD, EUR, CNY, JPY y GBP

## 📝 Notas importantes

- **Formato de las cotizaciones**: pesos por una unidad de la divisa extranjera (p. ej., 1 USD = 1562.99 ARS el 19 de noviembre de 2026). LibreFolio normaliza el tipo de cambio de forma interna.
- **El dólar estadounidense** es el tipo de cambio de referencia de la «Comunicación A 3500», cuyo método cambió el 1 de enero de 2026 (promedios ponderados de operaciones reales).
- **Los tipos de cambio de las demás divisas** son los propios del banco, calculados a partir de otro tipo de cambio del dólar que el banco publica. En la mayoría de los años, ambos tipos de cambio del dólar difieren en menos del 1 %, pero pueden llegar a diferir en unos pocos puntos porcentuales (hasta un 15 % en 2002 y un 6 % en 2018).
- **Términos**: el BCRA permite el uso de sus datos con fines informativos, educativos o académicos siempre que se cite al banco, pero no permite el uso comercial sin autorización. El proveedor está pensado para tu propia instancia: LibreFolio únicamente descarga los tipos de cambio para ti. La descripción del proveedor cita la fuente: «Fuente: Banco Central de la República Argentina».
- **Rublo ruso**: el tipo de cambio del RUB es el que publica el BCRA, no el del Banco Central de Rusia.
- **Datos irregulares**: en algunos días el banco registra una misma divisa dos veces con dos tipos de cambio distintos. LibreFolio omite ese día para esa divisa en lugar de adivinar.
- **La descarga del historial completo tarda unos 12 segundos por divisa** la primera vez.
