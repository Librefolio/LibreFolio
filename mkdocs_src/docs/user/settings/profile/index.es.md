# 👤 Perfil

La pestaña **Perfil** gestiona tu **identidad** en LibreFolio: quién eres y cómo inicias sesión.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile"
         alt="La pestaña Perfil, bloqueada: los iconos de lápiz y libro en la esquina superior derecha, el avatar, los campos Nombre de usuario y Correo electrónico, la fecha de creación de la cuenta y el bloque Seguridad con los botones Cambiar contraseña, Descargar mis datos y Eliminar cuenta">
</div>

Las opciones de visualización (idioma, divisa, tema) se encuentran en **[Preferencias](../preferences.md)**; las opciones de toda la instancia,
en **[Configuración › Administración › Configuración global](../../../admin/settings/index.md)**.

---

## 🔒 Bloqueo de edición

La pestaña se abre **bloqueada**, para que nada cambie por accidente.

1. Haz clic en el ✏️ **botón de lápiz** de la cabecera: los campos pasan a ser editables.
2. Modifica un campo: aparece con sus propios botones de **guardar** y **deshacer**. La cabecera ofrece **guardar todo** y **deshacer todo**.

Si vuelves a bloquear la pestaña con cambios sin guardar, un diálogo te pregunta si quieres descartarlos.

---

## 🖼️ Avatar

1. Desbloquea la pestaña, pasa el cursor sobre tu avatar y haz clic en la superposición de cámara 📷.
2. Elige una imagen de la [Biblioteca de archivos](../../files/index.md), una compartida o una tuya propia, o sube una nueva.
   Una imagen subida pasa por la **[herramienta de recorte de imágenes](../../misc/image-crop.md)**, con recorte cuadrado y vista previa circular.

El avatar se guarda al instante y aparece dondequiera que aparezca tu identidad: en la barra lateral, en el uso compartido con brókers y en las listas de colaboradores. Los administradores también lo ven en **[Configuración › Administración › Usuarios](../../../admin/users/accounts.md#accounts)**.

Como otros usuarios lo ven, la imagen es **compartida**: una imagen subida se almacena como compartida, y una imagen personal que elijas
pasa a ser compartida, con un aviso ([Compartida o personal](../../files/index.md#visibility)).

!!! note "También desde la página de bienvenida"

    Una cuenta nueva puede elegir la misma imagen una vez, en la
    **[configuración de bienvenida del primer inicio de sesión](../../getting-started/welcome.md#welcome-setup)**, con el mismo selector. Omitir ese
    paso deja tus iniciales como avatar.

---

## ✏️ Nombre de usuario, correo electrónico, Cuenta Creada

- **Nombre de usuario** y **Correo electrónico** cambian una vez desbloqueada la pestaña. Un nuevo nombre de usuario se aplica a tu inicio de sesión al instante.
- Un nuevo **correo electrónico** solicita tu contraseña actual y, cuando tu instancia puede enviar correos, espera tu
  confirmación desde la nueva dirección: consulta [Cambiar tu correo electrónico](email-change.md).
- **Cuenta Creada** muestra tu fecha de registro, en modo de solo lectura.

Cambiar solo tu nombre de usuario no solicita contraseña ni cierra la sesión en ningún dispositivo. El nuevo nombre de usuario no puede contener `@`:
LibreFolio interpreta cualquier cosa con una `@` como una dirección de correo electrónico al iniciar sesión. La pestaña muestra entonces *El nombre de usuario no puede
contener @: para iniciar sesión, siempre puedes usar tu dirección de correo electrónico.*, y se restaura tu nombre de usuario actual.

Los espacios, las letras acentuadas y los signos como `.`, `_`, `-` o `+` están permitidos.

---

## 🔐 Seguridad

- **[📧 Cambiar tu correo electrónico](email-change.md){: #email-change }** — la contraseña que solicita y cómo
  [✅ confirmar la nueva dirección](email-change.md#email-change-verified){: #email-change-verified } desde el enlace
  que envía LibreFolio por correo
- **[🔑 Cambiar contraseña](password.md){: #change-password }** — no requiere desbloqueo
- **[🪪 Cuenta SSO](sso.md){: #sso-account }** — entrar desde el proveedor de tu administrador, si lo hay
- **[🗑️ Eliminar cuenta](delete-account.md){: #delete-account }** — qué se elimina con tu cuenta y qué se conserva

---

## 📦 Tus datos {: #your-data }

**Descargar mis datos** guarda un ZIP con lo que es tuyo en esta instancia. No hace falta desbloquear nada.

1. Haz clic en **Descargar mis datos**: el navegador empieza a guardar el archivo al instante.
2. Abre el ZIP y lee su `README.md`, escrito en tu idioma: explica cómo volver a importar cada archivo.

| En el ZIP | Qué contiene |
|---|---|
| `brokers/` | Las transacciones de cada bróker que puedes ver, y los informes originales de los brókers de los que eres propietario |
| `assets/`, `fx/` | Los precios y eventos de los activos de tus transacciones, y los tipos de cambio de tus divisas |
| `files/` | Los archivos que has subido |
| `account/` | Tu perfil, tu configuración y la de tus complementos, solo para leer. La clave de un complemento nunca está: solo se indica si está definida |

Cada archivo se vuelve a importar por separado, aquí o en otra instancia. Las transacciones usan la importación
[CSV genérico](../../transactions/import/generic-csv.md); los precios, los eventos y los tipos de cambio usan **Importar CSV** en su
[editor de datos](../../assets/detail/data-editor.md).

Puedes iniciar una descarga a la vez, y otra cinco minutos después de la última. Con años de datos y muchos informes
puede tardar unos minutos.

??? info "Transferencias entre dos brókers"

    Cada bróker tiene su propio archivo, así que una transferencia vuelve como dos filas separadas. Importa ambos brókers y luego enlaza las dos
    filas con las sugerencias del [espacio de trabajo masivo](../../transactions/bulk-workspace.md).

---

## 🔗 Relacionado

- 🎛️ **[Preferencias de usuario](../preferences.md)** — Idioma, divisa base y tema
- ⚙️ **[Resumen de configuración](../index.md)** — Resumen de la configuración general
- ℹ️ **[Acerca de](../about/index.md)** — Información de versión, complementos y registro de cambios
- 🛡️ **[Configuración global](../../../admin/settings/index.md)** — Opciones de toda la instancia (administrador)
