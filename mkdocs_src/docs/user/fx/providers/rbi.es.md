# <img src="https://www.rbi.org.in/favicon.ico" alt="" width="32"> Reserve Bank of India (RBI)

El proveedor **Reserve Bank of India (RBI)** obtiene el tipo de referencia de la rupia india (INR) del archivo del RBI. Desde julio de 2018, el tipo de referencia lo calcula FBIL (Financial Benchmarks India) y es el tipo que utilizan las cuentas y las declaraciones de impuestos indias.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de referencia diario, en días hábiles en Mumbai
- ✅ **Historial**: desde el 25 de agosto de 1998, con un vacío de julio de 2018 a abril de 2022
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: INR 🇮🇳
- **Frecuencia de actualización**: cada día hábil en Mumbai
- **Clave de API**: no se necesita

## 💰 Divisas admitidas

7 divisas, todas frente al INR:

- USD 🇺🇸, GBP 🇬🇧, EUR 🇪🇺 (desde enero de 1999), JPY 🇯🇵
- AED 🇦🇪 e IDR 🇮🇩 (desde enero de 2026), RUB 🇷🇺 (desde septiembre de 2026)

## 📝 Notas importantes

- **Formato de cotización**: rupias por una unidad de la divisa extranjera (p. ej., 1 USD = 93,3461 INR el 19 de noviembre de 2026); el yen se cotiza por cada 100 yenes y la rupia indonesia se cotiza por cada 10 000 rupias indonesias. LibreFolio normaliza el tipo de cambio en segundo plano.
- **El vacío**: el archivo del RBI no tiene tipos desde el 25 de julio de 2018 hasta el 11 de abril de 2022, ni del 10 al 23 de julio de 2018. El RBI no publica ningún tipo para esos días: otro proveedor para el mismo par de divisas puede cubrir esos días.
- **Formulario de la página web**: los tipos se leen de un formulario del sitio web del RBI, que puede cambiar sin previo aviso. Si cambia, la actualización falla con un error claro en lugar de guardar valores erróneos. Las rutas que usan el RBI muestran esto como una nota ⚠️.
- **Condiciones**: FBIL no permite el uso comercial de sus datos sin autorización por escrito. El proveedor está pensado para tu propia instancia: LibreFolio descarga los tipos únicamente para ti. La descripción del proveedor indica la fuente: «Fuente: Reserve Bank of India (tipo de referencia FBIL)».
- **Rublo ruso**: el tipo de cambio del RUB es el que publica el RBI, no el del Banco Central de Rusia.
- **El historial completo tarda alrededor de un minuto** en descargarse la primera vez (una solicitud por año).
