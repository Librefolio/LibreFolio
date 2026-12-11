# 🌡️ Banner de calidad de datos {: #data-quality-banner }

Tus cifras valen tanto como los precios y los tipos de cambio que hay detrás de ellas. Cuando falta uno o es antiguo en la fecha de fin, un banner sobre las tarjetas de KPI nombra los activos o los pares de divisas a los que afecta, y sus botones corrigen lo que se puede corregir desde aquí.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Banner de calidad de datos del panel con enlaces por activo: dos activos con precios desactualizados y un par con tipos de cambio faltantes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💲 Precios {: #prices }

### 🕰️ Valorado según la última compra o venta {: #latest-trade }

Un activo sin proveedor de precios (introducido a mano, como un proyecto de crowdfunding inmobiliario) se valora al precio de su última compra o venta, a menos que introduzcas tú mismo un precio más reciente. Esto es intencionado: no hay advertencia.

Un activo que sí tiene proveedor de precios pero que, aun así, sigue sin precio de mercado en la fecha de fin, más de dos semanas después de que lo compraras por primera vez, se valora igual mientras tanto, y el banner lo incluye en la lista: por ejemplo, un bono comprado en la emisión, antes de su primera cotización.

### 🧾 Valorado al coste {: #valued-at-cost }

Un ajuste registra cuánto cuestan las unidades, nunca un precio, y lo mismo hace una transferencia, con una excepción:

- **Una transferencia a un activo que aún no tiene nada más** — sin precio de mercado, sin compra ni venta, sin ajuste, sin salida anterior. El coste que le diste cuenta como su precio, una estimación, hasta que un precio o una operación reales lo sustituyan. Su valor varía con el tipo de cambio de cada día, y el banner lo trata como un activo valorado según su última compra o venta: con un proveedor de precios, aparece en la lista a partir de dos semanas después de que llegara la transferencia.
- **Un activo cotizado movido entre tus brókers** conserva su precio de mercado.
- **Un activo sin ningún precio** (sin precio de mercado, sin compra ni venta y sin dicha transferencia, como uno recibido mediante un ajuste) se valora por lo que te costó, cuando ese coste se conoce, sin ganancias ni pérdidas no realizadas. Para un activo manual esto es intencionado; con un proveedor de precios, el banner lo incluye en la lista como *valorado al coste* a partir de dos semanas después de que lo adquirieras por primera vez, hasta que obtenga un precio.

### 🔄 Precios antiguos {: #old-prices }

Un activo con proveedor de precios cuyo último precio tiene **más de una semana de antigüedad** en la fecha de fin aparece en la lista. Haz clic en **Sincronizar precios**: la advertencia desaparece una vez que los precios están actualizados. Los activos manuales nunca se marcan así, ya que no hay nada que sincronizar.

---

## 💱 Tipos de cambio {: #rates }

### 🔄 Tipos de cambio antiguos {: #old-rates }

Cuando la cartera se valora en la fecha de fin con un tipo de cambio cuyo último valor almacenado tiene **más de una semana de antigüedad**, una fila enumera los pares, con un único botón **Sincronizar tipos de cambio** para todos ellos. Si el proveedor aún no tiene un tipo de cambio más reciente, una alerta lo indica en lugar de un simple mensaje de éxito, por ejemplo *El proveedor aún no tiene tipos de cambio más recientes para USD → EUR: inténtalo de nuevo más tarde*; la fila desaparece una vez que se almacena un tipo de cambio más reciente.

### 🕳️ Tipos de cambio faltantes {: #missing-rates }

Cada transacción hasta la fecha de fin se convierte al tipo de cambio de su propia fecha, y lo que posees, incluido el efectivo en otra divisa, al tipo de cambio de cada día del periodo que se muestra en pantalla. Cuando un par con proveedor no tiene **ningún tipo de cambio** para algunas de esas fechas, el banner lo incluye en la lista con el intervalo de las fechas faltantes.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-sync-rates" alt="El banner de calidad de datos con el botón Sincronizar tipos de cambio sobre una fila que nombra dos pares y el intervalo de sus fechas faltantes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Un importe se convierte con el último tipo de cambio correspondiente a su fecha o a una anterior, por antiguo que sea. Por tanto, las fechas faltantes son *anteriores* al primer tipo de cambio almacenado del par, a menudo mucho antes del periodo que se muestra en pantalla: cada transacción pasada cuenta para totales como tu P&L total y tu coste de compra.

Haz clic en **Sincronizar tipos de cambio** para rellenar los tipos de cambio que faltan:

- LibreFolio descarga ese intervalo con **una semana extra a cada lado** (nunca más allá de hoy), sea cual sea el periodo que muestre el panel. La semana extra cubre los fines de semana y los días festivos: un día en el extremo del intervalo toma el tipo de cambio del día laborable anterior.
- Una vez terminada la descarga, el panel se actualiza y un mensaje informa del resultado para cada par.
- Si los mismos pares siguen marcados, el proveedor no tiene tipos de cambio para esas fechas, normalmente porque son anteriores al inicio de su historial. El mensaje lo indica: introduce esos tipos de cambio a mano en el [Editor de datos](../fx/detail/data-editor.md) del par.

Los pares solo con tipos de cambio manuales (sin proveedor) reciben una advertencia propia: su botón **Ver FX** abre la página del primer par de la lista, donde añades los tipos de cambio tú mismo.

!!! tip "Rellena todo el historial de un par de una vez"

    Abre la [página de FX](../fx/index.md), elige el rango **Todo** y haz clic en [Sincronizar todo](../fx/sync.md): LibreFolio descarga todo lo que los proveedores publican para tus pares, hasta hoy. Un par que añadas con un proveedor lo hace por sí solo — consulta [Añadir un par de divisas](../fx/add-pair.md).

---

## 🧾 Datos que corregir en tus transacciones {: #fix-transactions }

### ❓ Coste de compra faltante {: #missing-cost }

Una transferencia o un ajuste aportó unidades sin un coste base. LibreFolio no puede saber cuánto costaron esas unidades, así que las cuenta a cero en tu coste de compra y muestra el coste medio y el P&L no realizado de esa posición como no disponibles (`—`). Para corregirlo, busca esa transferencia o ese ajuste entre tus [transacciones](../transactions/index.md) y asígnale su coste base.

### 🔤 Códigos de divisa que no son códigos ISO {: #non-iso-codes }

LibreFolio solo guarda códigos como `EUR`. Un importe en un número o un nombre como `978` o `EURO` no se puede convertir, y una fila que lo contenga no se podrá volver a guardar tras una edición hasta que se corrija su código. La advertencia indica el valor y el código al que corresponde (`978` es `EUR`), y no ofrece ningún tipo de cambio para añadir, ya que ninguno ayudaría.

- Cuando el valor es tu propia divisa predeterminada, la advertencia te indica que la vuelvas a elegir en **Configuración › Preferencias**.
- Tu administrador puede enumerar todos esos valores con `./dev.py db currencies` ([Códigos de divisa que no son códigos ISO](../../admin/cli_tools/currency_codes.md#currency-codes)).

??? info "Datos de una versión anterior"

    Esos códigos se guardaron tal como los escribió una versión anterior de LibreFolio.

---

## ℹ️ Transferencias entre brókers con distintos porcentajes de propiedad {: #different-shares }

El banner las señala sin pedirte que corrijas nada. Cada lado de la transferencia cuenta según el [porcentaje de propiedad](../brokers/sharing.md) de su propio bróker, así que lo que sale de un bróker y lo que llega al otro difieren, y LibreFolio cuenta esa diferencia como una ganancia o una pérdida.

!!! example "Una transferencia desde un bróker compartido"

    Mueves 1.000 € de un bróker del que posees el 50 % a otro del que posees el 100 %. En tus totales salen 500 € y llegan 1.000 €: la diferencia de 500 € cuenta como una ganancia.

---

## 🔗 Relacionado

- 📊 **[Panel](index.md)** — la página en la que aparece el banner
- 💱 **[Sincronización de FX](../fx/sync.md)** — descarga de tipos de cambio
- 🤝 **[Participación de brókers](../brokers/sharing.md)** — porcentajes de propiedad
