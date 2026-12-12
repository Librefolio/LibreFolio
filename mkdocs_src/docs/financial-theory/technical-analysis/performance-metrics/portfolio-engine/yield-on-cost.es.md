# 💸 Rendimiento sobre coste (YOC)

El rendimiento sobre coste (YOC) mide los **ingresos brutos registrados generados por unidad actual durante los últimos 365 días naturales**, en relación con el precio medio de compra por unidad de la posición abierta ([precio medio de compra, o PMC](../weighted-average-cost.md)). Cada importe de ingreso cuenta con su signo, por lo que una corrección registrada reduce los ingresos en lugar de sumarse a ellos.

LibreFolio lo calcula por separado para cada par $(a,b)$:

$$
(a,b) = (\text{activo},\ \text{bróker})
$$

Por tanto, el mismo activo mantenido en dos brókers tiene dos valores YOC independientes.

!!! warning "Ingresos brutos registrados — no una rentabilidad neta de impuestos"

    YOC utiliza los importes en efectivo de las transacciones `DIVIDEND` e `INTEREST` vinculadas a activos, cada uno con su signo, y el valor de las transacciones `REWARD` vinculadas a activos (ingresos en especie: `cost_basis_override` × cantidad, en `cost_basis_currency`, convertido a la fecha de la recompensa). Un `REWARD` sin valor o sin moneda hace que el par no esté disponible (`missing_fx`). Se rechaza un nuevo importe negativo, pero las filas más antiguas aún pueden contener uno: esa corrección reduce los ingresos, como ocurre en el panel. Las transacciones `TAX` y `FEE` separadas no se restan, por lo que el resultado no debe interpretarse como rendimiento después de impuestos ni como rendimiento neto de ingresos.

---

## 🧭 Alcance y ventana móvil

Sea $T$ la fecha de fin del informe seleccionada. YOC siempre utiliza la ventana inclusiva:

$$
\boxed{[T-364,\ T]}
$$

Esta ventana contiene 365 días naturales y es **independiente de la fecha de inicio del informe**. Mover el inicio de un informe del panel no cambia YOC cuando $T$ permanece sin cambios.

Solo son válidas las entradas vinculadas a activos del libro de transacciones personal:

| Incluido | Excluido |
|---|---|
| Filas de `Transaction` vinculadas a activos de tipo `DIVIDEND` o `INTEREST`, cualquiera que sea el signo de su importe en efectivo, y de tipo `REWARD`, contabilizadas al valor de las unidades recibidas | Transacciones `TAX`, `FEE` y `ADJUSTMENT` separadas |
| El importe en efectivo con signo, la moneda, la fecha, el activo y el bróker pagador | Ingresos de `AssetEvent` del proveedor o manuales |
| Ingresos asignados al par exacto $(a,b)$ | Ingresos sin activo |

El esquema de transacciones acepta un importe en efectivo exactamente cero en una transacción `DIVIDEND` o `INTEREST`, pero rechaza un nuevo importe negativo. Una fila negativa guardada anteriormente sigue siendo válida y cuenta con su signo. Un `ADJUSTMENT` puede afectar la cantidad reproducida, el PMC o las entradas de desdoblamiento vinculado, pero nunca entra en el numerador de ingresos de YOC.

El cálculo no tiene una lista de clases de activos permitidas. Se aplica a todos los tipos de posición larga abierta representados por el motor de cartera, incluidos criptoactivos y activos manuales, siempre que las entradas requeridas de libro, PMC, desdoblamiento y FX sean válidas.

---

## 🧮 Definición matemática

Para cada transacción de ingresos válida $j$:

| Símbolo | Significado |
|---|---|
| $D_j$ | Fecha de la transacción |
| $I_j$ | Importe bruto en efectivo de la transacción en la moneda $c_j$, con su signo: $I_j<0$ para una corrección negativa anterior |
| $C^*$ | Moneda de informe seleccionada |
| $q_j$ | Cantidad larga elegible en el bróker pagador al final del día $D_j-1$ |
| $s_j$ | Producto de los coeficientes de desdoblamiento vinculados con fecha desde $D_j$ hasta $T$, inclusive |
| $w_{a,b,T}$ | Precio medio de compra por unidad (PMC) del par $(a,b)$ en $T$, mantenido en $C^*$ a tipos históricos |

### 💱 Conversión de ingresos

Cada importe de ingreso se convierte a la moneda del informe en su propia fecha de transacción:

