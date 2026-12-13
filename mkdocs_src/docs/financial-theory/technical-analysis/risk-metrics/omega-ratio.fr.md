# ➗ Gains contre pertes (Omega)

Le ratio Omega met en regard tout ce qu'une série a gagné au-dessus d'un seuil et tout ce qu'elle a perdu en dessous. Il répond à une question que tout investisseur se pose sans le moindre outil statistique : *pour chaque euro perdu lors des mauvais jours, combien ont été gagnés lors des bons ?*

Contrairement aux ratios de [Sharpe](sharpe-ratio.md) et de [Sortino](sortino-ratio.md), il ne divise aucune moyenne par une dispersion. Il compare deux sommes des mêmes rendements, découpées à un même seuil, et lit donc la distribution **tout entière** — la taille de chaque gain et de chaque perte — plutôt que ses deux premiers moments.

---

## 🔢 Formule {: #formula }

Pour $N$ rendements de période $r_1, \dots, r_N$ et un seuil par période $\tau$ :

$$
\Omega(\tau) = \frac{\sum_{i=1}^{N} \max(r_i - \tau,\ 0)}{\sum_{i=1}^{N} \max(\tau - r_i,\ 0)}
$$

Le numérateur additionne de combien chaque observation est montée **au-dessus** du seuil ; le dénominateur additionne de combien chacune est descendue **en dessous**. Une observation exactement sur le seuil n'ajoute rien ni d'un côté ni de l'autre. C'est ce que calcule `omega_ratio()`, dans `backend/app/services/risk/metrics.py`.

### 🎯 Le seuil {: #threshold }

Le seuil n'est pas choisi au cas par cas. C'est le **taux sans risque** du lecteur — le taux unique de toutes les pages de risque, celui qu'utilisent le [ratio de Sortino](sortino-ratio.md) et la semi-déviation ; voir [Le taux sans risque](sharpe-ratio.md#risk-free-rate).

Le moteur le reçoit comme paramètre `target_annual_return`, un taux **annuel effectif** $R_f$, et le convertit en taux effectif par période via le facteur d'annualisation observé $f$ de la série :

$$
\tau = (1 + R_f)^{1/f} - 1
$$

C'est la même conversion que pour le ratio de Sharpe et le ratio de Sortino, via la même fonction (`daily_risk_free_rate`), si bien que les trois mesures appliquent un même taux à une même période — voir [Annualisation observée](observed-annualization.md) pour $f$.

!!! info "Le ratio lui-même n'est pas annualisé"

    Le facteur $f$ n'intervient **que** par $\tau$. Les deux sommes portent sur les mêmes observations, leur rapport est donc un nombre pur, sans unité de temps : il n'y a rien à mettre à l'échelle par $\sqrt{f}$ ni par $f$.

    Deux Omega mesurés sur des fenêtres de longueurs différentes sont donc directement comparables en tant que ratios — même si la fenêtre la plus courte est la moins fiable.

Au taux par défaut de 0 %, $\tau = 0$, et la formule divise simplement la somme des gains par la somme des pertes.

!!! example "Exemple numérique"

    Cinq rendements quotidiens : $+2\%$, $-1\%$, $+1\%$, $-0.5\%$, $+0.5\%$, à un taux sans risque de 0 %.

    $$
    \Omega = \frac{2 + 1 + 0.5}{1 + 0.5} = \frac{3.5}{1.5} \approx 2.33
    $$

    Pour chaque unité perdue lors des deux mauvais jours, environ 2,33 unités ont été gagnées lors des trois bons jours.

---

## 💡 Comment le lire {: #interpretation }

La valeur de référence est **1×** : les gains au-dessus du seuil égalent les pertes en dessous.

| Omega | Ce que signifie la valeur |
|---|---|
| $< 1$ | Les pertes sous le seuil l'emportaient sur les gains au-dessus : au total, la série a fait moins bien que le taux sans risque |
| $= 1$ | Gains et pertes s'équilibrent exactement : le rendement moyen égale le seuil |
| $> 1$ | Les gains l'emportaient sur les pertes : *1,25×* signifie que pour chaque unité perdue sous le seuil, 1,25 a été gagné au-dessus |

L'application écrit le chiffre comme un multiple à deux décimales — *1,25×* — et la phrase du bloc le lit ainsi : *pour chaque unité perdue lors des mauvais jours, 1,25 a été gagné lors des bons jours*.

