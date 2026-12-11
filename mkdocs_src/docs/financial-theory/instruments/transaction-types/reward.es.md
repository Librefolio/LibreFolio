# ![](../../../static/icons/transactions/reward.png){: width="32" style="vertical-align: middle;" } Recompensa

Una **Recompensa** registra unidades de un activo que recibes como pago en especie: staking de criptomonedas, un airdrop, una acción gratuita de una
plataforma. No se mueve efectivo. Las unidades llegan, y su valor el día en que llegan es **ingreso**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-reward" alt="El formulario de transacción con el tipo REWARD seleccionado"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔑 Propiedades clave

| Propiedad | Valor |
|----------|-------|
| **Código** | `REWARD` |
| **Efecto en efectivo** | Ninguno: una recompensa no mueve efectivo |
| **Efecto en el activo** | Obligatorio, una cantidad positiva: las unidades recibidas |
| **Valor en el momento de la recepción** | Obligatorio: el valor de **una** unidad el día en que se recibió, en la moneda que elijas |
| **Ingreso** | Sí: cantidad × valor en el momento de la recepción |

---

## 📊 Cuándo usarla

Usa una Recompensa cuando recibas unidades de un activo sin pagar por ellas:

- **Recompensas de staking**: una red proof-of-stake o un exchange te paga nuevos tokens por los que tienes en staking.
- **Airdrops**: un proyecto envía tokens a tu monedero.
- **Acciones promocionales**: un bróker te da una acción gratuita al abrir una cuenta.
- **Cashback de tarjeta pagado en un token**: el cashback llega como unidades, no como efectivo.

Un pago en **efectivo** por un activo que posees es un [Dividendo o interés](dividend-interest.md), no una Recompensa. Las unidades que
llegan sin valor propio —un desdoblamiento de acciones, una transferencia desde otro bróker— son un
[Ajuste](adjustment.md) o una [Transferencia de activos](transfer.md).

---

## 💰 Qué significa una Recompensa

Una Recompensa de $q$ unidades valoradas en $v$ por unidad se interpreta como **dos cosas que ocurren el mismo día**: un dividendo de valor
$V$, reinvertido de inmediato en una compra de las mismas unidades al mismo valor.

$$
V = q \times v
$$

| Efecto | Valor |
|--------|-------|
| **Ingreso** | $+V$, como un dividendo: cuenta en los ingresos y la rentabilidad del período |
| **Nuevo lote** | $q$ unidades con un coste de $V$, con fecha del día de la recompensa |
| **Efectivo** | Sin cambios: el «dividendo» y la «compra» se anulan |
| **Capital invertido** | Sin cambios: no aportaste dinero nuevo |

Así, una recompensa aumenta el valor de tu cartera **por su ingreso**, no por un depósito: la rentabilidad del período lo incluye.
Cuando vendas las unidades más adelante, la ganancia o la pérdida se mide respecto a $v$, el valor en el momento de la recepción, que pasa a ser su coste.

!!! note "El ingreso es una medida de rentabilidad, no una cifra fiscal"

    LibreFolio registra el valor en el momento de la recepción como ingreso porque es lo que la recompensa te aportó. Si tributa y cómo lo hace
    depende de tu país: en algunos, una recompensa tributa cuando se recibe; en otros, solo cuando se venden las unidades, o con un coste de cero.
    Comprueba las normas que se aplican a tu caso.

---

## 🧾 El valor en el momento de la recepción {: #the-value-on-receipt }

El valor es por **unidad individual**, no por el total: LibreFolio lo multiplica por la cantidad.

- **En el formulario de transacción**, LibreFolio lo sugiere a partir del historial de precios almacenado del activo: el cierre del propio día de la
  recompensa, por unidad, en la moneda del precio. Nunca es el cierre de otro día: mientras dejes la sugerencia tal como está,
  sigue la fecha y el activo, y un día sin precio almacenado deja el campo vacío. Puedes cambiarlo cada vez que la
  plataforma muestre otro valor: tu valor se mantiene, y el enlace **Usar el cierre del …** bajo el campo recupera el cierre de
  ese día.
- **Desde una importación**, el valor procede del archivo cuando la plataforma lo escribe (por ejemplo, `Subtotal` de Coinbase,
  `Native Amount` de Crypto.com, el precio por acción de Freetrade). Cuando el archivo no tiene valor (Bitvavo, CoinTracking, el
  CSV genérico), cada recompensa espera uno: en el espacio de trabajo masivo, **Rellenar desde el historial de precios** escribe el cierre de ese
  mismo día para todas ellas a la vez, y un día sin precio almacenado queda para que lo rellenes tú.

Un valor de `0` es un valor: un airdrop que aún no tiene mercado se recibe a cero, y su venta posterior es toda ganancia.

---

## 🔬 Las recompensas en el análisis de lotes

De forma predeterminada, cada recompensa abre **su propio lote**, con fecha del día de la recompensa, por su valor en el momento de la recepción. El ingreso se
atribuye a los lotes que ya tenías el día anterior, igual que el de un dividendo.

El panel de lotes también ofrece una segunda vista, **Recompensas en los lotes** (en el selector **Recompensas aparte** / **Recompensas en los lotes**, que aparece cuando el ámbito incluye una Recompensa). Responde a una pregunta distinta: «¿cuánto me costaron realmente
las unidades que compré, contando las recompensas que produjeron?»

- Las unidades de cada recompensa **se unen a los lotes que el bróker tenía al cierre del día anterior**, en proporción a su tamaño,
  sin coste y sin fecha propia.
- Cada lote crece y su coste medio por unidad baja; no se registra nada como ingreso.
- Cuando el bróker no tenía ningún lote de ese activo el día anterior (un airdrop de un token nuevo), la recompensa conserva un lote propio
  con un coste de cero, y una nota informativa lo indica.

Las dos vistas nunca cambian tus transacciones: el selector solo cambia cómo las lee el panel, y vuelve a
la primera vista cuando abres otro activo o cambias de brókeres.

---

## 🔗 Relacionado

- 💰 **[Dividendo e interés](dividend-interest.md)** — Ingreso recibido en efectivo
- 🧮 **[Ajuste](adjustment.md)** — Unidades añadidas o retiradas sin ingreso
- 🪙 **[Cripto](../asset-types/crypto.md)** — El tipo de activo en el que las recompensas de staking son más habituales
- 💰 **[Fiscalidad](../../fundamentals/taxation.md)** — Implicaciones fiscales de las transacciones
