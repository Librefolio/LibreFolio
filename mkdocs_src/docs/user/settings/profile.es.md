# 👤 Perfil

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile" alt="Perfil">
</div>

La pestaña **Perfil** gestiona tu **identidad** en LibreFolio: quién eres y cómo inicias sesión. Las opciones de visualización (idioma, moneda, tema) están en **[Preferencias](preferences.md)**; las opciones de toda la instancia están en **[Configuración › Administración › Configuración global](../../admin/settings/index.md)**.

## 🔒 Bloqueo de edición

La pestaña se abre **bloqueada**: los campos son de solo lectura hasta que hagas clic en el ✏️ **botón del lápiz** de la cabecera. Esto evita ediciones accidentales. Si vuelves a bloquear la pestaña con cambios sin guardar, un diálogo de confirmación te pregunta si quieres descartarlos.

Mientras está desbloqueada, cada campo modificado muestra sus propios botones de **guardar** / **deshacer**, y la cabecera ofrece **guardar todo** y **deshacer todo** para acciones en bloque.

## 🖼️ Avatar

Pasa el cursor sobre tu avatar (con la pestaña desbloqueada) y haz clic en la superposición de cámara 📷 para abrir el selector de imágenes: elige una imagen existente de la [Biblioteca de archivos](../files/index.md), una compartida o una tuya, o sube una nueva. Las imágenes subidas pasan por la **[herramienta de recorte de imagen](../misc/image-crop.md)** con el preajuste *avatar* (recorte cuadrado, vista previa circular).

