# 🔮 ¿Y si…? {: #what-if }

¿Qué le haría a la cartera que tienes hoy una crisis pasada, o un choque que imagines, y qué podría venir después? El bloque empieza cerrado: haz clic en su título para abrirlo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="El bloque ¿Y si…? abierto: la Repetición histórica: aviso Parcial, Añadir: Choque hipotético y Simulación, y la caja de Repetición histórica tras Ejecutar repetición, con el preajuste Crisis financiera global y su periodo, la caja del activo excluido, la frase del total y la tabla con Peso, Rentabilidad, Contribución, Impacto y Efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Repetición histórica** — un periodo real del pasado, aplicado a tu cartera tal como es hoy → [Repetición histórica](../../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
- **Choque hipotético** — una caída o una subida que supones para cada clase de activo, sector o geografía → [Choque hipotético](../../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- **Simulación** — un abanico de futuros posibles, construido a partir de tu propio historial → [Modos de simulación](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md)

**Cómo leerlo**

- **Añade una herramienta** con los botones **Añadir:**; su **×** la cierra y descarta su resultado. Las herramientas que dejes abiertas volverán la próxima vez, en este navegador.
- **Repetición histórica**: elige una crisis en **Preajuste**, o tu propio **Periodo**, y después **Ejecutar repetición**. Las posiciones sin precios para ese periodo quedan fuera, y puede que un botón ofrezca un periodo en el que todas tengan precios.
- **Choque hipotético**: haz clic en un escenario, como *Desplome bursátil*, para ejecutarlo; **Mostrar el choque por grupo de exposición** te permite cambiar sus supuestos.
- **Simulación**: elige un modo —*Historial remezclado* es el recomendado— y un horizonte, en días o como años, meses y días (`2y3m5d`), y después **Simular**. Lee el cono como un abanico de posibilidades, no como una previsión.

!!! note "La simulación depende del historial que lee"

    No lee el periodo de la página: de forma predeterminada usa todo el historial que comparten tus posiciones, hasta hoy, y el resultado indica qué fechas y cuántas observaciones. En **Días extraídos de** puedes elegir **Un periodo que yo elija** en su lugar: un tramo más tranquilo o más agitado de ese historial compartido, nunca anterior a él ni posterior a hoy; un inicio demasiado temprano se desplaza hasta donde empieza el historial compartido, y el resultado lo indica. Una posición con menos historial que el horizonte queda fuera —su peso cuenta como efectivo y el resultado la nombra—, a menos que ninguna de ellas llegue al horizonte: entonces todas participan, y cuando su historial compartido es más corto que el horizonte, una línea ámbar lo indica —véase [Cuánto historial lee la simulación](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="La caja de Simulación de ¿Y si…?: el aviso del modelo, los cinco modos con Historial remezclado recomendado, horizonte, trayectorias y semilla, y tras Simular las cifras terminales, el cono y Qué supuso esta simulación" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

*[⬅️ Volver a la pestaña Riesgo](index.md)*
