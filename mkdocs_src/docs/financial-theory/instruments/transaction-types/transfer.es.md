# 🔄 ![](../../../static/icons/transactions/transfer.png){: width="32" style="vertical-align: middle;" } Transferencia de activos

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-transfer" alt="Formulario de transacción — TRANSFER">
</div>

Las **transferencias de activos** mueven valores entre cuentas de bróker **sin una venta**. La posición sale de un bróker y llega a otro — no hay movimiento de efectivo y, en la mayoría de las jurisdicciones, no constituye un hecho imponible.

---

## 🔑 Propiedades clave

| Propiedad | Desde (origen) | Hacia (destino) |
|----------|---------------|-------------------|
| **Código** | `TRANSFER` | `TRANSFER` |
| **Efecto en efectivo** | — | — |
| **Efecto en activos** | ⬇️ Disminuye | ⬆️ Aumenta |
| **Bróker** | Bróker de origen | Bróker de destino |
| **Hecho imponible** | Varía según la jurisdicción | Varía |

---

## 📊 Cómo funciona

Una transferencia de activos registra **dos apuntes**: un cargo en el bróker de origen y un abono en el bróker de destino. Ambos hacen referencia al **mismo activo** con cantidades espejadas.

Escenarios habituales:

- Mover acciones de un bróker a otro
- Heredar activos
- Aportaciones en especie a un tipo de cuenta distinto (p. ej., ISA, 401k)

!!! info "Preservación del coste base"

    Al transferir activos, debe preservarse el **coste base original**. La transferencia en sí no es un hecho imponible en la mayoría de las jurisdicciones (aunque las reglas varían). En LibreFolio, el tramo receptor (cantidad > 0) debe llevar un coste base, y se rechaza una transferencia que no lo tenga (`costBasisRequired`). Por defecto es el coste automático (el precio medio de compra del bróker de origen), y puedes sustituirlo por una **sobrescritura manual del coste base**. El tramo de salida no lleva ninguno.

    Consulta **[📊 Precio medio de compra (PMC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** para saber cómo se calcula el coste base automático.

---

## 🔀 Relación con los ajustes

Una transferencia se almacena como dos filas `TRANSFER`, una por bróker, cada una vinculada a la otra mediante `related_transaction_id`. Dividir el par convierte las dos filas en `ADJUSTMENT` independientes, y promover dos ajustes los vuelve a convertir en una transferencia:

| Operación | Resultado |
|-----------|--------|
| **Dividir** (desvincular) | Transferencia → dos ajustes independientes |
| **Promover** (vincular) | Dos ajustes → Transferencia |

**Coste base al dividir y promover**: al dividir, el ajuste entrante conserva su coste base y el saliente no tiene ninguno: no tiene valor, así que en el bróker de origen sus unidades solo reducen la cantidad y su coste se contabiliza como pérdida realizada (véase [Ajustes salientes](adjustment.md#outgoing-adjustments)). Al promover, cualquier coste base almacenado en el ajuste saliente se descarta, ya que el lado de salida de una transferencia no lleva ninguno.

**Restricciones al promover**: mismo activo, brókers distintos, cantidades opuestas y que ninguna de las filas esté vinculada a un evento de activo (por ejemplo, un desdoblamiento), ya que una transferencia no puede llevar ese vínculo.

---

## 👵 Sucesión y brókers de origen no registrados en LibreFolio

Una `TRANSFER` real necesita dos brókers en LibreFolio: origen y destino. Si el expediente de origen está fuera de LibreFolio, es mejor modelar el tramo entrante como un `ADJUSTMENT` positivo sin efectivo con un `cost_basis_override` por unidad, y no como una transferencia emparejada. Las filas de sucesión de Crédit Agricole (`GIRO ALTRO DOSSIER`, `VERS.TITOLI`) usan este patrón: los valores heredados entran como capital en especie, no se crea ningún `DEPOSIT` de efectivo y el concepto de origen se mantiene en la descripción para facilitar la auditoría.

---

## 🔗 Relacionado

- 📊 **[Precio medio de compra](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Cómo se calcula el coste base en las transferencias
- 🏦 **[Transferencia de fondos](cash-transfer.md)** — Transferencias bancarias (efectivo, no activos)
- 💱 **[Conversión FX](fx-conversion.md)** — Cambio de divisas
- 📊 **[Ajuste](adjustment.md)** — Correcciones manuales
