# ⏱️ TWRR (taux de rendement pondéré par le temps)

## 💡 De quoi s'agit-il ?
Le TWRR mesure la **performance « pure »** de vos actifs et de votre stratégie choisis (le marché), en ignorant totalement le moment et le montant de vos dépôts ou retraits.

LibreFolio détecte les ruptures externes de sous-période à partir des deltas de la base de capital. Cela inclut le capital valorisé des ajustements/transferts en nature, de sorte que les actifs injectés au départ sont traités comme du capital de l'investisseur entrant dans le portefeuille, et non comme un rendement de marché. Un ajustement sortant n'a aucune valeur et ne constitue pas un flux ([Capital versé — Ajustements sortants](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)) : la valeur de ses unités quitte la NAV, et le rendement du jour l'interprète comme une perte.

C'est la mesure standard utilisée par les fonds communs de placement et les ETF, car les gestionnaires de fonds n'ont aucun contrôle sur le moment où les clients déposent ou retirent du capital ; ils doivent être évalués uniquement sur les rendements des investissements sous-jacents.

---

## 🧩 Qu'est-ce qu'une sous-période ?
Pour isoler la performance des actifs du calendrier des flux de trésorerie, le TWRR divise la chronologie d'évaluation en intervalles plus petits appelés **sous-périodes**.

Une **sous-période** est un intervalle de temps continu entre deux flux de trésorerie externes consécutifs (dépôts ou retraits).

Par définition :
* Une nouvelle sous-période commence immédiatement après tout flux de trésorerie externe.
* Pendant une sous-période donnée, **aucun capital externe n'est ajouté ni retiré** du portefeuille.
* Par conséquent, toute variation de la valeur du portefeuille pendant une sous-période est entièrement due à la performance des actifs (fluctuations de prix, dividendes, intérêts).

---

## 🧮 Comment ça fonctionne
Le TWRR calcule le taux de rendement de chaque sous-période individuellement, puis les relie (les multiplie) entre eux.

$$
R_{\text{TWRR}} = \prod_{i=1}^{n} (1 + r_i) - 1 = (1 + r_1) \times (1 + r_2) \times \dots \times (1 + r_n) - 1
$$

**Descriptions des variables :**

* $r_i$ = Le taux de rendement de la sous-période $i$.
* $n$ = Le nombre total de sous-périodes.

---

??? note "Exemple de déroulement du TWRR"

    ### 🧾 1. Le scénario

    * **Jour 0 :** Vous démarrez votre portefeuille avec un dépôt initial de **1 000 €**.
    * **Jour 10 :** Le marché monte. Votre portefeuille vaut maintenant **1 100 €**. Ce même jour, vous déposez **500 €** de liquidités supplémentaires.
    * **Jour 20 :** Le marché baisse. Votre portefeuille termine à une valeur finale de **1 440 €**.
    
    ### 🧩 2. Décomposition des sous-périodes
    La chronologie est divisée en deux sous-périodes en raison du flux de trésorerie du jour 10 :
    
    **Sous-période 1 (du jour 0 au jour 10) :**

    * Valeur de départ (\(V_{\text{start}}\)) : **1 000 €**
    * Valeur de fin (\(V_{\text{end}}\) avant le flux de trésorerie) : **1 100 €**
    * Rendement de la sous-période (\(r_1\)) :

    \[
    r_1 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1,100}{1,000} - 1 = +10\%
    \]
    
    **Sous-période 2 (du jour 10 au jour 20) :**

    * Valeur de départ (\(V_{\text{start}}\) après le flux de trésorerie) : 1 100 € + dépôt de 500 € = **1 600 €**
    * Valeur de fin (\(V_{\text{end}}\)) : **1 440 €**
    * Rendement de la sous-période (\(r_2\)) :

    \[
    r_2 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1,440}{1,600} - 1 = -10\%
    \]
    
    ### 🧮 3. Déroulement du calcul du TWRR
    Nous relions les rendements des sous-périodes entre eux :
    
    \[
    \begin{aligned}
    R_{\text{TWRR}} &= (1 + r_1) \times (1 + r_2) - 1 \\
    &= (1 + 0.10) \times (1 - 0.10) - 1 \\
    &= 1.10 \times 0.90 - 1 \\
    &= 0.99 - 1 \\
    &= -1\%
    \end{aligned}
    \]
    
    Les actifs que vous avez choisis ont augmenté de 10 % puis baissé de 10 %, ce qui donne un rendement net au niveau des actifs de **-1 %**.
    
    ### ⚖️ 4. TWRR vs ROI simple
    Calculons le **ROI simple** pour exactement le même scénario afin de voir le contraste :

    * Total des liquidités nettes investies = 1 000 € + 500 € = **1 500 €**
    * Valeur finale du portefeuille = **1 440 €**
    * ROI simple :

    \[
    ROI = \frac{1,440 - 1,500}{1,500} = -4\%
    \]
    
    **Pourquoi sont-ils différents ?**

    * Le **ROI simple (-4 %)** montre la performance réelle et brute de votre portefeuille. Il est tiré vers le bas parce que vous avez déposé 500 € juste avant une chute de 10 %, ce qui rend votre perte plus lourde en termes absolus.
    * Le **TWRR (-1 %)** isole la performance de la stratégie de l'actif. Il montre ce qui se serait passé si vous aviez investi une seule somme au départ et ne l'aviez plus jamais touchée.

---

## 🎯 Quand l'utiliser
* Pour juger la qualité des **actifs et de la stratégie que vous avez choisis**, indépendamment de votre taux d'épargne personnel ou de votre calendrier.
* Pour comparer directement la performance de votre portefeuille à des indices de référence externes (comme le S&P 500 ou un ETF indiciel).

---

## 🚫 Quand aucun TWRR n'est affiché {: #when-no-twrr }

La carte KPI et la ligne TWRR du graphique du tableau de bord suivent la même règle pour chaque jour de la période : un jour donné ne présente un TWRR que lorsque deux conditions sont réunies. Premièrement, la valeur du portefeuille ce jour-là est supérieure à zéro : un portefeuille que vous avez vidé — tout a été vendu et les liquidités retirées — ou dont les dettes dépassent ce qu'il détient n'a aucun rendement pondéré par le temps à afficher. Deuxièmement, la période contient au moins un flux externe (un dépôt ou un retrait) : sans cela, il n'y a aucune sous-période à enchaîner, donc aucun jour ne présente de TWRR, même avec une valeur positive. Cela se produit, par exemple, lorsque vous redéfinissez le début de la période après votre dernier dépôt ou retrait.

Un tel jour, la carte affiche `—` et la ligne comporte une rupture. La carte affiche toujours le dernier point de la ligne ; ainsi, une carte sans TWRR s'accompagne d'une ligne qui se termine par une rupture, et l'[Effet timing](timing-effect.md), qui a besoin du TWRR, affiche lui aussi `—`. Lorsque de nouveaux dépôts ramènent la valeur au-dessus de zéro, la ligne reprend à partir du rendement qu'elle avait atteint avant la rupture : les jours à zéro n'ajoutent ni gain ni perte, et la chaîne des sous-périodes poursuit sa capitalisation à partir de là.

Le premier point de la ligne fait exception : il vaut toujours 0, le point de départ de chaque rendement de la période.

---

!!! tip "Analyser la différence de performance"

    Pour comprendre comment vos flux de trésorerie personnels ont fait dévier vos rendements réels du rendement pur de la stratégie (TWRR), consultez la page [Effet timing](timing-effect.md).
