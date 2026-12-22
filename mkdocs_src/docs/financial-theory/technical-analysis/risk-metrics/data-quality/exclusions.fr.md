# 🚫 Exclusions {: #exclusions }

Un actif peut sortir de l'analyse à deux moments différents, et la distinction est enregistrée :

- **Avant toute tentative de calcul d'un indicateur**, lorsque ses données sources ne permettent pas d'en produire un : pas de prix exploitable, pas de conversion de devise exploitable, une devise invalide. Ils sont signalés comme actifs inexploitables, chacun portant sa raison.
- **Lorsque le périmètre est résolu**, si l'actif ne dispose d'aucune série de rendements préparée exploitable. Le périmètre est réduit aux actifs qui subsistent, chaque exclusion conserve sa raison, et un avertissement par raison nomme les actifs écartés.

Dans aucun des deux cas l'analyse ne refuse de s'exécuter : elle s'exécute sur ce qui reste et le dit. Un actif exclu modifie *ce qui a été mesuré*, il force donc hors de l'état propre tout résultat dont il a modifié la mesure — et uniquement ceux-là.

---

## 🎯 Quels résultats portent une exclusion {: #which-results-carry-an-exclusion }

Une exclusion est un trou dans les séries par actif du périmètre : la série de rendements de chaque position, alignée sur le [calendrier partagé](alignment.md#alignment-what-missing-data-actually-costs). Chaque résultat construit à partir de ces séries en hérite : l'actif est listé comme exclu, l'avertissement qui le nomme accompagne le résultat, et le résultat est `partial`.

Cela couvre :

- la corrélation, la contribution au risque, le couple risque/rendement et la simulation ;
- les KPI, la valeur à risque et la comparaison rejouée sur la composition actuelle — les poids du jour sont appliqués à ces séries ;
- les analyses d'un ensemble d'actifs choisis directement.

### 📜 Le mode historique d'un portefeuille {: #the-historical-mode-of-a-whole-portfolio }

L'exception est le mode historique d'un portefeuille : tous ses courtiers, une sélection de ceux-ci, ou un *sous-ensemble*, c'est-à-dire une sélection de ses actifs. Là, quatre analyses lisent le [rendement pondéré par le temps](../../performance-metrics/portfolio-engine/twrr.md) (TWRR) propre au portefeuille sur ses [jours d'observation](alignment.md#coverage), au lieu des séries par actif :

- les KPI (volatilité, Sharpe, Sortino, …) ;
- la [valeur à risque](../value-at-risk/index.md) historique et la [VaR conditionnelle](../conditional-value-at-risk.md) historique ;
- le repli ;
- la comparaison à un indice de référence, qui n'ajoute que la propre série de l'indice.

Pour un sous-ensemble, cet historique ne contient que les actifs sélectionnés, jour par jour, y compris ceux vendus pendant la période. Lorsque la valeur du sous-ensemble n'est pas connue un jour donné, par exemple parce qu'un taux de change manque, ces quatre analyses ne sont pas calculées.

Cet historique valorise déjà chaque position — une position sans cotation de marché est valorisée au prix de son dernier achat ou de sa dernière vente, ou à son coût lorsqu'elle n'a ni l'un ni l'autre.

Ainsi, un actif manquant dans les séries par actif ne coûte rien en valeur à ces quatre analyses : au plus, les jours où seul cet actif était coté cessent d'être des jours d'observation, et leurs rendements sont chaînés au jour suivant.

Ces quatre analyses n'héritent ni de l'exclusion ni de l'avertissement qui la nomme. Elles ne portent pas non plus l'avertissement selon lequel la part de la composition actuelle comptée à rendement nul inclut de la valeur en transit : une affirmation à propos d'une composition qu'elles n'utilisent jamais. La même requête signale néanmoins l'exclusion sur chaque résultat qui lit les séries par actif.

Ce qui peut encore rendre ces quatre analyses `partial`, ce sont les données qui sous-tendent l'historique du portefeuille lui-même et, pour la comparaison, la préparation de son indice de référence — voir [Statut du résultat](result-status.md#interpretation).

### ⚡ Les tests de stress {: #the-stress-tests }

Les tests de stress appliquent leurs propres règles :

- Un [rejeu historique](../historical-replay/index.md) prépare ses propres séries sur la fenêtre de son épisode. Il écarte les actifs qu'il ne peut pas valoriser aux deux extrémités de cette fenêtre, pour ses propres raisons, nommées dans ses propres avertissements.
- Un [choc hypothétique](../hypothetical-shock.md) ne lit aucune série de rendements : il applique un choc à chaque position via sa classification. Une exclusion des séries par actif ne lui coûte rien, et il n'hérite ni de l'exclusion ni de son avertissement.

---

## 🏷️ Raisons d'exclusion {: #exclusion-reasons }

Chaque actif exclu porte une seule raison, et chaque raison a sa propre phrase dans l'avertissement :

| Raison | Pourquoi l'actif a été écarté |
|---|---|
| `no_price_source` | Aucune source de prix ne lui est assignée et aucun prix n'a jamais été enregistré pour lui. Un état permanent plutôt qu'une lacune dans les données — typiquement un investissement privé, comme un prêt de crowdfunding, qu'aucun marché ne cote. |
| `missing_price` | Il dispose d'une source de prix, ou de prix enregistrés, mais d'aucun prix exploitable pour la période : la source n'a rien renvoyé pour lui, ou tous les prix enregistrés tombent après la période. |
| `missing_fx` | Ses prix n'ont pas pu être convertis dans la devise cible. |
| `invalid_currency` | Ses prix ne portent aucune devise valide. |
| `zero_price` | Il a un prix à zéro un jour que le calcul lit, ou part d'un zéro : aucun rendement ne peut en être calculé. La série du portefeuille compte encore ce jour-là. Dans le graphique risque/rendement au fil du temps, seules les fenêtres qui contiennent ce jour restent sans point. |
| `insufficient_history` | L'historique de la période est insuffisant pour lui donner une série de rendements exploitable. |

Les prix enregistrés uniquement *avant* la période ne provoquent jamais d'exclusion : le dernier d'entre eux est reporté dans la période, comme décrit dans [Alignement](alignment.md#alignment-what-missing-data-actually-costs).

Seul le résultat distingue les deux premières raisons : dans son rapport sur les données sources, un actif pour lequel aucun prix n'est disponible figure toujours parmi les actifs inexploitables en tant que `missing_price`.

---

## ⚖️ Le poids exclu {: #excluded-weight }

Les analyses de la composition actuelle qui expriment des poids — contribution au risque et risque/rendement — conservent une position exclue à son poids et la comptent à rendement nul. Les chiffres qu'elles calculent sont exactement ceux que donnerait le même argent placé en liquidités.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Le bloc « Suis-je aussi diversifié que je le pense ? » de l'onglet Risque du tableau de bord : trois cartes — le nombre effectif de positions, le ratio de diversification et la part non mesurée, répartie entre liquidités et positions sans prix — au-dessus des barres de poids en fonction de la contribution au risque par position et de la matrice de corrélation" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le résultat nomme cette part séparément, comme le fait la troisième carte ci-dessus :

- `excluded_weight` est la somme des poids des positions du périmètre laissées sans série — la partie *sans prix* de la carte ;
- `cash_weight` est le résidu à rendement nul : la part de la valeur du périmètre détenue hors des positions disposant d'une série — les liquidités, toute valeur en transit et les positions exclues.

Dans chaque résultat que produisent ces deux analyses, le poids exclu fait partie de ce résidu. L'emboîtement ne pourrait échouer que si les positions valaient plus que la valeur nette — un solde de trésorerie négatif non compensé par de la valeur en transit — et alors aucune des deux analyses ne produit de résultat : chacune renvoie `unavailable`.

Les sélections sans poids, comme un ensemble d'actifs choisis directement, ne portent ni l'un ni l'autre.