Avec un taux sans risque non nul, la phrase nomme le taux utilisé pour la réponse : un « mauvais jour » est alors tout jour sous ce taux, pas seulement un jour qui a perdu de l'argent.

Le ratio n'est jamais négatif (les deux sommes sont positives ou nulles) et n'a pas de borne supérieure : une série dont les rares manques sont minuscules peut afficher un Omega très grand. C'est une lecture exacte de la période, mais d'un petit dénominateur — le cas à regarder deux fois.

---

## 🔗 Relation avec le ratio de Sortino et la semi-déviation {: #relation-to-sortino }

Omega et le ratio de Sortino partagent leur seuil, et par là même leur signe. En divisant le numérateur et le dénominateur de $\Omega$ par $N$ et en réarrangeant, on obtient :

$$
\Omega - 1 = \frac{\sum_i (r_i - \tau)}{\sum_i \max(\tau - r_i,\ 0)} = \frac{\bar r - \tau}{LPM_1(\tau)}
\qquad\text{où}\qquad
LPM_1(\tau) = \frac{1}{N}\sum_{i=1}^{N} \max(\tau - r_i,\ 0)
$$

Le ratio de Sortino a le **même numérateur** sur une autre mesure des manques :

$$
So = \frac{\bar r - \tau}{\sqrt{LPM_2(\tau)}}\cdot\sqrt{f}
\qquad\text{où}\qquad
LPM_2(\tau) = \frac{1}{N}\sum_{i=1}^{N} \min(r_i - \tau,\ 0)^2
$$

