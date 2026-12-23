# 📋 Positions — ce que vous détenez {: #holdings }

Que détenez-vous à la date de fin, et comment se porte chaque position ? Le **Portefeuille** liste une ligne par actif et par courtier,
la plus grande valeur en premier.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-holdings-table" alt="L'onglet Positions du Portefeuille, vue tableau : une ligne par actif et par courtier avec ses colonnes valeur, poids, P&L et rendement" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

En bas, en italique, figurent les positions que vous avez **soldées au cours de la période**. Elles n'ont ni valeur, ni poids, ni
rendement, mais vous pouvez les cocher pour tracer leur courbe dans le [graphique](return-chart.md), et elles disposent des actions de ligne habituelles.

---

## 📊 Colonnes

| Colonne | Ce qu'elle affiche |
|:---|:---|
| **Actif** | L'actif, avec l'icône de son type |
| **Δ1** / **Δ1%** | Variation du jour du P&L latent à la quantité du jour, en montant et en % de la valeur de la veille |
| **P&L latent** / **P&L %** | Valeur actuelle moins ce qu'a coûté la position ouverte, en montant et en % de ce coût → [Valeur comptable](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualisé** | Rendement composé annuel depuis la première transaction, revenus et frais inclus → [Rendement annualisé net](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | Les dividendes et intérêts de la dernière année par unité, rapportés à son prix moyen → [Rendement sur coût](#yield-on-cost-yoc) |
| **Valeur** / **Poids** | Ce que vaut la position, et sa part dans votre valeur nette, liquidités incluses |
| **Qté** | Actions, parts ou cryptomonnaies détenues |
| **Prix** *(masqué)* | Le prix unitaire utilisé : le prix de marché, ou le prix de votre dernier achat ou de votre dernière vente en l'absence de cotation → [Résolution du prix](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **PRU** *(masqué)* | Prix d'achat moyen par unité, chaque achat au taux de change de sa propre date → [Prix de revient unitaire (PRU)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Lot ouvert le plus ancien** *(masqué)* | Date d'ouverture du lot le plus ancien encore ouvert chez ce courtier ; une division d'actions conserve les dates |
| **Courtiers** | Le courtier qui détient la position |

## 👁️ Comment le lire

- **Le poids inclut les liquidités**, donc la somme des lignes est inférieure à 100 % lorsque vous détenez des liquidités. Il affiche `—` quand votre valeur nette
  est nulle ou négative.
- **Le PRU conserve le taux de change de chaque achat**, tandis que la Valeur utilise celui de la date de fin : le P&L latent intègre
  l'évolution du taux depuis.
- **Δ1 compare deux prix à deux taux de change** : le prix du jour au taux du jour, comparé au dernier prix de marché connu jusqu'à
  la veille, au taux de la veille.
- **Dans la Carte**, les tuiles sont regroupées par courtier et par type d'actif (par type d'actif uniquement dans [Global](index.md#global-or-broker)) ; la taille représente la valeur, la couleur le P&L %. Faites défiler pour zoomer,
  glissez pour déplacer, et **Réinitialiser le zoom** (↺) réaffiche l'ensemble.

!!! note "Comptes imposables au Canada"

    Le tableau des positions affiche le coût de chaque position par courtier. Si vous détenez le même placement chez deux courtiers, consultez cet [exemple canadien de prix de base rajusté regroupé](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/) (en anglais).

!!! example "Δ1 d'un fonds coté en dollars"

    Un fonds coté en USD n'a pas bougé aujourd'hui, mais le dollar a gagné 1 % face à l'euro. Dans un portefeuille en euros, son Δ1% est
    de +1 % : seul le taux de change a bougé.

??? info "➖ Cellules vides — quand une valeur manque"

    - **`—` dans le P&L latent, le P&L % ou le PRU** : une partie de ce que vous avez payé est inconnue (un taux de change manquant à une
      date d'achat, ou un transfert ou un ajustement sans coût de base), ou le taux de change de la date de fin est manquant.
      La [bannière de qualité des données](../index.md#data-quality-banner) indique ce qu'il faut corriger.
    - **`—` dans Prix, avec un P&L latent de `0`** : l'actif n'a aucun prix, comme lorsque vous l'avez reçu via
      un ajustement ou un transfert ; sa Valeur correspond donc à ce qu'il vous a coûté.
    - **Δ1** et **Δ1%** nécessitent un prix de marché aujourd'hui et un prix daté d'hier ou d'une date antérieure : le premier jour de votre portefeuille, ils
      restent vides. **Annualisé** nécessite une position assez ancienne pour qu'un taux annuel ait un sens.

---

## 💸 Rendement sur coût (YOC) {: #yield-on-cost-yoc }

Combien chaque unité vous rapporte-t-elle, par rapport à ce qu'elle a coûté ? Le **YOC** compare les dividendes et intérêts reçus par
unité au cours des **365 derniers jours** à son prix d'achat moyen.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-yoc" alt="Le tableau du Portefeuille avec la colonne YOC à côté de Valeur : un rendement pour les positions qui ont versé des revenus au cours des 365 derniers jours, un tiret pour les autres" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "Un rendement sur coût de 5 %"

    Vous avez acheté des actions à un prix moyen de 20,00 €. Au cours de la dernière année, chaque action a versé 1,00 € de dividendes : le YOC est de 5 %,
    quel que soit le prix aujourd'hui.

- **Une seule valeur par actif et par courtier**, sur l'année qui se termine à la date de fin : déplacer la date de début ne la change
  pas.
- **Brut, et non net d'impôt** : les transactions distinctes d'impôt et de frais ne sont pas déduites.
- **Survolez une valeur** pour voir le revenu par unité, la période et les taux de change utilisés, chaque paiement au taux de sa propre
  date.
- **Survolez le titre YOC** (sur un téléphone, appuyez longuement dessus) pour voir ce qu'il mesure ; **Guide ↗** ouvre la page théorique.
- **`0.00%`** signifie un revenu enregistré à zéro, ou des corrections qui l'annulent ; un simple **`-`** signifie aucun revenu au
  cours de la dernière année.

🔗 **Théorie** : [Rendement sur coût](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md)
— les règles exactes, et en quoi le YOC diffère du rendement des dividendes ou du CAGR

??? info "🚦 Un tiret avec une icône ⓘ — quand le YOC n'est pas disponible"

    LibreFolio n'affiche pas de YOC partiel. Survolez l'icône ⓘ ambre pour en connaître la raison :

    - moins d'un an d'historique chez ce courtier et encore aucun revenu ;
    - un paiement sans unités détenues la veille ;
    - un historique d'achats, de ventes, de transferts ou de divisions qui ne concorde pas ;
    - un taux de change manquant, ou un prix moyen inconnu ;
    - des corrections au cours de la dernière année (anciennes lignes négatives de dividendes ou d'intérêts) supérieures au revenu lui-même.

    Une fois cela corrigé, le YOC est recalculé.

---

## 🔗 Voir aussi

- 📉 **[Rendement des positions](return-chart.md)** — le graphique sous le tableau
- 📈 **[Période](period.md)** — ce que chaque position a rapporté sur la période
