# 🧩 Positions sans historique suffisant {: #holdings-without-enough-history }

Un épisode de 2008 ne peut pas être rejoué sur un fonds lancé en 2019 : il n'y a aucun rendement à appliquer. L'analyse ne comble pas le manque par une hypothèse et ne s'arrête pas : elle **écarte la position** et rejoue les autres.

Chaque position est jugée sur ses propres cotations, non sur le calendrier partagé. Elle ne participe que si elle est valorisée aux deux extrémités de la fenêtre, à sept jours calendaires près — ceux du [seuil d'obsolescence](../data-quality/freshness.md#staleness-threshold) : au début, une cotation dans les sept jours précédant le début de la fenêtre — ou, pour un historique qui commence à l'intérieur de la fenêtre, une première cotation au plus tard sept jours après le début de la fenêtre ; à la fin, une dernière cotation dans les sept jours précédant la fin de la fenêtre. Le test s'exécute avant la préparation des séries de rendements, et l'ordre importe. Les séries rejouées partagent un même calendrier (voir [Limites](index.md#limitations)) : une position démarrant tard, si elle était conservée, déplacerait le début de ce calendrier et raccourcirait le rejeu de toutes les autres positions pour s'ajuster au sien.

---

## 🏷️ Pourquoi une position est écartée {: #why-a-holding-is-left-out }

Chaque position écartée porte exactement une raison :

| Raison | Ce que montrent les cotations de la position |
|---|---|
| Aucun cours sur la période | Aucune cotation à l'intérieur de la fenêtre, ni dans les sept jours précédant son début. |
| Première cotation après le début de la période | Son historique commence à l'intérieur de la fenêtre, plus de sept jours après le début. |
| Aucun cours récent au début de la période | Elle a été cotée avant la fenêtre, mais pas dans les sept jours précédant son début — une lacune dans un historique plus ancien, ou un rythme clairsemé comme une NAV mensuelle. |
| Aucun cours récent à la fin de la période | Aucun cours dans les sept derniers jours de la fenêtre. Les cotations ne sont lues que jusqu'à la fin de la fenêtre, si bien qu'une lacune et une radiation se ressemblent à cet endroit et partagent cette raison. |
| Aucun taux de change vers votre devise | Aucun taux de change de sa devise vers la devise dans laquelle l'analyse est exprimée. |
| Écartée par vous | L'utilisateur l'a écartée manuellement, lorsque cela est possible — voir [Proxies](#proxies). |

---

## ⚖️ Ce qui prend sa place {: #what-takes-its-place }

Le sort d'une position écartée dépend de l'existence ou non de pondérations dans le rejeu.

**Sur un portefeuille** — l'onglet Risque du tableau de bord ou de la page d'un courtier — la position quitte le rejeu, mais sa pondération reste. La pondération exclue est ajoutée à la part de liquidités $c$, ce qui signifie qu'elle est rejouée comme **rapportant exactement zéro** sur tout l'épisode. Ce zéro appartient au total, non à la position : la position n'obtient aucun rendement propre, et les rendements par position ne listent que les positions rejouées — un zéro parmi elles énoncerait un rendement que personne n'a mesuré.

Ce traitement mérite qu'on s'y arrête, car il n'est pas neutre. Écarter une position ne rend pas le portefeuille plus petit ; cela met cette fraction du portefeuille à plat. Dans un épisode où tout a chuté, une position de 10 % maintenue à plat constitue l'affirmation implicite qu'elle aurait été le meilleur actif que vous déteniez. Personne ne fait cette affirmation volontairement — le moteur l'applique de lui-même — c'est pourquoi le résultat nomme chaque position écartée, avec sa raison et sa part de la valeur.

**Sur une sélection d'actifs sans pondérations** — l'[onglet Corrélation](../../../../user/assets/correlation/index.md) de la page Actifs — il n'y a pas de part de liquidités pour porter quoi que ce soit. L'actif est simplement omis : il n'obtient aucun rendement, et non un rendement nul, et les chiffres parlent pour les actifs rejoués. Une sélection n'a pas de composition à additionner, si bien que ces rendements par actif constituent la réponse entière.

---

## 🔎 Ce que montre le résultat {: #what-the-result-shows }

Sur ces trois onglets, le rejeu indique ce qu'il a écarté avant les chiffres qu'il rapporte :

- un avertissement **au-dessus de tout le reste** lorsque plus de la moitié de la valeur du portefeuille est écartée, précisant la part que le résultat couvre encore : au-delà de ce point, le total ne parle que pour une minorité du portefeuille, le reste étant maintenu à plat à côté ;
- dès qu'une position est écartée, un encadré **au-dessus du total, lorsqu'il y en a un, et du tableau** liste les positions écartées, **regroupées par raison**, chacune sous forme de badge avec son icône et son nom — pour un portefeuille, avec en plus sa part de la valeur, sous une ligne indiquant quelle part de la valeur est comptée comme liquidités à rendement nul. La [période commune](#the-common-period), lorsqu'elle existe, est proposée dans le même encadré ;
- le tableau ne liste que les positions **rejouées**, des pires aux meilleures — un clic sur le titre d'une colonne trie selon cette colonne — chacune sur une ligne : son **Poids** ; son **Rendement**, le sien sur la période ; sa **Contribution**, le produit du poids par ce rendement, de sorte que les contributions s'additionnent pour donner le total ; son **Impact**, le montant gagné ou perdu ; et son **Effet**, une barre dans une colonne que vous pouvez élargir en faisant glisser le bord de son titre. La barre montre la contribution pour un portefeuille et le rendement pour une sélection. Elle part d'une ligne de zéro au milieu de la colonne — les pertes à gauche en rouge, les gains à droite en vert — sur une échelle commune à toutes les lignes, la plus grande amplitude atteignant le bord. Une position écartée n'a [aucun rendement propre](#what-takes-its-place), elle n'obtient donc pas de ligne, et non une ligne à zéro ;
- une colonne sans rien à montrer est omise, et non remplie de tirets : une sélection d'actifs n'a ni pondérations, ni contributions, ni montants, son tableau n'affiche donc que le **Rendement** et l'**Effet** ;
- lorsque toutes les positions sont écartées, aucun chiffre : le résultat indique qu'il n'y a **rien à rejouer** et liste les raisons.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="Et si… ? dans l'onglet Corrélation après exécution du rejeu : l'encadré des actifs écartés, sous forme de badges regroupés par raison, avec le bouton de période commune, au-dessus du tableau des actifs rejoués, avec Rendement et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📆 La période commune {: #the-common-period }

Lorsque ce sont les bords de la fenêtre qui ont fait écarter des positions — un démarrage tardif, une lacune avant la fenêtre, aucun cours récent à sa fin — l'analyse propose la partie de la fenêtre où elles sont valorisées elles aussi. Cette partie commence le lendemain de la plus tardive des premières cotations situées dans la fenêtre pour une position dépourvue de cours au début, de sorte que cette cotation devienne son cours de départ ; elle se termine à la plus précoce des dernières cotations d'une position dépourvue de cours récent à la fin. Avant d'être proposée, une seconde lecture des cotations sur cette fenêtre plus courte la confirme : chaque position qu'elle ramène, comme chaque position déjà couverte par la fenêtre, doit être valorisée aux deux extrémités de cette fenêtre plus courte, faute de quoi rien n'est proposé. Une position écartée pour absence de cours dans la fenêtre, ou pour absence de taux de change, n'en fait jamais partie : aucune fenêtre plus courte ne la ramènerait.

Sur ces onglets, la proposition est un bouton à l'intérieur de l'encadré qui liste ce qui a été écarté : il affiche ses dates et le nombre de positions qu'il ramène, et un clic le rejoue — y compris lorsque rien du tout n'a pu être rejoué sur la fenêtre d'origine. Lorsque le rejeu a porté sur l'une des crises prédéfinies — toujours choisie dans le menu, aux dates propres de la crise — et que la proposition est plus courte, elle est signalée comme ne couvrant qu'une partie de la crise. C'est le compromis : vous récupérez les positions, mais vous rejouez une portion plus courte que l'épisode, et tout ce que le marché a fait en dehors de cette portion ne figure plus dans la réponse. Choisir **Aucun préréglage**, une plage rapide ou une date de votre choix met la crise de côté : le rejeu suivant porte sur une période, non plus sur la crise, et ne comporte aucune telle mention.

---

## 🎭 Proxies {: #proxies }

Un proxy permet à la série de rendements d'un autre actif de tenir lieu d'une position dépourvue d'historique. Le rejeu le prend en charge, mais aucun écran ne le propose encore : le backend accepte, comme paramètres de la requête, un proxy pour une position ou l'exclusion de celle-ci, alors qu'aucun rejeu de l'application n'envoie ni l'un ni l'autre. Une position faisant l'objet d'un proxy est rejouée sur les rendements de son proxy au lieu d'être écartée, et un proxy sans rendements exploitables sur la fenêtre est refusé comme choix invalide, jamais abandonné silencieusement. Aucun rejeu de l'application, ni sur les trois onglets ci-dessus ni sur l'onglet **Risque & Scénarios** de la page de détail d'un actif, ne propose de proxy ni d'exclusion manuelle.

!!! warning "Un proxy est un choix, pas un fait"

    Remplacer une position par un proxy change la signification du résultat. Il ne dit plus ce qui serait arrivé à cette position ; il dit ce qui serait arrivé **si cette position s'était comportée comme son substitut** au cours de cet épisode. Cette condition fait partie de la réponse, ce n'est pas une note en bas de page — un indice large servant de proxy à une position concentrée sous-estimera la façon dont cette position aurait évolué, et aucune partie de l'arithmétique ne peut détecter l'inadéquation. Le résultat consigne les positions ayant fait l'objet d'un proxy.