$$
I_j^* =
I_j \cdot \mathrm{fx}(c_j,C^*,D_j)
$$

### 🧬 Normalización a unidades actuales

Los ingresos por unidad se asignan primero sobre la cantidad elegible del día anterior y después se normalizan para cada desdoblamiento vinculado válido en la fecha de ingresos o en una fecha posterior:

$$
g_{a,b,T}
=
\sum_{\substack{j \in (a,b)\\T-364 \leq D_j \leq T}}
\frac{I_j^*}{q_j \cdot s_j}
$$

Para un desdoblamiento 2 por 1, $s_j=2$: los ingresos históricos por unidad antigua se dividen entre dos para que sean comparables con las unidades actuales. También se incluye un desdoblamiento vinculado con fecha en $D_j$.

### 📊 Denominador del precio medio de compra

El denominador es el precio medio de compra por unidad de la posición, **ya expresado en la moneda del informe**: cuando se construyó el promedio, cada adquisición se incorporó a él al tipo de cambio de su propia fecha (véase la sección de múltiples monedas de [Precio medio de compra (PMC)](../weighted-average-cost.md)):

$$
w_{a,b,T}^*
=
\frac{C^{*}_{a,b,T}}{Q_{a,b,T}}
$$

donde $Q_{a,b,T}$ es la cantidad del fondo de coste medio del par en $T$ y $C^{*}_{a,b,T}$ su coste histórico en $C^*$: cada adquisición $i$ añadió $P_i \cdot \mathrm{fx}(\mathrm{ccy}(P_i), C^*, d_i)$ por el importe $P_i$ pagado en la fecha $d_i$, y cada reducción eliminó su parte proporcional.

No se aplica ninguna conversión en la fecha de fin del informe $T$: el denominador es lo que se pagó y no se mueve con el tipo de cambio de hoy.

LibreFolio informa entonces:

$$
\boxed{
\mathrm{YOC}_{a,b,T}
=
\frac{g_{a,b,T}}{w_{a,b,T}^*}
}
$$

El valor de la API es una fracción y la tabla Posiciones lo muestra como porcentaje. Un valor disponible puede ser positivo o exactamente cero. Cuando $g_{a,b,T}<0$ —las correcciones de la ventana superan sus ingresos—, LibreFolio no muestra ningún YOC (véanse las reglas de disponibilidad a continuación).

---

## 🔁 Reglas de cantidad, custodia, transferencia y desdoblamiento

La cantidad elegible $q_j$ se evalúa deliberadamente **al final del día anterior al pago**:

- solo cuenta la cantidad `LONG`;
- una **compra del mismo día se excluye**;
- una **venta del mismo día se incluye**, porque esas unidades existían al final del día $D_j-1$;
- la custodia del bróker se respeta durante toda la reproducción de transferencias;
- un fragmento en tránsito sigue contando para su bróker de origen, nunca para el de destino antes de la llegada;
- las unidades que llegan desde un bróker que no puede ver —por ejemplo, como copropietario del bróker receptor— cuentan desde su llegada: el otro bróker nunca se reproduce y su coste es el coste base de la propia transferencia entrante, que forma parte del precio medio de compra (sin él, YOC no está disponible).

Los ingresos permanecen asociados al bróker que los registró. Mover unidades del bróker A al bróker B **no** traslada automáticamente los ingresos históricos de A al YOC de B. Los ingresos posteriores registrados en B utilizan la cantidad elegible de B del día anterior y el precio medio de compra de B.

Los desdoblamientos vinculados posteriores y del mismo día reescalan los ingresos por unidad anteriores a las unidades que existen en $T$. LibreFolio utiliza filas explícitas de desdoblamiento vinculado; no infiere una reexpresión para todo el activo a partir de un desdoblamiento registrado solo en otro bróker. Si una reproducción conectada entre brókers contiene un desdoblamiento pero carece de una fila de desdoblamiento coincidente para el bróker de los ingresos o de la posición actual, la normalización es ambigua y YOC falla de forma segura. Un desdoblamiento vinculado inválido, duplicado, no coincidente o no positivo también hace que el par afectado no esté disponible en lugar de producir un resultado aproximado.

Las transacciones `ADJUSTMENT` siguen siendo solo entradas de reproducción: pueden cambiar la cantidad o el PMC y pueden llevar un desdoblamiento vinculado, pero sus importes nunca cuentan como ingresos.

