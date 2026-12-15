# <img src="https://traderepublic.com/favicon.ico" alt=""> Trade Republic

LibreFolio importa la **Exportación de transacciones** (*Esportazione transazioni*) de Trade Republic, el archivo CSV que Trade Republic ofrece desde abril de 2026 para las herramientas de seguimiento de carteras. Esta guía procede de una exportación real compartida por [valeriomicacchi-cpu](https://github.com/valeriomicacchi-cpu): ¡gracias!

## 📥 Cómo exportar

Las capturas de pantalla siguientes son del sitio web de Trade Republic, en italiano. Los datos personales están ocultos.

### Paso 1 — Abre tu perfil

Inicia sesión en el sitio web de Trade Republic y haz clic en el botón redondo con tu inicial, en la esquina superior derecha (la flecha).

![Trade Republic — la barra superior del sitio web, el botón redondo de perfil en la esquina superior derecha señalado por una flecha](../../../static/broker-guides/traderepublic/TradeRepublic_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Paso 2 — Abre los extractos de cuenta

En el panel del perfil, dentro de **Servizi**, haz clic en **Estratti conto** (*Extractos de cuenta*).

![Trade Republic — panel del perfil, con la entrada Estratti conto rodeada con un círculo](../../../static/broker-guides/traderepublic/TradeRepublic_2.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Paso 3 — Elige la exportación de transacciones

En la lista, haz clic en **Esportazione transazioni** (*Exportación de transacciones*, «exportación CSV para herramientas de monitorización»).

![Trade Republic — lista de Estratti conto, con la entrada Esportazione transazioni rodeada con un círculo](../../../static/broker-guides/traderepublic/TradeRepublic_3.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Paso 4 — Elige el periodo y crea el archivo

Establece **Inizio periodo** (*inicio*) y **Fine periodo** (*fin*), y luego haz clic en **Crea** (*Crear*). Trade Republic descarga
el archivo CSV: impórtalo en LibreFolio tal cual, siguiendo la **[Guía de importación](how-to/index.md)**.

![Trade Republic — diálogo de Esportazione transazioni, con el inicio y el fin del periodo y el botón Crea señalados](../../../static/broker-guides/traderepublic/TradeRepublic_4.png){ style="max-height: 360px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

!!! tip "¿Lo has abierto en Excel? Sigue funcionando"

    Si has abierto el archivo en Excel y lo has vuelto a guardar, puede que cada línea acabe dentro de una sola celda entre comillas.
    LibreFolio también reconoce esa forma y lee las mismas filas.

## 📝 Qué importa LibreFolio

Cada fila del archivo indica su **importe**, su **comisión** y su **impuesto** en columnas separadas. LibreFolio convierte cada uno de
ellos en su propia transacción, con el valor escrito en el archivo:

| En el archivo | En LibreFolio |
|---|---|
| Una compra o una venta (fondos, acciones, criptomonedas) | **Compra** o **Venta**, más una **Comisión** y un **Impuesto** sobre el mismo activo cuando la fila los incluya |
| Un pago de intereses | **Interés** (bruto), más un **Impuesto** por la retención fiscal |
| Un dividendo o una distribución | **Dividendo** (bruto), más un **Impuesto** por la retención fiscal |
| Impuesto de timbre (*TAX_OPTIMIZATION*) | **Impuesto** |
| Un impuesto devuelto (un impuesto positivo) | **Interés** con el nombre «Tax refund»: forma parte del rendimiento de tu inversión |
| Criptomonedas recibidas gratis (una recompensa de staking) | **Recompensa**: las criptomonedas que recibiste, sin efectivo, valoradas al precio escrito en el archivo. Su impuesto (la fila *Staking Reward for*) está [vinculado a ella](../form.md#linked-charges), cuando es la única recompensa de ese día |
| Una transferencia entrante, una transferencia saliente, un pago con tarjeta | **Depósito**, **Retiro** |

- **La comisión y el impuesto de una fila** están [vinculados](../form.md#linked-charges) a la transacción de esa fila: una compra, una
  venta, un interés, un dividendo, un depósito o un retiro. Las filas que solo contienen una comisión o un impuesto, y el impuesto de timbre
  (*TAX_OPTIMIZATION*), siguen siendo una **Comisión** o un **Impuesto** por separado. Cargos ya guardados sin vínculo: [Cargos de una importación](../linked-charges/index.md#import).
- **La fecha** de cada transacción es el día de la columna `date` del archivo, el día de la operación.
- **La divisa** es la de cada fila; LibreFolio nunca convierte importes.
- **Las criptomonedas** conservan su ticker (por ejemplo `ETH`); los demás valores, su ISIN.
- **Las filas con fecha posterior a hoy** aún no se han liquidado: se omiten, se listan en una nota azul y aparecerán con la próxima
  exportación.
- **Las filas que LibreFolio todavía no importa** — operaciones societarias (desdoblamientos, fusiones), vencimientos de bonos, Saveback, regalos, un
  dividendo revertido, una comisión positiva — se listan en un aviso ámbar durante la importación, con un enlace para abrir una incidencia en
  GitHub. Añádelas a mano si las necesitas.
- **Las filas de otra cuenta**, como una cuenta *JUNIOR* de un hijo, se ignoran y se listan en una nota azul: exporta esa
  cuenta desde su propio inicio de sesión e impórtala en un bróker propio.

## 🗂️ El CSV neerlandés antiguo

LibreFolio todavía lee un CSV antiguo separado por punto y coma con columnas en neerlandés (`Datum`, `Transactietype`, `Waarde (netto)`,
`Kosten`, `Belasting`…). Trade Republic nunca lo ofreció: lo genera la herramienta de la comunidad **pytr**, y el soporte de LibreFolio
se construyó sobre una muestra encontrada en línea, nunca verificada con una exportación real. Es preferible la exportación de transacciones descrita arriba.

- **Las columnas de comisión e impuesto (*Kosten*, *Belasting*) no se importan**: la fila en sí se importa, y un aviso ámbar
  enumera las filas que tienen una comisión o un impuesto, con un enlace para abrir una incidencia en GitHub.
- **Si no estás seguro de que el valor neto sea realmente neto**: consulta [Comprobar el importe neto](#check-the-net-amount) más abajo.

### 🔍 Comprobar el importe neto {: #check-the-net-amount }

!!! warning "No sabemos si el valor neto ya incluye la comisión y el impuesto"

    En el CSV neerlandés, LibreFolio importa cada Compra o Venta con la columna **`Waarde (netto)`** («valor neto») como su
    efectivo. **No sabemos** si ese valor ya contiene la comisión (**`Kosten`**) y el impuesto
    (**`Belasting`**) de la fila.

    Un ejemplo sencillo: compras acciones y Trade Republic te cobra una comisión de 1,00 EUR.

    - **Si el valor neto ya incluye la comisión** (por ejemplo, 101,00 EUR, de los cuales 1,00 es la comisión),
      la Compra ya es correcta. Añadir la comisión de 1,00 a mano, como sugiere el aviso ámbar, la
      contaría **dos veces**.
    - **Si el valor neto no incluye la comisión** (muestra 100,00 EUR), el efectivo de la Compra se queda
      corto en 1,00 EUR y hay que añadir la comisión a mano.

    El mismo razonamiento se aplica a una Venta y al impuesto.

**Qué comprobar antes de añadir nada:**

1. Elige una Compra o una Venta que tenga una comisión o un impuesto (el aviso ámbar enumera esas filas).
2. Compárala con tu **extracto de cuenta** o con el total que muestra la app de Trade Republic:
   ¿coincide el efectivo que salió de tu cuenta (o entró en ella, en una venta) con lo que LibreFolio muestra para
   esa fila?
3. Si ambos **coinciden**, la comisión ya está dentro: **no** la añadas. Si LibreFolio muestra **menos**
   que el movimiento real de efectivo, añade **Kosten** y **Belasting** a mano como transacciones independientes de comisión e impuesto.

¿Has encontrado un problema? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
