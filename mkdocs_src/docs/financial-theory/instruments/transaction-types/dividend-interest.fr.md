# ![](../../../static/icons/transactions/dividend.png){: width="32" style="vertical-align: middle;" } Dividendes et intérêts ![](../../../static/icons/transactions/interest.png){: width="32" style="vertical-align: middle;" }

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-dividend" alt="Formulaire de transaction — DIVIDEND">
</div>

Les **dividendes** et les **intérêts** représentent le rendement généré par les actifs de votre portefeuille. Il s’agit de paiements en espèces reçus sans vendre l’actif sous-jacent.

---

## 🔑 Propriétés clés

| Propriété | Dividende | Intérêt |
|----------|----------|----------|
| **Code** | `DIVIDEND` | `INTEREST` |
| **Effet sur la trésorerie** | ⬆️ Augmente le solde | ⬆️ Augmente le solde |
| **Effet sur l’actif** | — (quantité inchangée) | — (principal inchangé) |
| **Événement fiscal** | Oui (revenu imposable) | Oui (revenu imposable) |

---

## 💡 Quand les utiliser

Utilisez ces transactions lorsque des liquidités arrivent sur votre compte de courtage en tant que rendement d’un actif :

- **Dividende** : Revenus d’actions (actions, ETF distribuants).
- **Intérêts** : Revenus d’instruments à revenu fixe (obligations, comptes d’épargne, prêts P2P, financement participatif).

*Ne les utilisez pas pour le remboursement du principal (par exemple, le règlement à l’échéance d’une obligation).* Un rendement versé en **unités d’un actif** plutôt qu’en espèces (staking, airdrop) est une [Récompense](reward.md).

---

## 💰 Les dividendes en détail

### Événement vs transaction

| Concept | Événement de dividende | Transaction de dividende |
|---------|---------------|---------------------|
| **Portée** | Globale — affecte le prix de l’actif | Personnelle — affecte votre portefeuille |
| **Exemple** | « Apple a déclaré 0,25 $ par action » | « J’ai reçu 12,50 $ de mes 50 actions » |
| **Enregistré par** | Fournisseur ou saisie manuelle (éditeur de données) | Rapport de courtier (import BRIM) |
| **Impact sur le graphique** | Marqueur triangulaire (▲) sur le graphique des prix | Non visible sur le graphique |

### Montant du dividende

Le montant reçu dépend du nombre d’actions détenues à la **date d’enregistrement** :

$$
\text{Dividende reçu} = \text{Actions détenues} \times \text{Dividende par action}
$$

### Retenue à la source

De nombreuses juridictions appliquent une **retenue à la source** sur les dividendes — en particulier pour les actions étrangères. L’impôt est prélevé à la source :

$$
\text{Dividende net} = \text{Dividende brut} \times (1 - \tau_{retenue})
$$

Le montant retenu est généralement enregistré comme une transaction `TAX` distincte dans LibreFolio, ce qui permet de garder le dividende brut et la déduction d’impôt distincts à des fins de déclaration.

---

## 📈 Sources d’intérêts

| Source | Description | Fréquence |
|--------|-------------|-----------|
| **Coupons obligataires** | Paiements à taux fixe ou variable | Semestriel / Annuel |
| **Intérêts d’épargne** | Intérêts sur les dépôts en liquidités | Mensuel / Trimestriel |
| **Paiements de prêts P2P** | Part d’intérêts des remboursements de prêt | Mensuel |
| **Rendements du financement participatif** | Rendements à taux fixe sur les projets | Variable |

!!! tip "Théorie et formules"

    Pour les mathématiques du calcul des intérêts courus (intérêts simples ou composés, conventions de décompte des jours, indicateurs de rendement), voir :

    - **[📈 Événements liés aux intérêts](../asset-events/interest.md)** — Mécanismes d’accumulation et impact sur le prix
    - **[📅 Conventions de décompte des jours](../../fundamentals/day-count.md)** — Comment les périodes d’intérêt sont calculées

---

## 🔗 Voir aussi

- 💰 **[Événements liés aux dividendes](../asset-events/dividend.md)** — Comment les dividendes affectent le prix des actifs
- 📈 **[Événements liés aux intérêts](../asset-events/interest.md)** — Mécanismes d’accumulation et de coupons
- 🔬 **[Analyse des lots FIFO](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/income-allocation.md#income-allocation-across-lots)** — Comment les revenus sont répartis au prorata entre les lots ouverts
- 💰 **[Fiscalité](../../fundamentals/taxation.md)** — Traitement fiscal du rendement
- 🏛️ **[Obligations](../asset-types/bonds.md)** — Le principal actif productif d’intérêts
- 📈 **[Actions](../asset-types/stocks.md)** — La principale classe d’actifs versant des dividendes
