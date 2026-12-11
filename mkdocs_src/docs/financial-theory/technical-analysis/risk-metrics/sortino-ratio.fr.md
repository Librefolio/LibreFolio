# 📊 Ratio de Sortino

Le ratio de Sortino est une modification du ratio de Sharpe qui ne pénalise que la **volatilité à la baisse**. Il reconnaît que les investisseurs se préoccupent avant tout des pertes, et non des surprises à la hausse.

---

## 🔢 Formule {: #formula }

$$
So = \frac{R_p - R_f}{\sigma_d}
$$

où :

- $R_p$ = rendement du portefeuille (annualisé)
- $R_f$ = taux sans risque (ou rendement minimal acceptable)
- $\sigma_d$ = **déviation à la baisse** (annualisée)

Dans LibreFolio, le seuil est le **taux sans risque** du lecteur : l'unique taux annuel fixe défini dans le champ de taux de chaque page de risque (sous la ligne de période dans l'onglet Risque d'un actif unique, à côté de **Comparer avec** sur les autres pages), 0 % tant qu'il n'est pas défini, et la même valeur que le $R_f$ du ratio de Sharpe et que le seuil de [Gains contre pertes (Omega)](omega-ratio.md) et de la semi-déviation. Quel taux choisir, et pourquoi un bon du Trésor à court terme plutôt qu'une obligation à long terme, est expliqué dans [Le taux sans risque](sharpe-ratio.md#risk-free-rate).

!!! info "Comment le seuil entre dans le calcul"

    Le seuil — le rendement minimal acceptable — est fourni sous forme de taux **annuel effectif** et converti en taux **effectif par période** par la même conversion que celle utilisée par le ratio de Sharpe :

    $$
    r_{period} = (1 + r_{annual})^{1/f} - 1
    $$

    où $f$ est le même facteur d'annualisation que celui qui met à l'échelle la déviation à la baisse, mesuré à partir des données observées — voir [Annualisation observée](observed-annualization.md). Ce seuil par période est ensuite soustrait de chaque rendement de période, à la fois dans les rendements excédentaires et à l'intérieur de la déviation à la baisse ci-dessous, de sorte qu'une définition unique de ce qui est « acceptable » régit le numérateur comme le dénominateur.

### 📐 Déviation à la baisse {: #downside-deviation }

$$
\sigma_d = \sqrt{\frac{1}{N} \sum_{i=1}^{N} \min(R_i - R_f, 0)^2}
$$

Seuls les rendements **inférieurs** au seuil contribuent à la déviation à la baisse. Les rendements supérieurs au seuil contribuent pour zéro.

---

## ⚖️ Deux conventions de déviation à la baisse {: #two-downside-conventions }

Deux grandeurs différentes sont couramment appelées « déviation à la baisse », et elles diffèrent de deux manières — l'une négligeable, l'autre décisive.

| | Point de référence | Diviseur |
|---|---|---|
| **Convention du seuil** (utilisée ici) | Un seuil **choisi** — le rendement minimal acceptable | $N$, toutes les observations |
| **Convention de la moyenne** | La **moyenne de l'échantillon de la série elle-même** | $N - 1$, soit le nombre d'observations moins un |

**C'est le diviseur qui constitue la différence négligeable.** Lorsque le seuil coïncide avec la moyenne de l'échantillon, les deux résultats ne diffèrent que par le facteur $\sqrt{N/(N-1)}$ — sur une année d'observations quotidiennes, environ deux millièmes. C'est un choix comptable, non un changement de signification.

**C'est le point de référence qui constitue la différence décisive**, et l'écart qu'il ouvre n'a pas de borne supérieure. Les valeurs suivantes découlent directement des deux définitions appliquées à des séries construites — ce sont des calculs qu'un lecteur peut refaire, et non le résultat d'une exécution de LibreFolio :

| Série sur 250 observations | Convention de la moyenne | Convention du seuil (seuil $= 0$) |
|---|---|---|
| **Perd exactement 0,5 % chaque jour** | **0,000000** | **0,005000** |
| Alterne $+1\%$ et $-1\%$ autour de zéro | 0,007085 | 0,007071 |
| Gagne exactement 0,5 % chaque jour | 0,000000 | 0,000000 |

La première ligne contient tout l'argument. Un portefeuille qui perd un demi pour cent **chaque jour de l'année** ne s'écarte jamais de sa propre moyenne, car sa moyenne *est* cette perte quotidienne — la convention de la moyenne mesure donc son risque de baisse comme exactement nul. La convention du seuil, à qui l'on demande dans quelle mesure la série est passée sous zéro, répond qu'elle est passée dessous chacun des 250 jours.

!!! warning "Ce ne sont pas deux estimations d'une même grandeur"

    Les deux conventions répondent à des questions différentes. Mesurer par rapport à la moyenne de la série revient à demander *à quel point je suis irrégulier par rapport à moi-même* ; mesurer par rapport à un seuil choisi revient à demander *de combien je tombe sous ce que j'ai demandé*. Seule la seconde peut signaler que perdre régulièrement est un risque — la première, par construction, ne peut pas voir une perte qui ne varie jamais.

    Aucune n'est fausse en général. La convention de la moyenne appartient naturellement à l'optimisation de portefeuille, où la grandeur minimisée est la dispersion autour de la moyenne que l'allocation atteint. La question traitée par cette page est l'autre : le seuil est quelque chose que l'investisseur énonce à l'avance, et le ratio rend compte du résultat par rapport à lui.

LibreFolio utilise la **convention du seuil avec le diviseur $N$** — la formule donnée ci-dessus. Le seuil est un paramètre explicite de l'analyse et vaut zéro tant qu'on ne lui donne pas une autre valeur ; par défaut, la question posée est donc de savoir de combien le portefeuille est tombé sous le seuil de rentabilité et si son résultat était au-dessus de celui-ci.

---

## 💡 Interprétation {: #interpretation }

| Ratio de Sortino | Ce que signifie la valeur |
|---|---|
| $< 0$ | Le rendement est resté sous le seuil : le numérateur est négatif, quelle que soit la déviation à la baisse obtenue |
| $0 - 1.0$ | Moins d'une unité de rendement excédentaire par unité de déviation à la baisse |
| $1.0 - 2.0$ | Une à deux unités de rendement excédentaire par unité de déviation à la baisse |
| $> 2.0$ | Plus de deux unités de rendement excédentaire par unité de déviation à la baisse — rare sur de longues périodes, et beaucoup moins rare sur des périodes courtes et favorables |

!!! warning "Lisez l'échelle avant de lire le nombre"

    Ces plages sont exprimées en unités de déviation **à la baisse** ; un ratio de Sortino et un ratio de Sharpe de même valeur numérique n'énoncent donc pas la même chose au sujet d'un portefeuille. Et comme pour tout ratio de cette famille, la valeur dépend de la fenêtre et de la classe d'actifs sur laquelle elle a été mesurée : une courte période favorable et un cycle de marché complet ne produisent pas de chiffres comparables, même pour un même portefeuille. Le tableau dit ce que le nombre *est*, pas s'il est bon.

!!! example "Exemple numérique"

    Rendement du portefeuille : 12 %, taux sans risque : 3 %, déviation à la baisse : 10 %

    $$So = \frac{0.12 - 0.03}{0.10} = 0.90$$

    À comparer avec le ratio de Sharpe (si σ totale = 15 %) : $S = 0.60$. Le ratio de Sortino est plus élevé parce que la volatilité à la hausse est exclue.

---

## 📊 Ratio de Sharpe vs ratio de Sortino {: #sharpe-vs-sortino }

| Aspect | Ratio de Sharpe | Ratio de Sortino |
|--------|--------|---------|
| **Mesure du risque** | Écart type total | Déviation à la baisse uniquement |
| **Pénalise la hausse ?** | Oui ❌ | Non ✅ |
| **Idéal pour** | Distributions de rendements symétriques | Rendements asymétriques / dissymétriques |
| **Exemple** | Indice de marché large | Stratégies sur options, portefeuilles concentrés |

### 🔑 Quand préférer le ratio de Sortino {: #when-to-prefer-sortino }

- **Distributions dissymétriques** : stratégies présentant des gains importants occasionnels mais des pertes maîtrisées
- **Portefeuilles à base d'options** : des profils de gain intrinsèquement asymétriques
- **Actions de croissance** : tendance à avoir des distributions de rendements asymétriques à droite
- **Tout investisseur** qui se soucie davantage du risque de baisse que du risque total

---

## 🎛️ Équivalent en traitement du signal — Un détecteur RMS à demi-onde {: #signal-processing-equivalent }

Le signal de graphique **Semi-écart glissant** ne garde que la part de chaque rendement située sous l'objectif, l'élève au carré, en fait
la moyenne sur une fenêtre rectangulaire de $w$ observations (30 par défaut) et en prend la racine :

$$
d_t^{(w)} = \sqrt{\frac{1}{w}\sum_{i=t-w+1}^{t} \min(R_i - R_f,\ 0)^2}\ \times \sqrt{f}
$$

Le $\min(\cdot, 0)$ est un **redresseur à demi-onde** : la moitié supérieure de l'onde est coupée avant de mesurer la puissance, si bien qu'une
hausse n'ajoute rien et qu'une baisse ajoute son carré. Le diviseur est la fenêtre entière $w$, et non le nombre de baisses — la
convention de [Deux conventions de déviation à la baisse](#two-downside-conventions) — si bien qu'une fenêtre sans une seule baisse lit
zéro, une valeur définie.

Face à la [volatilité glissante](volatility.md#signal-processing-equivalent), qui mesure l'énergie des deux moitiés
autour de leur moyenne, l'écart entre les deux lignes lit l'asymétrie de la fenêtre. Pour des rendements répartis également autour
de l'objectif, le semi-écart vaut environ $\sigma/\sqrt{2}$ ; bien en dessous, l'énergie se trouvait dans les hausses.

---

## ⚠️ Limites {: #limitations }

!!! warning "Biais des petits échantillons"

    La déviation à la baisse exige un nombre suffisant de points de données sous le seuil. Avec peu de rendements négatifs (par exemple, de courtes périodes de marché haussier), l'estimation devient peu fiable et le ratio de Sortino peut être anormalement élevé et induire en erreur.

---

## 🔗 Voir aussi {: #related }

- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — Variante en volatilité totale
- ➗ **[Gains contre pertes (Omega)](omega-ratio.md)** — Le même numérateur, rapporté au déficit moyen plutôt qu'à la semi-déviation
- 📊 **[Volatilité](volatility.md)** — Comprendre l'écart type
- 📈 **[Perte maximale](max-drawdown.md)** — Une autre mesure axée sur le risque de baisse
