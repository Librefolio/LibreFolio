# 📐 Ratio de Sharpe

Le ratio de Sharpe est la mesure de **rendement ajusté au risque** la plus largement utilisée. Il mesure le rendement excédentaire obtenu par unité de volatilité totale.

---

## 🔢 Formule {: #formula }

$$
S = \frac{R_p - R_f}{\sigma_p}
$$

où :

- $R_p$ = rendement du portefeuille (annualisé)
- $R_f$ = taux sans risque (par ex., taux des bons du Trésor)
- $\sigma_p$ = écart-type du portefeuille (annualisé)

!!! info "Comment le taux entre dans le calcul"

    Le taux sans risque est fourni sous la forme d'un taux **annuel effectif** et converti en un taux **effectif par période** avant utilisation :

    $$
    r_{period} = (1 + r_{annual})^{1/f} - 1
    $$

    où $f$ est le même facteur d'annualisation que celui qui met à l'échelle la volatilité, mesuré à partir des données observées — voir [Annualisation](#annualization). Ce taux par période est soustrait de chaque rendement de période, et les rendements excédentaires qui en résultent sont ce sur quoi le ratio est construit.

    - **Utiliser le même $f$ que pour la volatilité** maintient le numérateur et le dénominateur sur la même période : un taux
      calendaire appliqué à des rendements de jours de bourse sous-estimerait la charge et flatterait le ratio.
    - **La conversion tient compte de la capitalisation** : un simple $r_{annual}/f$ traiterait le taux comme s'il ne se capitalisait pas
      sur l'année.

---

## 🏦 Le taux sans risque {: #risk-free-rate }

Le lecteur définit **un taux annuel fixe**, dans le champ de taux de chaque page d'analyse des risques : sous la ligne de période de l'onglet Risque d'un actif unique, à côté du sélecteur d'indice de référence sur les autres pages. Il vaut 0 % tant qu'il n'a pas été défini. La valeur est conservée dans le navigateur, par compte, et accompagne chaque requête : le backend ne stocke rien.

### 🎯 Un seul seuil pour toutes les mesures de rendement excédentaire {: #one-threshold }

La même valeur est utilisée partout où une mesure doit répondre à la question « au-dessus de quoi ? » :

| Mesure | Rôle du taux | Paramètre du moteur |
|---|---|---|
| [Ratio de Sharpe](#formula) | $R_f$, soustrait de chaque rendement | `risk_free_annual_rate` |
| [Ratio de Sortino](sortino-ratio.md) | Le seuil du numérateur et de la déviation à la baisse | `target_annual_return` |
| [Gains contre pertes (Omega)](omega-ratio.md) | La frontière entre gains et déficits | `target_annual_return` |
| Semi-déviation ([déviation à la baisse](sortino-ratio.md#downside-deviation)) | Le niveau en dessous duquel un rendement est considéré comme un déficit | `target_annual_return` |

Le moteur déclare les deux paramètres séparément ; l'application renseigne les deux à partir de l'unique taux, de sorte qu'un ratio de Sharpe et le ratio de Sortino qui l'accompagne n'appliquent jamais deux taux différents.

Les trois signaux glissants du graphique de l'actif qui utilisent un taux — **Ratio de Sharpe glissant**, **Semi-déviation glissante** et **Gains / Pertes glissants (Omega)** — lisent la même valeur : leur paramètre de taux est déclaré avec `x-control: "risk_free_rate"`, de sorte que le graphique affiche le taux du lecteur à la place d'un champ.

Les analyses qui utilisent le taux — `historical_kpi`, `asset_set_kpi`, `comparison`, `asset_set_comparison` et `asset_risk_return` — renvoient le taux qui leur a été appliqué dans `metadata.risk_free.annual_rate`. Ce qu'une page affiche comme « le taux utilisé » est lu depuis cet emplacement, et non depuis le champ : entre une modification et la nouvelle réponse, les deux diffèrent.

### 📏 Pourquoi un taux court, et non une obligation longue {: #why-a-short-rate }

Le taux dont le ratio a besoin est le rendement d'un investissement **sans** risque sur la période de mesure. La valeur observable la plus proche est le rendement d'un bon du Trésor **à court terme** — par exemple le dernier rendement d'un bon du Trésor à 12 mois, ou le bon équivalent dans la devise dans laquelle l'analyse est exprimée.

Le rendement d'une obligation d'État à 10 ans n'est pas un substitut :

- **Il verse une prime de terme.** Détenir une obligation longue expose l'investisseur au risque de taux d'intérêt : son prix baisse lorsque les taux montent. Son rendement inclut une rémunération de ce risque ; il s'agit donc déjà d'un rendement risqué, et non d'un rendement sans risque.
- **Pour un pays donné, il comporte un risque de crédit.** Le rendement de l'obligation longue d'un émetteur inclut une prime pour le risque de défaut de l'émetteur, que comporte bien moins un bon à court terme d'un émetteur très bien noté.
- **Il se situe généralement au-dessus des taux courts.** Avec une courbe des taux ascendante — la forme habituelle, mais pas la seule — le rendement long dépasse celui du bon, et l'utiliser alourdit la charge appliquée à chaque rendement.

L'effet sur le ratio est direct. Le ratio de Sharpe diminue d'environ la différence entre les deux taux divisée par la volatilité annuelle :

$$
\Delta S \approx -\frac{\Delta R_f}{\sigma_p}
$$

!!! example "Une différence d'un point dans le taux"

    Un actif dont la volatilité annuelle est de 14 %, mesuré avec un taux de 3,5 % au lieu de 2,5 % :

    $$
    \Delta S \approx -\frac{0.035 - 0.025}{0.14} \approx -0.07
    $$

    L'actif n'a pas changé ; son ratio de Sharpe a baissé d'environ 0,07 parce que le seuil auquel il est mesuré a été relevé par une prime qui n'est pas sans risque. (La conversion tenant compte de la capitalisation ci-dessus donne $-0.069$.)

!!! warning "Une seule constante sur toute la fenêtre"

    Le taux est une valeur annuelle fixe unique appliquée à chaque jour de la période, et non une série historique de taux. Sur une fenêtre qui couvre différents régimes de taux — des années proches de zéro suivies d'années de taux élevés — il s'agit d'une approximation, et le ratio en hérite. Réglez-le sur le taux qui représente le mieux la période mesurée.

---

## 💡 Interprétation {: #interpretation }

| Ratio de Sharpe | Ce que la valeur signifie |
|---|---|
| $< 0$ | Le portefeuille a rapporté moins que le taux sans risque sur la fenêtre : le rendement excédentaire au numérateur est négatif, donc aucun niveau de volatilité ne peut rendre le ratio positif |
| $0 - 0.5$ | Moins d'une demi-unité de rendement excédentaire par unité de volatilité : le portefeuille a beaucoup varié au regard de ce que cette variation a rapporté |
| $0.5 - 1.0$ | Entre une demi-unité et une unité de rendement excédentaire par unité de volatilité |
| $1.0 - 2.0$ | D'une à deux unités de rendement excédentaire par unité de volatilité : le rendement excédentaire était supérieur à la volatilité qui l'a produit |
| $> 2.0$ | Plus de deux unités de rendement excédentaire par unité de volatilité — rare sur de longues périodes, bien moins sur des périodes courtes et favorables |

Dans l'onglet **Risque**, le bloc **Suis-je payé pour ce risque ?** donne le ratio dans sa colonne *Sharpe* : une ligne pour
le portefeuille, une par position et une pour le benchmark lorsque vous ne le détenez pas, chacune mesurée sur sa propre série.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Le bloc Suis-je payé pour ce risque ? du Tableau de bord : un tableau avec le portefeuille, le benchmark et chaque position, avec les colonnes poids, volatilité, rendement annuel, Sortino, Sharpe, bêta et corrélation, et en dessous le graphique risque/rendement avec la ligne en pointillés passant par le losange du benchmark" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "Un même chiffre ne dit pas la même chose"

    Un ratio ne signifie rien s'il est détaché de la fenêtre et de la classe d'actifs sur lesquelles il a été mesuré. Une courte période favorable produit des valeurs qu'un cycle de marché complet ne soutiendrait pas, et les classes d'actifs aux rythmes de rendement différents occupent, par construction, différentes parties de l'échelle.

    Deux ratios ne sont comparables que lorsqu'ils couvrent la même période et ont été annualisés sur le même facteur observé — voir [Annualisation observée](observed-annualization.md). Le tableau indique ce que le nombre *est*, et non si le résultat était bon : ce jugement nécessite l'objectif pour lequel le portefeuille a été construit.

!!! example "Exemple numérique"

    Rendement du portefeuille : 12 %, taux sans risque : 3 %, volatilité : 15 %

    $$S = \frac{0.12 - 0.03}{0.15} = 0.60$$

    Pour chaque 1 % de volatilité, le portefeuille a gagné 0,60 % de rendement excédentaire.

---

## ⚙️ Annualisation {: #annualization }

Un ratio de Sharpe calculé sur des rendements par période est mis à l'échelle annuelle par la racine carrée du nombre de périodes contenues dans une année :

$$
S_{annual} = S_{period} \times \sqrt{f}
$$

Le facteur $f$ est **mesuré à partir des données observées** — le nombre de rendements réellement utilisés, remis à l'échelle d'une année civile complète sur l'intervalle qu'ils couvrent :

$$
f = \frac{N \times 365}{D}
$$

où $N$ est le nombre de rendements de période et $D$ le nombre de jours calendaires qu'ils couvrent. La racine carrée provient de l'additivité de la variance entre périodes indépendantes ; la mise à l'échelle suppose donc que les rendements sont IID (indépendants et identiquement distribués) — une approximation qui ne tient plus pour des rendements autocorrélés.

!!! info "√252 est un résultat, pas une constante"

    Une action cotée quotidiennement fournit environ 252 rendements sur une année civile complète, donc $f \approx 252$ et le fameux $\sqrt{252}$ est retrouvé comme résultat de la mesure plutôt qu'inscrit dans celle-ci. Un instrument valorisé chaque jour calendaire donne plutôt $f \approx 365$, et un fonds valorisé chaque semaine $f \approx 52$.

    → Voir **[Annualisation observée](observed-annualization.md)** pour la dérivation et des exemples détaillés.

---

## 🎛️ Équivalent en traitement du signal — Un momentum normalisé par son propre bruit {: #signal-processing-equivalent }

Le signal de graphique **Ratio de Sharpe glissant** est le rapport de deux fenêtres rectangulaires de $w$ observations (90 par défaut)
sur les mêmes rendements excédentaires :

$$
S_t^{(w)} = \frac{\text{MA}_w(R - r_{period})_t}{\sigma_t^{(w)}} \times \sqrt{f}
$$

- **Le numérateur est un momentum.** Pour de petits rendements $\sum R \approx \ln(P_t / P_{t-w})$, la moyenne sur fenêtre est donc
  proche d'un [taux de variation (ROC)](../indicators/roc.md) sur $w$ observations, divisé par $w$ : un filtre en peigne sur le logarithme
  du prix, qui répond à sa tendance et annule tout cycle dont la période divise $w$.
- **Le dénominateur est un contrôle automatique de gain.** Diviser par la [volatilité glissante](volatility.md#signal-processing-equivalent)
  ramène le momentum au niveau de bruit de la même fenêtre, comme le fait le [NATR](../indicators/natr.md) avec les amplitudes.

La ligne se lit donc comme un rapport signal/bruit : quelle part du mouvement de la fenêtre était de la dérive et quelle part du bruit. Une
fenêtre dont les rendements sont tous égaux n'a pas de bruit par lequel diviser, et la ligne n'y a pas de valeur.

---

## ⚠️ Limites {: #limitations }

### 📊 Pénalité symétrique {: #symmetric-penalty }

Le ratio de Sharpe pénalise la **volatilité à la hausse** autant que la volatilité à la baisse. Un actif qui connaît fréquemment des pics à la hausse (très souhaitable !) aura un ratio de Sharpe inférieur à celui d'un actif présentant le même rendement et moins de mouvements à la hausse.

→ Pour les distributions de rendement asymétriques, préférez le **[ratio de Sortino](sortino-ratio.md)**.

### 📈 Sensibilité aux valeurs aberrantes {: #sensitivity-to-outliers }

Quelques rendements extrêmes peuvent fortement déformer l'écart-type, rendant le ratio de Sharpe instable sur de courtes périodes.

### 🔄 Dépendance à la période d'observation {: #time-period-dependency }

Le ratio de Sharpe peut varier considérablement selon la fenêtre d'observation. Une stratégie affichant un excellent ratio de Sharpe sur 5 ans peut avoir un faible ratio de Sharpe sur 1 an (ou inversement).

---

## 🔗 Voir aussi {: #related }

- 📊 **[Ratio de Sortino](sortino-ratio.md)** — Variante uniquement à la baisse
- ➗ **[Gains contre pertes (Omega)](omega-ratio.md)** — Gains au-dessus du même taux, contre déficits en dessous de celui-ci
- 📊 **[Volatilité](volatility.md)** — Le dénominateur du ratio de Sharpe
- 📈 **[Rendements](../../fundamentals/returns.md)** — Le numérateur du ratio de Sharpe
