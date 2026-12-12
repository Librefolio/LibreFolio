# 🇮🇹 Borsa Italiana

**Borsa Italiana** es la bolsa de Milán, gestionada por Euronext. Este proveedor lee los precios, el historial de precios y los detalles de los instrumentos desde su sitio web público — no se necesita cuenta ni clave de API.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="provider-borsa-italiana" alt="La sección Proveedor de la ventana del activo con Borsa Italiana elegido"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🔍 Qué ofrece

- **Precio actual**: el último precio de mercado. Para un fondo de inversión, su NAV — solo cuando su fecha es hoy.
- **Historial**: apertura, máximo, mínimo, cierre y volumen diarios. Los fondos de inversión no tienen serie histórica: cada NAV se guarda en su propia fecha, así que el historial crece desde el día en que añades el fondo.
- **Búsqueda**: por nombre o ISIN. Cada instrumento aparece dos veces, 🇮🇹 y 🇬🇧 — o solo en tu [idioma preferido](#preferred-language): la bandera establece el idioma de su nombre y descripción. Los índices se excluyen, ya que no puedes comprarlos. ¿Sin resultados?
  LibreFolio también busca en la web una página de Borsa Italiana que coincida, a menos que tu administrador lo haya desactivado.
- **Detalles**: nombre, tipo y moneda; el ticker para acciones; el ISIN para fondos. La descripción, el sector y el país, así como los cupones y el vencimiento de un bono, son los [datos de perfil](../detail/profile/index.md) del activo, que el enriquecedor de Borsa Italiana lee de las mismas páginas.

Cubre lo que Borsa Italiana incluye en su listado — acciones italianas, ETF y ETC (ETFplus), bonos (MOT, ExtraMOT, EuroTLX) y fondos de inversión cerrados (MIV) — además de fondos de inversión y SICAV.

## 💱 Moneda y tipo

- **La moneda** es aquella en la que Borsa Italiana cotiza los precios: EUR para ETF y ETC en ETFplus, incluso cuando el propio fondo está denominado en USD; USD para un bono negociado en dólares en EuroTLX. Si LibreFolio no puede leerla, deja tu moneda tal como está — compruébala antes de guardar.
- **Tipo**: los ETF llegan como **ETF** simple, mientras que los ETC y ETN (la única etiqueta «ETC/ETN» del sitio) llegan como **ETF de materias primas**, una aproximación para un ETN sobre un índice o una divisa. Si sabes qué contiene el fondo, ajústalo (por ejemplo, **ETF de renta variable**): una [comprobación posterior con los datos del proveedor](../create-edit/provider.md#provider-data-comparison) conserva tu elección.

## ✏️ Configúralo

**Buscar en línea** rellena todo. Para configurar el proveedor manualmente, abre el activo con **Editar** (✏️) — o **+ Añadir activo** para uno nuevo — y despliega **Asignación de proveedor**:

1. Elige **Borsa Italiana** como **Proveedor**.
2. Escribe el **ISIN** del instrumento, por ejemplo `IT0003128367` (ENEL). Todas las páginas de instrumentos de [borsaitaliana.it](https://www.borsaitaliana.it) lo muestran.
3. Elige el **Idioma**: 🇬🇧 Inglés o 🇮🇹 Italiano.
4. Haz clic en **Probar configuración** y luego guarda.

**Buscar en línea** también rellena las otras tres opciones de configuración; configúralas manualmente solo en estos casos.

??? note "🧾 Código interno del fondo — para un fondo de inversión o una SICAV"

    Los fondos de inversión se valoran con el código de fondo propio de Borsa Italiana, no con el ISIN. Encuentra el fondo en [borsaitaliana.it](https://www.borsaitaliana.it/borsa/fondi/ricerca.html) y copia el código de la dirección de su página: en `…/borsa/fondi/dettaglio/2FADB602822.html` el código es `2FADB602822`. Deja el campo vacío en cualquier otro caso.

??? note "🧭 MIC de mercado y plataforma — cuando la página del instrumento no se abre"

    Algunos mercados deben indicarse explícitamente. Abre el instrumento en borsaitaliana.it: el código que sigue al ISIN en la dirección de la página es el **MIC de mercado** — en `…/scheda/US912810TU25-ETLX.html` es `ETLX`. **Plataforma** solo se necesita en EuroTLX, donde es `TLX`.

    | Mercado | MIC de mercado | Plataforma |
    |--------|:---:|:---:|
    | MTA (acciones italianas) | `MTAA` | — |
    | MOT (bonos) | `MOTX` | — |
    | ExtraMOT (bonos) | `XMOT` | — |
    | ETFplus (ETF, ETC) | `ETFP` | — |
    | MIV (fondos de inversión cerrados) | `MIVX` | — |
    | EuroTLX (bonos) | `ETLX` | `TLX` |

    Por ejemplo, el bono del Tesoro de EE. UU. `US912810TU25` en EuroTLX funciona una vez que **MIC de mercado** es `ETLX` y **Plataforma** es `TLX`; sus precios están en USD.

### 🌐 Tu idioma preferido {: #preferred-language }

¿Siempre eliges el mismo idioma en las búsquedas? Elígelo una vez como **Idioma preferido**, en la sección **Borsa Italiana** de **Configuración › Plugins**, o con **Configurar** junto al proveedor en el diálogo del activo. Tus búsquedas mostrarán entonces cada instrumento una sola vez, 🇮🇹 italiano o 🇬🇧 inglés. La opción **Ambos idiomas**, la predeterminada, muestra ambos, italiano primero. La búsqueda en el sitio web funciona igual, elijas lo que elijas.

Es una configuración personal: solo afecta a tus propias búsquedas, nunca un precio ni un activo que ya tengas, y el **Idioma** de un activo que configures manualmente sigue siendo elección tuya. Consulta [Configuración de plugins](../../settings/plugins/search-preferences.md#search-preferences).

## 🧾 Fondos de inversión y NAV

El NAV de un fondo se publica una vez al día, con retraso. LibreFolio guarda cada NAV en la fecha a la que corresponde, nunca como el precio de hoy: hasta que llegue el siguiente, el fondo se valora al último precio conocido — ese NAV, o tu propia operación si es más reciente.

El código del fondo se guarda en **Otros identificadores**; el ISIN real sigue siendo el identificador principal cuando la página del fondo lo muestra.

## ⚠️ Límites

- LibreFolio espacia sus solicitudes al sitio web, por lo que sincronizar muchos activos de Borsa Italiana puede tardar unos minutos.
- Un mercado que LibreFolio aún no puede leer da un error que te pide que notifiques el ISIN en [GitHub](https://github.com/Librefolio/LibreFolio/issues).

## 🔗 Relacionados

- 📋 **[Resumen de activos](../index.md)** — Gestiona tu biblioteca de activos
- 🏦 **[Proveedores de activos](./index.md)** — Otras fuentes de datos
- 📡 **[justETF](./justetf.md)** — Fuente alternativa para datos de ETF
- 🧩 **[Configuración de plugins](../../settings/plugins/index.md)** — Tu idioma preferido en las búsquedas
- 🛠️ **Para desarrolladores: [Proveedor de Borsa Italiana](../../../developer/backend/assets/provider_borsa_italiana.md)** — Solicitudes, análisis de páginas y mapeo de campos
