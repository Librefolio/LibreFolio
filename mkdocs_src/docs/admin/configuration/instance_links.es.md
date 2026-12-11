# 🔗 Enlaces de la instancia: soporte, términos de servicio, privacidad {: #instance-links }

**Las tres direcciones son públicas**: cualquiera que pueda acceder al servidor puede leerlas en `/api/v1/system/instance`.


## `LIBREFOLIO_SUPPORT_URL` {: #librefolio-support-url }

Dónde piden ayuda los usuarios de la instancia: una página con `http://` o `https://`, o una dirección de correo como `mailto:help@example.org`.

**Valor predeterminado**: _sin establecer_.

Por ejemplo, para un activo que la búsqueda no encuentra ([Avísanos](../../user/assets/create-edit/index.md#let-us-know), bajo los resultados de la búsqueda):

- **Una dirección de correo**: la aplicación de correo del usuario abre un mensaje con los detalles de la búsqueda.
- **Una página**: se abre en una pestaña nueva y recibe el informe en los parámetros de consulta `title` y `body`, como una incidencia de GitHub prerrellenada, de modo que un formulario de soporte pueda rellenarse solo. Los detalles también se copian, para pegarlos allí.
- **Sin establecer**: en una instalación propia (el perfil `selfhosted`), se abre una nueva incidencia pública en el GitHub de LibreFolio con los detalles, para que el usuario la revise antes de enviarla.

Cualquier otro valor se ignora, como si no estuviera establecido, y el servidor lo registra una vez ([Un valor que no se puede usar](#unusable-instance-link)). Una página cuya dirección contenga un nombre de usuario o una contraseña también cuenta como no establecida.

## `LIBREFOLIO_TOS_URL` {: #librefolio-tos-url }

Los términos de servicio de la instancia: una página con `http://` o `https://`, enlazada desde el enlace **Términos del servicio** del aviso legal.

**Valor predeterminado**: _sin establecer_.

El aviso legal que ve cada usuario (Configuración › Acerca de, la página de bienvenida, bajo la tarjeta de cada página de inicio de sesión, al pie de la barra lateral) apunta a los términos con el enlace **Términos del servicio**, abierto en una pestaña nueva. Sin establecer: sin enlace, solo el aviso. A diferencia de `LIBREFOLIO_SUPPORT_URL`, no se admite `mailto:`.

## `LIBREFOLIO_PRIVACY_URL` {: #librefolio-privacy-url }

La política de privacidad de la instancia, enlazada como **Política de privacidad** junto a los términos de servicio: las mismas reglas que `LIBREFOLIO_TOS_URL`.

**Valor predeterminado**: _sin establecer_.

## ⚠️ Un valor que no se puede usar {: #unusable-instance-link }

Un valor que no se pueda usar en `LIBREFOLIO_TOS_URL` o `LIBREFOLIO_PRIVACY_URL`, una dirección que incluya un nombre de usuario o una contraseña, nunca detiene el servidor: ese enlace permanece oculto y el aviso legal se muestra sin él.

El registro contiene un error, `Invalid instance link`, la primera vez que cada proceso del servidor responde a `/api/v1/system/instance` (la aplicación lo lee en cuanto se abre):

- `problem`: la variable y su valor. Un valor que contenga una `@` no se muestra: puede llevar un nombre de usuario o una contraseña.
- `consequence`: lo que cuesta hasta que lo corrijas, por ejemplo `the terms of service link stays hidden until it is fixed: the legal notice shows without it`.

Un `LIBREFOLIO_SUPPORT_URL` que no se pueda usar registra el mismo error, con su propio `consequence`. Corrige el valor y reinicia.