??? example "Operaciones del mismo día y un desdoblamiento posterior"

    Supongamos que se registra un dividendo de 20 € el 30 de junio. El bróker pagador tenía 100 unidades largas elegibles al final del día 29 de junio. Una compra o venta el 30 de junio no cambia ese denominador.

    Se produce un desdoblamiento vinculado 2 por 1 entre el 30 de junio y $T$, por lo que:

    $$
    g = \frac{20}{100 \times 2} = 0.10\ \mathrm{EUR}
    $$

    Si el precio medio de compra (PMC) en $T$ es 4,00 € por unidad actual:

    $$
    \mathrm{YOC} =
    \frac{0.10\ \mathrm{EUR}}{4.00\ \mathrm{EUR}}
    = 2.50\%
    $$

---

## 🌍 Resolución de FX y procedencia

YOC utiliza la política actual de FX histórico de la cartera:

- los ingresos solicitan FX para $D_j$;
- el precio medio de compra (PMC) no necesita FX en $T$: cada una de sus adquisiciones se convirtió en su propia fecha cuando se construyó el promedio;
- cuando falta la fecha exacta, se utiliza el último tipo de cambio almacenado en esa fecha o antes;
- no se sustituye por un tipo de cambio futuro.

La procedencia conserva tanto la **fecha solicitada** como la **fecha real del tipo de cambio** de cada conversión de ingresos, además del par de monedas y los días retrocedidos. Por tanto, la información emergente de Posiciones puede mostrar, por ejemplo, que una conversión de ingresos del 30 de junio utilizó el tipo de cambio más reciente del 28 de junio.

Si no se puede resolver alguna conversión de ingresos necesaria, todo el par no está disponible. Si el coste de una adquisición no se puede convertir —o una transferencia o un ajuste no tiene coste base—, el propio precio medio de compra no está disponible, y tampoco YOC. LibreFolio no omite silenciosamente la transacción afectada ni reutiliza un valor no relacionado.

---

## 🚦 Disponibilidad y comportamiento de fallo seguro

YOC distingue una ausencia válida de ingresos de un cálculo en el que no se puede confiar.

| Estado | Significado | Celda de Posiciones |
|---|---|---|
| **Disponible** | Existe al menos una transacción de ingresos válida, todas las entradas requeridas son válidas y los ingresos con signo por unidad $g_{a,b,T}$ son cero o más. El resultado es positivo cuando $g_{a,b,T}>0$; es exactamente cero cuando $g_{a,b,T}=0$ —por ejemplo, cuando todas las filas válidas se registran con importe cero, o una corrección compensa exactamente los ingresos—. La procedencia marca ese caso de cero exacto con `net_zero=true`. No se aplica una antigüedad mínima del par. | Porcentaje con dos decimales: por ejemplo, `2.50%` o `0.00%`. |
| **Sin ingresos** | No existe ninguna fila de ingresos válida en la ventana y el par tiene un historial de libro completo de 365 fechas. El valor de la API es cero, pero este estado es distinto de un cero disponible. | `-` con información emergente explicativa y sin icono de advertencia. |
| **No disponible** | El par sin ingresos es demasiado reciente, una entrada requerida del libro/cálculo no superó la validación, o las correcciones dejan los ingresos por unidad por debajo de cero. Su valor es `null` y su motivo identifica la causa. | `-` con un icono de información y una información emergente de motivo personalizada. |

El campo externo `yield_on_cost` es obligatorio y no nulo para cada posición. Por lo tanto, un resultado no disponible se representa mediante el estado `unavailable` del objeto de resultado y un `value` nulo, no mediante un campo externo ausente o nulo.

Sea $F_{a,b}$ la primera fecha de transacción vinculada a activos del par. Un resultado sin ingresos solo se vuelve válido cuando:

$$
(T-F_{a,b})+1 \geq 365
$$

De forma equivalente, $F_{a,b} \leq T-364$. Cerrar y reabrir posteriormente la posición **no** reinicia esta antigüedad: la primera transacción original del par sigue siendo el ancla.

Esta condición de un año se evalúa **solo cuando la ventana móvil no contiene transacciones de ingresos válidas**. No es una regla de anualización: un par más reciente con ingresos registrados válidos puede tener un YOC disponible porque la métrica simplemente suma los ingresos observados dentro de $[T-364,T]$.

El cálculo falla de forma segura ante cualquiera de estas condiciones:

