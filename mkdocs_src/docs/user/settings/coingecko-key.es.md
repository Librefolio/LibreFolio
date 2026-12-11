# 🔑 Obtener y configurar la clave de CoinGecko

[CoinGecko](../assets/providers/coingecko.md) valora tus criptomonedas y puede rellenar su
[perfil](../assets/providers/coingecko.md#profile). Necesita una clave de API: basta con una gratuita. Esta
página te lleva desde ninguna cuenta hasta el primer precio, en cinco pasos. Configurar la clave requiere un **administrador** de tu
LibreFolio.

## 💶 Cuánto cuesta {: #cost }

Nada. Una cuenta de CoinGecko es gratuita y no pide **ninguna tarjeta de crédito**. Su plan **Demo** permite 10 000 llamadas al mes y
100 por minuto ([planes de CoinGecko](https://www.coingecko.com/en/api/pricing)). Con una cartera habitual y la configuración
predeterminada, LibreFolio usa unas 2 700 al mes para los precios, más 4–5 por cada moneda cuyo perfil lee: consulta
[Créditos](../assets/providers/coingecko.md#credits).

## 1️⃣ Crear la cuenta {: #account }

1. Abre los [planes de API de CoinGecko](https://www.coingecko.com/en/api/pricing).
2. En **Demo**, elige **Start for Free** y regístrate.

La propia guía de CoinGecko, [Configuración de tu clave de API](https://docs.coingecko.com/docs/setting-up-your-api-key), muestra sus
pantallas paso a paso.

## 2️⃣ Crear la clave {: #key }

1. Abre el [panel de desarrollador](https://www.coingecko.com/en/developers/dashboard) de tu cuenta.
2. Elige **+ Add New Key**.
3. Copia la clave. No la compartas: es la contraseña de la API de tu cuenta de CoinGecko.

## 3️⃣ Introducirla en LibreFolio {: #set }

Como administrador:

1. Abre **Configuración › Plugins**.
2. En **Ajustes compartidos**, busca la tarjeta **CoinGecko**: es la cuenta de CoinGecko que usa cada plugin de CoinGecko.
3. Pega la clave en **Clave API**, deja **Plan** en «Demo (gratuito)» y **Guardar**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko" alt="La tarjeta de CoinGecko en Ajustes compartidos, antes de la clave"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La insignia de la tarjeta pasa de **Por configurar** a **Configurado**, y la clave aparece como **Establecida**. La clave es un
[secreto](plugins/secrets.md#secrets): una vez guardada, nadie puede volver a leerla, ni siquiera un administrador. Para cambiarla, pega una
nueva.

!!! tip "Alternativa: en el servidor"

    Quien administre el servidor puede establecer la clave en el entorno, `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY` (y
    `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_PLAN`, `demo` o `pro`). En ese caso, el campo no se puede cambiar desde la página
    ([Establecido por el servidor](plugins/personal-and-instance.md#set-by-the-server)).

## 4️⃣ Pruébalo {: #try }

1. Abre **Activos** y crea un nuevo activo.
2. En **Buscar en Línea**, escribe «bitcoin»: el chip de CoinGecko ya está activo y sus resultados aparecen entre los demás.
3. Elige **Bitcoin**. LibreFolio rellena el nombre, el tipo y la moneda, y luego ejecuta **Probar Configuración**:
   un precio y unos días de historial significan que la clave funciona.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="coingecko-search" alt="Buscar en línea con resultados de CoinGecko para bitcoin"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Cuando creas el activo, LibreFolio carga su historial: el último año en el plan Demo
([por qué](../assets/providers/coingecko.md#one-year)).

## 5️⃣ Vigila los créditos {: #credits }

- El [panel de desarrollador](https://www.coingecko.com/en/developers/dashboard) de CoinGecko muestra cuántas llamadas ha usado la clave
  este mes.
- LibreFolio también las cuenta: el bloque **Llamadas** de la tarjeta **CoinGecko** en **Ajustes compartidos**, dentro de **Configuración ›
  Plugins**, muestra las llamadas de esta instancia por minuto, hora, día, semana y mes, y un administrador puede establecer un límite
  en cada uno (consulta [Llamadas y sus límites](plugins/calls.md)). El mes de CoinGecko puede reiniciarse en un día distinto al de
  LibreFolio (el día 1, UTC): los dos recuentos pueden diferir, y el panel de CoinGecko muestra el recuento propio de la cuenta.
- ¿Te estás quedando sin créditos? Un administrador puede establecer un intervalo de **Actualización del precio** más largo (60, 120 o 240 minutos) en la tarjeta de CoinGecko,
  en **Precios**, dentro de **Configuración › Plugins**: los precios se actualizan con menos frecuencia y los créditos duran más.

## ⚠️ Conviene saber {: #limits }

- **Un año de historial** en el plan gratuito: carga los precios más antiguos con **Importar CSV** en el
  [Editor de datos](../assets/detail/data-editor.md#import-from-csv) del activo.
- **Para instancias autoalojadas**: CoinGecko está pensado para instancias que ejecutas tú mismo; un servicio alojado puede desactivarlo.
  Quien lo active para un servicio de pago o alojado es responsable de cumplir los términos de CoinGecko
  ([detalles](../assets/providers/coingecko.md#self-hosted)).
- **Los datos son de CoinGecko**, bajo [sus términos de API](https://www.coingecko.com/en/api_terms): quien crea la clave
  los acepta. LibreFolio menciona a CoinGecko con «Powered by CoinGecko», como piden los términos
  ([dónde](../assets/providers/coingecko.md#attribution)).
- **Una clave para toda la instancia**: los activos, los precios y el perfil de CoinGecko de cada usuario consumen los créditos de la misma cuenta.

## 🔗 Relacionado

- 🦎 **[CoinGecko](../assets/providers/coingecko.md)** — Qué ofrece el proveedor, el año de historial, los créditos
- 🧩 **[Configuración de plugins](plugins/index.md)** — Secretos, configuración establecida por el servidor, «por configurar»
