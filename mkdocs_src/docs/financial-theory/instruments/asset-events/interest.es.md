# 📈 Interés

Un evento de **interés** representa un pago periódico de intereses procedente de un instrumento de deuda, un valor de renta fija o un acuerdo de préstamo.

---

## 📖 Definición

El interés es el coste de pedir dinero prestado, pagado por el emisor (prestatario) al tenedor (prestamista). Para los inversores, los pagos de intereses representan ingresos obtenidos por mantener bonos, pagarés, depósitos a plazo o préstamos entre particulares (P2P).

A diferencia de los dividendos (que dependen de los beneficios de la empresa), los pagos de intereses son **obligatorios por contrato** — el emisor debe pagar la tasa acordada independientemente de los resultados financieros.

**Calendarios de intereses habituales:**

| Frecuencia | Instrumentos típicos |
|-----------|-------------------|
| Mensual | Cuentas de ahorro, préstamos P2P |
| Trimestral | Bonos corporativos, algunos bonos gubernamentales |
| Semestral | Bonos del Tesoro de EE. UU., muchos bonos gubernamentales europeos |
| Anual | Algunos bonos corporativos, depósitos a plazo |
| Al vencimiento | Bonos cupón cero, certificados de depósito |

---

## 🧮 Fórmulas de interés

??? example "📏 Interés simple"

    Interés calculado solo sobre el capital original — sin capitalización:

    $$
    I = P \times r \times t
    $$

    Donde:

    - $P$ = capital (inversión inicial)
    - $r$ = tasa de interés anual (p. ej., 0,04 para 4 %)
    - $t$ = tiempo en años

    Se utiliza para: préstamos a corto plazo, algunas cuentas de ahorro, letras del Tesoro.

??? example "📈 Interés compuesto"

    Interés calculado sobre el capital **más** los intereses acumulados previamente:

    $$
    A = P \times \left(1 + \frac{r}{n}\right)^{n \times t}
    $$

    Donde:

    - $A$ = importe final (capital + intereses)
    - $P$ = capital
    - $r$ = tasa de interés anual
    - $n$ = frecuencia de capitalización por año (12 = mensual, 4 = trimestral, 1 = anual)
    - $t$ = tiempo en años

    El interés obtenido es: $I = A - P$

    Se utiliza para: la mayoría de los bonos, cuentas de ahorro con reinversión, plataformas P2P.

---

## 📉 Impacto en el precio de mercado

Para los **bonos con cupón**, los pagos de intereses provocan un restablecimiento periódico del componente de **intereses devengados**:

1. Entre las fechas de cupón, el «precio sucio» del bono (precio limpio + intereses devengados) aumenta gradualmente
2. En la fecha de pago del cupón, los intereses devengados se restablecen a cero
3. El precio limpio puede bajar ligeramente alrededor de la fecha ex-cupón

??? example "Ciclo de cupón de un bono"

    Un bono con un valor nominal de 1.000 € paga un cupón del 4 % anual, pagadero semestralmente (20 € cada 6 meses).

    - **Día antes del cupón**: Precio limpio 980 €, intereses devengados 20 € → Precio sucio 1.000 €
    - **Fecha del cupón**: los intereses devengados se restablecen a 0 €, el inversor recibe 20 € en efectivo
    - **Día después del cupón**: Precio limpio 980 €, intereses devengados ≈ 0,11 € → Precio sucio 980,11 €

Para los activos de **Inversión programada** en LibreFolio, los eventos de interés modifican directamente el precio calculado. Desde el último cupón pagado (o desde el inicio, cuando no se ha pagado ninguno):

$$
\text{price}(d) = V_0 + I_{accrued}(d) - \sum_{k} C_k
$$

Donde:

- $V_0$ = valor de la inversión inicial
- $I_{accrued}(d)$ = intereses devengados hasta la fecha $d$
- $\sum_k C_k$ = suma de los eventos manuales `INTEREST` (pagos que registras) con fecha hasta $d$

Un cupón generado automáticamente (un período con `generate_interest`) no es un término de esta suma: restablece los intereses devengados y los ajustes manuales, y al día siguiente se reinicia desde $V_0$. Los eventos manuales `PRICE_ADJUSTMENT` se suman al mismo valor acumulado (véase [Ajuste de precio](price-adjustment.md)).

