# 📊 Tipos de activos

Los instrumentos difieren en el mundo real —cómo se valoran, si generan ingresos, cómo se gravan— y las páginas de detalle siguientes cubren esas diferencias. Dentro de LibreFolio, cada activo lleva exactamente un **tipo de activo**, y el tipo es una **clasificación** que se lee en tres lugares: elige el icono y la etiqueta que ves, decide dónde se contabiliza el activo en los gráficos de [asignación](../../portfolio-theory/asset-allocation.md) y da nombre al grupo en el que se incluye el activo cuando un [escenario de estrés](../../technical-analysis/risk-metrics/hypothetical-shock.md) aplica choques a la cartera por clase de activo. `INDEX` es, además, el único tipo que no admite transacciones.

La taxonomía tiene **dos niveles**. La mayoría de los tipos son independientes; dos de ellos —**ETF** y **Crowdfunding**— son **familias**, cuyos miembros además indican qué *contiene* el instrumento.

---

## 📋 Tipos base {: #base-types }

| | Tipo | Código | Descripción | |
|:---:|:---|:---|---|:---:|
| ![](../../../static/icons/asset-types/stock.png){: width="32" } | **Acción** | `STOCK` | Acciones de capital de una sola empresa. Los precios suelen obtenerse de bolsas públicas. | [📖](stocks.md) |
| ![](../../../static/icons/asset-types/etf.png){: width="32" } | **ETF** | `ETF` | Fondo cotizado de contenido mixto o no especificado (equilibrado, multiactivo) — el miembro genérico de la [familia ETF](#etf-family). | [📖](etfs.md) |
| ![](../../../static/icons/asset-types/bond.png){: width="32" } | **Bono** | `BOND` | Valores de renta fija que representan un préstamo a un prestatario (gobierno o empresa). | [📖](bonds.md) |
| ![](../../../static/icons/asset-types/crypto.png){: width="32" } | **Cripto** | `CRYPTO` | Criptomonedas y tokens digitales (Bitcoin, Ethereum, etc.). | [📖](crypto.md) |
| ![](../../../static/icons/asset-types/fund.png){: width="32" } | **Fondo** | `FUND` | Fondos de inversión colectiva y otros fondos de inversión gestionados profesionalmente. | [📖](mutual-fund.md) |
| ![](../../../static/icons/asset-types/crowdfunding.png){: width="32" } | **Crowdfund** | `CROWDFUND` | Préstamos de financiación participativa entre particulares y empresariales, a menudo valorados mediante pagos de intereses programados — el miembro genérico de la [familia Crowdfunding](#crowdfunding-family). | [📖](real-estate.md) |
| ![](../../../static/icons/asset-types/hold.png){: width="32" } | **Activo mantenido** | `HOLD` | Activos sin precios de mercado automáticos: arte, objetos de colección, participaciones en empresas no cotizadas. | — |
| ![](../../../static/icons/asset-types/commodity.png){: width="32" } | **Materia prima** | `COMMODITY` | Bienes físicos y sus exposiciones directas: oro, petróleo, productos agrícolas. | [📖](commodities.md) |
| ![](../../../static/icons/asset-types/real-estate.png){: width="32" } | **Inmobiliario** | `REAL_ESTATE` | Exposición inmobiliaria: REITs y otros vehículos inmobiliarios cotizados. | [📖](real-estate.md#three-ways-to-hold-property) |
| ![](../../../static/icons/asset-types/index.png){: width="32" } | **Índice** | `INDEX` | Índices de mercado (S&amp;P 500, MSCI World) utilizados como índices de referencia — no se negocian directamente, por lo que no se permiten transacciones. | [📖](index-benchmark.md) |
| ![](../../../static/icons/asset-types/other.png){: width="32" } | **Otro** | `OTHER` | Cualquier activo que los tipos anteriores no describan. | [📖](other.md) |

Un tipo es **una etiqueta por activo**: un ETF equilibrado se contabiliza entero en `ETF`, nunca se divide en sus componentes de renta variable y renta fija. El análisis *de transparencia* de un instrumento es tarea de su distribución sectorial y geográfica, no de su tipo.

---

## 🧬 Familias y subtipos {: #families-and-subtypes }

Un subtipo responde a una sola pregunta: **¿qué tipo base contiene este instrumento?** El segundo nivel, por tanto, no es una taxonomía paralela: *es* el conjunto de tipos base, visto a través de un contenedor. El miembro genérico de cada familia (`ETF`, `CROWDFUND`) sigue siendo una opción válida por derecho propio: es la opción residual para contenido mixto o no especificado, y el menú de tipos lo enumera primero en su familia, con una indicación que así lo señala.

El icono de un subtipo es el icono de su familia con un pequeño disco en la esquina —una **pastilla**— que muestra su contenido: el contenedor dice qué *es* el instrumento y la pastilla, qué *contiene* el instrumento. La pastilla es el icono del tipo base que el subtipo contiene; el ETF de mercado monetario, que no contiene ningún tipo base, toma prestado el icono de liquidez. Allí donde LibreFolio dibuja el icono de tipo, un subtipo muestra su icono compuesto; un activo con un icono personalizado conserva el suyo.

### ![](../../../static/icons/asset-types/etf.png){: width="24" style="vertical-align: middle;" } Familia ETF {: #etf-family }

| | Tipo | Código | Contiene | Consolida en |
|:---:|:---|:---|:---|:---|
| ![](../../../static/icons/asset-types/etf.png){: width="32" } | **ETF** | `ETF` | Contenido mixto o no especificado — el miembro genérico | `ETF` (él mismo) |
| ![](../../../static/icons/asset-types/etf-stock.png){: width="32" } | **ETF de renta variable** | `ETF_STOCK` | Acciones | `STOCK` |
| ![](../../../static/icons/asset-types/etf-bond.png){: width="32" } | **ETF de renta fija** | `ETF_BOND` | Bonos | `BOND` |
| ![](../../../static/icons/asset-types/etf-commodity.png){: width="32" } | **ETF de materias primas** | `ETF_COMMODITY` | Materias primas | `COMMODITY` |
| ![](../../../static/icons/asset-types/etf-real-estate.png){: width="32" } | **ETF inmobiliario** | `ETF_REAL_ESTATE` | Inmobiliario | `REAL_ESTATE` |
| ![](../../../static/icons/asset-types/etf-crypto.png){: width="32" } | **ETF de criptomonedas** | `ETF_CRYPTO` | Criptoactivos | `CRYPTO` |
| ![](../../../static/icons/asset-types/etf-liquidity.png){: width="32" } | **ETF de mercado monetario** | `ETF_MONETARY` | Instrumentos del mercado monetario | `ETF_MONETARY` (él mismo — véase [más abajo](#two-views-of-one-instrument)) |

El instrumento en sí se describe en la página [ETFs](etfs.md).

### ![](../../../static/icons/asset-types/crowdfunding.png){: width="24" style="vertical-align: middle;" } Familia Crowdfunding {: #crowdfunding-family }

| | Tipo | Código | Contiene | Consolida en |
|:---:|:---|:---|:---|:---|
| ![](../../../static/icons/asset-types/crowdfunding.png){: width="32" } | **Crowdfund** | `CROWDFUND` | Préstamos P2P y empresariales — el miembro genérico | `CROWDFUND` (él mismo) |
| ![](../../../static/icons/asset-types/crowdfunding-real-estate.png){: width="32" } | **Crowdfunding inmobiliario** | `CROWDFUND_REAL_ESTATE` | Préstamos respaldados por proyectos inmobiliarios | `REAL_ESTATE` |

Ambos se describen en la página [P2P / Crowdfunding](real-estate.md).

---

## ⚖️ Dos vistas de un mismo instrumento {: #two-views-of-one-instrument }

Los dos niveles responden a dos preguntas diferentes, y LibreFolio los mantiene separados.

- **La vista del contenedor** — *¿qué tipo de instrumento es?* — es la familia. El menú de tipos agrupa por familia, el icono conserva la forma de la familia y la etiqueta dice *ETF de renta variable*: ese es el instrumento que realmente posees.
- **La vista del contenido** — *¿a qué estoy expuesto?* — es la consolidación: un subtipo pertenece al tipo base que el subtipo contiene. Un ETF de renta variable y una acción son ambos exposición a renta variable, y a la pregunta *¿estoy tan diversificado como creo?* el contenedor no dice nada.

Formalmente, sea $c$ la aplicación que envía cada subtipo al tipo base que el subtipo contiene, y cada uno de los demás tipos —incluidos los miembros genéricos y `ETF_MONETARY`— a sí mismo. El peso de una clase de contenido $k$ es entonces

$$
W_k = \sum_{i \,:\, c(\tau_i) = k} w_i
$$

donde $\tau_i$ es el tipo de la posición $i$ y $w_i$ su peso en la cartera. La misma suma tomada sobre la aplicación de familias en lugar de $c$ —cada subtipo de ETF a `ETF`, `CROWDFUND_REAL_ESTATE` a `CROWDFUND`, cada uno de los demás tipos a sí mismo— da el peso de cada familia, la contraparte de la vista del contenedor.
La insignia de tipo sigue a la familia, no al contenido: una insignia de *ETF de renta variable* tiene el azul de la familia ETF, y un pequeño punto en ella muestra qué contiene el fondo. La forma en que el panel presenta la asignación por tipo se describe en el [Panel de asignación](../../../user/dashboard/charts/allocation-panel.md).

Dos excepciones merecen una frase cada una:

- **`ETF_MONETARY` consolida en sí mismo.** Un fondo de mercado monetario no tiene un tipo base al que consolidarse: el efectivo es un saldo de cuenta, no un activo que se compra, así que no es un tipo de activo. `ETF` enterraría el fondo entre los fondos mixtos, y *Liquidez* no es en absoluto un tipo de activo: es el grupo de asignación en el que LibreFolio contabiliza tu saldo de efectivo, por separado. En la vista del contenido, el ETF de mercado monetario es, por tanto, una clase propia; su insignia conserva el color de la familia ETF y su punto tiene el color de la liquidez.
- **`CROWDFUND_REAL_ESTATE` tiene dos respuestas.** En la vista del contenido contiene inmuebles y pertenece a la clase Inmobiliario; en los escenarios de estrés se le aplica el choque como al préstamo que es.

---

## 🌪️ Tipos en escenarios de estrés {: #types-in-stress-scenarios }

Un escenario de estrés que aplica choques a la cartera por clase de activo trata cada código como su **propio grupo**: allí, un subtipo nunca se agrupa dentro de su clase de contenido. En los valores predeterminados de los dos escenarios de clase de activo integrados, *Desplome de la renta variable* y *Aversión global al riesgo*, cada subtipo de ETF recibe exactamente el choque del tipo base que el subtipo contiene, mientras que el `ETF` genérico conserva un choque combinado propio, porque su contenido no está especificado; `ETF_MONETARY` no recibe choque.

La única excepción deliberada es `CROWDFUND_REAL_ESTATE`, que se mueve como `CROWDFUND` y no como `REAL_ESTATE`: un préstamo de crowdfunding es ilíquido y no se marca a mercado, y su riesgo es un impago que llega tarde. El razonamiento, y su límite conocido, están en la página [P2P / Crowdfunding](real-estate.md#in-stress-scenarios).

El choque de cada grupo de esos escenarios es editable, y un grupo que se deje sin configurar recibe un choque de cero —véase [Choque hipotético](../../technical-analysis/risk-metrics/hypothetical-shock.md#what-you-did-not-configure).

---

## 🔗 Relacionado

- 💸 **[Tipos de transacción](../transaction-types/index.md)** — Operaciones que afectan a tu cartera
- 📅 **[Eventos de activos](../asset-events/index.md)** — Operaciones corporativas que afectan a los precios de los activos
- 💰 **[Fiscalidad](../../fundamentals/taxation.md)** — Implicaciones fiscales por clase de activo
- 🧭 **[Asignación de activos](../../portfolio-theory/asset-allocation.md)** — Distribución de capital entre clases de activo
- ⚡ **[Choque hipotético](../../technical-analysis/risk-metrics/hypothetical-shock.md)** — Cómo se aplica el choque a los grupos por clase de activo
