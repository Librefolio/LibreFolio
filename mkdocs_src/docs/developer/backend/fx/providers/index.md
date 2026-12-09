# 🔌 FX Providers (Developer)

One page per Foreign Exchange (FX) rate provider of the backend: its source, how it reads it, the direction of its
rates, its errors and its tests. For the end-user perspective, see the
[User Manual — FX Providers](../../../../user/fx/providers/index.md).

## 🏛️ Providers at a Glance

| Provider | Code | Base Currency | Currencies | API Format | API Key | Test Level |
|:---|:---|:---:|:---:|:---:|:---:|:---|
| [**European Central Bank**](ecb.md) | `ECB` | EUR | ~44 | JSON (SDMX) | No | Stable |
| [**Federal Reserve**](fed.md) | `FED` | USD | 23 | CSV | No | Beta |
| [**Bank of England**](boe.md) | `BOE` | GBP | 15 | CSV | No | Beta |
| [**Swiss National Bank**](snb.md) | `SNB` | CHF | ~25 | JSON | No | Beta |
| [**Banca d'Italia**](bdi.md) | `BDI` | EUR | ~149 | JSON | No | Beta |
| [**Banco Central do Brasil**](bcb.md) | `BCB` | USD | 152 + BRL | CSV | No | Beta |
| [**Norges Bank**](norges.md) | `NORGES` | NOK | ~35 | CSV (SDMX) | No | Beta |
| [**National Bank of Ukraine**](nbu.md) | `NBU` | UAH | ~40 | JSON | No | Beta |
| [**Bank of Canada**](boc.md) | `BOC` | CAD | ~24 | JSON | No | Beta |
| [**Banco de México**](banxico.md) | `BANXICO` | MXN | 6 | JSON (SIE) | Yes (free token) | Beta |
| [**Czech National Bank**](cnb.md) | `CNB` | CZK | 30 | Text (one file per year) | No | Beta |
| [**South African Reserve Bank**](sarb.md) | `SARB` | ZAR | 25 | JSON | No | Beta |
| [**Bank of Korea**](bok.md) | `BOK` | KRW | 43 | JSON (ECOS) | Yes (free key) | Beta |
| [**Banco Central de Reserva del Perú**](bcrp.md) | `BCRP` | PEN | 1 (USD) | JSON (BCRPData) | No | Beta |
| [**TRM Colombia**](trm.md) | `TRM` | COP | 1 (USD) | JSON (Socrata) | No | Beta |
| [**Central Bank of the Republic of China (Taiwan)**](cbc.md) | `CBC` | TWD | 1 (USD) | JSON | No | Beta |
| [**Central Bank of Nigeria**](cbn.md) | `CBN` | NGN | 12 | JSON (undocumented) | No | Beta |
| [**Central Bank of Kenya**](cbk.md) | `CBK` | KES | 21 | JSON (wpDataTables, undocumented) | No | Beta |
| [**Reserve Bank of India**](rbi.md) | `RBI` | INR | 7 | HTML (ASP.NET form) | No | Beta |
| [**Bank of Ghana**](bog.md) | `BOG` | GHS | 17 | JSON (wpDataTables, page nonce) | No | Beta |
| [**National Bank of Romania**](bnr.md) | `BNR` | RON | 39 | XML (ten-day and yearly files) | No | Beta |
| [**Bank of Israel**](boi.md) | `BOI` | ILS | 13 | CSV (SDMX) | No | Beta |
| [**Narodowy Bank Polski**](nbp.md) | `NBP` | PLN | 148 (32 daily + 116 weekly) | JSON | No | Beta |
| [**Banco Central de la República Argentina**](bcra.md) | `BCRA` | ARS | 33 | JSON | No | Beta |

The provider folder `backend/app/services/fx_providers/` also holds two codes that are not in the table: `MANUAL`, the
sentinel of a pair whose rates are entered by hand (it never fetches), and `MOCKFX` / `MOCKFX_FAIL`, doubles for the
tests (`test_only`, not served outside test mode).

### 📝 General Notes

- **Base Currency**: the currency against which the provider quotes all other rates. LibreFolio converts between any
  pair, whatever the provider's base currency.
- **Update Frequency**: ECB, BOE, BDI, BCB, NORGES and BOC publish one rate per business day of their country (weekdays
  only). NBU has a row for every day, weekends included, each valid from the day after it is set ([NBU](nbu.md)).
- **Weekly and monthly sources**: FED holds one rate per US business day, but FRED releases them once a week, on Mondays
  ([FED](fed.md#release-schedule)). The SNB publishes monthly averages only, stored on the 1st of each month.
- **API Keys**: BANXICO and BOK need a free key from their bank: a secret `PluginSettingField`, set by an administrator
  in the plugin settings or with `LIBREFOLIO_PLUGIN_FX_<CODE>_<FIELD>`. Without it they are «to configure» and the sync
  does not call them. The other providers use public APIs, with no registration.

## 📚 Technical Details

- [🇪🇺 ECB (European Central Bank)](ecb.md)
- [🇺🇸 FED (Federal Reserve FRED)](fed.md)
- [🇬🇧 BOE (Bank of England)](boe.md)
- [🇨🇭 SNB (Swiss National Bank)](snb.md)
- [🇮🇹 BDI (Banca d'Italia)](bdi.md)
- [🇧🇷 BCB (Banco Central do Brasil)](bcb.md)
- [🇳🇴 NORGES (Norges Bank)](norges.md)
- [🇺🇦 NBU (National Bank of Ukraine)](nbu.md)
- [🇨🇦 BOC (Bank of Canada)](boc.md)
- [🇲🇽 BANXICO (Banco de México)](banxico.md)
- [🇨🇿 CNB (Czech National Bank)](cnb.md)
- [🇿🇦 SARB (South African Reserve Bank)](sarb.md)
- [🇰🇷 BOK (Bank of Korea)](bok.md)
- [🇵🇪 BCRP (Banco Central de Reserva del Perú)](bcrp.md)
- [🇨🇴 TRM (TRM Colombia)](trm.md)
- [🇹🇼 CBC (Central Bank of the Republic of China, Taiwan)](cbc.md)
- [🇳🇬 CBN (Central Bank of Nigeria)](cbn.md)
- [🇰🇪 CBK (Central Bank of Kenya)](cbk.md)
- [🇮🇳 RBI (Reserve Bank of India)](rbi.md)
- [🇬🇭 BOG (Bank of Ghana)](bog.md)
- [🇷🇴 BNR (National Bank of Romania)](bnr.md)
- [🇮🇱 BOI (Bank of Israel)](boi.md)
- [🇵🇱 NBP (Narodowy Bank Polski)](nbp.md)
- [🇦🇷 BCRA (Banco Central de la República Argentina)](bcra.md)

---

## 🔗 Related Documentation

- [💱 FX Configuration & Routing](../configuration/index.md) — Technical details on the routing algorithm and configuration.
- [💱 FX Architecture](../architecture/index.md) — Main backend service architecture.
