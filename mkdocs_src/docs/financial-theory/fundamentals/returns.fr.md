# 📈 Rendements et taux de croissance

Cette page présente les fondements mathématiques des **rendements d’investissement** — comment mesurer, comparer et annualiser les taux de croissance. Ces concepts sont utilisés dans l’ensemble des outils de mesure et des analyses de portefeuille de LibreFolio.

---

## 📊 Rendement simple (discret)

Le **rendement simple** sur une période est la variation en pourcentage :

$$
R_{simple} = \frac{P_{end} - P_{start}}{P_{start}} = \frac{P_{end}}{P_{start}} - 1
$$

!!! example

    Si EUR/USD passe de 1,10 à 1,14 :

    $$R = \frac{1.14 - 1.10}{1.10} = 0.0364 = 3.64\%$$

### 📊 Propriétés

- **Intuitif** : représente directement « combien vous avez gagné/perdu »
- **Non additif** : on ne peut pas simplement additionner les rendements simples des différentes périodes pour obtenir le rendement total
- **Capitalisation** : les rendements multi-périodes doivent être **multipliés**, pas additionnés

$$
R_{total} = (1 + R_1)(1 + R_2) \cdots (1 + R_n) - 1
$$

---

## 📐 Rendement logarithmique (continu)

Le **rendement logarithmique** est le logarithme népérien du rapport des prix :

$$
r_{log} = \ln\left(\frac{P_{end}}{P_{start}}\right) = \ln(P_{end}) - \ln(P_{start})
$$

### 📊 Propriétés

- **Additif dans le temps** : rendement logarithmique total = somme des rendements logarithmiques des sous-périodes

$$
r_{total} = r_1 + r_2 + \cdots + r_n
$$

- **Symétrique** : une variation de +5 % suivie d’une variation de −5 % ramène exactement au point de départ
- **Approximativement égal** au rendement simple pour les petites valeurs : $r_{log} \approx R_{simple}$ lorsque $R_{simple}$ est petit

### 🔄 Conversion

$$
r_{log} = \ln(1 + R_{simple}) \qquad R_{simple} = e^{r_{log}} - 1
$$

---

## 📅 Rendement annualisé

Pour comparer des rendements sur différentes périodes, nous les **annualisons** — en projetant le taux de croissance observé sur une année complète.

### 📈 Taux de croissance annuel composé (CAGR)

La méthode d’annualisation la plus courante. Étant donné un rendement total sur $d$ jours calendaires :

$$
R_{annual} = \left(\frac{P_{end}}{P_{start}}\right)^{365/d} - 1
$$

C’est ce que l’[outil Mesures](../../user/fx/detail/measures.md) de LibreFolio affiche comme variation annuelle, avec deux conditions : les périodes de moins de 30 jours affichent « — » (aucune valeur annualisée), et il en va de même pour une ligne qui change de signe, car un facteur de croissance négatif n’a pas de taux composé.

!!! example

    EUR/USD passe de 1,10 à 1,14 sur 90 jours :

    $$R_{annual} = \left(\frac{1.14}{1.10}\right)^{365/90} - 1 = (1.0364)^{4.056} - 1 \approx 15.5\%$$

### 📐 Rendement logarithmique annualisé

Pour les rendements logarithmiques, l’annualisation se résume à une mise à l’échelle :

$$
r_{annual} = r_{log} \times \frac{365}{d}
$$

Cette linéarité est l’un des principaux avantages des rendements logarithmiques en finance quantitative.

---

## 🔄 Relation entre les rendements simples et logarithmiques

| Propriété | Rendement simple $R$ | Rendement logarithmique $r$ |
|----------|:---:|:---:|
| **Capitalisation** | Multiplicatif : $(1+R_1)(1+R_2)$ | Additif : $r_1 + r_2$ |
| **Symétrie** | Asymétrique : +10 % puis −10 % ≠ 0 | Symétrique : +10 % puis −10 % = 0 |
| **Annualisation** | $(1+R)^{365/d} - 1$ | $r \times 365/d$ |
| **Rendements de portefeuille** | La somme pondérée fonctionne ✅ | La somme pondérée ne fonctionne pas ❌ |
| **Séries temporelles** | Non additif ❌ | Additif ✅ |
| **Interprétation** | « J’ai gagné 5 % » | « Le taux de croissance logarithmique était de 0,0488 » |

!!! tip "Quand utiliser l’un ou l’autre ?"

    - **Les rendements simples** pour communiquer les résultats aux utilisateurs et calculer les rendements au niveau du portefeuille
    - **Les rendements logarithmiques** pour l’analyse statistique, l’estimation de la volatilité et les modèles de séries temporelles

---

## 🔁 Rendement glissant {: #rolling-return }

Un **rendement glissant** est le rendement simple décrit dans les sections ci-dessus, mesuré sur une fenêtre qui glisse le long de la série : une valeur par date, chacune portant sur la même période. LibreFolio compte cette période en **jours calendaires**, et un même calcul alimente deux fonctionnalités de la page d’un actif : le mode **Rendement glissant** du graphique et le signal **Rendement glissant** du panneau Signaux, dans la famille des risques, qui superpose la même série aux prix. Le bouton de guide 📖 sur la carte du signal **Rendement glissant** ouvre cette page.

