# <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" alt="" width="32"> TRM Colombia (TRM)

El proveedor **TRM** obtiene la «Tasa de Cambio Representativa del Mercado», el tipo de cambio oficial del dólar estadounidense frente al peso colombiano (COP) certificado por la Superintendencia Financiera de Colombia, con un historial que se remonta a 1991.

## 📊 Capacidades

- ✅ **Precio actual**: un valor para cada día, publicado el día anterior
- ✅ **Historial**: desde el 2 de diciembre de 1991
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: COP 🇨🇴
- **Frecuencia de actualización**: cada día hábil bancario colombiano, para el día siguiente
- **Clave de API**: no requerida

## 💰 Divisas admitidas

- **USD** 🇺🇸 únicamente

## 📝 Notas importantes

- **Formato de las cotizaciones**: los tipos de cambio se expresan en pesos por cada dólar estadounidense (p. ej., 1 USD = 3316.70 COP el 14 de noviembre de 2026). LibreFolio normaliza el tipo de cambio internamente.
- **Cómo se calcula**: la TRM válida para un día proviene de las operaciones spot del día hábil bancario colombiano anterior y se publica el día anterior.
- **Todos los días tienen un valor**: los fines de semana y festivos llevan la TRM que la Superintendencia declara válida para ellos, la calculada en el último día hábil bancario anterior. LibreFolio la almacena en cada uno de esos días. Las rutas que usan la TRM muestran esto como una nota ℹ️.
- **Fuente y licencia**: los datos provienen del portal de datos abiertos de Colombia (datos.gov.co) bajo la licencia Creative Commons Attribution-ShareAlike 4.0. La descripción del proveedor indica la fuente: «Fuente: Superintendencia Financiera de Colombia».