---

## 📊 Métricas de rentabilidad

??? example "📐 Rentabilidad actual"

    La medida de rentabilidad más sencilla — ingreso anual en relación con el precio actual:

    $$
    \text{Rentabilidad actual} = \frac{\text{Cupón anual}}{\text{Precio de mercado actual}} \times 100
    $$

    Donde:

    - **Cupón anual** = pagos totales de cupón por año (p. ej., 40 € para un bono del 4 % con un valor nominal de 1.000 €)
    - **Precio de mercado actual** = lo que pagarías por comprar el bono hoy

    Limitación: ignora la plusvalía o minusvalía si se mantiene hasta el vencimiento.

??? example "📐 Rentabilidad al vencimiento (YTM)"

    La rentabilidad total prevista si el bono se mantiene hasta el vencimiento, teniendo en cuenta **todos** los flujos de efectivo: los pagos de cupón, la devolución del valor nominal y la diferencia entre el precio de compra y el valor nominal.

    La YTM es la tasa $y$ que satisface:

    $$
    P = \sum_{t=1}^{T} \frac{C}{(1+y)^t} + \frac{F}{(1+y)^T}
    $$

    Donde:

    - $P$ = precio de mercado actual
    - $C$ = pago de cupón por período
    - $F$ = valor nominal (devuelto al vencimiento)
    - $T$ = número de períodos hasta el vencimiento
    - $y$ = rentabilidad al vencimiento (por período)

    La YTM debe resolverse numéricamente (no tiene solución en forma cerrada).

---

## 🧮 Cómo gestiona LibreFolio los intereses

En LibreFolio, un evento `INTEREST` (y la transacción de cartera correspondiente) se registra con:

- **Fecha**: la fecha de pago de intereses
- **Importe**: el importe en efectivo recibido
- **Moneda**: la moneda del pago

### La diferencia contable: intereses vs. dividendos
Es crucial distinguir entre una transacción de **interés** y una de **dividendo** a nivel de base de datos:

1. **Interés (basado en deuda/rendimiento)**: un pago de intereses representa el rendimiento de una deuda o de depósitos de efectivo (p. ej., cuentas de ahorro bancarias, préstamos P2P o cupones de bonos). En el seguimiento de carteras por partida doble, estos representan entradas de efectivo (`cash.amount > 0`) en las que el activo subyacente es opcional. La transacción de base de datos requiere `quantity = 0` porque no se intercambian unidades del activo durante un pago de intereses en efectivo.
2. **Dividendo (basado en renta variable)**: un dividendo es una distribución de utilidades pagada a los accionistas. Requiere estrictamente que exista un activo de renta variable subyacente (el activo es obligatorio), y el pago depende directamente del número de acciones poseídas en la fecha ex-dividendo. Al igual que los intereses, los dividendos son movimientos puros de efectivo (`quantity = 0`).

Para los activos del proveedor **Inversión programada**, los intereses devengados determinan directamente el cálculo del precio. Un evento `INTEREST` se genera automáticamente solo para los períodos configurados con `generate_interest` habilitado: en cada fecha de vencimiento de dicho período, el evento incluye los intereses devengados (el valor por encima del capital, solo cuando es positivo), y luego el valor se restablece al capital y el devengo se reinicia. Sin esa marca, no se emite ningún evento `INTEREST` y el devengo simplemente incrementa el valor. Para los bonos con precio de mercado, los eventos de interés sirven como marcadores informativos.

---

## 🔗 Relacionado

- 📅 **[Resumen de eventos de activos](index.md)** — Todos los tipos de eventos
- 📆 **[Convenciones de recuento de días](../../fundamentals/day-count.md)** — Cómo se calculan los períodos de devengo de intereses
- 🏁 **[Liquidación al vencimiento](maturity-settlement.md)** — Devolución final del capital al vencimiento del bono
- 📈 **[Rentabilidades y tasas de crecimiento](../../fundamentals/returns.md)** — Medición de la rentabilidad total
