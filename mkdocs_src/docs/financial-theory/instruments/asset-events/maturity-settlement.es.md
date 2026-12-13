# 🏁 Liquidación al vencimiento

Un evento de **liquidación al vencimiento** marca el final de un instrumento financiero a plazo fijo — el emisor devuelve el principal (valor nominal) al inversor y no se realizan más cálculos de precio.

---

## 📖 Definición

El vencimiento es la fecha en la que un instrumento de deuda (bono, pagaré, certificado de depósito, préstamo a plazo) alcanza su fin contractual. En esta fecha:

1. Se devuelve el **principal** (valor nominal / valor a la par) al inversor
2. Se realiza cualquier **pago final de intereses** (si corresponde)
3. El instrumento **deja de existir** — no hay más fijación de precios ni negociación

### Instrumentos con fecha de vencimiento

| Instrumento | Vencimiento típico | Liquidación |
|------------|-----------------|------------|
| **Letras del Tesoro** | 4 semanas – 1 año | Valor nominal al vencimiento |
| **Bonos gubernamentales** | 2 – 30 años | Valor nominal + cupón final |
| **Bonos corporativos** | 1 – 30 años | Valor nominal + cupón final |
| **Certificados de depósito** | 1 mes – 5 años | Principal + intereses devengados |
| **Depósitos a plazo** | 1 mes – 5 años | Principal + intereses |
| **Préstamos P2P** | 1 – 5 años | Principal restante |

---

## 📉 Impacto en el precio de mercado

A medida que un bono se aproxima a su vencimiento, su precio de mercado converge hacia el **valor nominal** (par), independientemente de si cotizaba con prima o con descuento:

$$
\lim_{d \to \text{maturity}} P(d) = \text{Face Value}
$$

Este fenómeno se denomina **pull to par**:

- **Bonos con prima** (precio > par): el precio disminuye gradualmente hacia el par
- **Bonos con descuento** (precio < par): el precio aumenta gradualmente hacia el par

!!! example "Ejemplo: vencimiento de un bono gubernamental"

    Un bono gubernamental a 10 años con valor nominal de €1,000 y cupón anual del 3 %:

    - **En la emisión** (2015): precio = €1,000 (par)
    - **A mitad de su vida** (2020): precio = €1,050 (con prima, porque las tasas de mercado bajaron)
    - **Cerca del vencimiento** (2024): precio = €1,005 (convergiendo al par)
    - **Al vencimiento** (2025-01-15): el inversor recibe:
        - €1,000 (devolución del valor nominal)
        - €30 (cupón anual final)
        - Total: €1,030

!!! example "Ejemplo: bono cupón cero"

    Un bono cupón cero con valor nominal de $1,000 comprado a $850:

    - **En la compra**: precio = $850 (descuento)
    - **Al vencimiento**: el inversor recibe $1,000
    - **Rentabilidad implícita**: $150 ($1,000 − $850)
    - No hay pagos de intereses intermedios — toda la rentabilidad proviene de la liquidación al vencimiento

---

## 📊 Después del vencimiento

Una vez registrado un evento de liquidación al vencimiento en LibreFolio:

- La **serie de precios del activo termina** en la fecha de vencimiento
- El importe de la liquidación representa el **punto de datos final**
- El activo puede permanecer en el sistema para análisis histórico, pero no recibirá nuevos datos de precios

!!! note "Excepción: intereses de demora después del vencimiento"

    Los activos valorados por el proveedor de **inversión programada** se pueden configurar con **intereses de demora**: una vez finalizado el último periodo programado, se aplica primero un periodo de gracia configurable (en días) y, después, se sigue devengando interés a una tasa de penalización más allá del vencimiento. En ese caso, la serie de precios no se detiene en el vencimiento. La serie termina solo si en la configuración de intereses de demora está activada la opción **generar intereses**: entonces el proveedor añade un `MATURITY_SETTLEMENT` en la última fecha de vencimiento tardío y la serie se detiene después de ella. Sin esa opción, el devengo nunca termina — consulte el [proveedor de inversión programada](../../../user/assets/providers/scheduled-investment.md#late-interest).

---

## 🧮 Cómo gestiona LibreFolio la liquidación al vencimiento

En LibreFolio, un evento `MATURITY_SETTLEMENT` se registra con:

- **Fecha**: la fecha de vencimiento
- **Importe**: el importe devuelto ese día (normalmente el valor nominal / principal; consulte la nota sobre la inversión programada a continuación para saber cómo lo establece el proveedor)
- **Moneda**: la moneda de la liquidación
- **Notas**: descripción opcional (p. ej., "Bono del Tesoro a 10 años vencido")

Para el proveedor de **inversión programada** no existe una configuración independiente de la fecha de vencimiento: la fecha de vencimiento es la `end_date` del **último periodo programado**. El proveedor crea automáticamente un `MATURITY_SETTLEMENT` en esa fecha solo si el último periodo tiene activada la opción **generar intereses** y los **intereses de demora** están desactivados. Su importe es lo que queda después del cupón de ese día: el principal cuando el cupón final se paga ese día (el cupón es un evento `INTEREST` independiente), o el valor devengado de ese día cuando no se paga cupón. Con una liquidación establecida, no se produce más devengo después del vencimiento:

$$
\text{price}(d) = \begin{cases}
\text{initial\\_value} + \text{accrued}(d) - \Sigma\text{INT} + \Sigma\text{ADJ} & \text{if } d < \text{maturity} \\
\text{settlement\\_amount} & \text{if } d \geq \text{maturity}
\end{cases}
$$

Sin esa liquidación (último periodo con la opción generar intereses desactivada, o intereses de demora activados sin su propia opción generar intereses), la fórmula no se aplica y no existe ningún evento de liquidación.

---

## 🔗 Relacionado

- 📅 **[Resumen de eventos de activos](index.md)** — Todos los tipos de eventos
- 📈 **[Interés](interest.md)** — Pagos periódicos de cupones antes del vencimiento
- 📆 **[Convenciones de recuento de días](../../fundamentals/day-count.md)** — Cómo se calcula el devengo entre fechas de cupón
- 📊 **[Ajuste de precio](price-adjustment.md)** — Cambios de valor no monetarios antes del vencimiento
