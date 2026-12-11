# <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" alt="" width="32"> Banco Central de Reserva del Perú (BCRP)

El proveedor **Banco Central de Reserva del Perú (BCRP)** obtiene el tipo de cambio interbancario del dólar estadounidense publicado por el banco central de Perú, cotizado frente al sol peruano (PEN), con un histórico que se remonta a 1997.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio diario, publicado con uno a tres días de retraso
- ✅ **Histórico**: desde el 2 de enero de 1997
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio FX)

## 🔧 Especificaciones

- **Divisa base**: PEN 🇵🇪
- **Frecuencia de actualización**: cada día hábil en Perú, publicado con uno a tres días de retraso
- **Clave API**: no requerida

## 💰 Divisas admitidas

- Solo **USD** 🇺🇸: el tipo interbancario, lado de venta

El banco también publica un tipo de cambio del euro que LibreFolio no utiliza, ya que dicho tipo no sigue los tipos de cambio de referencia (entre el 5 y el 12 de noviembre de 2026 estuvo entre un 2 % y un 6 % por encima del tipo de referencia USD × EUR/USD).

## 📝 Notas importantes

- **Formato de cotización**: los tipos se expresan en soles por un dólar estadounidense (p. ej., 1 USD = 3.4162 PEN el 10 de noviembre de 2026). LibreFolio normaliza el tipo de cambio internamente.
- **Qué tipo de cambio se usa**: el promedio de las ventas interbancarias de dólares estadounidenses del día. Las rutas que usan BCRP lo muestran como una nota ℹ️.
- **Retraso**: el banco publica cada día con uno a tres días de retraso. Hasta entonces, ese día no tiene valor; llega en una actualización posterior.
- **Días festivos**: no hay tipo de cambio en los días festivos peruanos.
- **Fuente**: las condiciones de uso del banco permiten reutilizar sus estadísticas si se cita la fuente. La descripción del proveedor lo hace: «Fuente: BCRP (BCRPData)».
