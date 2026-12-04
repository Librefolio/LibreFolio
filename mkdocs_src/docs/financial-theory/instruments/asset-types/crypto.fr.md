# ![](../../../static/icons/asset-types/crypto.png){: width="32" style="vertical-align: middle;" } Crypto

**Les cryptomonnaies** sont des actifs numériques qui utilisent une technologie cryptographique pour sécuriser les transactions sur des réseaux blockchain décentralisés. Elles fonctionnent indépendamment des systèmes bancaires traditionnels.

---

## 🔑 Caractéristiques clés

| Propriété | Détail |
|----------|--------|
| **Code dans LibreFolio** | `CRYPTO` |
| **Source des prix** | Négociation 24 h/24 et 7 j/7 sur les plateformes d'échange de cryptomonnaies (Binance, Coinbase, Kraken, etc.) |
| **Devise** | Généralement exprimée en USD, mais négociable sur de nombreuses paires fiat et crypto |
| **Dividendes** | Aucun pour la plupart ; les jetons proof-of-stake versent des récompenses de staking en nature, enregistrées comme [Récompenses](../transaction-types/reward.md) |
| **Volatilité** | Nettement plus élevée que celle des actifs traditionnels |
| **Fournisseurs typiques** | [CoinGecko](../../../user/assets/providers/coingecko.md) (prix via l'identifiant CoinGecko, nécessite la clé API de l'instance), Yahoo Finance (par ex., `BTC-USD`), ou prix saisis manuellement dans l'[Éditeur de données](../../../user/assets/detail/data-editor.md) |

---

## 📊 Concepts clés

### 🔐 Décentralisation

Contrairement aux actions ou aux obligations, les cryptomonnaies n'ont pas d'émetteur central. La valeur est déterminée uniquement par l'offre et la demande sur les plateformes d'échange mondiales.

### 📈 Capitalisation boursière

$$
\text{Capitalisation boursière} = \text{Prix actuel} \times \text{Offre en circulation}
$$

La capitalisation boursière est la principale mesure pour comparer les actifs crypto. Bitcoin représente généralement 40 à 60 % de la capitalisation boursière totale des cryptomonnaies.

### 🔄 Paires de négociation

Les actifs crypto se négocient par **paires** (par ex., BTC/USD, ETH/BTC). LibreFolio suit chaque cryptomonnaie comme un actif unique avec une devise de référence, en utilisant les [taux de change](../../../user/fx/index.md) pour la conversion.

### ⚡ Staking

Certaines cryptomonnaies proof-of-stake (PoS) permettent aux détenteurs de « staker » leurs jetons pour percevoir des récompenses — fonctionnellement similaires aux [intérêts](../asset-events/interest.md) des obligations, mais versées en nouveaux jetons plutôt qu'en espèces.

Dans LibreFolio, chaque paiement est une [**Récompense**](../transaction-types/reward.md) : il s'agit des jetons reçus, sans contrepartie en espèces, valorisés au jour de leur arrivée. Cette valeur constitue un revenu, et elle devient le coût des nouveaux jetons. Les importateurs Coinbase, Crypto.com, Bitvavo et CoinTracking enregistrent le staking de cette manière ; lorsque le fichier ne fournit aucune valeur, l'espace de travail groupé la renseigne à partir de l'historique des prix du jeton.

---

## ⚠️ Points d'attention

- **Forte volatilité** : des variations quotidiennes de 5 à 10 % sont courantes
- **Risque réglementaire** : les règles varient considérablement selon la juridiction et évoluent rapidement
- **Traitement fiscal** : de nombreux pays traitent les cryptomonnaies différemment des actifs traditionnels — voir [Fiscalité](../../fundamentals/taxation.md)
- **Marchés 24 h/24 et 7 j/7** : contrairement aux actions, les cryptomonnaies ne cessent jamais d'être négociées

---

## 🔗 Voir aussi

- 📈 **[Rendements et taux de croissance](../../fundamentals/returns.md)** — Mesurer la performance des cryptomonnaies
- 💰 **[Fiscalité](../../fundamentals/taxation.md)** — Considérations fiscales propres aux cryptomonnaies
- 📊 **[Volatilité](../../technical-analysis/risk-metrics/volatility.md)** — Mesurer le risque des actifs volatils
