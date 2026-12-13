# ![](../../../static/icons/asset-types/crypto.png){: width="32" style="vertical-align: middle;" } Criptomonedas

Las **criptomonedas** son activos digitales que utilizan tecnología criptográfica para realizar transacciones seguras en redes blockchain descentralizadas. Funcionan de forma independiente de los sistemas bancarios tradicionales.

---

## 🔑 Características principales

| Propiedad | Detalle |
|----------|--------|
| **Código en LibreFolio** | `CRYPTO` |
| **Cotización** | Negociación 24/7 en exchanges de criptomonedas (Binance, Coinbase, Kraken, etc.) |
| **Divisa** | Normalmente cotizada en USD, pero negociable frente a muchos pares fiat y cripto |
| **Dividendos** | Ninguno para la mayoría; los tokens de proof-of-stake pagan recompensas de staking en especie, registradas como [Recompensas](../transaction-types/reward.md) |
| **Volatilidad** | Significativamente mayor que la de los activos tradicionales |
| **Proveedores habituales** | [CoinGecko](../../../user/assets/providers/coingecko.md) (precios por ID de CoinGecko, requiere la clave API de la instancia), Yahoo Finance (p. ej., `BTC-USD`), o precios introducidos a mano en el [Editor de datos](../../../user/assets/detail/data-editor.md) |

---

## 📊 Conceptos clave

### 🔐 Descentralización

A diferencia de las acciones o los bonos, las criptomonedas no tienen un emisor central. El valor se determina puramente por la oferta y la demanda en los exchanges de todo el mundo.

### 📈 Capitalización de mercado

$$
\text{Capitalización de mercado} = \text{Precio actual} \times \text{Oferta circulante}
$$

La capitalización de mercado es la métrica principal para comparar activos cripto. Bitcoin suele representar entre el 40 y el 60 % de la capitalización total del mercado cripto.

### 🔄 Pares de negociación

Los activos cripto se negocian en **pares** (p. ej., BTC/USD, ETH/BTC). LibreFolio rastrea cada cripto como un único activo con una divisa de referencia, usando [tipos de cambio](../../../user/fx/index.md) para la conversión.

### ⚡ Staking

Algunas criptomonedas de proof-of-stake (PoS) permiten a los tenedores "stakear" sus tokens para obtener recompensas — funcionalmente similar al [interés](../asset-events/interest.md) de los bonos, pero pagado en tokens nuevos en lugar de efectivo.

En LibreFolio cada pago es una [**Recompensa**](../transaction-types/reward.md): los tokens recibidos, sin efectivo, valorados el
día en que llegan. Ese valor es ingreso, y se convierte en el coste de los nuevos tokens. Los importadores de Coinbase, Crypto.com, Bitvavo y
CoinTracking registran el staking de esta forma; cuando el fichero no proporciona un valor, el espacio de trabajo masivo lo rellena a partir del
histórico de precios del token.

---

## ⚠️ Consideraciones

- **Alta volatilidad**: son habituales las oscilaciones diarias de entre el 5 y el 10 %
- **Riesgo regulatorio**: las normas varían mucho según la jurisdicción y evolucionan rápidamente
- **Tratamiento fiscal**: muchos países tratan las cripto de forma diferente a los activos tradicionales — consulta [Fiscalidad](../../fundamentals/taxation.md)
- **Mercados 24/7**: a diferencia de las acciones, las cripto nunca dejan de negociarse

---

## 🔗 Relacionado

- 📈 **[Rentabilidades y tasas de crecimiento](../../fundamentals/returns.md)** — Medir el rendimiento de las cripto
- 💰 **[Fiscalidad](../../fundamentals/taxation.md)** — Consideraciones fiscales específicas para cripto
- 📊 **[Volatilidad](../../technical-analysis/risk-metrics/volatility.md)** — Medir el riesgo en activos volátiles
