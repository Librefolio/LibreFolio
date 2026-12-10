# 💸 Capital depositado y P&L total {: #deposited-capital-total-pnl-and-cash-pools }

## 💡 Resumen del concepto

**Base de capital** = capital económico acumulado aportado desde el inicio:

$$
\mathrm{CapitalBaseline}(t)=
\sum_{\tau \leq t}\mathrm{ExternalCashFlow}(\tau)
+ \sum_{\tau \leq t}\mathrm{InKindCapital}(\tau)
$$

**P&L total** = todo el valor generado por encima de las aportaciones externas:

$$
\boxed{\mathrm{TotalPnL}(t) = \mathrm{NAV}(t) - \mathrm{CapitalBaseline}(t)}
$$

`InKindCapital` cubre los valores que entran o salen del ámbito sin efectivo:

- filas ADJUSTMENT entrantes que llevan un coste base (`cost_basis_override`, no vinculado a un desdoblamiento), **a coste**: el coste que añaden a la posición; una fila saliente nunca cuenta: no tiene valor ([Ajustes salientes](outgoing-adjustments.md#outgoing-adjustments));
- patas de TRANSFER cuya otra pata no está en el ámbito —está en un bróker fuera de la vista, falta o nunca se vinculó— **a valor de mercado** en su propia fecha: $+$ para los valores recibidos, $-$ para los valores enviados. Una pata recibida con un coste base, para un título sin cotización y sin otra operación en o antes de su fecha, da al título su precio: su propio coste, como una [estimación](../price-resolution.md#transfer-cost-estimate), así que en su fecha su valor de mercado es ese coste y la pata es neutra. Un título sin ningún precio en esa fecha —sin cotización, sin BUY ni SELL y sin tal estimación en o antes de ella— cuenta **a coste** en su lugar: el coste que la pata mueve en su posición, el coste que añade una pata recibida o el precio medio de compra que elimina una pata enviada. Un coste desconocido cuenta como cero, igual que en el coste propio de la posición. Mientras el coste de la posición esté completo, el NAV valora la posición a ese mismo coste y la pata es neutra; con parte del coste desconocida, la posición no tiene valor en el NAV, pero la pata aún mueve su coste conocido, así que no queda nada en el capital una vez que las unidades desaparecen. No cuenta nada si el título no se puede valorar ese día: tiene un precio, pero falta el tipo de cambio.

Estas filas mueven valor sin efectivo: son capital, no ganancias ni pérdidas. Un ADJUSTMENT saliente no es capital: realiza como pérdida el precio medio de compra al que renuncia su posición.

---

## 🎯 Qué cuenta

| Transacción | Efecto sobre la base de capital |
|------------|-----------------|
| DEPOSIT / WITHDRAWAL (sin vincular) | ✅ Sí |
| CASH\_TRANSFER / FX\_CONVERSION cuya otra pata está fuera de la vista, falta o nunca se vinculó (huérfana) | ✅ Sí, por su importe, como un depósito o un retiro |
| CASH\_TRANSFER / FX\_CONVERSION / TRANSFER con ambas patas en la vista (pareja interna) | ❌ No. Por bróker, una pareja entre dos brókeres mueve capital del remitente al receptor el día de llegada, sumando cero ([Transferencias internas](broker-lines.md#internal-transfers-broker-lines)) |
| TRANSFER de valores cuya otra pata está fuera de la vista, falta o nunca se vinculó (huérfana) | ✅ Sí, capital en especie a valor de mercado en su fecha, o a coste para un título sin ningún precio |
| ADJUSTMENT entrante con `cost_basis_override`, no vinculado a un desdoblamiento | ✅ Sí, capital en especie a coste |
| ADJUSTMENT saliente | ❌ No: no tiene valor, y realiza el coste de sus unidades como pérdida ([Ajustes salientes](outgoing-adjustments.md#outgoing-adjustments)) |
| ADJUSTMENT vinculado a un desdoblamiento | ❌ No, solo reescala la cantidad |
| BUY, SELL, DIVIDEND, INTEREST, FEE, TAX | ❌ No |
| Variación del tipo de cambio en efectivo mantenido en otra divisa (sin transacción) | ❌ No: un resultado, parte de TotalPnL; los flujos de capital (depósitos, retiros, patas de efectivo huérfanas) entraron en la base de capital al tipo de sus propias fechas |

---

## 🔗 Relacionados

- 💼 [NAV](../nav.md) — el otro término del P&L total
- 📊 [P&L período](../period-pnl/index.md) — versión por ventana
- ⚙️ [Motor de cartera](../index.md) — modelo matemático completo
- 📈 [Resumen de métricas de rendimiento](../../index.md) — todas las métricas de rendimiento de un vistazo
