# 📊 Tableau de bord

Le tableau de bord est le **centre de commande de votre portefeuille** : un seul écran qui vous dit ce que vaut votre
portefeuille, comment il se comporte et où votre argent est alloué.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Le haut du tableau de bord : les préréglages de période et les dates, les filtres de devise et de courtier, export IA et Actualiser, les onglets, puis les cartes P&L période, Rendements et Valeur nette, ainsi que les Soldes de trésorerie" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗂️ Disposition en onglets

1. **Vue d'ensemble** (par défaut) — les chiffres et les graphiques de l'ensemble du portefeuille, ci-dessous.
2. **[Positions](positions/index.md)** — les positions ouvertes, les pondérations et les lots (FIFO) derrière chacune.
3. **[Allocation](allocation.md)** — où une partie de votre portefeuille est exposée : filtres par classe, actif et catégorie d'exposition, un
   graphique ou une carte, un tableau et une matrice classe par dimension.
4. **[Risque](#risk-tab)** — le panneau **Risque du portefeuille**.
5. **[Transactions](#transactions-tab)** — les opérations de la période et des courtiers sélectionnés.

---

## 📈 Onglet Vue d'ensemble

| Section | Description |
|---------|-------------|
| **[Cartes KPI](kpi-cards.md)** | Valeur nette, P&L période et métriques de rendement. |
| **Soldes de trésorerie** | Soldes liquides par devise chez les courtiers du périmètre. |
| **[Graphique de croissance](charts/growth.md)** | La valeur du portefeuille dans le temps en trois vues : valeurs absolues (Abs), taux de rendement (%) et l'argent réellement gagné (P&L). |
| **[Panneau d'allocation](charts/allocation-panel.md)** | Ce dont le portefeuille est composé, par Type, Secteur, Zone ou Actif, aujourd'hui et dans le temps. |
| **[Calendrier des coupons](coupon-calendar.md)** | Quand vos obligations paient, combien, et ce qui a été encaissé. Seulement quand vous détenez des obligations. |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="La vue d'ensemble du tableau de bord : les cartes KPI et les Soldes de trésorerie en haut, puis le graphique de croissance du portefeuille en vue Abs à côté du donut d'allocation d'actifs par type" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🪙 Soldes de trésorerie

Le panneau **Soldes de trésorerie** additionne votre trésorerie par devise : des USD chez un courtier et des EUR chez un
autre s'affichent côte à côte. Avec le filtre de courtier activé, il ne compte que la trésorerie des courtiers
sélectionnés.

---

## 🛡️ Onglet Risque {: #risk-tab }

Le panneau **Risque du portefeuille** répond à cinq questions : **Quel mal cela peut-il faire ?**, **Comment
évolue-t-il ?**, **Suis-je aussi diversifié que je le crois ?**, **Suis-je payé pour ce risque ?** et **Que se passe-t-il si… ?**
Voir [Onglet Risque](risk/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Le bloc À quel point cela peut-il faire mal ? : les cartes Une mauvaise journée, Trente mauvaises journées et La pire chute, chacune avec son montant, et leurs lignes de détail (la pire journée et sa date, les pires 30 jours et leur date, les dates de la pire chute et sa durée, la remontée nécessaire, le repli à risque, la moyenne au-delà du seuil, l'indice d'Ulcer) ; puis le Temps passé sous le sommet, et la Distribution des rendements quotidiens avec le seuil de VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il suit la période et la devise cible du tableau de bord, et couvre chaque courtier que vous détenez avec une part
supérieure à 0 %, ou seulement ceux que le filtre de courtier conserve : un sous-titre précise alors que le risque est
celui de ce sous-ensemble.

---

## 💸 Onglet Transactions {: #transactions-tab }

Les opérations de la période et des courtiers sélectionnés, dans une liste qui fonctionne comme l'onglet Transactions
d'un courtier, avec les mêmes boutons, colonnes, actions de ligne et barre de sélection. Voir
[Transactions](../transactions/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="transactions-tab" alt="L'onglet Transactions du tableau de bord : les opérations de la période et des courtiers sélectionnés, dans la même liste que l'onglet Transactions d'un courtier" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Avec un seul courtier dans le filtre, **Importer** et **Ajouter une Transaction** démarrent sur celui-ci ; avec
  plusieurs, vous choisissez le courtier dans le formulaire.
- **Rapports téléversés** affiche une section par courtier du filtre.
- Un transfert associé à un courtier que vous pouvez seulement consulter n'a pas de case à cocher.

---

## 🎛️ Période, filtres et export IA

- **Période** — des préréglages de **1S** à **Tout**, ou une plage personnalisée via le sélecteur de dates.
- **Filtre de courtier** — les courtiers pris en compte, sur chaque onglet, Risque inclus.
- **Devise cible** — la devise unique dans laquelle chaque montant est converti. La liste propose votre devise par
  défaut et les deux extrémités de chacune de vos paires FX.
- **Export IA** (:material-brain:) — un export dans le presse-papiers des faits du périmètre (**Exporter les
  données**), ou des faits accompagnés d'une question ciblée (**Demander une analyse**), au niveau de détail
  **Compact**, **Standard** ou **Complet**. LibreFolio ne contacte aucun service d'IA. Voir
  [export IA de portefeuille](../ai-export/portfolio.md) ou l'[aperçu de l'export IA](../ai-export/index.md).
- **Actualiser** (:material-refresh:) — recalcule tout : voir [Revenir et actualiser](#coming-back-and-refreshing).

Vos choix sont conservés pour la session dans cet onglet du navigateur, rechargement compris, et sont réinitialisés
lorsque vous vous déconnectez. La période est partagée avec les autres pages qui en ont une (Actifs, FX, leurs pages de
détail et la page de chaque courtier).

??? info "💱 Une devise absente de la liste"

    Une devise qu'une [route en chaîne](../fx/add-pair.md) ne fait que traverser n'est pas proposée : la synchronisation
    d'une chaîne n'enregistre que le taux de sa propre paire, LibreFolio n'a donc aucun taux pour convertir vers cette
    devise. Donnez-lui sa propre paire : choisissez **Créer un forex…** en bas de la liste, ou cochez **Créer aussi les
    paires intermédiaires** lorsque vous ajoutez une paire via une route en chaîne.

!!! tip "Le périmètre compte"

    Lorsque vous filtrez sur un seul courtier, les virements *vers d'autres courtiers* deviennent des flux externes pour ce périmètre. Cela affecte les calculs du [Capital versé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) et du [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md).

!!! note "Le partage influence ces chiffres"

    Le tableau de bord ne compte que les courtiers que vous **possédez** avec une part supérieure à 0 %, chacun **mis à l'échelle de votre part de détention** :
    avec une part de 50 %, vous voyez la moitié de la valeur, des revenus et du P&L de ce courtier dans les totaux.

    Les courtiers où vous êtes **Éditeur** ou **Lecteur** (toujours une part de 0 %) sont exclus, comme ceux que vous détenez à 0 % : ils n'apparaissent ni dans les totaux, ni dans le filtre de courtier, ni dans aucun onglet. Leur propre page de courtier les compte **en entier**, pour chaque rôle. Voir
    [Partage de courtiers](../brokers/sharing.md).

La page d'un courtier est ce même tableau de bord sur un seul courtier, avec l'onglet **Info** propre à ce courtier : voir [La page du courtier est le tableau de bord sur un seul courtier](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Revenir et actualiser {: #coming-back-and-refreshing }

Revenez au tableau de bord, depuis la barre latérale ou avec le **←** d'une page d'actif, et il affiche aussitôt ce
qu'il affichait lorsque vous l'avez quitté, tous les onglets compris : aucun espace réservé de chargement, et les
chiffres des KPI ne s'incrémentent pas à partir de zéro. Si vous avez changé la période entre-temps sur une autre page, il s'ouvre
sur cette période.

- **Si rien n'a changé entre-temps**, LibreFolio ne recalcule rien.
- **Si quelque chose a changé** (une transaction ; des prix, taux ou événements saisis à la main ou synchronisés ; un
  actif modifié ou fusionné ; l'un de vos courtiers ou votre accès à celui-ci ; le prix live que vérifie une page
  d'actif ouverte), les anciens chiffres restent à l'écran pendant que LibreFolio recalcule, puis les nombres passent aux
  nouvelles valeurs. Une synchronisation qui n'a rien apporté de nouveau n'est pas un changement.

**Actualiser** recalcule tout, même lorsque rien n'a changé : les chiffres, la vue Période, le panneau des lots et
l'onglet Risque. Ce que vous voyez reste affiché pendant ce temps.

Si un recalcul échoue, les chiffres déjà à l'écran restent et un message vous en informe. Dans l'onglet Risque, cela ne
vaut que pour la période et la devise que vous consultez : un nouveau choix dont le calcul échoue affiche *Impossible de
charger les données de risque.* au lieu des chiffres de votre choix précédent.

---

## 🌡️ Bannière de qualité des données {: #data-quality-banner }

Lorsqu'un prix ou un taux de change est manquant ou obsolète à la date de fin, une bannière au-dessus des cartes KPI indique
quels actifs ou quelles paires sont concernés, et comment les corriger : [Bannière de qualité des données](data-quality.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Bannière de qualité des données du tableau de bord avec des liens par actif : deux actifs dont les prix sont obsolètes, et une paire dont les taux de change sont manquants" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Dans cette section

- 💰 **[Cartes KPI](kpi-cards.md)** — Valeur nette, P&L période et Rendements expliqués
- 📊 **[Graphiques](charts/index.md)** — Graphique de croissance et Panneau d'allocation expliqués
- 🗓️ **[Calendrier des coupons](coupon-calendar.md)** : les coupons de vos obligations, encaissés et attendus
- 🌡️ **[Bannière de qualité des données](data-quality.md)** — prix et taux manquants ou obsolètes, et que faire
- 🔍 **[Positions et analyse](positions/index.md)** — Positions ouvertes, vues tableau et carte, et analyse détaillée des lots fiscaux FIFO.
- 🥧 **[Allocation](allocation.md)** — Filtrez votre portefeuille et voyez où cette partie est exposée, par secteur, zone, type ou actif.

## 🔗 Théorie associée

- **[NAV / Valeur nette](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valeur comptable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L période](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)**
- **[Capital versé et P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- **[Aperçu des métriques de performance](../../financial-theory/technical-analysis/performance-metrics/index.md)**
