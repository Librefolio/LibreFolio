# ![](../../../static/icons/asset-types/crypto.png){: width="32" style="vertical-align: middle;" } Crypto

**Cryptocurrencies** are digital assets that use cryptographic technology for secure transactions on decentralized blockchain networks. They operate independently of traditional banking systems.

---

## 🔑 Key Characteristics

| Property | Detail |
|----------|--------|
| **Code in LibreFolio** | `CRYPTO` |
| **Pricing** | 24/7 trading on crypto exchanges (Binance, Coinbase, Kraken, etc.) |
| **Currency** | Typically quoted in USD, but tradeable against many fiat and crypto pairs |
| **Dividends** | None for most; proof-of-stake tokens pay staking rewards in kind, recorded as [Rewards](../transaction-types/reward.md) |
| **Volatility** | Significantly higher than traditional assets |
| **Typical providers** | [CoinGecko](../../../user/assets/providers/coingecko.md) (prices by CoinGecko id, needs the instance's API key), Yahoo Finance (e.g., `BTC-USD`), or prices entered by hand in the [Data Editor](../../../user/assets/detail/data-editor.md) |

---

## 📊 Key Concepts

### 🔐 Decentralization

Unlike stocks or bonds, cryptocurrencies have no central issuer. The value is determined purely by supply and demand across global exchanges.

### 📈 Market Capitalization

$$
\text{Market Cap} = \text{Current Price} \times \text{Circulating Supply}
$$

Market cap is the primary metric for comparing crypto assets. Bitcoin typically represents 40-60% of total crypto market capitalization.

### 🔄 Trading Pairs

Crypto assets trade in **pairs** (e.g., BTC/USD, ETH/BTC). LibreFolio tracks each crypto as a single asset with a reference currency, using [FX rates](../../../user/fx/index.md) for conversion.

### ⚡ Staking

Some proof-of-stake (PoS) cryptocurrencies allow holders to "stake" their tokens to earn rewards — functionally similar to [interest](../asset-events/interest.md) on bonds, but paid in new tokens instead of cash.

In LibreFolio each payment is a [**Reward**](../transaction-types/reward.md): the tokens received, with no cash, valued on
the day they arrive. That value is income, and it becomes the cost of the new tokens. The Coinbase, Crypto.com, Bitvavo and
CoinTracking importers record staking this way; when the file gives no value, the bulk workspace fills it from the
token's price history.

---

## ⚠️ Considerations

- **High volatility**: Daily swings of 5-10% are common
- **Regulatory risk**: Rules vary widely by jurisdiction and are evolving rapidly
- **Tax treatment**: Many countries treat crypto differently from traditional assets — see [Taxation](../../fundamentals/taxation.md)
- **24/7 markets**: Unlike stocks, crypto never stops trading

---

## 🔗 Related

- 📈 **[Returns & Growth Rates](../../fundamentals/returns.md)** — Measuring crypto performance
- 💰 **[Taxation](../../fundamentals/taxation.md)** — Crypto-specific tax considerations
- 📊 **[Volatility](../../technical-analysis/risk-metrics/volatility.md)** — Measuring risk in volatile assets
