# ⚖️ Alinear con el banco {: #align-with-the-bank }

¿LibreFolio tiene el mismo efectivo y las mismas acciones que el banco? Algunos bancos indican sus saldos en los archivos que importas,
como un conjunto de informes de [Danske Bank](../danske-bank/index.md) o [Crédit Agricole](../credit_agricole/index.md). Después de
**Revisión**, **Importar N transacciones** puede abrir a continuación **Alinear con el banco**. Compara lo que LibreFolio tendrá con
lo que indica el banco y propone lo que cierra la diferencia.

---

## 🎯 Los puntos comparados {: #points }

Cada punto es un día en el que el banco indica tu efectivo y, a veces, demuestra la tenencia de acciones de algunas posiciones.

| Tarjeta | El día | ¿Corregido? |
|---|---|---|
| **Punto de partida** | El día anterior al historial que tus archivos pueden reconstruir; lo que ocurrió antes se resume ahí | Sí |
| **Después del hueco** | El final de un periodo que tus archivos no cubren por completo, cuando muestran que algo se movió en él | Sí |
| **Comprobación de fin de periodo** | Cualquier otro saldo que indiquen los archivos | Nunca: se lee **Cuadra** o **No cuadra** |

Si LibreFolio ya tiene el historial de un punto, procedente de una importación anterior o introducido a mano, la comparación no encuentra ninguna
diferencia y no propone nada.

!!! example "Un punto de partida"

    Tus archivos empiezan el 1 de marzo. El banco indica 2.000 € la noche del 28 de febrero, y tus archivos demuestran que tenías
    40 participaciones de un fondo. Si LibreFolio aún no tiene nada para el bróker, propone un **Depósito** de 2.000 € y un
    **Ajuste** de 40 participaciones, ambos el 28 de febrero.

## 🃏 Revisar las correcciones {: #review-the-corrections }

Las correcciones propuestas son de dos tipos:

- un **Depósito** o un **Retiro** que lleva el efectivo al saldo del banco;
- un **Ajuste** para cada posición que demuestren tus archivos.

1. Las tarjetas de la parte superior muestran cada punto. Haz clic en una para ver su comparación y sus correcciones; vuelve a hacer clic para verlas
   todas.
2. Las correcciones, etiquetadas como `gap_fix`, están **seleccionadas por defecto**: desmarca las que no quieras y luego haz clic en
   **Continuar**.
3. En el editor, introduce el **coste por acción** de cada posición marcada con *coste por introducir*: la web del banco muestra el precio medio de compra de cada
   posición. **Guardar Todo** espera a que lo introduzcas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Alinear con el banco, con las tarjetas de puntos encima de las correcciones gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El paso se abre **solo cuando hay algo que mostrar**, así que normalmente no se abre después de una importación anual que se solapa con la
anterior. Si la comparación falla, puedes **Continuar** sin correcciones.

??? info "Operaciones realizadas pero aún no pagadas"

    LibreFolio registra una operación el día en que la hiciste, mientras que el saldo del banco cambia solo cuando se paga la operación.
    Por eso, cada comparación cuenta las operaciones importadas ya realizadas pero aún no pagadas ese día.

## 🏦 Dónde cae cada punto {: #per-bank }

Los archivos de cada banco indican saldos distintos, así que los puntos caen en días diferentes:

| | [Danske Bank](../danske-bank/index.md) | [Crédit Agricole](../credit_agricole/index.md) |
|---|---|---|
| **Punto de partida** | El día anterior al primer día de la exportación de valores, que cubre como máximo un año | El inicio de la exportación de la cuenta |
| **Después del hueco** | Un periodo que ninguna exportación de valores cubre, mientras que el extracto de la cuenta de efectivo muestra operaciones en él | Un [mes sin archivo de cuenta](../credit_agricole/index.md#month-without-account-file) |
| **Comprobación de fin de periodo** | El que ocurra primero de estos dos días: el final del último periodo de valores y el último día que cubre el extracto de la cuenta de efectivo | Cada saldo de cierre (`Saldo Finale`) y el efectivo de la cabecera del archivo de valores |
| **Acciones demostradas por** | Un dividendo, la línea antigua de una escisión o una venta de más acciones de las que compraste | Una transferencia desde otro expediente, en el punto de partida |

## ✅ Comprobación de fin de periodo {: #end-of-period-check }

Una comprobación **nunca se corrige**: tu siguiente importación trae las operaciones de los últimos días. Si no coincide, añade a
mano el movimiento que la importación omitió (el detalle del conjunto en **Analizar** dice lo que leyó).

## 🕳️ Huecos {: #gaps }

Un **hueco** es un periodo que tus archivos no cubren, mientras que los saldos a ambos lados muestran que algo se movió en él: te
saltaste más de un año o dejaste un agujero entre dos exportaciones. La tarjeta del conjunto te avisa de ello.

- Si el banco aún tiene ese periodo, **expórtalo y súbelo con los demás**: entonces los saldos cuadran y la
  corrección desaparece.
- Si no puedes, mantén la corrección **Después del hueco**: así tu efectivo coincide con el del banco. Los valores comprados o vendidos en
  el hueco deben comprobarse en la web del banco y corregirse a mano.

## 🔁 Correcciones importadas anteriormente {: #earlier-corrections }

Si un nuevo conjunto cubre la fecha de una corrección `gap_fix` importada anteriormente, elimina esa corrección después de la importación, como
pide la tarjeta del conjunto, o el efectivo se cuenta dos veces.

## ⚠️ Límites {: #limits }

- **Valores que nunca aparecen**: un valor que no se movió en tus archivos y no pagó dividendos no se puede ver.
  Comprueba tus posiciones en la web del banco y añade a mano las que falten.
- **Capital invertido**: una corrección de posición negativa elimina acciones sin reducir tu capital invertido.
- **No se puede retroceder en el tiempo**: una exportación más antigua que el historial que LibreFolio tiene para el bróker no se importa; la
  tarjeta del conjunto lo indica.

<nav class="lf-step-nav" markdown>
[← Paso 4: Revisar](review.md){ .lf-step-nav__prev }
[El espacio de trabajo masivo →](../../bulk-workspace.md){ .lf-step-nav__next }
</nav>
