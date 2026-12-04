# ✂️ Desdoblamiento

Un **desdoblamiento de acciones** (o desdoblamiento inverso) es una acción corporativa que cambia el número de acciones en circulación mientras mantiene constante la capitalización de mercado total.

---

## 📖 Definición

En un desdoblamiento de acciones, una empresa divide sus acciones existentes en varias acciones nuevas. El **valor total** de la posición de un inversor permanece igual; solo cambian el número de acciones y el precio por acción.

### Desdoblamiento directo

La empresa aumenta el número de acciones. Cada acción existente se convierte en varias acciones a un precio proporcionalmente menor.

| Proporción | Significado |
|-------|---------|
| **2:1** | Cada acción se convierte en 2 acciones a la mitad del precio |
| **3:1** | Cada acción se convierte en 3 acciones a un tercio del precio |
| **4:1** | Cada acción se convierte en 4 acciones a un cuarto del precio |
| **10:1** | Cada acción se convierte en 10 acciones a una décima parte del precio |

### Desdoblamiento inverso

La empresa reduce el número de acciones. Varias acciones existentes se fusionan en menos acciones a un precio proporcionalmente mayor.

| Proporción | Significado |
|-------|---------|
| **1:2** | Cada 2 acciones se convierten en 1 acción al doble del precio |
| **1:10** | Cada 10 acciones se convierten en 1 acción a 10× el precio |
| **1:20** | Cada 20 acciones se convierten en 1 acción a 20× el precio |

---

## 📉 Impacto en el precio de mercado

Un desdoblamiento provoca un **cambio de precio inmediato y proporcional** que es matemáticamente neutro:

$$
P_{\text{after}} = \frac{P_{\text{before}}}{\text{proporción del desdoblamiento}}
$$

$$
Q_{\text{after}} = Q_{\text{before}} \times \text{proporción del desdoblamiento}
$$

Donde $P$ es el precio por acción y $Q$ es la cantidad de acciones.

!!! example "Ejemplo: desdoblamiento 4:1 de Apple (agosto de 2020)"

    - **Antes del desdoblamiento**: 100 acciones × $500 = $50,000 de valor total
    - **Después del desdoblamiento**: 400 acciones × $125 = $50,000 de valor total
    - **Cambio de precio**: −75 % (pero el valor de la posición no cambia)

!!! example "Ejemplo: desdoblamiento inverso 1:10"

    - **Antes**: 1,000 acciones × $0.50 = $500 de valor total
    - **Después**: 100 acciones × $5.00 = $500 de valor total
    - **Motivo**: la empresa quiere elevar el precio de la acción por encima de los requisitos mínimos de cotización de la bolsa

---

## 📊 Por qué las empresas realizan desdoblamientos

### Desdoblamientos directos

- **Accesibilidad**: un precio por acción más bajo hace que la acción sea más accesible para los inversores minoristas
- **Liquidez**: un mayor número de acciones en circulación puede aumentar el volumen de negociación
- **Psicología**: un precio nominal más bajo puede atraer a más compradores
- **Opciones**: un precio por acción más bajo reduce el capital necesario para los contratos de opciones (100 acciones por contrato)

### Desdoblamientos inversos

- **Cumplimiento de cotización**: las bolsas exigen precios mínimos por acción (p. ej., $1.00 en NASDAQ)
- **Percepción institucional**: algunos fondos tienen requisitos de precio mínimo
- **A menudo, una señal de advertencia**: los desdoblamientos inversos suelen asociarse con empresas en dificultades

---

## 📈 Ajuste histórico de precios

Al analizar precios históricos a lo largo de varios desdoblamientos, los proveedores de datos suelen proporcionar **precios ajustados**: todos los precios históricos se dividen entre la proporción acumulada de los desdoblamientos para que el gráfico muestre una línea uniforme.

Por ejemplo, si Apple cotizaba a $100 antes de un desdoblamiento 4:1, el precio histórico ajustado pasa a ser $25 para coincidir con la escala posterior al desdoblamiento.

---

## 🧮 Cómo gestiona LibreFolio los desdoblamientos

En LibreFolio, un evento `SPLIT` se registra con:

- **Fecha**: la fecha efectiva del desdoblamiento
- **Valor**: la proporción del desdoblamiento (p. ej., `2` para un desdoblamiento 2:1, `0.1` para un desdoblamiento inverso 1:10)
- **Notas**: descripción opcional (p. ej., "desdoblamiento directo 4:1")

Los eventos de desdoblamiento aparecen como **marcadores en el gráfico** y ayudan a explicar discontinuidades repentinas en el precio. Al usar **precios ajustados** de proveedores como Yahoo Finance, el desdoblamiento ya está incorporado en los datos de precios.

### Efecto en la cartera

Un desdoblamiento **redistribuye el coste existente de una posición sobre una nueva cantidad de acciones**: el coste total permanece igual, mientras que cambia el número de acciones. En el registro de transacciones se refleja mediante transacciones `ADJUSTMENT` vinculadas al evento `SPLIT`, y esas filas nunca añaden ni eliminan coste o capital.

- **Una interpretación compartida.** El motor de la cartera, las repeticiones del precio medio de compra (PMC), el análisis de lotes, el rendimiento sobre coste y el resumen del bróker reconocen estas filas mediante un módulo compartido, de modo que todos coinciden en el efecto que tiene un desdoblamiento.
- **Proporción válida.** La proporción debe ser un número finito mayor que cero; no se puede usar un desdoblamiento con ninguna otra proporción.
- **No se necesita coste de compra.** Un `ADJUSTMENT` entrante vinculado y sin coste es un reescalado de la posición, no una adquisición, por lo que no necesita coste de compra.
- **Protegido contra ediciones.** Mientras existan esos ajustes entrantes sin coste, el almacén de eventos se niega a cambiar el tipo de ese `SPLIT` o a eliminarlo: sin el desdoblamiento, serían adquisiciones de coste desconocido.

---

## 🔗 Relacionado

- 📅 **[Resumen de eventos de activos](index.md)** — Todos los tipos de evento
- 💸 **[Tipos de transacción](../transaction-types/index.md)** — Cómo afectan los desdoblamientos a las transacciones de la cartera
- 📚 **[Tipos de activos](../asset-types/index.md)** — Tipos de activos que pueden desdoblarse