- un `DIVIDEND` o `INTEREST` no tiene cantidad larga elegible al final del día $D_j-1$ (en ese caso, un `REWARD`, como un airdrop o una recompensa por aprendizaje, se omite en su lugar: queda fuera del numerador y no hace que el par no esté disponible, aunque su valor sigue contando en el coste medio);
- la reproducción de transacciones o transferencias es inconsistente;
- los datos de desdoblamiento vinculado son inválidos o inconsistentes;
- falta el FX histórico requerido;
- el precio medio de compra (PMC) falta o no es positivo; se considera que falta también cuando el coste de una adquisición no pudo convertirse o esta no tiene coste base.

Una entrada requerida incorrecta hace que todo el par no esté disponible. No hay suma parcial, sustituto de evento de activo, fallback de ingresos del proveedor ni aproximación por cantidad actual.

Un ingreso negativo no es una entrada incorrecta, pero no deja ningún rendimiento que mostrar. Cuando todas las entradas son válidas y $g_{a,b,T}<0$ —las correcciones registradas en la ventana superan sus ingresos—, el par no está disponible con el motivo `negative_net_income`, y la información emergente de Posiciones muestra *Las correcciones superan los ingresos del último año.* Su procedencia conserva los ingresos negativos por unidad (`gross_income_per_unit`). Una suma de exactamente cero no es este caso: sigue disponible en `0.00%`, con `net_zero=true`.

---

## 🖥️ Cómo leer YOC en LibreFolio

YOC aparece en la tabla compartida **Posiciones**, utilizada tanto por la pestaña Posiciones del panel como por la pestaña Posiciones de cada bróker:

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-yoc" alt="Posiciones — Rendimiento sobre coste">
</div>

- visible por defecto justo al lado de **Anualizado**;
- los valores disponibles, incluido el cero exacto, se fijan en dos decimales;
- los valores positivos no llevan `+` inicial;
- un cero disponible aparece como `0.00%` y tiene `net_zero=true` en su procedencia;
- un guion normal sin ingresos no tiene icono de advertencia;
- un guion de no disponible tiene un icono de información cuya información emergente explica el motivo específico y la procedencia disponible;
- las opciones de mostrar/ocultar se comparten entre las vistas del panel y del bróker y persisten entre sesiones.

Cada fila sigue siendo específica de un bróker. En el ámbito multi-bróker del panel, dos filas para el mismo activo pueden, por tanto, mostrar valores diferentes. Consulte [Posiciones y análisis](../../../../user/dashboard/positions/index.md) para ver la guía de la tabla orientada al usuario.

---

## ⚖️ Qué no es YOC

| Métrica | Denominador y horizonte | Por qué difiere del YOC de LibreFolio |
|---|---|---|
| [**Rendimiento por dividendo de mercado**](../../../instruments/asset-events/dividend.md) | Dividendo anual por acción dividido por el precio de mercado actual | Medida de mercado/proveedor; YOC utiliza solo ingresos personales registrados y el precio medio de compra (PMC). |
| **Rendimiento acumulado en efectivo** | Ingresos totales de todo el período divididos por el coste base total actual | YOC utiliza solo $[T-364,T]$, reconstruye los ingresos por unidad histórica elegible y no divide el efectivo de todo el período por el coste base agregado actual. |
| [**Rentabilidad anualizada neta / CAGR**](net-annualized-return.md) | Rentabilidad total neta compuesta durante la ventana de tenencia | Incluye rendimiento de mercado, ingresos, comisiones e impuestos; YOC aísla los ingresos brutos registrados y no se anualiza a partir de una rentabilidad acumulada. |
| [**Rendimiento actual del bono**](../../../instruments/asset-events/interest.md) | Cupón anual dividido por el precio actual del bono | Medida de cupón/precio a nivel del valor; YOC utiliza el libro del bróker registrado por el inversor y el PMC. |
| [**Rentabilidad al vencimiento (YTM)**](../../../instruments/asset-events/interest.md) | Tasa de descuento que iguala los cupones futuros y el valor de reembolso de un bono con su precio | TIR prospectiva del bono; YOC es retrospectivo, basado en transacciones y se aplica a todos los tipos de posición. |

---

## 🔗 Relacionados

- 📊 [Precio medio de compra (PMC)](../weighted-average-cost.md) — denominador del precio medio de compra
- 🖥️ [Posiciones del panel](../../../../user/dashboard/positions/index.md) — estados de las columnas, formato y preferencia compartida
- 💰 [Transacciones de dividendos e intereses](../../../instruments/transaction-types/dividend-interest.md) — entradas válidas del libro personal
- ⚙️ [Motor de cartera](index.md) — estado de la posición y capa de métricas
