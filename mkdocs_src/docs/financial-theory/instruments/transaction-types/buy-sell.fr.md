# ![](../../../static/icons/transactions/buy.png){: width="32" style="vertical-align: middle;" } Achat & Vente ![](../../../static/icons/transactions/sell.png){: width="32" style="vertical-align: middle;" }

<div class="lf-screenshot-carousel" data-carousel="buy-sell" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> ACHAT' alt="Achat">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> VENTE' alt="Vente">
</div>

Les deux types de transactions les plus fondamentaux : **l'achat** augmente vos positions et diminue la trésorerie ; **la vente** fait l'inverse et réalise un gain ou une perte.

---

## 🔑 Propriétés clés

| Propriété | Achat | Vente |
|----------|-----|------|
| **Code** | `BUY` | `SELL` |
| **Effet sur la trésorerie** | ⬇️ Diminue | ⬆️ Augmente |
| **Effet sur l'actif** | ⬆️ Augmente les positions | ⬇️ Diminue les positions |
| **Événement fiscal** | Non | Oui (réalise un gain/une perte) |

---

## 📊 Fonctionnement

### 🛒 Achat

Lorsque vous achetez un actif, un **lot** est créé avec :

- **Date** : le moment où l'achat a eu lieu
- **Quantité** : nombre d'actions/parts achetées
- **Prix unitaire** : le prix du lot, le montant de la transaction divisé par sa quantité (les frais ne sont pas inclus)

Un BUY n'enregistre qu'une **quantité** et un **montant** ; le prix unitaire n'est qu'une façon pratique de saisir le montant. Les deux suivent une seule convention, celle de la cotation du marché :

$$
\text{amount} = \frac{\text{quantity}}{\text{quote base quantity}} \times \text{unit price}
$$

Une obligation cotée en pourcentage du nominal (par 100) n'est donc pas simplement `quantity × unit_price`. La valeur calculée est arrondie selon la règle du pair le plus proche (arrondi bancaire), à la précision de la colonne qui la stocke (6 décimales pour le montant, 12 pour le prix).

Les **frais** ne font pas partie de l'achat ni du lot. Une commission est une transaction `FEE` distincte : vous pouvez la lier à la transaction, sinon LibreFolio l'apparie (transactions du même jour, puis transactions de la veille, puis positions, sinon elle reste non rattachée). Le moteur FIFO l'alloue ensuite aux lots en tant que *frais alloués*, indiqués séparément du prix du lot.

### 💰 Vente

Lors d'une vente, LibreFolio apparie la vente aux lots existants selon le **FIFO** (First In, First Out) pour déterminer :

$$
\text{Realized P}\&\text{L} = Q_{matched} \times (P_{sell} - P_{buy})
$$

Les frais ne sont **pas** soustraits dans ce chiffre : ils sont alloués aux lots et indiqués séparément. Pour une position courte, le signe est inversé, et lorsque les devises d'achat et de vente diffèrent, le P&L réalisé n'est pas calculé (il est vide).

<div id="fifo-matching"></div>

!!! info "Appariement FIFO"

    LibreFolio calcule l'appariement des lots **à l'exécution** — il n'est pas persisté dans la base de données. Cela permet des analyses de scénarios flexibles et une prise en charge future éventuelle d'autres méthodes d'appariement (LIFO, identification spécifique).

---

## 🔗 Voir aussi

- 📊 **[Prix de revient unitaire (PRU)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Coût moyen par unité sur plusieurs achats
- 🔬 **[Analyse des lots FIFO](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)** — Exploration lot par lot de l'appariement FIFO présenté ci-dessus
- 💰 **[Fiscalité](../../fundamentals/taxation.md)** — Plus-values, méthodes d'appariement, report des pertes
- 📈 **[Rendements](../../fundamentals/returns.md)** — Mesure de la performance des investissements
