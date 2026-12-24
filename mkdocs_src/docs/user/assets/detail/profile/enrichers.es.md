# 🔌 Enriquecedores: de dónde vienen los datos {: #enrichers }

Un **enriquecedor** es una fuente que lee el perfil de un activo de un sitio web o de un registro público. LibreFolio incluye cinco:

| Enriquecedor | Normalmente lee |
|---|---|
| [justETF](../../providers/justetf.md) | ETFs y ETCs: descripción, coste anual, tamaño del fondo, países, sectores, la estructura del fondo (índice, gestora, replicación, política de distribución, domicilio, divisa) |
| [Yahoo Finance](../../providers/yahoo-finance.md) | Acciones: descripción, sector, industria, país, capitalización bursátil. Fondos: descripción, coste anual, gestora, fecha de lanzamiento, sectores |
| [Borsa Italiana](../../providers/borsa-italiana.md) | Bonos: cupones, fecha de devengo, vencimiento, rentabilidades, duración modificada, emisor, descripción, países, sectores. Para un BTP con cupón escalonado (BTP Valore, BTP Più), también el calendario de sus tipos, y la prima de fidelidad de un BTP que la tenga, ambos leídos del texto del payout: cuando ese texto no es claro, quedan vacíos para que los escribas tú. Acciones: sector, capitalización bursátil y, desde la página de perfil de la empresa, su descripción, país, sitio web y los ingresos y el beneficio neto del último ejercicio fiscal. Fondos: divisa, fecha de lanzamiento, comisión de gestión |
| ESMA (FIRDS) | Cualquier instrumento negociado en un mercado europeo, a partir del registro oficial de la Autoridad Europea de Valores y Mercados: el LEI del emisor y la forma jurídica; de un bono, su vencimiento, el tipo de cupón, un cupón fijo y si lo garantiza un Estado; de un fondo, si acumula o distribuye. Va después de las demás fuentes, rellenando lo que estas dejan vacío |
| [CoinGecko](../../providers/coingecko.md#profile) | Solo criptomonedas: descripción, sitio web, fecha de lanzamiento (el día del primer bloque), capitalización bursátil, categorías. Necesita la clave de API de CoinGecko de la instancia |

Los datos siguen siendo de las fuentes, con sus condiciones de uso: LibreFolio los lee para el uso personal de quienes usan la instancia.

Un activo puede tener varios enriquecedores, **en orden**: el orden es su prioridad. Para cada dato, gana el primer enriquecedor de la
lista que dé un valor; si esa fuente no responde, el dato pasa al siguiente.

```mermaid
flowchart LR
    E["Enriquecedores<br/>(en orden)"] --> R["Lectura semanal<br/>o Realinear"]
    R --> P["Perfil<br/>(con su historial)"]
    H["Editar los datos<br/>(a mano)"] --> P
    P --> T["Pestaña Perfil"]
```

!!! tip "✍️ Un valor que corriges a mano"

    Lo que escribes a mano se mantiene hasta que una fuente vuelve a leer ese dato: en esa lectura vuelve el valor de la fuente,
    a menos que sea el mismo que el tuyo, y los [últimos cambios](changes.md#latest-changes) lo indican. Si una fuente sigue dando un valor que no quieres,
    elimina ese enriquecedor del activo, o pon otro antes.

## 🧩 Elegir los enriquecedores {: #choose-enrichers }

En el formulario del activo ([Crear y editar](../../create-edit/index.md)), el botón **Enriquecedores** está junto a **Consultar Proveedor**, con el
número de enriquecedores elegidos. Abre la ventana **Enriquecedores del activo**:

- **Enriquecedores elegidos** — la lista, en su orden. Arrastra una fila para moverla (flechas en el móvil); **#1** es el primero al que se
  pregunta. Cada fila muestra el identificador que lee el enriquecedor, qué rellena (costes, países, sectores, cupones…) y, para
  un activo que ya existe, su última lectura y cómo fue (*leído el …*, *…: no encontrado*, *…: sin respuesta*).
- Abre una fila (✏️, **Cambiar el vínculo**) para **Buscar en** esa fuente, fijar el **Tipo de identificador** y el
  **Identificador** a mano, y **Probar el vínculo**: la prueba dice qué encontró y qué rellenaría. Un enriquecedor
  que solo lee un tipo de identificador lo muestra como fijo (*ISIN · el único que lee ESMA (FIRDS)*): no hay nada que elegir.
- **Mostrar los demás enriquecedores** lista los que no están en la lista, con el motivo (*eliminado por ti*, *no cubre este
  tipo de activo*…); **+** vuelve a añadir uno.
- **Usar estos enriquecedores** devuelve la lista al formulario del activo. No se guarda nada hasta que guardes el activo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="enrichers-window" alt="La ventana Enriquecedores del activo para un activo sin enriquecedores: justETF y ESMA reconocidos y elegidos, Yahoo Finance encontrado solo por su ticker y dejado fuera, y Buscar en línea abierto con tres resultados de Yahoo Finance, cada uno listo para añadir con +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔎 Reconocidos al abrir {: #enrichers-recognize }

Para un activo que existe, abrir la ventana inicia el reconocimiento por sí solo. No hace falta un ISIN completo: basta con
cualquier identificador que lea un enriquecedor, y también con la fuente de precios del activo (el recuadro de arriba lo muestra, por ejemplo
*Precios · Yahoo Finance · SWDA.MI*). Una línea en la parte superior indica en qué punto está (*Buscando los enriquecedores que conocen este
activo… 2 de 4 respondieron*, después *2 enriquecedores conocen el activo: …*). Volver a abrir la ventana no vuelve a preguntar.

- **Un activo sin enriquecedores**: los encontrados entran en **Enriquecedores elegidos** ya vinculados, en el orden predeterminado, hasta
  que cambies la lista. No se guarda nada hasta **Usar estos enriquecedores** y después el **Guardar** del activo.
- **Un activo que ya tiene enriquecedores** conserva su lista: los demás encontrados esperan en **Fuera de la lista**, con su nombre
  y **+**.
- **Un ticker solo** nunca entra por sí mismo, ya que puede tratarse de otra cotización: el enriquecedor espera en **Fuera de la lista**
  (*encontrado solo con el ticker …: comprueba que es este*). El símbolo de la fuente de precios del activo sí entra.
- **+** rellena el vínculo con lo que ya tiene el activo (ESMA toma el ISIN del activo). La fila solo se abre si
  aún falta el identificador, o si no se encontró nada con él (*No se encontró nada con …: corrígelo o busca*).

### 🌐 Buscar en línea {: #enrichers-search-online }

**Buscar en línea**, en la parte superior de la ventana, busca el activo en las propias fuentes.

- **Sugerencias** — el nombre, el ISIN y el ticker del activo: un toque busca. O escribe un nombre, un ISIN o un ticker en el
  campo: busca tras una breve pausa, a partir de 2 caracteres.
- Píldoras de **Enriquecedores** — los enriquecedores que no están en tu lista y cubren el tipo del activo, cada uno con un interruptor.
  Uno sin búsqueda propia (ESMA) dice *solo ISIN* y solo responde cuando escribes o eliges un ISIN.
- Una línea nombra los enriquecedores que ya están en tu lista, que no se buscan (*¿Uno equivocado? Elimínalo con 🗑 y se podrá
  volver a buscar*).
- Cada resultado está listo para añadir con **+**: va al final de **Enriquecedores elegidos** y la búsqueda sigue abierta. Las
  filas y la píldora de esa fuente desaparecen: un enriquecedor por fuente.
- Un resultado con un ISIN distinto del del activo, o del de uno ya elegido, lo indica y te pide confirmación
  (**Añadir igualmente**).
- Añadir un resultado que lleva un ISIN también pregunta una vez a ESMA, con ese ISIN (*con el ISIN de …*). Ese ISIN se
  propone para la columna ISIN vacía del activo como fila sugerida: nunca sobrescribe uno, y un ticker nunca se
  propone.

**Al crear**, en cuanto el formulario contiene un **ISIN** completo, LibreFolio **reconoce** por sí mismo qué enriquecedores
conocen el activo: una línea bajo la cabecera del formulario dice lo que encontró (por ejemplo *2 enriquecedores encontrados: justETF, Borsa Italiana.
Se guardarán con el activo.*) con **Revisar o cambiar**. Después les pide sus datos y rellena los campos vacíos del perfil en el formulario
(*Sus datos se están leyendo ahora.*). Sin un ISIN completo (un símbolo elegido en una búsqueda de precios, por ejemplo), abrir
la ventana **Enriquecedores** pregunta una vez, como para un activo que existe.

!!! info "🔒 Desactivado o sin configurar"

    El administrador puede desactivar un enriquecedor para toda la instancia
    (**Los proveedores activos** en [Configuración: Cuentas y búsqueda de activos](../../../../admin/configuration_accounts/index.md)), y algunos enriquecedores necesitan su
    configuración antes de poder leer. Ese enriquecedor sigue en la lista del activo, atenuado y marcado como *no activo en esta
    instancia* o *por configurar*: el activo conserva su vínculo y su perfil, pero no se lee de esa fuente.
    **Configurar**, cuando puedes cambiar su configuración, la abre sobre la ventana.

## 🕐 Cuándo se lee el perfil {: #when-read }

- **Una vez a la semana**, por su cuenta: por defecto el **sábado a las 03:00**, para cada activo habilitado con al menos un enriquecedor.
  El administrador fija el día y la hora
  ([Planificador de datos de mercado](../../../../admin/settings/scheduler.md#market-data-scheduler)).
- **Justo después de guardar**, cuando se crea un activo con enriquecedores o se cambian los enriquecedores de un activo, ya sea desde la página del activo o
  desde la página Activos. Mientras tanto, **Realinear** en la pestaña **Perfil** está ocupado, y un aviso dice *Perfil leído desde los
  enriquecedores* cuando termina la lectura (o qué fuentes no respondieron).
- **Cuando lo pides**, con [Realinear](realign.md) en la barra de herramientas de la pestaña **Perfil**.
- **Con los precios, en la página Activos**: **Sinc. Todo**, el **Sincronizar** de las filas seleccionadas y el **Sincronizar** de una tarjeta
  o una fila leen los enriquecedores de los activos que tienen alguno, [junto con sus precios](realign.md#refresh-all).

En la página del activo, el **Sincronizar** del **Resumen** lee solo los precios.

---

## 🔗 Relacionado

- 🗂️ **[Clasificación](../classification.md)** — La distribución sectorial y geográfica en detalle
- ➕ **[Crear y editar](../../create-edit/index.md)** — El formulario del activo, donde se eligen los enriquecedores
- 🔌 **[Proveedores](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko y las demás fuentes
- 🕐 **[Planificador de datos de mercado](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Para administradores: el día y la hora de la lectura semanal
