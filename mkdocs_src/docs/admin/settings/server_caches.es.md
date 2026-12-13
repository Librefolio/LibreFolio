# 🗄️ Cachés del servidor {: #server-caches }

LibreFolio mantiene en memoria las respuestas recientes de los proveedores y los resultados calculados.

**Dónde:** **Configuración global › Memoria › Estado de la caché**, al final de la categoría. El panel enumera cada caché con **Tamaño / Máx.** y **TTL** (cuánto se conserva una entrada). Haz clic en la cabecera de una columna para ordenar; **Actualizar** actualiza las cifras.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="El panel Estado de la caché: cada caché con su tamaño frente a su máximo, su duración y un botón Vaciar, bajo Actualizar y Vaciar todo">
</div>

El panel muestra sus cifras incluso con la pestaña bloqueada. Con la pestaña desbloqueada, **Vaciar** vacía una caché y **Vaciar todo** todas ellas, para forzar datos nuevos sin reiniciar. Un reinicio también vacía todas las cachés.

!!! warning "Vaciar una caché ralentiza la siguiente obtención"

    Ambas acciones piden confirmación primero. Después de vaciar, la siguiente solicitud de esos datos vuelve a los proveedores: espera una ralentización similar a la de un reinicio del servidor hasta que las cachés se vuelvan a llenar.

??? note "🧵 Varios workers — cuando el servidor se ejecuta con `--workers`"

    Cada proceso worker tiene sus propias cachés. El panel muestra y vacía las del worker que respondió; reinicia el servidor para vaciarlas todas.
