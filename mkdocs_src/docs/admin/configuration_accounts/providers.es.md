# 🔌 Proveedores: orden en la búsqueda y proveedores activos

## 🥇 El orden de los proveedores de precios en la búsqueda {: #provider-order }

Cuando creas un activo, la búsqueda consulta a todos los proveedores de precios a la vez y enumera los resultados proveedor por
proveedor.

Cada proveedor declara su nivel, **premium** (una fuente que una instancia avala, como datos con licencia) o
**community** (el predeterminado), y su prioridad dentro del nivel. Los resultados de los proveedores premium
van primero. Ninguno de los proveedores incluidos con LibreFolio es premium, así que sin un proveedor premium la búsqueda mantiene su orden.

**Dónde**: en el `.env` de LibreFolio. Reinicia LibreFolio tras un cambio: el servidor recibe las variables de `.env` cuando
arranca, y las aplica desde la siguiente búsqueda.

### `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` {: #librefolio-asset-providers-premium }

Los proveedores que hay que contar como premium, por código, separados por comas, como `yfinance,justetf`: exactamente estos, sea lo que sea lo que declaren.

**Predeterminado**: no definida: lo que declara cada proveedor.

### `LIBREFOLIO_ASSET_PROVIDERS_ORDER` {: #librefolio-asset-providers-order }

Los proveedores que hay que listar primero, en este orden, por código, separados por comas; los demás siguen en el orden que declaran.
Los proveedores premium siguen yendo antes que los demás.

**Predeterminado**: no definida: lo que declara cada proveedor.

Para ambas variables:

- Los códigos de los proveedores incluidos con LibreFolio son `yfinance`, `justetf`, `borsa_italiana`, `coingecko`, `css_scraper`
  y `scheduled_investment`; un proveedor que añadas tiene el suyo. Las mayúsculas y minúsculas y los espacios alrededor de los códigos no
  importan.
- Un código que ningún proveedor tiene se ignora, y el servidor lo registra una vez.

---

## 🔌 Los proveedores activos {: #enabled-providers }

De forma predeterminada, todos los proveedores de precios, todos los proveedores de tipos de cambio y todos los enriquecedores (una fuente del perfil del activo)
incluidos con LibreFolio, o añadidos a él, están activos.

Una instancia puede conservar solo algunos de ellos: los demás entonces no existen para ella. No se listan, no se buscan, no se
ofrecen cuando asignas un proveedor a un activo o a una ruta de tipos de cambio, y su configuración no se muestra.
Un proveedor que llega con una actualización permanece desactivado hasta que lo incluyas.

**Dónde**: en el `.env` de LibreFolio. Reinicia LibreFolio tras un cambio: el servidor recibe las variables de `.env` cuando
arranca.

### `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` {: #librefolio-asset-providers-enabled }

Los proveedores de precios que hay que conservar, por código, separados por comas, como `yfinance,justetf`.

**Predeterminado**: no definida: todos.

### `LIBREFOLIO_FX_PROVIDERS_ENABLED` {: #librefolio-fx-providers-enabled }

Los proveedores de tipos de cambio que hay que conservar, por código, separados por comas, como `ecb,fed`. Los tipos introducidos a mano (`MANUAL`)
siempre se quedan.

**Predeterminado**: no definida: todos.

### `LIBREFOLIO_ENRICHERS_ENABLED` {: #librefolio-enrichers-enabled }

Los enriquecedores que hay que conservar, las fuentes del perfil del activo, por código, separados por comas, como `justetf`. Un activo
vinculado a uno excluido conserva su vínculo y su perfil; LibreFolio no lo lee de ese enriquecedor.

**Predeterminado**: no definida: todos.

Para las tres variables:

- Las mayúsculas y minúsculas y los espacios alrededor de los códigos no importan. Un código que ningún proveedor tiene se ignora, y el servidor lo registra una vez.
  Una lista formada solo por tales códigos no deja ningún proveedor activo (salvo `MANUAL`): revisa el registro tras un cambio.
- No se elimina nada. Un activo ya asignado a un proveedor que excluyes conserva su asignación y sus precios
  guardados, y no obtiene nuevos. Nunca se piden tipos de cambio a un proveedor excluido: un par toma sus tipos de
  su siguiente ruta, y se guardan bajo el nombre del proveedor que los dio.
- La configuración compartida por varios proveedores o enriquecedores (como una clave de API) desaparece con el último que la lee.