### 🗓️ Sur une fenêtre de jours calendaires {: #rolling-return-calendar }

Chaque date est mesurée par rapport à la clôture exactement $N$ jours calendaires plus tôt. Avec $\hat{P}(d)$ la clôture retenue du jour calendaire $d$ — la dernière clôture disponible à la date $d$ ou avant, convertie dans la devise du graphique, de sorte qu’un week-end ou un jour férié renvoie à la séance précédente — le rendement au jour $d$ est

$$
R^{[N]}(d) = \frac{\hat{P}(d)}{\hat{P}(d - N)} - 1
$$

Dans le mode du graphique, les préréglages **1W**, **1M**, **3M** et **1Y** fixent $N$ à 7, 30, 90 et 365 jours, et une fenêtre personnalisée compte 7 jours par semaine, 30 par mois et 365 par an ; sur la carte du signal, $N$ est la **Fenêtre**, un nombre entier de jours — 30 par défaut, au moins 1. Un point reste vide, jamais estimé, lorsque l’une des deux extrémités n’a pas de clôture retenue ou a une clôture qui n’est pas positive ; lorsque aucun point de la plage ne peut être calculé, le résultat n’est pas disponible. Le mode du graphique affiche aussi, pour chaque point, la date de référence demandée et les dates du prix et du taux de change réellement utilisés — voir le [Graphique interactif](../../user/assets/detail/chart.md#rolling-return).

### ⚖️ Jours calendaires, pas séances {: #sessions-or-calendar-days }

La fenêtre est une période, pas un nombre de cotations. Les autres indicateurs du panneau Signaux comptent en revanche des cotations : les [indicateurs techniques](../technical-analysis/indicators/index.md) comptent les séances, les jours ayant leur propre cotation, et la volatilité glissante, le ratio de Sharpe et le bêta comptent les observations de rendement. Un même nombre peut alors correspondre à des périodes différentes — 30 séances d’un instrument coté en semaine couvrent environ six semaines, 30 séances d’un instrument coté tous les jours couvrent 30 jours — tandis qu’une fenêtre de $N$ jours calendaires couvre exactement $N$ jours pour chaque actif, quel que soit son rythme de cotation : deux rendements glissants avec le même $N$ comparent toujours la même période. Le rendement est défini à chaque date du graphique, et un jour de fermeture à l’une des extrémités est ramené à la dernière clôture qui le précède.

Le rendement glissant est un rendement simple fondé uniquement sur les prix : il n’ajoute ni dividendes, ni coupons, ni flux de trésorerie, et il n’est pas annualisé. Pour le comparer à un rendement sur une période différente, annualisez-le avec la formule du CAGR ci-dessus, $d$ étant $N$ — en gardant à l’esprit le piège des périodes très courtes ci-dessous.

---

## 📏 Conventions de décompte des jours

Le nombre de jours $d$ peut être calculé différemment selon la convention :

- **Actual/365** : jours calendaires (ce que LibreFolio utilise)
- **Actual/360** : jours calendaires sur une année de 360 jours (courant sur les marchés monétaires)
- **30/360** : suppose des mois de 30 jours et une année de 360 jours

Pour plus de détails, voir [Conventions de décompte des jours](day-count.md).

---

## 💰 Méthodes de calcul du rendement d’un portefeuille

Lorsqu’un portefeuille présente des **flux de trésorerie** (dépôts, retraits), une seule formule de rendement ne suffit pas, car les apports ou retraits de capital dilueraient ou gonfleraient artificiellement le rendement en pourcentage.

Pour résoudre ce problème, on utilise des indicateurs de performance avancés :
- **TWRR (taux de rendement pondéré dans le temps)** : isole la performance des actifs, en ignorant le calendrier des flux de trésorerie de l’investisseur.
- **MWRR (taux de rendement pondéré par les flux de trésorerie)** : mesure la performance personnelle de l’investisseur, en tenant compte du calendrier des flux de trésorerie.

Pour approfondir le fonctionnement de ces indicateurs, leurs différences et leur utilisation par LibreFolio, consultez le chapitre dédié [Indicateurs de performance](../technical-analysis/performance-metrics/index.md).

---

## ⚠️ Pièges

1. **Périodes très courtes** : annualiser un rendement sur 3 jours peut produire des chiffres trompeurs (par exemple, une variation de 0,1 % sur 3 jours → 12,5 % annualisé). Pour cette raison, LibreFolio n’annualise pas les périodes de moins de 30 jours : l’outil Mesures et le CAGR du backend affichent « — » à la place
2. **Prix négatifs** : les rendements logarithmiques ne sont pas définis pour les valeurs négatives — ce n’est pas un problème pour les taux de change
3. **Fréquence de capitalisation** : le CAGR suppose une capitalisation continue ; les instruments réels peuvent capitaliser quotidiennement, mensuellement ou trimestriellement
