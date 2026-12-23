# <img src="https://assets.revolut.com/assets/favicons/favicon-32x32.png" alt=""> Revolut

## 📥 Cómo exportar

Para exportar tu historial de transacciones de acciones/criptomonedas desde la aplicación de Revolut (para Revolut X, consulta [Revolut X](#revolut-x) más abajo):

1. Abre tu **aplicación móvil de Revolut** o inicia sesión a través del cliente web.
2. Ve a la pestaña **Invest** (o Acciones/Cripto).
3. Toca **... (Más)** junto al saldo de tu cartera y, a continuación, selecciona **Extractos**.
4. Selecciona la cuenta deseada (por ejemplo, la cuenta de Acciones) y toca **Extracto de transacciones**.
5. Establece el período de tiempo, elige **CSV** como formato y exporta. Transfiere el archivo a tu ordenador.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Marcador de posición de captura: aplicación de Revolut — selección de extractos en Invest y exportación CSV] -->
</div>

## ⚠️ Errores habituales

!!! warning "Cuenta de trading vs. cuenta principal"

    Asegúrate de exportar el extracto desde la subcuenta **Invest/Trading**. El extracto de la tarjeta de débito principal de Revolut usa un formato de archivo completamente distinto y este plugin no puede analizarlo. El **Extracto de cuenta** de Revolut X, en cambio, es un archivo distinto, y sí es compatible: consulta [Revolut X](#revolut-x).

## 📝 Notas

- Admite operaciones de acciones, compras y ventas de criptomonedas, recompensas de staking de criptomonedas (consulta [Revolut X](#revolut-x)), dividendos pagados, comisiones de custodia y transferencias de fondos.
- Gestiona automáticamente importes en varias divisas dentro del mismo archivo.
- **Comisiones.** En un archivo de cripto (el de la aplicación de Revolut o el de Revolut X), una comisión distinta de cero es una **Comisión**
  [vinculada](../form.md#linked-charges) a su compra o venta. Una comisión de custodia en un extracto de Invest es una fila propia, una
  **Comisión** no vinculada a ninguna operación.
- Las transferencias entre tus propias cuentas se omiten discretamente, ya que no cambian nada.

## 🔀 Desdoblamientos de acciones {: #stock-splits }

En un archivo de **Invest**, una fila **STOCK SPLIT** con una **Quantity** positiva se importa como un **Ajuste** entrante de las acciones añadidas (la **Quantity** de la fila es el número de acciones nuevas, no el total después del desdoblamiento), sin coste alguno.

El importador no puede distinguir un desdoblamiento de una entrega gratuita de acciones o de una escisión, por lo que marca la fila. El final del asistente de importación (el paso **Revisión**) te indica cuántas filas parecen desdoblamientos, y el editor masivo muestra un banner: *N filas pueden ser desdoblamientos de acciones*. Para cada fila muestra el ticker, las acciones añadidas y la fecha. Cuando las filas anteriores en el archivo indican cuántas acciones tenías antes del desdoblamiento, también muestra el **ratio** resultante (por ejemplo, 3 para un desdoblamiento 3 por 1) y las acciones en cartera.

Dos botones te permiten resolverlo:

- **Crear el evento de DESDOBLAMIENTO y vincularlo** abre el pequeño formulario de evento con el tipo ya establecido en **Desdoblamiento** y el ratio rellenado con el sugerido. Puedes cambiarlo: escribe `3` para un desdoblamiento 3 por 1, `0.25` para un desdoblamiento inverso 1 por 4.
- **Vincular a un evento existente** te permite elegir uno de los eventos del activo, si ya has creado el desdoblamiento.

Una vez que la fila está vinculada, la entrada del banner desaparece. Vuelve a aparecer si la fila pierde ese evento, por ejemplo cuando cambias su activo. Si aún no se ha elegido el activo de la fila, el banner te pide que lo elijas primero. Para obtener más información sobre los eventos, consulta [Eventos de activos](../../assets/detail/events.md).

!!! note "🔢 Cuando el bróker redondea la cantidad"

    Los brókeres a veces redondean las acciones que registran (por ejemplo, 0.1643 en lugar de 0.16431924). Si la cantidad de la fila difiere de tu posición multiplicada por (el ratio menos uno), el banner lo indica y muestra la diferencia en acciones. La vista **Lotes** sigue el ratio del evento, mientras que el **Panel** y el coste medio siguen la cantidad de la fila. La diferencia es pequeña, pero tras vender toda la posición puede quedar un lote minúsculo que no se puede vender.

!!! warning "Vincula el desdoblamiento a un evento Desdoblamiento"

    Hasta que la fila esté vinculada a un evento **Desdoblamiento**, las nuevas acciones entran sin coste y diluyen el coste medio del activo. La vista **Lotes** muestra un lote con un coste de 0. Si vendes parte de la posición, LibreFolio vende primero los lotes antiguos y caros al precio posterior al desdoblamiento, por lo que verás una pérdida, y más adelante una ganancia cuando se consuma el lote de coste cero. Un activo sin cotizaciones también permanece sobrevalorado: las nuevas acciones cuentan a valor completo, aunque el precio no se haya dividido. Vincular el evento hace que el coste siga a las acciones antiguas, lo cual es correcto para un desdoblamiento. El archivo no indica si las acciones proceden de un desdoblamiento, una entrega gratuita o una escisión, así que la elección es tuya.

## 🪙 Revolut X {: #revolut-x }

Revolut X, el exchange de criptomonedas de Revolut, ofrece un **Extracto de cuenta** como archivo CSV. LibreFolio lo lee con el mismo plugin: lo subes como cualquier otro archivo de Revolut.

### 📥 Cómo exportar desde Revolut X {: #revolut-x-export }

1. Abre **Revolut X**.
2. Abre **Cuenta** arriba a la derecha y luego **Documentos y extractos**.
3. Elige **Extracto de cuenta**.
4. Elige el periodo y el formato **CSV**.
5. De vuelta en esa pestaña, abre el archivo desde el enlace que se muestra y guárdalo.

Las etiquetas pueden diferir ligeramente según el idioma de tu Revolut X. El nombre del archivo se parece a `revx-account-statement_<from>_<to>_<lang>_….csv`. Sea cual sea el idioma, sus columnas (`Symbol`, `Type`, `Quantity`, `Price`, `Value`, `Fees`, `Date`) y sus tipos siguen en inglés.

### 📝 Qué se importa {: #revolut-x-imported }

| Tipo en el archivo | En LibreFolio |
|---|---|
| `Buy`, `Sell` | Una **Compra** o una **Venta** de la criptomoneda, por el efectivo de la columna `Value`. Una comisión distinta de cero se convierte en una **Comisión** vinculada a su operación. |
| `Staking reward` | Una **Recompensa**: las criptomonedas que recibiste, sin efectivo. |
| `Stake`, `Unstake` | No se importan, se listan en una nota informativa. |
| Cualquier otro tipo (`Send`, `Receive`…) | Todavía no se importa, se lista en un aviso con un enlace para abrir una incidencia en GitHub. |

**Recompensas de staking.** El archivo no da ningún valor para ellas y LibreFolio nunca inventa uno: cada recompensa pide su valor en el momento de la recepción, el valor de una sola unidad el día en que se recibió (no el total), antes de poder importarse. En el espacio de trabajo masivo, **Rellenar desde el historial de precios** escribe el cierre del activo de ese mismo día, por unidad, en la divisa del precio. Un día sin precio guardado queda para que lo rellenes tú; los valores siempre se pueden cambiar.

**Stake y Unstake.** Estas filas mueven criptomonedas hacia o desde el staking: no se compra, vende ni recibe ninguna criptomoneda, y siguen siendo tuyas, así que tus posiciones no cambian. La nota informativa las cuenta y muestra las filas del archivo. Las recompensas que genera el staking se importan en sus propias filas.

### 🕛 Fechas y zonas horarias {: #revolut-x-dates }

Revolut X escribe la fecha con el día primero, con una hora de 24 horas (por ejemplo `22 Nov 2026, 01:12:50`), en tu zona horaria local, sin nombrarla. LibreFolio usa el día escrito en el archivo, sin convertirlo.

Una fila fechada a menos de dos horas de la medianoche podría caer el día anterior o posterior en otra zona horaria. Estas filas se listan en una nota informativa: si tu cuenta de Revolut está configurada en otra zona horaria, comprueba sus fechas. La exportación de cripto de la aplicación de Revolut también escribe horas locales, así que la misma nota puede aparecer para ella.

## 🚧 Limitaciones conocidas

- **Los desdoblamientos inversos no se importan.** Una fila **STOCK SPLIT** con una **Quantity** negativa, cero o ausente (o sin ticker) se incluye en un aviso ámbar, con un enlace para abrir una incidencia en GitHub: añádela manualmente.
- **Solo archivos de Invest.** Los desdoblamientos de acciones se leen en los extractos de Invest, no en los de Cripto.
- **Las transferencias de cripto todavía no se importan.** En un archivo de cripto (el de la aplicación de Revolut o el de Revolut X), `Send`, `Receive` y cualquier otro tipo no listado en [Qué se importa](#revolut-x-imported) se listan en un aviso con un enlace para abrir una incidencia en GitHub: añádelos manualmente.
- **¿Algo no cuadra?** Abre una [incidencia](https://github.com/Librefolio/LibreFolio/issues) con un archivo de ejemplo anonimizado.

## 🔗 Referencia para desarrolladores

→ [Proveedor de Revolut — Detalles de implementación](../../../developer/backend/brim/providers_list.md)
