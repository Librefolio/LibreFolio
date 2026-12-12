# ![](../../../static/icons/transactions/fee.png){: width="32" style="vertical-align: middle;" } Frais & impôts ![](../../../static/icons/transactions/tax.png){: width="32" style="vertical-align: middle;" }

<div class="lf-screenshot-carousel" data-carousel="fee-tax" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal-fee" data-title='<img src="/LibreFolio/static/icons/transactions/fee.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FEE' alt="Frais">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-tax" data-title='<img src="/LibreFolio/static/icons/transactions/tax.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TAX' alt="Impôt">
</div>

Les **frais** et les **impôts** représentent des coûts qui réduisent la valeur de votre portefeuille. Ce sont des types de transactions distincts pour différencier les frais facturés par le courtier des obligations imposées par le gouvernement.

---

## 🔑 Propriétés Clés

| Propriété | Frais | Impôt |
|----------|-----|-----|
| **Code** | `FEE` | `TAX` |
| **Effet sur le cash** | ⬇️ Diminue le solde | ⬇️ Diminue le solde |
| **Effet sur l'actif** | — | — |
| **Exemples** | Commission, frais de garde, spread | Impôt sur les plus-values, retenue à la source, droit de timbre |

---

## 📊 Types de Frais

| Type de frais | Description | Fréquence |
|----------|-------------|-----------|
| **Commission de trading** | Coût par transaction facturé par le courtier | Par transaction |
| **Frais de garde** | Frais de tenue de compte | Mensuel/Trimestriel |
| **Spread** | Différence entre le prix d'achat et le prix de vente | Implicite par transaction |
| **Frais de conversion de devise** | Coût du change de devises | Par conversion |
| **Frais de gestion (TER)** | Frais annuels d'un ETF/Fonds | Déduit du NAV |

---

## 💰 Types d'impôts

| Type d'impôt | Description | Moment du prélèvement |
|----------|-------------|-------------|
| **Impôt sur les plus-values** | Impôt sur le profit réalisé lors d'une vente | À la vente |
| **Retenue à la source** | Impôt déduit à la source (dividendes, intérêts) | Au paiement |
| **Droit de timbre** | Impôt sur les transactions (ex. : stamp duty au Royaume-Uni) | À l'achat |
| **Taxe sur les transactions financières** | Impôt sur les transactions (ex. : taxe Tobin en Italie) | À la transaction |

---

## 📐 Impact sur les Rendements

Les frais et les impôts réduisent directement votre rendement net. La relation entre la performance brute et nette est la suivante :

$$
R_{net} = R_{gross} - \frac{\text{Fees} + \text{Taxes}}{V_{start}}
$$

Où :

- $R_{gross}$ = rendement avant frais (ce que le marché vous a donné)
- $R_{net}$ = rendement après frais (ce que vous conservez réellement)
- $V_{start}$ = valeur du portefeuille au début de la période

!!! note "Comment LibreFolio attribue les frais et impôts"

    Un `FEE` / `TAX` **lié à un actif** est alloué aux lots spécifiques auxquels il se rapporte et détermine le
    **P&L net / rendement net** de ce lot (voir
    [Analyse des Lots FIFO → Coûts & Métriques Nettes](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)).
    Un coût **sans actif** (`asset_id = null`, par ex. des frais de plateforme fixes) est au niveau du portefeuille
    et est géré par le Portfolio Engine à la place — il n'atterrit jamais sur un seul lot.

### 📉 Effet composé des frais

Sur de longues périodes de détention, même de petits frais récurrents érodent considérablement les rendements en raison de l'effet d'érosion des intérêts composés (**compounding drag**) :

$$
V_{final} = V_0 \times (1 + r - f)^n
$$

Où :

- $V_0$ = investissement initial
- $r$ = taux de rendement annuel brut (ex. : 0,07 pour 7 %)
- $f$ = taux de frais annuel (ex. : 0,01 pour 1 %)
- $n$ = nombre d'années

!!! example "Le frein de 1 % sur 30 ans"

    Avec 10 000 $ investis à un rendement brut de 7 % :

    - **Sans frais** : 10 000 $ × $(1.07)^{30}$ = **76 123 $**
    - **Avec 1 % de frais** : 10 000 $ × $(1.06)^{30}$ = **57 435 $**

    Les frais annuels de 1 % vous coûtent **18 688 $** — soit une réduction de 26 % de la valeur finale.

---

## 🔗 Liens connexes

- 📈 **[Rendements & Taux de croissance](../../fundamentals/returns.md)** — Comment les rendements sont mesurés (brut vs net)
- 💰 **[Fiscalité](../../fundamentals/taxation.md)** — Théorie fiscale complète et efficacité fiscale
- 🛒 **[Achat & Vente](buy-sell.md)** — Commissions de trading liées aux transactions
- 💱 **[Conversion FX](fx-conversion.md)** — Spreads FX cachés comme frais implicites
