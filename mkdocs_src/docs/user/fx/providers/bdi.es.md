# ![](../../../static/icons/fx/bdi.png) Banca d'Italia (BDI)

El proveedor **Banca d'Italia (BDI)** obtiene los tipos de cambio diarios, cotizados frente al euro (EUR), que la Banca d'Italia publica para unas 150 divisas. Cubre casi todas las divisas del mundo, por lo que una divisa que ningún otro proveedor de LibreFolio ofrece, como el naira nigeriano o el chelín keniano, llega al euro en un solo paso.

## 📊 Capacidades

- ✅ **Precio actual**: tipo diario, actualizado cada día hábil italiano
- ✅ **Historial**: desde el 4 de enero de 1999, el primer día de la serie del euro
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio, FX)

## 🔧 Especificaciones

- **Divisa base**: EUR 🇪🇺
- **Frecuencia de actualización**: cada día hábil italiano
- **Clave de API**: no requerida (datos públicos)

## 💰 Divisas admitidas

La Banca d'Italia publica tipos para unas 150 divisas. LibreFolio lee la lista del banco, por lo que sigue lo que el banco publica. Entre ellas:

- **Principales**: USD 🇺🇸, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳
- **África**: NGN 🇳🇬 (naira nigeriano), KES 🇰🇪 (chelín keniano), GHS 🇬🇭 (cedi ghanés), EGP 🇪🇬 (libra egipcia), UGX 🇺🇬 (chelín ugandés), MAD 🇲🇦, ZAR 🇿🇦, XOF y XAF (francos CFA)
- **Asia y Oriente Medio**: VND 🇻🇳 (dong vietnamita), PKR 🇵🇰 (rupia pakistaní), BDT 🇧🇩, LKR 🇱🇰, AED 🇦🇪, SAR 🇸🇦, INR 🇮🇳, IDR 🇮🇩
- **América Latina y el Caribe**: DOP 🇩🇴 (peso dominicano), PEN 🇵🇪, COP 🇨🇴, CLP 🇨🇱, ARS 🇦🇷, BRL 🇧🇷, MXN 🇲🇽

El naira, los chelines, el cedi, el dong, la rupia pakistaní y el peso dominicano, entre muchas otras, no los publica el BCE.

Las divisas cuyo tipo el banco ha suspendido (el 16 de noviembre de 2026: el rublo bielorruso, el rial iraní, el won norcoreano y el rublo ruso) no se ofrecen. Los DEG (XDR) del FMI, que el banco también incluye en su lista, se ofrecen como cualquier otra divisa: constituyen la unidad de cuenta del FMI, una cesta de USD, EUR, CNY, JPY y GBP, no una materia prima.

## 📝 Notas importantes

- **Formato de cotización**: los tipos se expresan como unidades de la divisa extranjera por un euro (p. ej. 1 EUR = 1498.5186 NGN el 13 de noviembre de 2026). LibreFolio normaliza el tipo entre bastidores.
- **Tipos indicativos**: la Banca d'Italia publica estos tipos a título indicativo, no como índice de referencia. Para las divisas principales son los tipos de referencia del BCE; para las demás los calcula el banco y, en algunas divisas cuyo tipo fija su gobierno, el valor puede reflejar el tipo oficial del día anterior. Las rutas que usan BDI muestran esto como una nota ⚠️.
- **Para uso propio**: los tipos los descarga tu instancia de LibreFolio y se conservan para ti.
- **Días festivos**: no se publican tipos los fines de semana ni en los días festivos italianos.
- **Historial**: los tipos comienzan el 4 de enero de 1999. Una primera sincronización de todo el historial tarda un par de segundos por divisa.
- **Fuente**: la descripción del proveedor señala a la Banca d'Italia como fuente de sus tipos: «Fuente: Banca d'Italia».
