# <img src="https://www.boi.org.il/favicon.ico" alt="" width="32"> Banco de Israel (BOI)

El proveedor **Banco de Israel (BOI)** obtiene los tipos de cambio representativos publicados por el banco central de Israel, cotizados frente al nuevo séquel (ILS), con un historial que se remonta a 1986. Además de las principales divisas, incluye el dinar jordano y la libra egipcia.

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio representativo diario, días hábiles israelíes
- ✅ **Historial**: desde enero de 1986 (EUR desde enero de 1999)
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Divisa base**: ILS 🇮🇱
- **Frecuencia de actualización**: días hábiles israelíes
- **Clave de API**: no requerida

## 💰 Divisas admitidas

13 divisas, todas frente al ILS:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺
- **Nórdicas**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Región**: JOD 🇯🇴, EGP 🇪🇬
- **África**: ZAR 🇿🇦

## 📝 Notas importantes

- **Formato de las cotizaciones**: séqueles por una unidad de la divisa extranjera (p. ej., 1 USD = 3,282 ILS el 19 de noviembre de 2026); el yen se cotiza por cada 100 yenes. LibreFolio normaliza el tipo de cambio de forma interna.
- **Historial desde 1986**: las series del banco se remontan más atrás, pero entre 1980 y 1985 registran valores en séqueles antiguos en muchos de esos días, por lo que LibreFolio comienza en enero de 1986. Aún pueden aparecer algunos días erróneos aislados (JOD el 4 de marzo de 1991 y el 7 de octubre de 2002).
- **La libra libanesa no se ofrece**: el banco la publica por cada 10 libras con cuatro decimales, por lo que su tipo de cambio salta en torno a un 30 % en cada paso.
- **Términos**: el Banco de Israel no permite copiar ni publicar sus datos sin su consentimiento por escrito. El proveedor está pensado para tu propia instancia: LibreFolio descarga los tipos de cambio únicamente para ti. La descripción del proveedor indica la fuente: «Fuente: Bank of Israel».
