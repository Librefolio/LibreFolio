# 📜 Modal del registro de cambios {: #changelog-modal }

El **modal del registro de cambios** integrado en la aplicación muestra el registro de cambios incluido con LibreFolio, en el idioma de tu interfaz. Puedes acceder a él desde dos lugares:

- el **número de versión en la parte inferior de la barra lateral** (en cualquier página), y
- la **etiqueta de versión justo debajo del título de esta página Acerca de** (Configuración → Acerca de).

Cada versión se muestra en tu idioma cuando su traducción está disponible; una versión aún no traducida aparece en inglés, marcada con una pequeña etiqueta **Aún no traducida**.

- Un **panel plegable por versión** — solo la versión más reciente empieza abierta; las secciones y subsecciones también se pliegan.
- Un **índice de versiones** con chips en la parte superior: al hacer clic en una versión, se despliega y se desplaza directamente hasta ella.
- Un **cuadro de búsqueda** que desciende por los pliegues: las secciones coincidentes se abren automáticamente y los chips de resultado, en los que se puede hacer clic, saltan al punto exacto.
<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="changelog-modal-search" alt="Búsqueda en el modal del registro de cambios abriendo los pliegues coincidentes">
</div>

- Botones de **expandir todo / contraer todo**, y un enlace al archivo del registro de cambios en GitHub.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="changelog-modal" alt="Modal del registro de cambios con versiones plegables y búsqueda">
</div>

---

## 🔄 Comprobación de actualizaciones

La cabecera del modal también tiene un botón **Buscar actualizaciones**. Pregunta al servidor qué versión está
en ejecución, vuelve a leer la última versión **estable** de GitHub (en lugar de reutilizar el resultado
que la comprobación automática conserva durante una hora) y compara ambas. Una versión más reciente solo cuenta
cuando su imagen de Docker está disponible en el registro, así que una versión cuya compilación aún está en curso
todavía no se ofrece; consulta [Notificaciones de actualización](../../../admin/index.md#update-notifications).

Una comprobación iniciada aquí siempre te dice cómo fue:

- Si LibreFolio está **actualizado**, aparece un aviso de confirmación con la versión detectada en línea.
- Si GitHub **no tiene ninguna versión estable** o la **imagen de Docker de una versión más reciente aún no está disponible**,
  un aviso lo indica.
- Si la comprobación **falla** —por ejemplo, cuando no se puede acceder a GitHub o al registro—, un error
  te pide que lo intentes de nuevo. Una comprobación fallida nunca informa de que estás actualizado.
- Si existe una versión más reciente y eres **administrador**, el modal **Nueva versión disponible** se abre de
  inmediato, por encima del registro de cambios: las versiones actual y más reciente una al lado de la otra, con **Cómo actualizar**
  (la [guía de actualización](../../installation.md#updating)) y **Notas de la versión en GitHub**. Puedes
  cerrarlo con **Recordármelo más tarde** (se te recordará en el próximo inicio de sesión) u
  **Omitir esta versión** (la comprobación automática no vuelve a avisar de esa versión; una comprobación iniciada
  aquí sigue mostrándola). La comprobación automática también se aplica a los administradores al iniciar sesión — consulta
  [Notificaciones de actualización](../../../admin/index.md#update-notifications) para el flujo del lado del administrador.
- Si existe una versión más reciente y **no eres administrador**, el diálogo **Actualización disponible — contacta con un administrador**
  enumera los **administradores** de la instancia —con direcciones de correo electrónico cuando están disponibles, cada una con un enlace mailto
  y un botón de copiar— para que sepas a quién pedirle la actualización. La comprobación automática nunca se aplica a los no administradores.

---

## ✨ Novedades tras una actualización {: #whats-new }

Cuando LibreFolio se ha actualizado desde tu última visita, la próxima vez que lo abras, una
ventana **Novedades en LibreFolio** muestra qué ha cambiado: la parte del registro de cambios correspondiente a cada versión
publicada desde la última que viste. Si tu cuenta es más antigua que esta ventana, muestra la parte de
la versión que se está ejecutando actualmente.

- Cada parte está en el idioma de tu interfaz cuando su traducción está lista; de lo contrario, está en inglés,
  marcada como **Aún no traducida**, igual que en el registro de cambios.
- **Registro de cambios completo** abre el registro de cambios completo en GitHub, en una nueva pestaña.
- **Entendido** cierra la ventana, y también lo hacen <kbd>Esc</kbd> y un clic fuera de ella. No vuelve a aparecer
  hasta la próxima actualización. Si LibreFolio no puede registrar que la cerraste, por ejemplo porque
  se cayó la conexión, la ventana vuelve a mostrarse la próxima vez que abras LibreFolio.
- Espera a que no haya ninguna guía ni otra ventana abierta, y aparece antes que la
  [ventana emergente de donaciones](support.md#donation-popup) y el aviso de actualización.
- Una cuenta nueva nunca la ve: empieza con la versión con la que se creó.