El avatar se guarda de inmediato y se usa en toda la aplicación allí donde se muestra tu identidad: la barra lateral, el uso compartido de brókers y las listas de colaboradores. Los administradores también lo ven en **[Configuración › Administración › Usuarios](../../admin/users/accounts.md#accounts)**, junto a tu nombre de usuario.

Como los demás usuarios ven tu avatar, su imagen es **compartida**: una imagen que subas aquí se guarda como compartida, y una de tus imágenes personales pasa a ser compartida cuando la eliges, con un aviso (consulta [Compartida o personal](../files/index.md#visibility)).

!!! note "También se puede definir desde la página de bienvenida"

    Las cuentas recién creadas pueden elegir la misma imagen una vez, durante la
    **[configuración de bienvenida del primer inicio de sesión](../getting-started.md#welcome-setup)** — es el
    mismo selector, al que se llega desde otra pantalla. Si omites ese paso, tus iniciales
    quedan como avatar; siempre puedes añadir o cambiar una imagen más tarde desde aquí.

## ✏️ Nombre de usuario, correo electrónico y cuenta creada

- **Nombre de usuario** y **Correo electrónico** son editables (se requiere la pestaña desbloqueada). Un nuevo nombre de usuario se aplica a tus credenciales de acceso de inmediato. Un nuevo correo electrónico también solicita tu contraseña actual y, cuando tu instancia puede enviar correos, espera a que lo confirmes desde la nueva dirección: consulta [Cambiar tu correo electrónico](#email-change) más abajo.
- **Cuenta creada** es un campo de solo lectura que muestra tu fecha de registro.

### 📧 Cambiar tu correo electrónico {: #email-change }

En cuanto el correo del campo sea una dirección distinta de la actual, aparece un campo **Contraseña actual** justo debajo del campo de correo, con un recordatorio: *Para cambiar tu correo electrónico, introduce tu contraseña actual. Se cerrará la sesión en tus otros dispositivos.* El botón de guardar del correo, y **guardar todo**, permanecen desactivados hasta que la escribas.

- **Contraseña incorrecta**: la pestaña indica *La contraseña actual es incorrecta*. Tu nuevo correo permanece en su campo y solo se vacía la contraseña: vuelve a escribirla y guarda.
- **Contraseñas incorrectas, una y otra vez**: las contraseñas incorrectas introducidas aquí y los inicios de sesión fallidos con tu nombre de usuario desde la misma dirección se cuentan juntos. Cuando se acumulan 10 intentos fallidos en 15 minutos, el cambio se rechaza incluso con la contraseña correcta, y tampoco se permite iniciar sesión con tu nombre de usuario desde esa dirección, durante un máximo de 15 minutos. La pestaña indica entonces *Demasiadas contraseñas incorrectas: espera unos minutos e inténtalo de nuevo.*, y conserva tanto tu nuevo correo como la contraseña que escribiste: vuelve a guardar cuando termine la espera.
- **Correo rechazado por otro motivo**, por ejemplo porque otra cuenta ya lo usa, como su correo o como su nombre de usuario, incluso con otras mayúsculas: la pestaña muestra el motivo y vuelve a aparecer tu correo actual.
- **Correo guardado** (en una instancia que no puede enviar correos con enlaces; cuando puede, consulta [Confirmar la nueva dirección](#email-change-verified) más abajo, donde la dirección espera tu confirmación): sigues con la sesión iniciada en este dispositivo. Se cierra la sesión en todos los demás dispositivos conectados a tu cuenta, que tendrán que iniciarla de nuevo. Cualquier enlace de restablecimiento de contraseña que se te haya enviado antes del cambio deja de funcionar, incluso uno que siga esperando en tu buzón antiguo.
- **Un correo a cada dirección**: cuando tu instancia puede enviar correos, LibreFolio escribe a la dirección que tenías antes para informarte del cambio, y a tu nueva dirección para confirmar que ahora es la de tu cuenta. El primero no muestra nada de la nueva dirección e indica qué hacer si no has hecho el cambio; el segundo no muestra nada de la antigua. Si alguno no llega, revisa también la carpeta de spam.
- **Solo han cambiado las mayúsculas**, como `Anna@example.com` en lugar de `anna@example.com`: sigue siendo tu dirección, así que la pestaña no pide contraseña, la guardas de inmediato, no se cierra la sesión en ningún dispositivo y sigue verificada. Solo se comparan así las letras de la A a la Z; las letras acentuadas no: `Émile@example.com` y `émile@example.com` son dos direcciones diferentes.

#### ✅ Confirmar la nueva dirección {: #email-change-verified }

Cuando tu instancia puede enviar correos con enlaces, una nueva dirección **no se usa hasta que la confirmes**: quienquiera que escriba una dirección, esta debe ser accesible, y debes ser tú quien la abra. (Sin el correo configurado, la dirección cambia de inmediato, como se describe arriba.)

1. Guarda la nueva dirección con tu contraseña actual, como se describe arriba. Tu cuenta conserva su correo actual y sigues con la sesión iniciada en todos los dispositivos. Aparece un cuadro azul bajo la fila **Correo electrónico** con la dirección pendiente, **escrita por completo** (para que se vea cualquier error tipográfico), la fecha de caducidad de su enlace y dos botones: **Enviar de nuevo** y **Cancelar la solicitud**. Una notificación emergente indica a dónde se envió el enlace.
2. LibreFolio envía por correo un enlace, válido durante **24 horas**, a la **nueva** dirección, y un aviso a la dirección que tienes ahora de que se ha solicitado un cambio. El aviso no dice nada de la nueva dirección e indica que cambies tu contraseña si no has sido tú.
3. Abre el enlace y pulsa **Confirmar la nueva dirección**. La dirección pasa a ser aquella a la que se envió el enlace, ya verificada. **Sigues con la sesión iniciada en el navegador donde has confirmado**: LibreFolio abre tu Perfil con un mensaje de que la dirección ha cambiado. Se cierra la sesión en todos los demás dispositivos conectados a tu cuenta, que deberán iniciarla de nuevo con la nueva dirección.

**El enlace solo confirma desde dentro de tu cuenta.** En cuanto se abre, antes de cualquier clic, la página comprueba el enlace sin usarlo y muestra qué puede hacer ese navegador con él:

- **Sesión iniciada con la cuenta que solicitó el cambio**: aparece el botón **Confirmar la nueva dirección**, y basta con un clic.
- **Sin sesión iniciada** (una ventana privada, otro navegador): la página te pide que inicies sesión con la cuenta que solicitó el cambio, y su botón abre el inicio de sesión. Una vez iniciada la sesión, vuelves a la página, donde un clic confirma.
- **Otra cuenta con la sesión iniciada en ese navegador**: la página indica que el enlace pertenece a otra cuenta, sin decir nunca cuál, y que nada ha cambiado. Su botón cierra la sesión de esa cuenta y abre el inicio de sesión, para que la cuenta correcta pueda iniciar sesión y volver.
- **Un enlace que ya no funciona** (la solicitud se canceló o se sustituyó, el enlace ya se usó o ha caducado, o está incompleto): la página lo indica de inmediato, sin botón **Confirmar la nueva dirección** y con un enlace para volver al inicio de sesión. Nada ha cambiado: solicita el cambio de nuevo desde tu Perfil.

Alguien que reciba el enlace por error no puede hacer nada con él: sin tu cuenta no confirma nada, y el enlace sigue siendo válido para ti. Un programa de correo que abra por sí solo los enlaces de un mensaje tampoco confirma nada: solo lo hace el clic en **Confirmar la nueva dirección**.

- **Enviar de nuevo**: un nuevo enlace a la misma dirección, con una nueva caducidad; el enlace anterior deja de funcionar una vez enviado el nuevo correo. Con al menos 60 segundos de diferencia, y como máximo 5 correos de confirmación por hora.
- **Cancelar la solicitud**: el enlace deja de funcionar y tu dirección se mantiene como está. La solicitud también se cancela al cambiar o restablecer tu contraseña, al desactivar la cuenta, al solicitar otra dirección y cuando un administrador revoca el enlace desde la pestaña Usuarios.
- **Si no se envía**: la pestaña lo indica (*No se pudo enviar el correo*, o que la instancia no puede enviar correos ahora, o que se solicitaron demasiados) y tu dirección no cambia, sin nada pendiente. LibreFolio nunca recurre a cambiar la dirección sin la confirmación.
- **Si la dirección se ocupó mientras tanto**: el enlace deja de funcionar, y *Este enlace ya no funciona* aparece cuando pulsas **Confirmar la nueva dirección**.

Cambiar solo tu nombre de usuario no pide contraseña ni cierra la sesión en ningún dispositivo. El nuevo nombre de usuario no puede contener `@`, porque al iniciar sesión LibreFolio interpreta cualquier cosa con una `@` como una dirección de correo electrónico: la pestaña indica *El nombre de usuario no puede contener @: para iniciar sesión, siempre puedes usar tu dirección de correo electrónico.*, y vuelve a aparecer tu nombre de usuario actual. Los espacios, las letras acentuadas y los signos como `.`, `_`, `-` o `+` están permitidos.

!!! info "Por qué se pide tu contraseña"

    Tu dirección de correo electrónico es la vía de recuperación de tu cuenta: un enlace de restablecimiento de contraseña enviado allí permite a quien lo lea elegir una nueva contraseña. Sin esta comprobación, alguien con un momento dentro de tu sesión abierta (un ordenador desbloqueado, una cookie de sesión robada) podría poner su propia dirección en tu cuenta y quedarse con ella para siempre. Sin tu contraseña, no puede cambiar la dirección.

## 🔐 Seguridad

### 🔑 Cambiar contraseña

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal" alt="Cambiar contraseña">
</div>

El botón **Cambiar contraseña** (siempre disponible, no requiere desbloquear) abre un modal que requiere:

1. Tu **contraseña actual** (para verificar)
2. Una **nueva contraseña** que cumpla todas las reglas de la lista de comprobación bajo el campo: al menos 8 caracteres, una letra mayúscula, una letra minúscula, un número y un carácter especial, y que debe ser distinta de la actual
3. La **confirmación** de la nueva contraseña

La lista de comprobación se actualiza según lo que escribes, y el servidor aplica exactamente las mismas reglas. Cuentan las letras y los dígitos de cualquier alfabeto: `É` es una letra mayúscula y `é` una minúscula. Un carácter especial es cualquier cosa que no sea una letra, un número ni un espacio, como `!`, `_` o `€`. Si el servidor aun así rechaza la nueva contraseña, el modal indica *La contraseña no cumple los requisitos de seguridad*, y la lista de comprobación muestra qué reglas faltan.

Las contraseñas actuales incorrectas y los inicios de sesión fallidos con tu nombre de usuario desde la misma dirección se cuentan juntos, como en [el correo electrónico](#email-change): cuando se acumulan 10 intentos fallidos en 15 minutos, el cambio se rechaza incluso con la contraseña actual correcta, y tampoco se permite iniciar sesión con tu nombre de usuario desde esa dirección, durante un máximo de 15 minutos. El modal indica entonces *Demasiadas contraseñas incorrectas: espera unos minutos e inténtalo de nuevo.*, y conserva lo que escribiste en sus tres campos: inténtalo de nuevo cuando termine la espera.

Tras la confirmación, tu sesión sigue activa: no necesitas volver a iniciar sesión. Se cierra la sesión en todos los demás dispositivos conectados a tu cuenta. Cualquier enlace de restablecimiento de contraseña enviado antes del cambio deja de funcionar.

### 🗑️ Eliminar cuenta

El botón **Eliminar cuenta** elimina de forma permanente tu cuenta y su configuración. Su diálogo muestra primero qué se llevaría consigo la eliminación y luego te pide que escribas tu **nombre de usuario**. **Eliminar permanentemente** actúa de inmediato: se cierra tu sesión y vuelves a la página de inicio de sesión.

Tus brókers siguen la misma regla que [abandonar un bróker compartido](../brokers/sharing.md), y el diálogo los enumera antes de que confirmes:

- **Eliminados, con todas sus transacciones y archivos**: los brókers de los que eres el **único propietario**, cada uno con su número de transacciones. Sus archivos de informes importados también se eliminan, y desaparecen también para los usuarios con quienes los compartiste. Si no hay ninguno, el diálogo indica *No se elimina ningún bróker*;
- **Brókers compartidos que se mantienen (solo se pierde el acceso)**: todos los demás brókers que puedes abrir, con tu rol en cada uno. Se mantienen para sus otros usuarios: solo se elimina tu acceso;
- un aviso cuando las transacciones de otros brókers son mitades de transferencias con los brókers que se eliminan: permanecen, sin su otra mitad. Una transferencia recibida se convierte en un ajuste por su coste, y una transferencia enviada a uno de esos brókers, en un ajuste que saca los activos del bróker que los envió, sin valor: su coste cuenta allí como una pérdida realizada (consulta [Editar o eliminar un bróker](../brokers/index.md)).

Si el diálogo no puede cargar esa lista, no te permite eliminar: ciérralo e inténtalo de nuevo. Si la eliminación falla por un motivo técnico, no se elimina nada.

!!! warning "Irreversible"

    La eliminación de tu cuenta no se puede deshacer. Si eres el **único administrador activo** de la instancia, la eliminación se rechaza: primero haz que otra cuenta sea administradora, desde la pestaña [Usuarios](../../admin/users/index.md).

---

## 🔗 Relacionado

- 🎛️ **[Preferencias de usuario](preferences.md)** — Idioma, moneda base y tema
- ⚙️ **[Resumen de configuración](index.md)** — Resumen de la configuración general
- ℹ️ **[Acerca de](about.md)** — Información de versión, plugins y registro de cambios
- 🛡️ **[Configuración global](../../admin/settings/index.md)** — Opciones de toda la instancia (administrador)
