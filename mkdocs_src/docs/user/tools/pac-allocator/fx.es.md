# 💱 Cambio (solo cuando es necesario)

Este paso aparece solo cuando el escenario necesita tipos de cambio. Contiene un tipo $x$ por cada par de divisas en juego, cada uno **Auto** o **Manual**:

- **Auto**: el último tipo válido almacenado en LibreFolio, leído cuando se abre el paso y de nuevo justo antes del cálculo. No se llama a ningún proveedor de datos. Un tipo almacenado que el planificador no puede usar (0 o infinito, que una versión anterior podía guardar) se omite en favor del anterior válido, con un aviso que nombra el par, el día omitido y el día usado: corrige ese día en **Editar tipos de cambio** del par; hasta entonces, los resultados pueden ser ligeramente aproximados.
- **Manual**: tu propio tipo.

También contiene un **Spread de conversión** $s$: un porcentaje de cada importe convertido, mantenido como margen por un cambio en el tipo oficial o por comisiones del bróker. Convertir un importe $D$ al tipo $x$ (unidades recibidas por cada unidad convertida) da

$$
D \cdot x\,(1 - s)
$$

en lugar de $D \cdot x$. La valoración, que compara y suma importes en la divisa de valoración, usa el tipo oficial $x$ sin spread; las conversiones usan el tipo con el spread, $x\,(1 - s)$.

Los tipos también deben ser coherentes entre sí, de modo que ninguna conversión cree valor: con efectivo en CHF, un Activo en USD y valoración en EUR, por ejemplo, un CHF convertido a USD después del spread no puede valer más en EUR que un CHF,

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

y lo mismo se cumple para cada conversión que el plan pueda necesitar entre dos divisas distintas de la divisa de valoración. De lo contrario, el cálculo no comienza y el resultado es **Entrada no válida** (consulta [Leer el resultado](result.md)): la causa puede ser un tipo **Manual** o tipos **Auto** de días o fuentes diferentes, así que alinea los tipos o establece un **Spread de conversión** que cubra la diferencia. Solo se tolera una diferencia lo bastante pequeña como para provenir de almacenar tipos con diez decimales: la conversión entonces usa el tipo a través de la divisa de valoración cuando este es menor,

$$
\min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
\frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
$$

así que sigue sin crear valor. Cuando los tipos son coherentes, este tipo es el habitual $x\,(1 - s)$. Tus tipos no se modifican: cada conversión del plan muestra el tipo del que parte como *spot* y el tipo que usa como *aplicado*.

Cada importe que el plan registra se redondea una vez, sobre su valor final exacto, a la unidad mínima de su divisa (el céntimo para EUR o USD), y siempre en contra del plan: los importes que recibe (lo que entrega una conversión) se redondean a la baja, los importes que paga (el coste de una orden y su comisión) se redondean al alza. Así, el redondeo nunca mejora un plan, dividir una conversión en otras más pequeñas no aporta nada, y la parte de redondeo de **No invertido** nunca es negativa. La columna **Redondeo** de **Saldos por bróker y divisa** muestra cuánto de cada fila proviene del redondeo: ≈ marca una cifra mostrada redondeada, como cuando la diferencia exacta no tiene forma decimal finita (por ejemplo, tras convertir USD → EUR a $1/1.085$), y una diferencia por debajo de la unidad mínima conserva los dígitos que necesita, como ≈ −0,0022 en lugar de ≈ −0,00.

Cuando LibreFolio no tiene un tipo para un par, el paso ofrece **Añadir el par** o **Descargar los tipos**: cada uno abre la ventana correspondiente de la página de Cambio, y no se añade ni descarga nada hasta que lo confirmes allí.

Aún no soportado: un tipo de cambio o spread distinto por bróker, un margen de seguridad sobre el tipo, una comisión de conversión además del spread, y conversiones en más de un paso (por ejemplo, EUR → USD → CHF).
