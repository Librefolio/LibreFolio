# <img src="https://www.finpension.ch/favicon.ico" alt=""> Finpension

!!! info "Beta"

    Este plugin está en **Beta**: se ha probado con archivos de muestra, pero podrían existir casos aislados.

## 📥 Cómo exportar

Para exportar tus transacciones desde Finpension:

1. Inicia sesión en tu [cuenta de Finpension](https://app.finpension.ch).
2. Ve al panel de control de tu cartera o cuenta activa.
3. Haz clic en la pestaña **Transactions** (Transazioni / Transaktionen).
4. Haz clic en el botón **Export** o de descarga y selecciona **CSV**.
5. Guarda el archivo en tu ordenador.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Finpension Portal - Transactions page and Export button] -->
</div>

## ⚠️ Errores comunes

!!! warning "No modifiques los delimitadores"

    Las exportaciones de Finpension utilizan el punto y coma `;` como separador de columnas: LibreFolio lo detecta. Las fechas solo se leen como `YYYY-MM-DD`, y los números solo con punto para los decimales y sin separador de miles. Evita abrir el archivo en editores de hojas de cálculo (como Excel) y volver a guardarlo, ya que esto podría alterar la estructura bruta del CSV.

## 📝 Notas

- Plataforma de pensiones suiza.
- Importa compras, ventas, intereses, dividendos, depósitos en efectivo, retiradas y comisiones administrativas fijas. Las filas de cualquier otra categoría se dejan fuera y se listan en un aviso, con un enlace para abrir una incidencia en GitHub.
- Denominado en CHF.

## 🔗 Referencia para desarrolladores

→ [Proveedor Finpension — Detalles de implementación](../../../developer/backend/brim/providers_list.md)
