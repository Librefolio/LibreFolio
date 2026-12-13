# <img src="https://ecos.bok.or.kr/favicon.ico" alt="" width="32"> Banco de Corea (BOK)

El proveedor **Banco de Corea (BOK)** obtiene los tipos de cambio diarios publicados por el banco central de Corea, cotizados frente al won (KRW): los tipos básicos del dólar estadounidense y del yuan, y los de 41 monedas más, muchas de Asia y Oriente Medio. Necesita una clave API gratuita del banco: [ver más abajo](#key).

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio diario, días hábiles coreanos
- ✅ **Historial**: USD desde 1964; la mayoría de las monedas principales desde las décadas de 1970 a 1990; 22 monedas desde 2015; CNY desde 2016
- ❌ **Búsqueda**: sin búsqueda de activos (solo tipos de cambio)

## 🔧 Especificaciones

- **Moneda base**: KRW 🇰🇷
- **Frecuencia de actualización**: todos los días hábiles coreanos
- **Clave API**: obligatoria (gratuita): [Obtener la clave API](#key)

## 💰 Monedas admitidas

43 monedas, todas frente al KRW:

- **Principales**: USD 🇺🇸, EUR 🇪🇺, JPY 🇯🇵, GBP 🇬🇧, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳, HKD 🇭🇰
- **Asia**: TWD 🇹🇼, SGD 🇸🇬, THB 🇹🇭, MYR 🇲🇾, IDR 🇮🇩, PHP 🇵🇭, VND 🇻🇳, BND 🇧🇳, INR 🇮🇳, PKR 🇵🇰, BDT 🇧🇩, MNT 🇲🇳, KZT 🇰🇿
- **Europa**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, HUF 🇭🇺, PLN 🇵🇱, CZK 🇨🇿, RUB 🇷🇺, TRY 🇹🇷
- **Oriente Medio y África**: SAR 🇸🇦, QAR 🇶🇦, AED 🇦🇪, KWD 🇰🇼, BHD 🇧🇭, JOD 🇯🇴, ILS 🇮🇱, EGP 🇪🇬, ZAR 🇿🇦
- **Américas**: MXN 🇲🇽, BRL 🇧🇷, ARS 🇦🇷

## 📝 Notas importantes

- **Formato de cotización**: wones por una unidad de la moneda extranjera (p. ej. 1 USD = 1331,1 KRW el 19 de noviembre de 2026); el yen, la rupia indonesia y el dong se cotizan por cada 100 unidades. LibreFolio normaliza el tipo de cambio internamente.
- **Qué tipos**: USD y CNY son los tipos básicos del banco; los demás son tipos obtenidos por arbitraje que el banco construye a partir de ellos.
- **Dos decimales**: las monedas pequeñas se mueven en saltos amplios: el tugrik mongol (0,37 KRW) alrededor del 3 %, el peso argentino alrededor del 1 %.
- **Rublo ruso**: el tipo RUB es el que publica el Banco de Corea, no el del Banco Central de Rusia.
- **Fuente y condiciones**: las condiciones de uso se aceptan al solicitar la clave y no pueden leerse de antemano. LibreFolio descarga los tipos únicamente para tu propia instancia. La descripción del proveedor nombra la fuente: «Fuente: Bank of Korea (ECOS)».

## 🔑 Obtener la clave API {: #key }

El servicio de datos del banco, ECOS, solicita una clave, y es gratuita.

1. Abre el sitio de ECOS Open API: [ecos.bok.or.kr/api](https://ecos.bok.or.kr/api/), y regístrate para solicitar una clave de autenticación. Mantenla privada: es tuya.
2. Un **administrador** de tu LibreFolio la configura, de cualquiera de las dos formas:
    - en la configuración de plugins de la instancia, para el proveedor de FX **BOK**, el campo **Clave API**;
    - o con la variable de entorno `LIBREFOLIO_PLUGIN_FX_BOK_API_KEY`, que entonces **bloquea** el campo.

   Cómo funcionan la configuración de plugins y las variables: [Configuración de plugins](../../settings/plugins/index.md) (manual de usuario) y [Configuración de plugins](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings) (administrador). La clave es un [secreto](../../settings/plugins/secrets.md#secrets).

Hasta que se configure la clave, BOK está [por configurar](../../settings/plugins/status.md#configured): en la ventana de rutas de un par
(por ejemplo KRW → USD) su ruta aparece atenuada, y al hacer clic en ella se indica que falta la clave API de ECOS del Banco de Corea;
el botón **Configurar** de un administrador abre allí el mismo campo **Clave API**. La sincronización no llama al banco.