et $\sqrt{LPM_2(\tau)}\cdot\sqrt{f}$ est la semi-déviation annualisée, la [déviation à la baisse](sortino-ratio.md#downside-deviation) que publient à la fois le ratio de Sortino et le bloc « Comment évolue-t-il ? ».

Trois conséquences en découlent, chacune exacte :

- **Le même signe.** $\Omega > 1$ exactement lorsque le ratio de Sortino est positif, $\Omega = 1$ exactement lorsqu'il est nul, et $\Omega < 1$ exactement lorsqu'il est négatif.
- **Le même vide.** Les deux sont indéfinis dans un seul cas : aucune observation sous le seuil. Le code teste ce cas une fois, sur la semi-déviation (`_no_downside`), pour les deux mesures — l'application n'affiche donc jamais un ratio de Sortino manquant à côté d'un Omega énorme.
- **Une pondération différente des pertes.** $LPM_1$ est le manque *moyen* ; $LPM_2$ élève chaque manque au carré avant de faire la moyenne, si bien que quelques pertes profondes dominent cette mesure.

    Deux séries ayant le même rendement excédentaire moyen et le même total de manques ont le même Omega ; celle dont les manques se concentrent sur quelques grandes journées a un ratio de Sortino plus faible. Lus ensemble, les deux disent si les pertes ont été nombreuses et petites, ou peu nombreuses et grandes.

---

## 📍 Où il apparaît {: #where-it-appears }

| Surface | Ce qu'elle affiche | Calculé par |
|---|---|---|
| Onglet Risque, bloc « Comment évolue-t-il ? » | La carte *À quoi ressemblaient les jours* (nom technique *Gains contre pertes · Omega*), et la phrase de titre du bloc | `historical_kpi` (champ `omega_ratio`), sur la série du périmètre |
| Onglet Corrélation, tableau « Comment chacun a-t-il bougé ? » | La colonne *Gains / pertes*, une valeur par actif sélectionné | `asset_set_kpi`, un `omega_ratio` par élément |
| Graphique d'actif, signal **Gains / pertes glissants (Oméga)** | Une courbe du ratio sur une fenêtre glissante, avec une ligne de référence à **1×** (*Gains = pertes*) | Signal `RISK_ROLLING_OMEGA` (`rolling_omega_values`) |

Dans l'onglet Risque, la série est la série historique que lisent les cartes « Quel mal cela peut-il faire ? » :

- le rendement pondéré dans le temps d'un portefeuille ou d'un compte courtier ;
- les rendements de prix sur un actif ;
- les pondérations du jour rejouées, sur un portefeuille restreint à certains de ses actifs — voir la page [Perte maximale](max-drawdown.md#formula).

Dans l'onglet Corrélation, chaque actif est mesuré sur ses propres rendements de prix, sur le calendrier commun de la sélection.

### 📈 Le signal glissant {: #rolling-signal }

Le signal du graphique applique la même formule à chaque fenêtre de $w$ rendements de prix consécutifs — 90 par défaut, entre 2 et 500 — et trace le résultat à la fin de chaque fenêtre. Son seuil est le taux sans risque du lecteur, partagé avec les pages de risque (le paramètre est déclaré avec `x-control: "risk_free_rate"`), et non un champ du signal.

- Une fenêtre **sans aucun rendement sous le seuil** n'a pas de valeur à cet endroit (`null`, jamais une valeur de remplacement), et le signal porte l'avertissement `undefined_metric_window` avec le nombre de fenêtres indéfinies. C'est seulement quand **toutes** les fenêtres sont indéfinies que le signal est indisponible dans son ensemble.
- L'axe part de 0 et le niveau de référence se situe à **1×** : au-dessus, la fenêtre a gagné davantage qu'elle n'a perdu.
- Avec une fenêtre courte sur une période calme, le dénominateur peut ne contenir qu'un ou deux petits manques, et la courbe présente un pic. Le pic est un effet arithmétique réel ; fixer l'échelle de l'axe à la main ramène la zone autour de 1 dans le champ de vision.

---

## 🎛️ Équivalent en traitement du signal — les deux demi-redressements comparés {: #signal-processing-equivalent }

L'Omega glissant décompose chaque rendement excédentaire en ses deux parties **redressées en demi-onde**, additionne chacune sur la même fenêtre rectangulaire, et divise une somme par l'autre :

$$
\Omega_t^{(w)} = \frac{\sum_{i} \max(R_i - \tau,\ 0)}{\sum_{i} \max(\tau - R_i,\ 0)}, \qquad i = t-w+1, \dots, t
$$

C'est ainsi que se construit le [RSI](../indicators/rsi.md), sur des rendements plutôt que des variations de prix : à un seuil nul, Omega joue le rôle de la force relative $RS$ du RSI. Sur l'échelle du RSI, $100\,\Omega / (1 + \Omega)$, l'exemple ci-dessus ($\Omega \approx 2.33$) se situe à 70, la ligne de surachat.

La [page du RSI](../indicators/rsi.md) lisse plutôt chaque moitié avec la moyenne exponentielle de Wilder : la fenêtre rectangulaire oublie une grande journée d'un coup après $w$ observations, là où le RSI la laisse s'estomper.

---

## ➖ Quand il est vide {: #when-it-is-blank }

Omega est indéfini — `null`, affiché « — » — lorsque **aucune observation n'est tombée sous le seuil**. Le dénominateur est nul, et un ratio sur rien n'est pas un grand nombre : c'est l'absence de nombre.

Le résultat porte alors l'avertissement `omega_undefined` — dans le tableau de l'onglet Corrélation, un avertissement de ce code nommant les actifs concernés. Il ne marque pas le résultat comme partiel : la série est complète, elle n'est simplement jamais descendue sous le taux.

À un taux sans risque de 0 %, cela signifie une période sans une seule observation perdante. Avec un taux positif, c'est encore plus rare, car tout rendement inférieur au taux — même un petit gain — est un manque.

---

## ⚠️ Limites {: #limitations }

!!! warning "Sensible à un petit dénominateur"

    La stabilité du ratio n'est pas meilleure que celle de la somme des manques. Sur une fenêtre courte, ou une période calme avec peu de jours sous le seuil, un mauvais jour de plus peut le faire varier fortement. Le chiffre décrit la période ; ce n'est pas une propriété de l'actif.

!!! warning "Il dépend du seuil"

    Omega est une fonction de $\tau$, pas un nombre unique : relever le taux sans risque fait passer des gains au dénominateur et abaisse le ratio. Deux Omega ne sont comparables que s'ils sont mesurés au même taux — c'est pourquoi l'application affiche le taux utilisé pour la réponse.

!!! warning "Il ignore l'ordre des jours"

    Comme le ratio de Sortino et la [valeur à risque](value-at-risk/index.md), Omega lit la distribution, pas le chemin : mélangez les rendements et il ne bouge pas. La profondeur et la durée des chutes relèvent de la [perte maximale](max-drawdown.md).

---

## 🔗 Voir aussi {: #related }

- 📊 **[Ratio de Sortino](sortino-ratio.md)** — le même numérateur, sur la semi-déviation
- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — où le taux sans risque est expliqué
- 🌗 **[La forme des journées](return-shape.md)** — les autres mesures de « Comment évolue-t-il ? »
- 🗓️ **[Annualisation observée](observed-annualization.md)** — le facteur qui convertit le taux annuel en seuil
