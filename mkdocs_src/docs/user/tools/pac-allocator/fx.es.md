# 💱 3. Cambio (solo cuando sea necesario)

Este paso aparece solo cuando el escenario necesita tipos de cambio: cuando algún efectivo o algún precio está en una divisa
distinta de la divisa de valoración.

## 💱 Tipos de cambio y spread

El paso contiene un tipo de cambio $x$ por cada par de divisas implicado, y cada uno puede ser **Auto** o **Manual**:

- **Auto**: el último tipo de cambio válido almacenado en LibreFolio, que se lee en cuanto el plan lo necesita y de nuevo justo antes
  del cálculo. No se llama a ningún proveedor de datos.
- **Manual**: tu propio tipo de cambio.

También contiene un **spread de conversión** $s$: un porcentaje de cada importe convertido, que se retiene como margen por una variación del
tipo de cambio o por comisiones del bróker. Convertir un importe $D$ al tipo de cambio $x$ da $D \cdot x\,(1 - s)$.

La valoración, que compara y suma importes en la divisa de valoración, usa el tipo de cambio $x$ sin el spread.

!!! example "Una conversión con un 0,5 % de spread"

    Conviertes 1.000,00 EUR a USD a un tipo de cambio de 1,10. Sin el spread obtendrías 1.100,00 USD; con
    $s = 0.5\%$ el plan contabiliza 1.094,50 USD.

Cuando LibreFolio no tiene un tipo de cambio para un par, el paso ofrece **Añadir el par** o **Descargar los tipos**. Cada opción abre la
ventana correspondiente de la página de FX; no se añade ni se descarga nada hasta que confirmes allí.

??? info "Un tipo de cambio almacenado que el planificador no puede usar"

    Un tipo de cambio almacenado de 0, o uno infinito, se descarta y se usa el anterior válido. Un aviso indica el par, el día
    omitido y el día utilizado. Corrige ese día en **Editar tipos de cambio** del par: hasta entonces, los resultados pueden no ser del todo exactos.

## ⚖️ Tipos de cambio coherentes entre sí

Ninguna conversión puede crear valor. Con efectivo en CHF, un activo en USD y valoración en EUR, un CHF convertido a USD,
tras el spread, no puede valer más en EUR que un CHF:

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

Lo mismo se aplica a toda conversión entre dos divisas distintas de la divisa de valoración. De lo contrario, el resultado
es **Entrada no válida** ([Leer el resultado](result.md)).

- La causa puede ser un tipo de cambio **Manual**, o tipos de cambio **Auto** de días u orígenes distintos.
- Para corregirlo, alinea los tipos de cambio o establece un **spread de conversión** que cubra la diferencia.

??? info "Se tolera una diferencia mínima"

    Se tolera una diferencia lo bastante pequeña como para deberse a que los tipos de cambio se almacenan con diez decimales. La conversión utiliza entonces el tipo de cambio cruzado que pasa por la divisa de valoración cuando este sea menor:

    $$
    \min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
    \frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
    $$

    Tus tipos de cambio no se modifican: cada conversión del plan muestra el tipo de cambio de partida como *spot* y el tipo de cambio aplicado como *efectivo*.

## 🪙 El redondeo siempre va en contra del plan

Cada importe que contabiliza el plan se redondea una sola vez, a la unidad mínima de su divisa (el céntimo para EUR o el centavo para USD):

- los importes que recibe, como lo que entrega una conversión, se redondean **hacia abajo**;
- los importes que paga, como el importe de una orden y su comisión, se redondean **hacia arriba**.

Así, el redondeo nunca mejora un plan, y dividir una conversión en otras más pequeñas no aporta nada. La columna **Redondeo**
de **Saldos por bróker y divisa** muestra cuánto de cada fila proviene del redondeo; ≈ marca una cifra que se muestra
redondeada.

??? info "No admitido"

    Un tipo de cambio o spread distinto por bróker, un margen de seguridad sobre el tipo de cambio, una comisión de conversión adicional al spread, y
    conversiones en más de un paso (por ejemplo, EUR → USD → CHF).

---

<nav class="lf-step-nav" markdown>
[← 2. Rutas y objetivos](routing-targets.md){ .lf-step-nav__prev }
[4. Estrategia y cálculo →](strategy.md){ .lf-step-nav__next }
</nav>
