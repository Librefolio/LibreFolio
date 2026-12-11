# 👤 Perfil

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile" alt="Perfil">
</div>

La pestaña **Perfil** gestiona tu **identidad** en LibreFolio: quién eres y cómo inicias sesión. Las opciones de visualización (idioma, moneda, tema) están en **[Preferencias](../preferences.md)**; las opciones de toda la instancia están en **[Configuración › Administración › Configuración global](../../../admin/settings/index.md)**.

---

## 🔒 Bloqueo de edición

La pestaña se abre **bloqueada**: los campos son de solo lectura hasta que hagas clic en el ✏️ **botón del lápiz** de la cabecera. Esto evita ediciones accidentales. Si vuelves a bloquear la pestaña con cambios sin guardar, un diálogo de confirmación te pregunta si quieres descartarlos.

Mientras está desbloqueada, cada campo modificado muestra sus propios botones de **guardar** / **deshacer**, y la cabecera ofrece **guardar todo** y **deshacer todo** para acciones en bloque.

---

## 🖼️ Avatar

Pasa el cursor sobre tu avatar (con la pestaña desbloqueada) y haz clic en la superposición de cámara 📷 para abrir el selector de imágenes: elige una imagen existente de la [Biblioteca de archivos](../../files/index.md), una compartida o una tuya, o sube una nueva. Las imágenes subidas pasan por la **[herramienta de recorte de imagen](../../misc/image-crop.md)** con el preajuste *avatar* (recorte cuadrado, vista previa circular).

El avatar se guarda de inmediato y se usa en toda la aplicación allí donde se muestra tu identidad: la barra lateral, el uso compartido de brókers y las listas de colaboradores. Los administradores también lo ven en **[Configuración › Administración › Usuarios](../../../admin/users/accounts.md#accounts)**, junto a tu nombre de usuario.

Como los demás usuarios ven tu avatar, su imagen es **compartida**: una imagen que subas aquí se guarda como compartida, y una de tus imágenes personales pasa a ser compartida cuando la eliges, con un aviso (consulta [Compartida o personal](../../files/index.md#visibility)).

!!! note "También se puede definir desde la página de bienvenida"

    Las cuentas recién creadas pueden elegir la misma imagen una vez, durante la
    **[configuración de bienvenida del primer inicio de sesión](../../getting-started/welcome.md#welcome-setup)** — es el
    mismo selector, al que se llega desde otra pantalla. Si omites ese paso, tus iniciales
    quedan como avatar; siempre puedes añadir o cambiar una imagen más tarde desde aquí.

---

## ✏️ Nombre de usuario, correo electrónico y cuenta creada

- **Nombre de usuario** y **Correo electrónico** son editables (se requiere la pestaña desbloqueada). Un nuevo nombre de usuario se aplica a tus credenciales de acceso de inmediato. Un nuevo correo electrónico también solicita tu contraseña actual y, cuando tu instancia puede enviar correos, espera a que lo confirmes desde la nueva dirección: consulta [Cambiar tu correo electrónico](email-change.md#email-change) más abajo.
- **Cuenta creada** es un campo de solo lectura que muestra tu fecha de registro.

Cambiar solo tu nombre de usuario no pide contraseña ni cierra la sesión en ningún dispositivo. El nuevo nombre de usuario no puede contener `@`, porque al iniciar sesión LibreFolio interpreta cualquier cosa con una `@` como una dirección de correo electrónico: la pestaña indica *El nombre de usuario no puede contener @: para iniciar sesión, siempre puedes usar tu dirección de correo electrónico.*, y vuelve a aparecer tu nombre de usuario actual. Los espacios, las letras acentuadas y los signos como `.`, `_`, `-` o `+` están permitidos.

---

## 🔐 Seguridad

- **[📧 Cambiar tu correo electrónico](email-change.md){: #email-change }** — [✅ Confirmar la nueva dirección](email-change.md#email-change-verified){: #email-change-verified }
- **[🔑 Cambiar contraseña](password.md){: #change-password }**
- **[🗑️ Eliminar cuenta](delete-account.md){: #delete-account }**

---

## 🔗 Relacionado

- 🎛️ **[Preferencias de usuario](../preferences.md)** — Idioma, moneda base y tema
- ⚙️ **[Resumen de configuración](../index.md)** — Resumen de la configuración general
- ℹ️ **[Acerca de](../about/index.md)** — Información de versión, plugins y registro de cambios
- 🛡️ **[Configuración global](../../../admin/settings/index.md)** — Opciones de toda la instancia (administrador)
