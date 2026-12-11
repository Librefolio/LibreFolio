# ✏️ Cambiar una configuración {: #change-a-setting }

Cada configuración de la pestaña se cambia de la misma manera: desbloquea la pestaña, edita, guarda.

---

## 🔓 1. Desbloquear la pestaña {: #1-unlock-the-tab }

**Dónde:** **Configuración › Administración › Configuración global**. El panel agrupa la configuración por categoría.
Haz clic en el **icono de candado** (🔒) de la cabecera.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Configuración global, pestaña bloqueada: las categorías a la izquierda, cada configuración con su valor, después el estado del planificador, su programación y las cachés del servidor" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💾 2. Editar y guardar {: #2-edit-and-save }

- No se escribe nada hasta que hagas clic en **Guardar** junto a una configuración o en **Guardar todo** en la cabecera. **Deshacer** y **Deshacer todo** recuperan los valores guardados.
- **Restablecer al valor predeterminado** y **Restablecer todo a los valores predeterminados** rellenan los valores predeterminados, listos para guardar.
- Los valores guardados se aplican de inmediato, sin reiniciar.

??? note "🔒 Bloquear con cambios sin guardar — cuándo un diálogo pregunta antes"

    Haz clic en el candado con cambios sin guardar: pregunta si quieres descartarlos. **Cancelar** conserva tus ediciones; **Descartar** recupera los valores guardados y bloquea la pestaña.

??? tip "💻 Configuraciones faltantes — recréalas desde la línea de comandos"

    Cada inicio del servidor recrea las configuraciones faltantes con su valor predeterminado. Para hacerlo sin reiniciar, **en la terminal del servidor**, con la [herramienta de línea de comandos](../cli_tools/index.md):

    ```bash
    pipenv run ./dev.py user init-settings
    ```

    Los valores que cambiaste se conservan.
