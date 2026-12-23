# 📜 Modal del registro de cambios {: #changelog-modal }

El **modal del registro de cambios** muestra qué cambió en cada versión de LibreFolio, en el idioma de tu interfaz. Ábrelo desde
el **número de versión en la parte inferior de la barra lateral**, en cualquier página, o desde la **etiqueta de versión bajo el título** de
la pestaña [Acerca de](index.md).

<div class="lf-screenshot-carousel" data-carousel="changelog-modal" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="changelog-modal" data-title="Versiones"
         alt="Modal del registro de cambios con versiones plegables y búsqueda">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="changelog-modal-search" data-title="Buscar"
         alt="Búsqueda en el modal del registro de cambios que abre las secciones coincidentes">
</div>

- Solo la versión más reciente empieza abierta; sus secciones y subsecciones también se pliegan. **Expandir todo** y
  **Contraer todo** las abren o las cierran todas.
- Un chip de versión en la parte superior despliega esa versión y desplaza la vista hasta ella.
- La búsqueda abre las secciones que coinciden; un chip de resultado salta al punto exacto.
- Una versión aún no traducida aparece en inglés, marcada como **Aún sin traducir**. Un enlace abre el archivo del registro de cambios en
  GitHub.

---

## 🔄 Comprobación de actualizaciones {: #checking-for-updates }

El encabezado del modal tiene un botón **Buscar actualizaciones**: compara la versión que se ejecuta aquí con la última
versión **estable** de GitHub, que se vuelve a leer en lugar de tomarse de la memoria horaria de la comprobación automática. Quien pregunta a GitHub es tu instancia, no tu navegador.

Cuando un administrador ha desactivado la [comprobación automática](../../../admin/settings/what_each_setting.md#setting-check-for-a-new-version), solo los administradores ven el botón.

Una versión
solo cuenta cuando su imagen de Docker está en el registro, así que una que todavía se está compilando aún no se ofrece
([Notificaciones de actualización](../../../admin/index.md#update-notifications)).

Una comprobación iniciada aquí siempre te dice cómo ha ido:

- Si LibreFolio está **al día**, aparece un aviso de confirmación con la versión detectada en línea.
- Si GitHub no tiene **ninguna versión estable**, o la **imagen de Docker de una versión más reciente aún no está disponible**,
  una advertencia lo indica.
- Si la comprobación **falla**, por ejemplo cuando no se puede acceder a GitHub o al registro, un error te pide que vuelvas a intentarlo.
  Una comprobación fallida nunca informa de que estás al día.
- Si existe una versión más reciente y eres **administrador**, el modal **Nueva versión disponible** se abre encima del
  registro de cambios, con **Cómo actualizar** (la [guía de actualización](../../installation.md#updating)) y **Notas de la versión en
  GitHub**.

    <div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
        <img class="gallery-img" data-category="auth" data-name="update-available-modal" alt="El diálogo Nueva versión disponible sobre el panel, como al iniciar sesión: la versión en ejecución y la nueva una al lado de la otra, Cómo actualizar, Notas de la versión en GitHub, Omitir esta versión y Recordármelo más tarde">
    </div>

    **Recordármelo más tarde** hace que vuelva a aparecer en el siguiente inicio de sesión; **Omitir esta versión** impide que la comprobación automática
    vuelva a preguntar por esa versión, mientras que una comprobación iniciada aquí aún la muestra. Los administradores también se comprueban
    automáticamente al iniciar sesión ([Notificaciones de actualización](../../../admin/index.md#update-notifications)).
- Si existe una versión más reciente y **no eres administrador**, el diálogo **Actualización disponible — contacta a un administrador**
  enumera los administradores de la instancia, para que sepas a quién preguntar. Sus direcciones de correo electrónico, cuando están disponibles, incluyen un
  enlace mailto y un botón de copiar. Los usuarios que no son administradores nunca se comprueban automáticamente.

---

## ✨ Novedades después de una actualización {: #whats-new }

Cuando LibreFolio se haya actualizado desde tu última visita, la próxima vez que lo abras, una ventana **Novedades de LibreFolio**
mostrará la parte del registro de cambios correspondiente a cada versión publicada desde la última que viste.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="whats-new-modal" alt="La ventana Novedades de LibreFolio con la parte del registro de cambios de la nueva versión, Registro de cambios completo y Entendido">
</div>

- Cada parte está en el idioma de tu interfaz cuando su traducción está lista; de lo contrario, está en inglés,
  marcada como **Aún sin traducir**, como en el registro de cambios.
- **Registro de cambios completo** abre el registro de cambios completo en GitHub, en una pestaña nueva.
- **Entendido** cierra la ventana, y también lo hacen <kbd>Esc</kbd> y un clic fuera de ella. No vuelve
  a aparecer hasta la próxima actualización. Si LibreFolio no puede registrar que la cerraste, por ejemplo porque
  se perdió la conexión, la ventana vuelve a mostrarse la próxima vez que abras LibreFolio.
- Espera a que no haya abierta ninguna guía ni otra ventana, y aparece antes de la
  [ventana emergente de donaciones](support.md#donation-popup) y del aviso de actualización.
- Una cuenta nueva nunca la ve: empieza con la versión en la que se creó.

??? info "Datos de una versión anterior"

    Una cuenta anterior a esta ventana no tiene registrada una última versión vista: la ventana muestra la parte correspondiente a la versión en ejecución.

---

## 🔗 Relacionado

- ℹ️ **[Acerca de](index.md)** — Versión, licencia e información del sistema
- 🔔 **[Notificaciones de actualización](../../../admin/index.md#update-notifications)** — La comprobación automática, para administradores
