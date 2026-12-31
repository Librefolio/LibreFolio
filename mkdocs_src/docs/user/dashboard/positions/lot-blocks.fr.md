# 🧩 Analyse des lots — les cinq blocs

Le panneau [Analyse des lots](lots.md) présente les lots d'une position en cinq blocs. Ils partagent une même
sélection et un même filtre **Ouverts / Fermés**.

---

## 💹 1. PRU / Prix de marché

Comment le prix se compare-t-il à ce que vous avez payé, et où se situe chaque lot ?

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Le graphique PRU / Prix de marché : la ligne du prix de marché, une ligne de PRU par courtier avec la ligne Combiné en pointillés, et une bulle par lot parmi les marqueurs des transactions" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Prix de marché** : en pointillés lorsque LibreFolio l'estime à partir de votre dernière transaction →
  [Chaîne de prix de valorisation](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **PRU** : une ligne de PRU par courtier, et une ligne **Combiné** en pointillés lorsque l'actif est détenu chez
  plusieurs courtiers →
  [Prix de revient unitaire (PRU)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bulles** : une par lot long, positionnée à son rendement total, parmi les marqueurs de vos transactions et paiements

**Comment le lire**

- **Abs / %** affiche les prix ou leur variation par rapport au premier point ; **Auto / Depuis 0** définit où commence
  l'axe.
- **La couleur des bulles** correspond au courtier d'ouverture ; leur **taille** est la quantité du lot (**Abs**) ou sa
  valeur d'ouverture (**%**). Une **bordure en pointillés** signifie une valorisation au coût.
- **Une interruption dans une ligne de PRU** correspond à un jour dont le PRU est inconnu : aucune moyenne erronée
  n'est tracée.
- **La ligne du prix de marché** couvre toute la période : après que vous avez tout vendu, elle se poursuit jusqu'à la
  date de fin.

## 🕒 2. Vie du lot et conservation

Sur quelle période chaque lot était-il ouvert, et quel courtier le détenait ? Une **barre** par lot, colorée selon le
courtier qui le détient et dont l'épaisseur correspond à la quantité détenue. Elle est bleue en pointillés
lorsqu'elle est en transit, avec une voie par courtier après un transfert.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="Le graphique Vie du lot et conservation : une barre horizontale par lot, de l'ouverture à la clôture, colorée selon le courtier qui le détient" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Ouverts / Fermés** affiche uniquement les lots ouverts, uniquement les lots clôturés, ou les deux.
- **Une barre plus fine** indique qu'une partie de sa quantité a été perdue, par exemple lors d'une vente partielle.
- **Cliquez** sur une barre pour sélectionner son lot, **double-cliquez** dessus pour retrouver sa ligne dans le
  tableau.

Les **marqueurs sur une barre** sont les événements du lot : ▲ achat, ▼ vente, ◆ transfert, **+** ajustement entrant,
**×** ajustement sortant et │ division. Survolez, touchez ou mettez le focus sur un marqueur pour voir ce qui s'est
passé, la date, la quantité et le courtier.

??? info "Transferts et événements du même jour sur les marqueurs"

    Un transfert entre vos courtiers affiche **Depuis** et **Vers**. Un transfert avec un courtier hors du panneau
    n'indique que le courtier que vous consultez. Un point où plusieurs événements ont lieu le même jour les liste tous.

## 📋 3. Tableau des lots

Chaque lot avec ses chiffres, selon le filtre et la sélection du panneau.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Le tableau unifié des lots : une ligne par lot, ouverts et clôturés, avec son courtier, ses dates, sa quantité, ses valeurs et ses rendements" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Date d'ouverture**, **P&L total**, **Rendement total**, **Annualisé**, **Valeur actuelle**, **Quantité ouverte** et
  **Conservation**, avec une ligne **Totaux** →
  [Analyse des lots FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Revenus** lorsqu'un lot en a perçu, et **Frais**, **Taxes**, **P&L net** et **Rendement net** lorsqu'un lot
  supporte des coûts →
  [Coûts et métriques nettes](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)
- D'autres colonnes, comme la **Valeur d'ouverture**, se cachent derrière l'icône en forme d'œil.

**Cliquez** sur une ligne pour la sélectionner, **double-cliquez** pour la retrouver dans la chronologie ; la couleur
de la ligne est celle du courtier d'ouverture. Le menu **⋮** propose **Voir le détail du lot**, **Aller au lot dans le
Gantt**, **Aller à la transaction d'ouverture** et **Copier l'identifiant du lot**, une référence stable pratique pour
le support.

??? info "🎁 Récompenses regroupées sur une seule ligne"

    Lorsque deux lots ou plus chez un courtier ont été ouverts par des
    [Récompenses](../../../financial-theory/instruments/transaction-types/reward.md), ils apparaissent sur une seule
    ligne, **N récompenses**, avec la première et la dernière date et les sommes de leurs chiffres.

    - Cliquez sur la ligne pour la déplier : ses lots s'affichent un par un, juste en dessous.
    - Sa case à cocher sélectionne tous ses lots et affiche un état mixte lorsque seuls certains sont sélectionnés.
    - Chaque lot ouvert par une Récompense affiche une étiquette **Récompense** à côté de sa date.
    - Avec **Récompenses dans les lots**, un lot ayant reçu des récompenses indique combien il en a reçu sous sa date :
      cliquez pour les lister.

## 💰 4. Comparaison valeur / rendement

Combien valent les lots sélectionnés, et combien ont-ils rapporté depuis l'ouverture ? Si aucun n'est sélectionné, le
graphique couvre tous les lots visibles.

<div class="lf-screenshot-carousel" data-carousel="carousel-lot-comparison" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Valeur" alt="Le graphique Comparaison valeur / rendement en mode Valeur : valeur résiduelle, produit de la vente et revenus cumulés empilés jusqu'à la valeur globale, face à la valeur d'ouverture">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Rendement" alt="Le graphique Comparaison valeur / rendement en mode Rendement : le rendement total de chaque lot en pourcentage depuis l'ouverture">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-net-line" data-title="➖ Net" alt="Le graphique Comparaison valeur / rendement en mode Rendement pour un prêt qui verse des intérêts imposés : le rendement agrégé et, en dessous, la ligne Net en tirets avec ce qui reste après l'impôt">
</div>

- **Valeur** : **Valeur résiduelle**, **Produit des ventes** et **Revenus cumulés** empilés jusqu'à la
  **Valeur globale**, face à la **Valeur d'ouverture**.
- **Rendement** : le résultat depuis l'ouverture, en montant (**Abs**) ou en pourcentage (**%**) : un
  **Rendement agrégé**, plus une ligne par lot lorsque vous en comparez plusieurs.
- **Net**, une ligne en tirets dans les deux vues : ce qui reste après les frais et les taxes. Elle n'apparaît que si les
  lots en supportent ; survolez-la pour lire combien ils ont pris.

!!! example "Valeur globale"

    Un lot ouvert à 1 000 €. Vous en avez vendu la moitié pour 600 €, reçu 30 € de dividendes, et le reste vaut
    550 €. Sa **Valeur globale** est de 1 180 € : le lot a gagné 180 €.

??? info "Lignes en tirets, interruptions et débuts plats"

    - **Une ligne en tirets** dans **Valeur**, en dehors de **Net**, signifie que la valeur actuelle d'un lot est estimée
      au coût : son actif n'a aucun prix. La ligne **Net** est alors en points.
    - **Une interruption de la ligne Net** : des frais, une taxe ou un revenu de ces jours n'ont pas de taux de change, donc
      ce qui reste n'est pas connu.
    - **Un début plat** : jusqu'au premier prix de l'actif (prix de marché, achat ou vente, ou le coût d'un transfert
      qui l'a fait entrer), un lot est valorisé à ce qu'il vous a coûté. Un jour dont le prix n'a pas de taux de
      change est ignoré.

## 🧾 5. Détail du lot

Toute l'histoire d'un lot. Ouvrez cette fenêtre avec **Voir le détail du lot** (⋮) ou en cliquant sur sa cellule
**Conservation**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="La fenêtre Détail du lot d'un achat : son résumé — sens, quantités, prix et valeur d'ouverture, valeur actuelle, produit de la vente, revenus, P&L de marché, P&L FIFO, P&L total et rendement" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Résumé** : valeur d'ouverture et valeur actuelle, produit de la vente, **P&L de marché**, **P&L FIFO**
  (**P&L LIFO** en [LIFO](lots.md)), **P&L total** et **Rendement total** ; **Revenus de l'actif** et
  **Rendement des revenus** lorsqu'un lot a perçu des revenus.
- **Décomposition nette** : le P&L total moins les frais et impôts alloués au lot.
- **Conservation actuelle** et **Historique** : où se trouve le lot maintenant, et chaque événement depuis son
  ouverture. Un transfert entre deux de vos courtiers apparaît sur deux lignes, *A → En transit* et
  *En transit → B*.

**Aller à la transaction** ouvre la transaction de la ligne d'Historique que vous avez choisie, par défaut celle
d'ouverture. Les quantités correspondent aux positions complètes chez le courtier, comme l'indique le ⓘ à côté.

??? info "Un transfert avec un courtier hors du panneau"

    Il est comptabilisé comme des unités entrantes ou sortantes. Les unités reçues ouvrent un nouveau lot le jour de
    leur arrivée, au coût que porte le transfert. Les unités envoyées clôturent leurs lots le jour de leur départ, au
    prix de marché de ce jour, de sorte que le gain obtenu est considéré comme réalisé ici.

    L'Historique identifie ces mouvements par **TRANSFERT+** et **TRANSFERT-**. Pour suivre les lots d'origine tout au
    long du mouvement, ouvrez le panneau avec les deux courtiers (aucun filtre de courtier sur le tableau de bord).

---

## 🔗 Voir aussi

- 🔬 **[Analyse des lots](lots.md)** — ouvrir le panneau, FIFO ou LIFO, les avertissements
