# 💶 ![](../../../static/icons/transactions/deposit.png){: width="32" style="vertical-align: middle;" } Dépôt & Retrait ![](../../../static/icons/transactions/withdrawal.png){: width="32" style="vertical-align: middle;" }

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-deposit" alt="Formulaire de transaction — DEPOSIT">
</div>

Les **dépôts** et les **retraits** retracent les mouvements de trésorerie en entrée et en sortie d'un compte courtier. Ils n'impliquent aucun actif — seul le solde de trésorerie change.

---

## 🔑 Propriétés clés

| Propriété | Dépôt | Retrait |
|----------|---------|------------|
| **Code** | `DEPOSIT` | `WITHDRAWAL` |
| **Effet sur la trésorerie** | ⬆️ Augmente le solde | ⬇️ Diminue le solde |
| **Effet sur les actifs** | — | — |
| **Événement fiscal** | Non | Non |

---

## 💡 Pourquoi ils sont essentiels

Les dépôts et les retraits ne modifient pas la valeur de marché de votre portefeuille, mais ils sont essentiels pour la **mesure de la performance** :

- **Rendement pondéré par les flux (MWR)** : tient compte du moment et de l'ampleur des flux de trésorerie — directement affecté par les dépôts/retraits
- **Rendement pondéré par le temps (TWR)** : élimine l'effet des flux de trésorerie afin de mesurer la performance « pure » du portefeuille

Sans un suivi précis des dépôts/retraits, il est impossible de distinguer les rendements *générés* par le portefeuille des rendements *causés* par l'ajout ou le retrait de trésorerie.

Nuance liée à l'importation depuis un courtier : un export limité aux titres peut omettre les jambes de trésorerie du compte bancaire qui ont financé les opérations ou encaissé le produit des ventes. Dans ce cas, un plugin peut générer automatiquement les contreparties de trésorerie afin de maintenir la trésorerie courtier importée neutre : `DEPOSIT + BUY` pour un achat au comptant, ou `SELL + WITHDRAWAL` pour une vente/rachat. Crédit Agricole ne fonctionne plus de cette manière : son plugin importe un lot de rapports téléversés ensemble : l'export des titres (« Lista Movimenti Deposito Titoli ») et l'export du compte espèces (« Lista Movimenti Conto »). Chaque coupon, achat, rachat et échéance est importé une seule fois, associé à la trésorerie indiquée par l'export du compte espèces, de sorte qu'aucun `DEPOSIT` ni `WITHDRAWAL` d'équilibrage n'est généré pour les jambes appariées. Le solde d'ouverture de l'export Excel du compte espèces initialise la trésorerie, et une période sans export du compte espèces devient une correction de trésorerie proposée.

!!! tip "En savoir plus"

    Consultez **[📈 Rendements & taux de croissance](../../fundamentals/returns.md)** pour les formules et la méthodologie.

---

## 🔗 Voir aussi

- 📈 **[Rendements & taux de croissance](../../fundamentals/returns.md)** — calcul TWR vs MWR
- 🛒 **[Achat & vente](buy-sell.md)** — transactions qui utilisent la trésorerie déposée
