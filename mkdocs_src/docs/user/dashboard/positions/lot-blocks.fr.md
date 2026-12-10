# 🧩 Analyse des lots — les cinq blocs

## 💹 1. PRU / Prix de marché

Comment le prix se compare-t-il à ce que vous avez payé, et où en est chaque lot ?

**Indicateurs affichés**

- **Prix de marché** — en tirets lorsque LibreFolio l’estime à partir de votre dernière transaction → [Chaîne de prix de valorisation](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **PRU** — une ligne par courtier, et une ligne **Combinée** en tirets lorsque l’actif se trouve chez plusieurs → [Prix de revient unitaire (PRU)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bulles** — une par lot long, à son rendement total, parmi les marqueurs de vos transactions et paiements → [Analyse des lots FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)

**Comment le lire**

- **Abs / %** affiche les prix ou leur variation depuis le premier point ; **Auto / Depuis 0** définit le point de départ de l’axe.
- **La couleur de la bulle** est celle du courtier d’ouverture, sa **taille** la quantité du lot (**Abs**) ou sa valeur d’ouverture (**%**) ; une **bordure en tirets** signifie une valorisation au coût.
- **Un trou dans une ligne de PRU** correspond à un jour dont le PRU est inconnu : aucune moyenne erronée n’est tracée.
- **La ligne du prix de marché** couvre toute la période, y compris les jours sans lot ouvert : après que vous avez tout vendu, elle continue jusqu’à la date de fin.

## 🕒 2. Durée de vie et conservation des lots

Quand chaque lot était-il ouvert, et quel courtier le détenait ?

**Indicateurs affichés**

- **Barres** — une par lot, colorée selon le courtier qui le détient et aussi épaisse que la quantité détenue ; en violet en tirets pendant le transit, avec une voie par courtier après un transfert → [Moteur FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)

**Comment le lire**

- **Ouverts / Clôturés** ne conserve que les lots ouverts, que les lots clôturés, ou les deux.
- **Une barre plus fine** a perdu une partie de sa quantité, par exemple à cause d’une vente partielle.
- **Cliquez** sur une barre pour sélectionner son lot, **double-cliquez** dessus pour trouver sa ligne dans le tableau.
- **Les marqueurs sur une barre** sont les événements du lot : ▲ achat, ▼ vente, ◆ transfert, **+** ajustement entrant, **×** ajustement sortant et │ division. Survolez un marqueur, touchez-le ou atteignez-le au clavier pour voir ce qui s’est passé, la date, la quantité (masquée par ••• en mode confidentialité) et le courtier : un transfert entre vos courtiers indique **De** et **Vers**, un transfert avec un courtier hors du panneau ne nomme que le courtier que vous consultez, et un point où plusieurs événements tombent le même jour les liste tous. Cliquez ou double-cliquez sur un marqueur comme sur sa barre.

## 📋 3. Tableau des lots

Chaque lot avec ses chiffres, selon le filtre et la sélection du panneau.

**Indicateurs affichés**

- **Date d’ouverture**, **P&L total**, **Rendement total**, **Annualisé**, **Valeur actuelle**, **Quantité ouverte** et **Conservation**, avec une ligne **Totaux** → [Analyse des lots FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Revenus** lorsqu’un lot en a reçu, et **Frais**, **Impôts**, **P&L net** et **Rendement net** lorsqu’un lot supporte des coûts → [Coûts et indicateurs nets](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)

**Comment le lire**

- **Cliquez** sur une ligne pour la sélectionner, **double-cliquez** pour la retrouver dans la chronologie ; la couleur de la ligne est celle du courtier d’ouverture.
- **Le menu ⋮** propose **Voir le détail du lot**, **Aller au lot dans le Gantt**, **Aller à la transaction d’ouverture** et **Copier l’identifiant du lot** — une référence stable, pratique pour le support.
- **D’autres colonnes**, comme **Valeur d’ouverture**, attendent derrière l’icône en forme d’œil.
- **Récompenses** regroupées sur une ligne : lorsque deux lots ou plus chez un courtier ont été ouverts par des [Récompenses](../../../financial-theory/instruments/transaction-types/reward.md), ils s’affichent sur une seule ligne, **N récompenses**, avec la première et la dernière date et les sommes de leurs chiffres ; son rendement est la somme de leur P&L sur la somme de leur coût. Cliquez dessus pour l’ouvrir ou la fermer : ouverte, ses lots suivent un par un, juste en dessous, quel que soit le tri. Sa case à cocher sélectionne tous ses lots pour les graphiques, et affiche un état mixte lorsque seulement certains sont sélectionnés. Avec **Récompenses dans les lots**, seules les récompenses qui ont conservé un lot propre sont regroupées. Chaque lot ouvert par une Récompense, regroupé ou seul, affiche une étiquette **Récompense** à côté de sa date. Avec **Récompenses dans les lots**, un lot qui a intégré des récompenses indique combien sous sa date : cliquez pour les lister, chacune avec son jour, son étiquette et les unités que le lot a intégrées.

## 💰 4. Comparaison valeur / rendement

Que valent les lots sélectionnés, et qu’ont-ils rapporté depuis leur ouverture ? Si aucun n’est sélectionné, le graphique couvre tous les lots visibles.

**Indicateurs affichés**

- **Valeur** — **Valeur résiduelle**, **Produit des ventes** et **Revenus cumulés** empilés jusqu’à la **Valeur globale**, face à la **Valeur d’ouverture** → [Analyse des lots FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Rendement** — le résultat depuis l’ouverture, en montant (**Abs**) ou en pourcentage (**%**) : un **Rendement agrégé**, plus une ligne par lot lorsque vous en comparez plusieurs

**Comment le lire**

- **Valeur globale supérieure à la valeur d’ouverture** : les lots ont gagné, ventes et revenus compris.
- **Une ligne en tirets** dans **Valeur** signifie que la valeur actuelle d’un lot est estimée au coût : son actif n’a aucun prix — ni prix de marché, ni achat ou vente, ni transfert dont le coût fait office de prix jusqu’à la date de fin.
- **Un début plat** : jusqu’au premier prix de l’actif — prix de marché, achat ou vente, ou coût d’un transfert qui l’a fait entrer avant tout le reste —, un lot, par exemple celui que vous avez reçu par un ajustement, est valorisé à ce qu’il vous a coûté, sans gain ni perte. Un jour dont le prix n’a pas de taux de change est quant à lui exclu.

## 🧾 5. Détail du lot

Toute l’histoire d’un lot. Ouvrez-la avec **Voir le détail du lot** (⋮) ou en cliquant sur sa cellule **Conservation**.

**Indicateurs affichés**

- **Résumé** — valeur d’ouverture et valeur actuelle, produit, **P&L FIFO**, **P&L total**, **Rendement total**, et **Rendement en trésorerie** lorsque le lot a reçu des revenus → [Analyse des lots FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Décomposition nette** — le P&L total moins les frais et impôts alloués au lot → [Coûts et indicateurs nets](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)
- **Conservation actuelle** et **Historique** — où se trouve le lot maintenant, et chaque événement depuis son ouverture. Un transfert entre deux de vos courtiers s’affiche sur deux lignes, *A → En transit* et *En transit → B*, même lorsque les unités partent et arrivent le même jour

**Comment le lire**

- **Les quantités correspondent à la position complète du courtier**, comme l’indique l’icône ⓘ à côté.
- **Un transfert avec un courtier hors du panneau** compte comme des unités entrantes ou sortantes. Les unités reçues ouvrent un nouveau lot le jour de leur arrivée, au coût que porte le transfert. Les unités envoyées clôturent leurs lots le jour de leur départ, au prix de marché de ce jour, de sorte que le gain réalisé chez ce courtier est comptabilisé ici comme réalisé. L’Historique du lot étiquette ces mouvements **TRANSFERT+** et **TRANSFERT-**, et les graphiques les marquent comme des transferts — ◆ sur Durée de vie et conservation des lots, **Transfert entrant** et **Transfert sortant** sur les marqueurs de PRU / Prix de marché — sans nommer l’autre courtier. Pour suivre les lots d’origine tout au long du mouvement, ouvrez le panneau avec les deux courtiers (aucun filtre de courtier sur le Tableau de bord). Un transfert encore en route au dernier jour du panneau affiche ses unités comme en transit.
- **Aller à la transaction** ouvre la transaction de la ligne d’Historique que vous avez choisie — par défaut, celle d’ouverture.

??? warning "⚠️ Lorsque le panneau vous avertit"

    - **Une bannière repliée** liste ce qui manque — un taux, un prix, un coût d’achat — avec une puce par lot concerné qui mène à sa bulle. Corrigez les données manquantes comme pour la [bannière de qualité des données](../index.md#data-quality-banner) : pour un taux de change, la bannière du panneau propose les mêmes boutons que celle du Tableau de bord — **Ajouter la paire** lorsque la paire n’est pas configurée, **Synchroniser les taux** lorsque ses taux manquent ou sont obsolètes — et le panneau, ainsi que le Tableau de bord, se mettent à jour une fois les taux disponibles. Chaque méthode a sa propre bannière : avec des lots dans deux devises, un taux peut manquer dans une méthode et pas dans l’autre. La bannière repliée liste aussi les revenus et coûts qu’aucun lot n’a pu prendre — un dividende versé après la vente de tous les lots, par exemple —, chacun avec son propre montant et sa date.
    - **Un message rouge** signifie que les quantités ou les transferts de certaines transactions de l’actif ne s’additionnent pas, ses lots ne peuvent donc pas être reconstruits. Il liste chaque transaction à corriger avec son jour, son courtier, ce qui ne va pas et un bouton **Aller à la transaction**. Pendant ce temps, le panneau masque les lots, leur chronologie et la comparaison, et le premier graphique ne conserve que ses lignes de **PRU** et le **Prix de marché**. Corrigez ces transactions et les lots réapparaissent.
    - **Valorisé au coût** : les jours précédant le premier prix de l’actif — aucun prix de marché, aucun achat ou vente, aucun transfert dont le coût fait office de prix —, ses lots sont valorisés à ce qu’ils ont coûté, sans gain ni perte de marché, et la bannière nomme ces jours. Sans aucun prix jusqu’à la date de fin, la bulle du lot a une bordure en tirets.
