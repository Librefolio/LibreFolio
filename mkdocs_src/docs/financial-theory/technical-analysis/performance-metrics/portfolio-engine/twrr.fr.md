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

## 🛒 Un jour avec de l'argent frais et un achat {: #new-money-day }

LibreFolio connaît une seule valeur par jour, à la clôture. Lorsque vous déposez et achetez le même jour, le prix peut
bouger entre votre achat et la clôture. Ce mouvement concerne tout l'argent en jeu après l'achat, argent frais compris.

La journée est donc coupée en deux à l'achat, et les deux rendements sont multipliés :

$$
r = \left(1 + \frac{V_1 - F - G - V_0}{V_0}\right) \times \frac{V_1}{V_1 - G} - 1
$$

* $V_0$, $V_1$ = la valeur du portefeuille à la clôture d'hier et d'aujourd'hui.
* $F$ = le dépôt net du jour.
* $G$ = ce que les achats du jour ont gagné entre le prix que vous avez payé et la clôture, moins les coûts du jour :
  les frais et impôts liés à ces achats, à un dépôt ou à rien, et ce qu'une conversion de devises a perdu par rapport au taux du
  jour.

!!! example "Un gros dépôt à côté d'un petit solde"

    Vous détenez 50 € en liquidités. Aujourd'hui, vous déposez 5 000 €, achetez 50 parts à 100 €, et elles clôturent à
    98 € : une perte de 100 € sur 5 050 €. Alors $V_1 = 4,950$, $G = -100$, et le rendement du jour est
    $4,950 / 5,050 - 1 = -1.98\%$. Diviser la perte par les 50 € de la veille donnerait -200 %.

Un jour sans dépôt net, ou dont les achats n'ont rien gagné à la clôture, $r$ est le simple
$(V_1 - F - V_0) / V_0$.

??? info "Ce qu'une seule valeur par jour ne peut pas dire"

    - **Quel argent a payé.** Avec un dépôt et un achat le même jour, la règle considère que l'achat a été fait après le
      dépôt, même si des liquidités plus anciennes l'ont payé.
    - **Le chemin de la journée.** Ce que vous déteniez déjà est mesuré de clôture à clôture, avant que l'achat ne soit
      compté. Si vous rachetez une action au prix d'hier et qu'elle clôture en baisse de 2 %, la baisse compte dans les
      deux moitiés.
    - **Un coût ancien.** Un frais sans [lien](../../../../user/transactions/linked-charges/index.md) compte sur tout l'argent, même s'il concernait
      l'argent ancien. Vous détenez 1 000 €, déposez 10 000 € et payez 10 € de droits de garde : la journée affiche
      -0,09 %. Sans le dépôt, elle affiche -1 %.
    - **Un coût lié à une vente ou à un dividende** compte avec cette opération, sur l'argent qui était là avant le dépôt.

### 🌱 Un jour qui part de zéro {: #zero-start-day }

Le premier jour d'un portefeuille, ou le jour où vous en remplissez un qui était vide, n'a pas d'« avant ». Seule la
seconde moitié compte :

$$
r = \frac{V_1}{V_1 - G} - 1
$$

!!! example "Le premier jour"

    Vous déposez 5 000 € et achetez 50 parts à 100 € ; elles clôturent à 98 €. Le rendement du jour est
    $4,900 / 5,000 - 1 = -2\%$, et la ligne du TWRR part de là, pas de 0.

Un jour qui part sous zéro, avec un portefeuille endetté, rend 0 : un pourcentage d'une dette n'a pas de sens.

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

La carte KPI et la ligne TWRR du graphique du tableau de bord suivent la même règle : la carte est le dernier point de la
ligne. Un jour n'a pas de TWRR dans cinq cas :

- **Vos dettes dépassent ce que vous détenez** : le portefeuille vaut moins de zéro, et le pourcentage d'une dette n'a pas de sens.
- **Tout a été perdu** : il ne reste rien sur quoi capitaliser les rendements suivants.
- **Le portefeuille est vide depuis l'ouverture de la période** : rien n'a encore produit de rendement.
- **La période ne contient ni dépôt ni retrait** : par exemple, elle commence après votre dernier mouvement de ce type.
- **La valeur n'est pas connue** : un actif n'a ni prix ni coût, et le reste ne vaut rien.

Un tel jour, la carte affiche `—` et la ligne comporte une rupture. L'[Effet timing](timing-effect.md), qui a besoin du TWRR,
affiche lui aussi `—`. La ligne reprend lorsque la valeur repasse au-dessus de zéro.

!!! example "Un jour sans prix"

    Vos 1 000 € sont tous dans un fonds. Il est remplacé par un nouveau, qui n'a pas de prix pendant un jour, puis vaut
    1 050 €. Ce jour affiche `—`, et le suivant +5 %. L'argent que vous ajoutez ou retirez un tel jour compte le premier jour
    suivant qui a une valeur.

### 🏁 Un portefeuille que vous avez vidé {: #emptied }

Lorsque vous vendez tout et retirez les liquidités, l'argent sorti dit ce que le dernier jour a rapporté. Ce jour a donc son
rendement, et la carte et la ligne restent à ce chiffre jusqu'à votre prochain dépôt. Les jours à zéro n'ajoutent ni gain ni
perte.

!!! example "Vendu sous le dernier prix"

    Une année commence avec un portefeuille qui vaut 1 000 €. En novembre, il vaut 1 050 € ; vous vendez tout pour 980 € et
    vous les retirez. Le TWRR de l'année est de −2 %, et il est toujours de −2 % en décembre.

Le premier point de la ligne est toujours 0, le point de départ de chaque rendement de la période, sauf si la période s'ouvre
sur un [jour qui part de zéro](#zero-start-day).

---

!!! tip "Analyser la différence de performance"

    Pour comprendre comment vos flux de trésorerie personnels ont fait dévier vos rendements réels du rendement pur de la stratégie (TWRR), consultez la page [Effet timing](timing-effect.md).
