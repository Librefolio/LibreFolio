# ![](../../../static/icons/asset-types/bond.png){: width="32" style="vertical-align: middle;" } Bonos

Un **bono** es un valor de renta fija que representa un préstamo de un inversor a un prestatario (gobierno o corporación). El prestatario paga intereses periódicos (**cupones**) y devuelve el principal (**valor nominal**) al vencimiento.

---

## 🔑 Características clave

| Propiedad | Detalle |
|----------|--------|
| **Código en LibreFolio** | `BOND` |
| **Valoración** | El precio de mercado se cotiza por cada 100 de valor nominal (p. ej., 98.50 = 98.5 % del valor par). En LibreFolio, este es el campo **Unidades por precio unitario** del activo (`quote_base_quantity`): un bono tiene 100 por defecto (cualquier otro tipo, 1), y puede cambiarlo. El valor de una posición es `quantity / Units per single price × price` |
| **Moneda** | Denominado en la moneda de emisión |
| **Cupones** | Cupones a tasa fija o variable, pagados semestralmente o anualmente. |
| **Vencimiento** | Fecha fija en la que se devuelve el principal |
| **Proveedores típicos** | Yahoo Finance, Borsa Italiana, Inversión programada o precios introducidos manualmente en el [Editor de datos](../../../user/assets/detail/data-editor.md) |

---

## 📊 Conceptos de valoración de bonos

### 💵 Valor nominal (par)

El importe que el emisor devolverá al vencimiento —normalmente, $1,000 o €1,000 por bono.

### 📈 Tasa de cupón

La tasa de interés anual que se paga sobre el valor nominal:

$$
\text{Cupón anual} = \text{Valor nominal} \times \text{Tasa de cupón}
$$

### 📊 Rendimiento al vencimiento (YTM)

El rendimiento total esperado si el bono se mantiene hasta el vencimiento, teniendo en cuenta el precio de compra, los pagos de cupones y el valor nominal al vencimiento. La fórmula del YTM es una **aproximación matemática** ampliamente utilizada a cómo el mercado valora los bonos en respuesta a los cambios en las tasas de interés, y sirve como base para muchas otras métricas de renta fija:

$$
P = \sum_{t=1}^{n} \frac{C}{(1 + y)^t} + \frac{F}{(1 + y)^n}
$$

donde $P$ = precio, $C$ = cupón, $F$ = valor nominal, $y$ = YTM, $n$ = periodos.

### 📉 Precio sucio frente a precio limpio

- **Precio limpio**: el precio cotizado, excluyendo los intereses devengados
- **Precio sucio**: precio limpio + intereses devengados (lo que realmente se paga)

$$
\text{Precio sucio} = \text{Precio limpio} + \text{Intereses devengados}
$$

Los intereses devengados dependen de la [Convención de recuento de días](../../fundamentals/day-count.md).

---

## 📈 Relación precio–rendimiento

Los precios de los bonos se mueven **de forma inversa** a los rendimientos:

- Cuando las tasas de interés suben → los precios de los bonos bajan
- Cuando las tasas de interés bajan → los precios de los bonos suben

Esto se debe a que los bonos existentes con cupones más bajos resultan menos atractivos en comparación con los nuevos bonos emitidos a tasas más altas.

---

## 🔗 Relacionados

- 📈 **[Eventos de interés](../asset-events/interest.md)** — Pagos de cupones y devengo
- 🏁 **[Liquidación al vencimiento](../asset-events/maturity-settlement.md)** — Devolución del capital al final de la vida
- 📊 **[Ajuste de precio](../asset-events/price-adjustment.md)** — Valoración a mercado y reducciones de valor
- 📅 **[Convenciones de recuento de días](../../fundamentals/day-count.md)** — Cómo se calculan los intereses devengados
