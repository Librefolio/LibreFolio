# 📊 Ajuste de precio

Un evento de **ajuste de precio** representa un cambio no monetario en el valor razonable de un activo — como una reducción de valor, una corrección por valoración a mercado, un recorte o una revalorización.

---

## 📖 Definición

Los ajustes de precio capturan cambios de valor que **no se deben a la negociación en el mercado** y **no implican flujo de caja** para el inversor. Son modificaciones algebraicas (positivas o negativas) del valor razonable calculado del activo.

Estos eventos son especialmente relevantes para activos que no tienen una cotización de mercado continua, como deuda privada, instrumentos ilíquidos o activos seguidos mediante el proveedor de inversión programada.

### Escenarios comunes

| Escenario | Importe | Descripción |
|----------|--------|-------------|
| **Reducción de valor** | Negativo | Reducción del valor contable debido a un deterioro |
| **Valoración a mercado** | +/− | Revalorización periódica para reflejar el valor razonable actual |
| **Recorte** | Negativo | Reducción forzada (p. ej., durante una reestructuración de deuda) |
| **Revalorización** | Positivo | Revisión al alza del valor razonable tras eventos positivos |
| **Ajuste de NAV** | +/− | Corrección del valor neto para fondos de inversión cerrados |

---

## 📉 Impacto en el precio de mercado

Para los **activos valorados a precio de mercado** (acciones, ETF), los ajustes de precio son poco frecuentes y normalmente informativos — el precio de mercado ya refleja el evento.

Para los **activos valorados mediante modelo**, el ajuste modifica directamente el precio calculado. Hoy en día, solo el proveedor de **inversión programada** aplica eventos `PRICE_ADJUSTMENT` a un precio; un activo valorado manualmente no los usa para cambiar su precio. Entre dos cupones pagados, los ajustes se acumulan:

$$
\text{price}(d) = \text{base{\_}value}(d) + \sum_{i : d_i \leq d} \text{PRICE{\_}ADJUSTMENT}_i
$$

Cuando un período paga intereses automáticamente (`generate_interest`), cada cupón automático restablece a cero el ajuste acumulado, por lo que solo siguen contando los ajustes con fecha posterior al último cupón pagado.

!!! example "Ejemplo: Reducción de valor de un bono"

    Un bono corporativo valorado inicialmente en €1,000 sufre una reducción parcial de valor después de que el emisor informe de dificultades financieras.

    - **Antes del ajuste**: Valor calculado = €1,000
    - **Evento de ajuste de precio**: importe = −200
    - **Después del ajuste**: Valor calculado = €800

    Esto no es una transacción de mercado — es una corrección del modelo de valor razonable.

!!! example "Ejemplo: Recorte de un préstamo P2P"

    Un préstamo P2P de €5,000 sufre un recorte del 20% durante una reestructuración de deuda.

    - **Evento de ajuste de precio**: importe = −1,000
    - **Nuevo valor razonable**: €4,000

---

## 📊 Cuándo usar ajustes de precio

Usa `PRICE_ADJUSTMENT` cuando:

- ✅ El valor razonable del activo cambia sin una transacción de mercado
- ✅ Necesitas registrar una reducción de valor o un deterioro
- ✅ El activo se valora mediante modelo (inversión programada) y necesita una corrección manual
- ✅ Una reestructuración de deuda afecta el valor del principal

**No** los uses para:

- ❌ Cambios regulares del precio de mercado (se capturan mediante puntos de datos de precio)
- ❌ Pagos en efectivo (usa `DIVIDEND` o `INTEREST` en su lugar)
- ❌ Cambios en la cantidad de acciones (usa `SPLIT` en su lugar)

---

## 🧮 Cómo gestiona LibreFolio los ajustes de precio

En LibreFolio, un evento `PRICE_ADJUSTMENT` se registra con:

- **Fecha**: La fecha efectiva del ajuste
- **Importe**: El cambio algebraico (positivo para aumentos, negativo para disminuciones)
- **Moneda**: La moneda del ajuste
- **Notas**: Descripción del motivo (p. ej., "Reducción parcial de valor por incumplimiento del emisor")

Para el proveedor de **inversión programada**, los ajustes de precio forman parte de la fórmula principal, que se mantiene desde el último cupón pagado (o desde el inicio cuando no se ha pagado ninguno):

$$
\text{price}(d) = \text{initial{\_}value} + \text{accrued{\_}interest}(d) - \sum \text{INTEREST} + \sum \text{PRICE{\_}ADJUSTMENT}
$$

Aquí las sumas abarcan los eventos manuales `INTEREST` y `PRICE_ADJUSTMENT` de la programación. Un cupón generado automáticamente no es un término separado: restablece tanto el interés acumulado como los ajustes y, al día siguiente, se reinicia desde el valor inicial.

---

## 🔗 Relacionado

- 📅 **[Resumen de eventos de activos](index.md)** — Todos los tipos de evento
- 📈 **[Interés](interest.md)** — Pagos periódicos de intereses
- 🏁 **[Liquidación al vencimiento](maturity-settlement.md)** — Devolución final del capital
