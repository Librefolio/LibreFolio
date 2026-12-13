# 💰 Dividendo

Un **dividendo** es una distribución en efectivo que una empresa (o un fondo) paga a sus accionistas y que representa una parte de los beneficios de la empresa.

---

## 📖 Definición

Los dividendos son pagos periódicos realizados con los beneficios de una empresa a sus accionistas. Normalmente se pagan trimestralmente (habitual en EE. UU.) o semestralmente/anualmente (habitual en Europa). Los ETF también distribuyen los dividendos cobrados de sus posiciones subyacentes.

**Fechas clave** en el ciclo de vida del dividendo:

| Fecha | Significado |
|------|---------|
| **Fecha&nbsp;de declaración** | El consejo de administración anuncia el importe del dividendo y las fechas |
| **Fecha&nbsp;ex-dividendo** | Primer día de negociación en el que los compradores NO reciben el dividendo. Normalmente, el precio de la acción cae por el importe del dividendo en la apertura del mercado. |
| **Fecha&nbsp;de registro** | La empresa comprueba quién posee las acciones (normalmente 1-2 días después de la fecha ex) |
| **Fecha&nbsp;de pago** | El efectivo se deposita en las cuentas de los accionistas |

---

## 📉 Impacto en el precio de mercado

En la **fecha ex-dividendo**, el precio de la acción cae teóricamente por el **importe exacto del dividendo**. Esto se debe a que los nuevos compradores en esa fecha no recibirán el próximo pago.

!!! example "Ejemplo"

    **Apple (AAPL)** cotiza a 180,00 $. La acción pasa a cotizar ex-dividendo con un dividendo trimestral de 0,25 $.

    - **Cierre antes de la fecha ex**: 180,00 $
    - **Apertura en la fecha ex** (teórica): 179,75 $
    - **Diferencia**: −0,25 $ (= importe del dividendo)

    En la práctica, las fuerzas del mercado pueden hacer que el precio de apertura real difiera, pero la bolsa **ajusta el precio de referencia** a la baja en exactamente 0,25 $.

---

## 📊 Efecto en la rentabilidad total

Aunque el precio cae por el importe del dividendo, la **rentabilidad total** (variación del precio + dividendos recibidos) permanece neutral en el momento del pago. Con el tiempo, los dividendos reinvertidos se capitalizan de forma significativa.

$$
\text{Rentabilidad total} = \frac{P_{\text{fin}} - P_{\text{inicio}} + \sum D_i}{P_{\text{inicio}}}
$$

Donde $D_i$ representa cada pago de dividendo recibido durante el período de tenencia.

---

## 🔢 Rentabilidad por dividendo

La **rentabilidad por dividendo** expresa el dividendo anual como porcentaje del precio actual de la acción:

$$
\text{Rentabilidad por dividendo} = \frac{\text{Dividendos anuales por acción}}{\text{Precio actual por acción}} \times 100\%
$$

!!! tip "Rangos típicos"

    - Acciones de crecimiento: 0–1%
    - Empresas consolidadas: 2–4%
    - Alto rendimiento / REITs: 4–8%+

---

## 🧮 Cómo gestiona LibreFolio los dividendos

LibreFolio mantiene dos registros relacionados para un dividendo:

- **El evento de activo `DIVIDEND`** (lo que pagó el activo): **Fecha** (la fecha del evento, normalmente la fecha ex-dividendo), **Valor** = el pago en efectivo por acción, en su **moneda** de pago (p. ej., USD, EUR).
- **La transacción de cartera `DIVIDEND`** (lo que recibió): **Fecha** = la fecha de la operación (el día en que se realizó la operación), **Importe en efectivo** = el total recibido (siempre positivo), en la moneda de pago, y `quantity = 0`. Requiere un activo.

Una transacción puede vincularse al evento de activo mediante `asset_event_id`. El vínculo nunca se crea automáticamente: una transacción y un evento coinciden cuando tienen el mismo activo y la misma fecha, y el listado de conciliación de eventos muestra las transacciones no vinculadas con sus eventos candidatos.

### La diferencia contable: dividendo frente a interés
Es crucial distinguir entre una transacción de **dividendo** y una de **interés** a nivel de base de datos:

1. **Dividendo (basado en renta variable)**: En el seguimiento de carteras por partida doble, un dividendo representa una entrada de efectivo (`cash.amount > 0`) generada por la tenencia de acciones de un activo de renta variable concreto. El número de acciones poseídas en la fecha ex es constante: no se añaden ni se eliminan acciones nuevas durante este pago en efectivo. Por tanto, la transacción de la base de datos requiere `quantity = 0` para evitar el doble cómputo o inflar el saldo de acciones. No se almacena el número de acciones que generaron el pago: un importador que encuentra una cantidad distinta de cero en una fila de dividendo la descarta y genera una advertencia. La descripción consiste solo en notas de texto libre.
2. **Interés (basado en deuda/rendimiento)**: Un pago de intereses representa el rendimiento de la deuda o de los depósitos de efectivo (p. ej., cuentas de ahorro o cupones de bonos). A diferencia de los dividendos, los intereses no requieren estrictamente que exista un activo de renta variable subyacente (el activo es opcional).

Para los **activos con precio de mercado** (Yahoo Finance, justETF), los eventos de dividendo son informativos: explican la diferencia de precio en la fecha ex, pero no modifican el precio obtenido. Para los activos de **inversión programada**, el papel equivalente lo desempeñan los **eventos de interés (cupón)**, que el motor genera automáticamente en cada fecha de vencimiento y que son parte integral del modelo de precios; el proveedor de inversión programada nunca genera eventos de dividendo.

---

## 🔗 Relacionado

- 📅 **[Resumen de eventos de activos](index.md)** — Todos los tipos de eventos
- 💸 **[Tipos de transacción](../transaction-types/index.md)** — Cómo aparecen los dividendos en las transacciones de cartera
- 📈 **[Rentabilidades y tasas de crecimiento](../../fundamentals/returns.md)** — Rentabilidad total, incluidos los dividendos
