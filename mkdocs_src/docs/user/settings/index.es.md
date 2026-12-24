# ⚙️ Configuración

El panel de Configuración de LibreFolio te permite personalizar la aplicación y, si eres administrador, gestionar la configuración global.

<div class="lf-screenshot-carousel" data-carousel="settings-tabs" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="profile" data-title="Perfil"
         alt="La pestaña Perfil, bloqueada: el avatar, los campos Nombre de usuario y Correo electrónico, la fecha de creación de la cuenta y el bloque Seguridad con Cambiar contraseña y Eliminar cuenta">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="user-preferences" data-title="Preferencias"
         alt="La pestaña Preferencias: Visualización, Moneda, Apariencia e Introducción a la izquierda, luego Idioma, Moneda predeterminada, Tema, Forma de la línea y la tarjeta Introducción y guías">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="plugins" data-title="Plugins"
         alt="La pestaña Plugins: el menú de familias a la izquierda, el campo de búsqueda y las fuentes de cada familia">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="about" data-title="Acerca de"
         alt="La pestaña Acerca de: el logo y la versión de LibreFolio, la descripción del proyecto y las tarjetas Sitio web oficial, Repositorio de GitHub y Licencia">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="global-settings" data-title="Administración"
         alt="Configuración Global, la primera pestaña de Administración: las categorías a la izquierda, cada ajuste con su valor">
</div>

Todos los usuarios disponen de cuatro pestañas; los administradores también tienen el grupo **Administración**, que reúne las pestañas de la instancia:

- 👤 **[Perfil](profile/index.md)** — Nombre de usuario, correo electrónico, avatar, contraseña y eliminación de la cuenta.
- 🎛️ **[Preferencias](preferences.md)** — Idioma, divisa base y tema.
- 🧩 **[Plugins](plugins/index.md)** — Lo que solicitan las fuentes de precios y de tipos de cambio: tus propias preferencias de búsqueda y la configuración de la instancia, que solo los administradores pueden cambiar.
- ℹ️ **[Acerca de](about/index.md)** — Información de licencia, números de versión, plugins instalados y el registro de cambios dentro de la aplicación.
- 🗂️ **Administración** — Las pestañas de la instancia, solo para administradores, a la derecha de la barra en una pantalla ancha:
    - ⚙️ **[Configuración global](../../admin/settings/index.md)** — Configuración de toda la instancia, que se aplica a todos los usuarios.
    - 👥 **[Usuarios](../../admin/users/index.md)** — Las cuentas de la instancia, las invitaciones y los enlaces de restablecimiento de contraseña.
    - 💾 **[Copia de seguridad](../../admin/backup_restore/create_app.md#settings-backup)** — Los datos de toda la instancia en un único archivo, creado y descargado desde la aplicación.
    - ✉️ **[Correo electrónico](../../admin/email/email_tab.md#email-tab)** — Si LibreFolio puede enviar correos y un correo de prueba.
    - 🛡️ **Seguridad** — Cómo está configurada la instancia y qué necesita atención primero: consulta «Seguridad» en [Configuración global](../../admin/settings/index.md).

---

## 🗂️ El grupo Administración {: #administration }

Solo los administradores tienen este grupo. Haz clic en **Administración** para abrir su primera pestaña, **Configuración global**: a continuación, aparece una segunda fila de pestañas debajo de la primera, con **Configuración global**, **Usuarios**, **Copia de seguridad**, **Correo electrónico** y **Seguridad**. Si vuelves a hacer clic en **Administración** mientras una de ellas está abierta, permanecerás en ella.

- 👤 **¿No eres administrador?** No tienes **Administración**: tus pestañas terminan en **Acerca de**, y un enlace a una de las pestañas de administración abre tu **Perfil** en su lugar. La configuración de la instancia sigue aplicándose a ti: la cambia tu administrador.
- 🔢 **Un número en Seguridad**, repetido en **Administración**, indica cuántos elementos de las comprobaciones de seguridad de la instancia requieren la revisión de un administrador.
- 🔗 **Cada pestaña tiene su propia dirección**, que puedes guardar en marcadores o compartir: `/settings/profile`, `/settings/preferences`, `/settings/plugins`, `/settings/about` y, para los administradores, `/settings/admin/global`, `/settings/admin/users` y las demás pestañas del grupo. La dirección sigue a la pestaña que abres, y **Atrás** vuelve a la pestaña anterior. Una dirección que la app no conoce abre la primera pestaña.
- 📱 **En un teléfono**, las pestañas muestran solo sus iconos, y el título situado encima de ellas indica la pestaña abierta.

## ↔️ Cuando las pestañas no caben {: #tabs-overflow }

En una ventana estrecha, o en un idioma con nombres más largos como el francés o el español, una fila de pestañas puede ser más ancha que el panel. La fila se desplaza entonces lateralmente y se difumina en cada lado donde hay más pestañas ocultas. Cuando abres una pestaña, cambias el tamaño de la ventana o cambias el idioma, la fila se desplaza para que la pestaña abierta se vea completa.

---

## 🔗 Relacionado

- 🏦 **[Brókers](../brokers/index.md)** — Gestiona tus cuentas de bróker
- 👥 **[Multiusuario y uso compartido](../brokers/sharing.md)** — Invita a colaboradores y gestiona el acceso
