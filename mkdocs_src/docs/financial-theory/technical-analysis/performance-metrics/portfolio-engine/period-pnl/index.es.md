# 📊 P&L período (ganancias y pérdidas)

## 💡 ¿Qué es el P&L período?

La ganancia o pérdida monetaria absoluta generada por tu cartera dentro de $[t_0, t_1]$, ajustada por los flujos de efectivo externos. El panel la muestra en la tarjeta **P&L Período**.

<div class="kpi-card-crop-container card-period-pnl">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Tarjeta P&L Período">
</div>

---

## 🧮 Fórmula

$$
\boxed{\mathrm{PnL}_{\text{period}} = \mathrm{NAV}(t_1)-\mathrm{NAV}(t_0)-\Delta \mathrm{CapitalBaseline}_{[t_0,t_1]}}
$$

El delta de la línea base proviene de `cumulative_external_cash_flow`, por lo que incluye flujos de efectivo y capital en especie valorado de ajustes/transferencias. Un ajuste saliente no tiene valor y no saca nada ([Capital depositado — Ajustes salientes](../deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).

---

## 🧮 Descomposición {: #decomposition }

$$
\mathrm{PnL}_{\text{period}} = \Delta\mathrm{UGL} + \mathrm{Realized} + \mathrm{Income} - \mathrm{FeesTaxes} + \mathrm{Other}
$$

| Componente | Definición |
|-----------|-----------|
| $\Delta\mathrm{UGL}$ | Cambio en la ganancia/pérdida no realizada durante el período: valor de mercado − coste base abierto de las posiciones mantenidas en cada límite, dejando fuera los valores en tránsito ([la variación no realizada del período](../portfolio-aggregation.md#two-unrealized-figures)) — para activos valorados en otra moneda, incluido el efecto del tipo de cambio sobre su coste histórico |
| Realizado | Suma de (importe obtenido − coste histórico de las unidades entregadas) para las ventas del período y los ajustes salientes no vinculados a un desdoblamiento, cuyo importe obtenido es cero; los importes obtenidos se convierten al tipo de cambio de la fecha de la transacción ([Motor de cartera — §8](../period-contribution.md#8-realized-gain-loss)) |
| Ingresos | DIVIDENDO + INTERÉS + RECOMPENSA en el período. Una recompensa es un ingreso recibido en unidades, sin efectivo: se valora a `cost_basis_override` × cantidad; una recompensa sin valor es ingreso desconocido, no cero |
| Comisiones e impuestos | comisión + impuesto en el período |
| Otros | Lo que cierra la identidad: el resultado de cambio sobre el efectivo mantenido en otra moneda (efecto del tipo de cambio sobre el efectivo), la ganancia que los valores acumularon fuera de la vista antes de cruzar su límite (transferencias a valor de mercado), más un residual |

```mermaid
flowchart LR
    P["P&L período"] --> U["ΔUGL"]
    P --> RZ["Realizado"]
    P --> I["Ingresos"]
    P --> F["− Comisiones e impuestos"]
    P --> O["Otros"]
    O --> FX["Efecto del tipo de cambio<br>sobre el efectivo, por bróker"]
    O --> T["Transferencias a valor de mercado,<br>por bróker"]
    O --> RS["Residual"]
```

Otros se calcula como:

$$
\mathrm{Other} = \mathrm{PnL}_{\text{period}} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

Como el coste base conserva sus tipos de cambio históricos (véase [Valor contable](../book-value.md)), el efecto de los tipos de cambio sobre los activos extranjeros forma parte de $\Delta\mathrm{UGL}$, no de Otros.

El efectivo mantenido en otra moneda es distinto: tanto el NAV como el valor contable lo valoran al tipo de cambio de cada día, por lo que su efecto de tipo de cambio se cancela en la ganancia/pérdida no realizada. Es la primera parte de Otros, el [efecto del tipo de cambio sobre el efectivo](other-effects.md#fx-on-cash) de cada bróker. La segunda parte son las [transferencias a valor de mercado](other-effects.md#transfers-at-market-value), también por bróker:

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \sum_{b \in S} \mathrm{TMV}_b + \mathrm{Residual}
$$

El residual contiene lo que ni los cuatro componentes, ni el resultado de cambio sobre el efectivo, ni las transferencias a valor de mercado pueden ver:

- la variación del tipo de cambio del efectivo mientras viaja entre dos brókers: en tránsito, no pertenece al saldo de ningún bróker;
- el coste de un cambio de divisas, en un bróker o entre dos: −1.000 USD que valen 920 € al tipo del día, cambiados por +900 €, dan −20 €, que no es ni una comisión ni una venta;
- el valor de los activos que viajan entre dos brókers en un día límite;
- una venta excluida de Realizado porque su importe obtenido no se pudo convertir, o una venta o un ajuste saliente excluidos porque el coste de su posición está incompleto;
- el coste del polvo: una venta que deja $10^{-5}$ unidades o menos en una posición saca del coste base abierto lo que queda sin venderlo, por lo que su coste no está ni en $\Delta\mathrm{UGL}$ ni en Realizado ([un ejemplo](../period-contribution.md#7-period-contribution)).

## 📝 Ejemplo

- NAV en $t_0$: 27.000 €
- Aumento de la línea base de capital en el período: 1.000 €
- NAV en $t_1$: 33.000 €

$$
\mathrm{PnL} = 33\,000 - 27\,000 - 1\,000 = +5\,000 \text{ EUR}
$$

---

## 🔗 Relacionado

- 🧩 [Otros efectos del período](other-effects.md) — efecto del tipo de cambio sobre el efectivo y transferencias a valor de mercado, por bróker
- 💱 [Variación no realizada por moneda](by-currency.md) — efecto del activo y efecto del tipo de cambio
- 🎯 [Contribución por posición](per-position.md) — las filas de la vista de Período
- 💼 [NAV](../nav.md) — punto final de toda fórmula de P&L
- 📖 [Valor contable](../book-value.md) — coste base histórico detrás de la ganancia/pérdida no realizada
- 💸 [Capital depositado](../deposited-capital/index.md) — P&L total desde el inicio
- ⚙️ [Motor de cartera](../index.md) — modelo matemático completo
- 📈 [Resumen de métricas de rendimiento](../../index.md) — todas las métricas de rendimiento de un vistazo
