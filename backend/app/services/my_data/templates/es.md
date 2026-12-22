# LibreFolio — los datos de $username

Descargados el $date (UTC). Son tus datos en archivos que puedes abrir en cualquier sitio y volver a importar en LibreFolio
uno por uno, en esta instancia o en otra.

## Qué hay aquí

| Carpeta o archivo | Qué contiene |
|---|---|
| `account/` | Tu perfil, tus ajustes, los de los plugins y los datos de activos que corregiste a mano. Para leer, no para importar. |
| `brokers/<bróker>/transactions.csv` | Todas las transacciones de un bróker que puedes ver. |
| `brokers/<bróker>/reports.zip` | Los reportes subidos a ese bróker, tal como estaban. Solo de los brókeres de los que eres propietario. |
| `assets/<activo>/prices.csv`, `events.csv` | Los precios y los eventos (dividendos, desdoblamientos) de cada activo de tus transacciones. |
| `fx/<par>/rates.csv` | Los tipos de cambio entre las divisas de tus datos. |
| `files/` | Los archivos que subiste. |
| `MISSING.txt` | Solo si se eliminó un archivo durante la descarga: los nombres de los que faltan. |

Si en una carpeta falta un archivo, es que no había nada que escribir.

## Cómo volver a importarlos

Empieza por las transacciones: necesitan su bróker, y la importación te ayuda a crear los activos.

**Transacciones.** Crea el bróker, luego abre **Transacciones**, **Importar**, elige su `transactions.csv` y el plugin
**CSV genérico**. Las comisiones y los impuestos vuelven vinculados a su operación, y los cambios de divisa, en pares.
Guía: https://librefolio.github.io/LibreFolio/es/user/transactions/import/generic-csv/

> Importa `transactions.csv` o los reportes del mismo bróker, no ambos: contienen las mismas operaciones.

**Dos activos con el mismo código.** Si dos activos de un archivo tienen el mismo ISIN o el mismo símbolo, lo conserva el
primero. El segundo se escribe con su código siguiente (`asset_symbol`) o solo con su nombre (`asset_name`): comprueba qué
activo le propone la importación.

**Movimientos entre dos brókeres.** Un archivo es un solo bróker, así que cada movimiento se divide en dos: las unidades
salen de un archivo y entran en otro como `ADJUSTMENT`, y el efectivo como `WITHDRAWAL` y `DEPOSIT`. Importa los dos
brókeres y luego vincula las dos mitades con las sugerencias del espacio de trabajo masivo.
Guía: https://librefolio.github.io/LibreFolio/es/user/transactions/bulk-workspace/

**Reportes.** Extrae `reports.zip` e importa un reporte como la primera vez, con el plugin de su bróker.
Guía: https://librefolio.github.io/LibreFolio/es/user/transactions/import/

**Precios y eventos.** Abre el activo, **Editar precios y eventos**, elige la pestaña y luego **Importar CSV**. Si el
activo tiene un proveedor, los eventos que vinieron de él quedan fuera: una sincronización los trae de vuelta.
Guía: https://librefolio.github.io/LibreFolio/es/user/assets/detail/data-editor/

**Tipos de cambio.** Abre el par, luego su editor de datos e **Importar CSV**.
Guía: https://librefolio.github.io/LibreFolio/es/user/fx/detail/data-editor/

**Archivos.** Vuelve a subirlos desde la página **Archivos**.
Guía: https://librefolio.github.io/LibreFolio/es/user/files/

Un apóstrofo delante de un texto que empieza por `=`, `+`, `-` o `@` evita que una hoja de cálculo lo ejecute como fórmula.
La importación lo quita.

## Qué no hay aquí

- Los datos de otras personas: sus brókeres, sus archivos y sus ajustes.
- Los reportes de los brókeres que puedes ver pero de los que no eres propietario.
- Tu contraseña y las claves que diste a los plugins: `plugin_settings.json` solo dice si cada una está definida.
- El vínculo entre un dividendo y el evento de su activo.
- Lo que vive solo en tu navegador, como los borradores del AI Export y los ajustes de los gráficos.
