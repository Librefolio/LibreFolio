# 🚫 Exclusions {: #exclusions }

Un actif peut sortir de l’analyse à deux moments différents, et la distinction est enregistrée.

**Avant toute tentative de calcul de métrique**, lorsque ses données sources ne peuvent pas en soutenir une : aucun prix exploitable, aucune conversion de devise exploitable, une devise invalide. Ces actifs sont signalés comme actifs inutilisables, chacun portant son motif.

**Lorsque le périmètre est résolu**, si l’actif ne dispose d’aucune série de rendements préparée exploitable. Le périmètre demandé est alors réduit aux actifs qui subsistent, chaque exclusion conserve son motif, et un avertissement par motif nomme exactement les actifs écartés.

Dans aucun des deux cas l’analyse ne refuse de s’exécuter : elle s’exécute sur ce qui reste et le dit. Un actif exclu constitue un changement dans *ce qui a été mesuré*, et c’est pourquoi il fait sortir de l’état propre tout résultat dont il a changé la mesure — et seulement ceux-là.

---

## 🎯 Quels résultats portent une exclusion {: #which-results-carry-an-exclusion }

Une exclusion est un trou dans les séries par actif du périmètre : les séries de rendements de chaque position, alignées sur le [calendrier partagé](alignment.md#alignment-what-missing-data-actually-costs). Tout résultat construit à partir de ces séries en hérite — l’actif est listé comme exclu, l’avertissement qui le nomme accompagne le résultat, et le résultat est `partial`. Cela couvre la corrélation, la contribution au risque, le risque/rendement et la simulation ; les KPI, la valeur à risque et la comparaison rejouées sur la composition actuelle, c’est-à-dire les pondérations d’aujourd’hui appliquées à ces séries ; les analyses d’un ensemble d’actifs choisis directement ; et les analyses d’une *tranche* d’un portefeuille, une sélection de ses positions. Une tranche ne peut pas être découpée dans l’historique propre du portefeuille ; même en mode historique, elle est donc rejouée à partir des séries des positions sélectionnées.

L’exception est le mode historique d’un portefeuille dans son ensemble — tous ses courtiers ou une sélection de ceux-ci, mais pas une tranche de ses positions. Là, quatre analyses lisent l’historique de rendements du portefeuille lui-même, son [rendement pondéré par le temps](../../performance-metrics/portfolio-engine/twrr.md) (TWRR), sur ses [jours d’observation](alignment.md#coverage), au lieu des séries par actif : les KPI (volatilité, Sharpe, Sortino, …), la [valeur à risque](../value-at-risk/index.md) historique et la [VaR conditionnelle](../conditional-value-at-risk.md), le repli et la comparaison à un indice de référence, qui n’ajoute que la série propre de l’indice de référence. Cet historique valorise déjà chaque position — une position sans cotation de marché à la valeur de son dernier achat ou de sa dernière vente, ou à son coût lorsqu’elle n’a connu ni achat ni vente —, de sorte qu’un actif absent des séries par actif ne coûte rien en valeur à ces quatre analyses : au plus, les jours où seul cet actif était coté cessent d’être des jours d’observation, et leurs rendements sont enchaînés dans le suivant. Elles n’héritent ni de l’exclusion ni de l’avertissement qui la nomme, ni de l’avertissement selon lequel la part de la composition actuelle comptée à rendement nul inclut de la valeur en transit, une affirmation sur une composition qu’elles n’utilisent jamais. La même requête signale toujours l’exclusion sur chaque résultat qui lit les séries par actif. Ce qui peut encore rendre ces quatre analyses `partial`, ce sont les données derrière l’historique du portefeuille lui-même et, pour la comparaison, la préparation de son indice de référence — voir [Interprétation](result-status.md#interpretation).

Les tests de résistance appliquent leurs propres règles. Un [rejeu historique](../historical-replay/index.md) prépare ses propres séries sur la fenêtre de son épisode et laisse de côté — pour ses propres raisons, nommées dans ses propres avertissements — les actifs qu’il ne peut pas valoriser aux deux extrémités de cette fenêtre. Un [choc hypothétique](../hypothetical-shock.md) ne lit aucune série de rendements du tout : il applique ses chocs à chaque position via la classification de la position ; une exclusion des séries par actif ne lui coûte donc rien, et il n’hérite ni de l’exclusion ni de son avertissement.

---

## 🏷️ Motifs d’exclusion {: #exclusion-reasons }

Chaque actif exclu porte un motif, et chaque motif dispose de sa propre phrase dans l’avertissement :

| Motif | Pourquoi l’actif a été écarté |
|---|---|
| `no_price_source` | Aucune source de prix ne lui est affectée et aucun prix n’a jamais été enregistré pour lui. Rien n’est configuré pour le valoriser ; il s’agit donc d’un état permanent plutôt que d’une lacune dans les données — typiquement un investissement privé, comme un prêt de crowdfunding, qu’aucun marché ne cote. |
| `missing_price` | Il possède une source de prix, ou des prix enregistrés, mais aucun prix exploitable pour la période : la source n’a rien renvoyé pour lui, ou tous les prix enregistrés tombent après la période. |
| `missing_fx` | Ses prix n’ont pas pu être convertis dans la devise cible. |
| `invalid_currency` | Ses prix ne portent aucune devise valide. |
| `insufficient_history` | L’historique de la période est insuffisant pour lui fournir une série de rendements exploitable. |

Des prix enregistrés uniquement *avant* la période ne provoquent jamais d’exclusion : le dernier d’entre eux est reporté dans la période, comme décrit sous [Alignement](alignment.md#alignment-what-missing-data-actually-costs). Seul le résultat permet de distinguer les deux premiers motifs : dans son rapport sur les données sources, un actif que rien ne valorise est toujours listé parmi les actifs inutilisables comme `missing_price`.

---

## ⚖️ Le poids exclu {: #excluded-weight }

Les analyses de la composition actuelle qui indiquent des pondérations — la contribution au risque et le risque/rendement — conservent une position exclue à sa pondération et la comptent à rendement nul : les chiffres qu’elles calculent sont exactement ceux que donnerait le même argent détenu en liquidités. Le résultat nomme cette part séparément. `excluded_weight` est la somme des pondérations des positions du périmètre laissées sans série, et il est indiqué à côté de `cash_weight`, le résidu à rendement nul : la part de la valeur du périmètre détenue en dehors des positions qui ont une série — liquidités, toute valeur en transit et les positions exclues. Dans chaque résultat que produisent ces deux analyses, le poids exclu fait partie de ce résidu. Les deux ne pourraient manquer de s’emboîter que si les positions valaient plus que la valeur nette — un solde de trésorerie négatif non compensé par de la valeur en transit — et, dans ce cas, aucune des deux analyses ne produit de résultat : il revient `unavailable`. Les sélections sans pondérations, comme un ensemble d’actifs choisis directement, ne portent ni l’un ni l’autre.
