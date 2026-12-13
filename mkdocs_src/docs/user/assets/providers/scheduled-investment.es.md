# <img src="../../../../../static/scheduled_investment.png" alt=""> Inversión programada

El proveedor de inversión programada calcula el valor de un activo a partir de su calendario de intereses en lugar de leer un precio de mercado. Úselo para cuentas de ahorro, depósitos a plazo, préstamos P2P o de crowdfunding, y bonos que siga por sus intereses devengados. En la lista **Proveedor** aparece como **Calculadora de inversión programada**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="provider-scheduled-investment" alt="La sección Proveedor de la ventana del activo con la Calculadora de inversión programada y el calendario de intereses de un bono"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🔍 Qué ofrece

- ✅ **Precio actual** e **historial**, calculados a partir de su calendario: no se consulta ningún sitio web y el mismo calendario siempre da los mismos valores.
- ✅ **Eventos**: con **Generar cupón**, pagos de intereses y una liquidación final al vencimiento, además de los eventos que añada usted mismo.
- ❌ **Búsqueda** y **detalles**: no procede. Tampoco hay ningún identificador que introducir: LibreFolio crea uno por usted.

## 📋 Editor del calendario de intereses {: #interest-schedule-editor }

Al elegir el proveedor en **Asignación de proveedor** se abre el editor de **Calendario de intereses**. Empiece por la configuración general del calendario:

- **Valor inicial** y **Moneda**: el importe invertido o el valor nominal; por ejemplo, 10.000 EUR.
- **Tipo de interés**: **Simple** o **Compuesto** — véase [Cómo se calcula el valor](#how-value-is-calculated).
- **Recuento de días**: cómo se cuentan los días de un año — **ACT/365**, **ACT/360**, **ACT/ACT** o **30/360**. Véase [Convenciones de recuento de días](../../../financial-theory/fundamentals/day-count.md).

Después, añada los periodos con **Añadir primer periodo** y **Añadir periodo** para los siguientes:

| Columna | Qué introducir |
|---|---|
| **Periodo** | Fecha de inicio y de fin, ambas incluidas |
| **Tasa %** | La tasa anual como porcentaje: `5.00` significa un 5 % anual |
| **Frecuencia** | Con qué frecuencia vence el interés: Diaria, Semanal, Mensual, Trimestral, Semestral o Anual |
| **Generar cupón** | Márquelo para pagar los intereses devengados en cada fecha de vencimiento |

Los periodos deben sucederse unos a otros, sin huecos ni solapamientos. **Dividir** corta un periodo en dos; marque periodos contiguos y haga clic en **Fusionar** en la barra situada en la fila del título de la sección para unirlos. **Fusionar** muestra cuántos periodos une; aparece a partir de dos periodos marcados y permanece deshabilitado e indica el motivo cuando los periodos marcados no son contiguos. **Eliminar** en la misma barra quita los periodos marcados.

!!! note "Límites de un calendario"

    Cada periodo debe estar comprendido entre el 1 de enero de 1900 y el 31 de diciembre de 2200, y el calendario completo puede abarcar como máximo 100 años, con un máximo de 1.200 periodos. Los días de gracia de los [intereses de demora](#late-interest) tampoco pueden superar los 100 años (36.525 días). Se rechaza un calendario fuera de estos límites: **Probar configuración** y el cálculo del precio (**Recalcular** en la página del activo) informan de que los parámetros no son válidos.

### ⚡ Intereses de demora {: #late-interest }

Para un préstamo reembolsado con retraso, active **⚡ Intereses de demora** debajo de los periodos: el activo sigue creciendo después de que termine el último periodo. Aparece una fila de demora con su propia **Tasa %**, **Frecuencia** y **Generar cupón**. Haga clic en el periodo de esa fila para establecer los días de gracia y elija **Simple** o **Compuesto** (la opción predeterminada) junto al interruptor.

- Durante los días de gracia, el interés sigue devengándose a la tasa del último periodo.
- Una vez transcurridos, se aplica la tasa de demora.
- Con **Generar cupón** en la fila de demora, los intereses de demora se pagan como un evento de **Interés** en
  cada una de sus fechas de **Frecuencia**.

### 📅 Eventos del activo

Añada eventos puntuales con **Añadir evento**: una **Fecha**, un **Tipo**, un **Valor** y **Notas** opcionales. Cada evento se tiene en cuenta a partir de su fecha.

| Tipo | Efecto sobre el valor |
|---|---|
| **Interés** | Un pago de intereses que haya recibido: el valor disminuye en ese importe |
| **Ajuste de precio** | Un ajuste a la baja (negativo) o un ajuste al alza (positivo) |
| **Liquidación al vencimiento** | Solo un registro: un evento que añada usted mismo aparece en la lista, pero no modifica el valor. La liquidación real, que cierra el activo e impide que su valor siga cambiando, la genera LibreFolio cuando **Generar cupón** está marcado en el último periodo y los intereses de demora están desactivados |

## 🧮 Cómo se calcula el valor {: #how-value-is-calculated }

LibreFolio recorre el calendario día a día. En el día $d$, el valor es

$$
V(d) = V_0 + I(d) - \sum \text{Eventos de interés} + \sum \text{Ajustes de precio}
$$

donde $V_0$ es el **Valor inicial**, $I(d)$ el interés devengado hasta ese momento y las sumas abarcan los eventos hasta el día $d$. Cada día añade interés a la tasa anual del periodo, $r$, durante $\Delta t$, que es la fracción del año correspondiente a un día según el **Recuento de días** (por ejemplo, $1/365$ con ACT/365):

- **Simple** — interés solo sobre el valor inicial: $\Delta I = V_0 \, r \, \Delta t$
- **Compuesto** — interés también sobre el interés ya devengado: $\Delta I = (V_0 + I) \, r \, \Delta t$

Con **Generar cupón**, en cada fecha de vencimiento la ganancia $V(d) - V_0$, cuando es positiva, se paga como un evento de interés: el valor se reinicia en $V_0$ y tanto $I$ como las sumas se reinician desde cero.

- **Antes del primer periodo**, el valor es el valor inicial.
- **Después del último periodo**, el valor se mantiene en su importe final, a menos que los intereses de demora estén activados. Con **Generar cupón** en el último periodo y sin intereses de demora, el último cupón se paga en la fecha de fin y un evento de liquidación al vencimiento cierra el activo con el valor que queda después: el valor inicial.
- **El gráfico** recibe un punto en cada fecha de **Frecuencia**: elija **Diaria** para obtener una línea suave.

??? example "🧮 Un préstamo de 10.000 € al 5 %, con un cupón cada mes"

    Interés simple, ACT/365, un periodo que comienza el 1 de enero, **Frecuencia** Mensual y **Generar cupón** marcado. La primera fecha de vencimiento es el 1 de febrero, 31 días después: el préstamo ha generado unos 42,47 € ($10\,000 \times 0.05 \times 31/365$). Ese importe se paga como un evento de interés y el valor vuelve a 10.000 € para crecer de nuevo en febrero.

## 🔗 Relacionado

- 📅 **[Eventos del activo](../detail/events.md)** — Cómo se muestran los eventos en el gráfico del activo
- 🛠️ **Para desarrolladores: [Proveedor de inversión programada](../../../developer/backend/assets/provider_scheduled_investment.md)** — Motor, eventos y almacenamiento en caché
