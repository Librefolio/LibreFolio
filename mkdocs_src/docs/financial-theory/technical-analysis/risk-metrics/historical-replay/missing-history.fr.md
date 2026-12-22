# 🧩 Positions sans historique suffisant {: #holdings-without-enough-history }

Un épisode de 2008 ne peut pas être rejoué sur un fonds lancé en 2019 : il n’y a pas de rendements à appliquer. L’analyse ne comble pas le vide par une hypothèse et ne s’arrête pas : elle **écarte la position** et rejoue les autres.

Chaque position est jugée sur ses propres cotations, et non sur le calendrier commun. Elle ne participe que si elle est cotée aux deux extrémités de la fenêtre, avec une tolérance de sept jours calendaires correspondant au [seuil d’obsolescence](../data-quality/freshness.md#staleness-threshold) :

- **au début**, une cotation dans les sept jours précédant le début de la fenêtre — ou, pour un historique qui commence à l’intérieur de la fenêtre, une première cotation au plus sept jours après le début de la fenêtre ;
- **à la fin**, une dernière cotation datant d’au plus sept jours avant la fin de la fenêtre.

Le test est exécuté avant la préparation des séries de rendements, et l’ordre compte. Les séries rejouées partagent un même calendrier (voir [Limitations](index.md#limitations)) : une position commençant tard, si elle était conservée, déplacerait le début de ce calendrier et raccourcirait le rejeu de toutes les autres positions pour l’aligner sur le sien.

---

## 🏷️ Pourquoi une position est écartée {: #why-a-holding-is-left-out }

Chaque position écartée porte exactement une raison :

| Raison | Ce que montrent les cotations de la position |
|---|---|
| Aucun cours sur la période | Aucune cotation à l’intérieur de la fenêtre, ni dans les sept jours précédant son début. |
| Première cotation après le début de la période | Son historique commence à l’intérieur de la fenêtre, plus de sept jours après le début. |
| Aucun cours récent au début de la période | Elle était cotée avant la fenêtre, mais pas dans les sept jours précédant son début — une lacune dans un historique plus ancien, ou un rythme espacé comme une NAV mensuelle. |
| Aucun cours récent à la fin de la période | Aucun cours dans les sept derniers jours de la fenêtre. Les cotations ne sont lues que jusqu’à la fin de la fenêtre ; une lacune et une radiation y sont donc indiscernables et partagent cette raison. |
| Aucun taux de change vers votre devise | Aucun taux de change de sa devise vers la devise dans laquelle l’analyse est exprimée. |
| Prix à zéro sur la période | Une cotation dans la fenêtre, ou celle dont elle part, est à zéro : aucun rendement ne peut en être calculé. |
| Écartée par vous | Le lecteur l’a écartée manuellement, lorsque cela est possible — voir [Proxys](#proxies). |

---

## ⚖️ Ce qui prend sa place {: #what-takes-its-place }

Ce qu’il advient d’une position écartée dépend de la présence ou non de pondérations dans le rejeu.

**Sur un portefeuille** — l’onglet Risque du Tableau de bord ou de la page d’un courtier — la position quitte le rejeu, mais pas sa pondération. La pondération exclue est ajoutée à la part de liquidités $c$ : elle est rejouée comme **rapportant exactement zéro** sur tout l’épisode.

Ce zéro appartient au total, pas à la position. La position ne reçoit aucun rendement qui lui soit propre, et la liste des rendements par position ne contient que les positions qui ont été rejouées : un zéro parmi elles affirmerait un rendement que personne n’a mesuré.

!!! warning "Une position écartée est maintenue à plat"

    Écarter une position ne rend pas le portefeuille plus petit ; cela maintient à plat cette fraction du portefeuille. Dans un épisode où tout a baissé, une position de 10 % maintenue à plat constitue l’affirmation implicite qu’elle aurait été le meilleur actif que vous possédiez.

    Le moteur l’applique de lui-même, c’est pourquoi le résultat nomme chaque position qu’il a écartée, avec sa raison et sa part de la valeur.

**Sur une sélection d’actifs sans pondérations** — l’[onglet Corrélation](../../../../user/assets/correlation/index.md) de la page Actifs — il n’y a pas de part de liquidités pour maintenir quoi que ce soit à plat.

L’actif est simplement omis : il ne reçoit aucun rendement, pas même un rendement nul. Une sélection n’a pas de composition à additionner, de sorte que les rendements par actif des actifs rejoués constituent toute la réponse.

---

## 🔎 Ce que montre le résultat {: #what-the-result-shows }

Sur ces trois onglets, le rejeu indique ce qu’il a écarté avant les chiffres qu’il rapporte.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="Et si… ? dans l’onglet Corrélation après Exécution du rejeu : la zone des actifs écartés, sous forme de badges regroupés par raison, avec le bouton de période commune, au-dessus du tableau des actifs rejoués, avec Rendement et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Plus de la moitié de la valeur du portefeuille écartée** : un avertissement, au-dessus de tout le reste, indique la part que le résultat couvre encore. Au-delà de ce point, le total ne parle plus que pour une minorité du portefeuille, le reste étant maintenu à plat à côté.
- **Au moins une position écartée** : une zone située au-dessus du total et du tableau les liste, regroupées par raison. Sur un portefeuille, chacune porte sa part de la valeur, sous une ligne indiquant quelle part de la valeur est comptée comme liquidités à rendement nul. La [période commune](#the-common-period), lorsqu’elle existe, est proposée dans la même zone.
- **Toutes les positions écartées** : aucun chiffre. Le résultat indique qu’il n’y a **rien à rejouer** et en liste les raisons.

Le tableau ne liste que les positions qui ont été **rejouées**, les moins bonnes en premier ; un clic sur le titre d’une colonne effectue le tri selon cette colonne.

| Colonne | Ce qu’elle contient |
|---|---|
| **Pondération** | Sa pondération dans la composition actuelle (portefeuille uniquement) |
| **Rendement** | Son propre rendement sur la période |
| **Contribution** | La pondération multipliée par ce rendement : les contributions s’additionnent pour former le total (portefeuille uniquement) |
| **Impact** | Le montant gagné ou perdu (portefeuille uniquement) |
| **Effet** | Une barre partant d’une ligne zéro au centre — pertes à gauche en rouge, gains à droite en vert — sur une même échelle partagée par toutes les lignes, la plus grande amplitude atteignant le bord : la contribution sur un portefeuille, le rendement sur une sélection. Faites glisser le bord de son titre pour l’élargir |

Une colonne sans rien à afficher est omise, et non remplie de tirets : une sélection d’actifs n’a ni pondérations, ni contributions, ni montants, de sorte que son tableau n’affiche que **Rendement** et **Effet**. Une position écartée n’a [aucun rendement qui lui soit propre](#what-takes-its-place), elle n’obtient donc pas de ligne, et non une ligne à zéro.

---

## 📆 La période commune {: #the-common-period }

Lorsque ce sont les bords de la fenêtre qui ont écarté des positions — un démarrage tardif, une lacune avant la fenêtre, aucun cours récent à sa fin — l’analyse propose la partie de la fenêtre où elles sont aussi cotées :

- elle **commence** le lendemain de la première cotation la plus tardive dans la fenêtre parmi les positions sans cours au début, de sorte que cette cotation devienne le cours de départ de la position concernée ;
- elle **se termine** à la plus précoce des dernières cotations parmi les positions sans cours récent à la fin.

Avant d’être proposée, une seconde lecture des cotations sur cette fenêtre plus courte la confirme : chaque position qu’elle réintègre, ainsi que chaque position déjà couverte par la fenêtre, doit être cotée aux deux extrémités de cette fenêtre plus courte, faute de quoi rien n’est proposé.

Une position écartée faute de cours dans la fenêtre, ou faute de taux de change, n’en fait jamais partie : aucune fenêtre plus courte ne la réintégrerait.

!!! example "Un prêt coté pour la première fois en janvier"

    Vous rejouez du 9 novembre 2025 au 9 novembre 2026, et la première cotation d’un prêt a lieu le 8 janvier 2026. La proposition est *Rejouer du 9 janvier 2026 au 9 novembre 2026* : la première cotation du prêt devient son cours de départ, et il est réintégré.

Sur ces onglets, la proposition est un bouton à l’intérieur de la zone de ce qui a été écarté : il affiche ses dates et le nombre de positions qu’il réintègre, et un clic lance ce rejeu — y compris lorsque rien du tout n’a pu être rejoué sur la fenêtre d’origine.

!!! info "Une période commune à l’intérieur d’une crise intégrée"

    Lorsque le rejeu a porté sur l’une des crises intégrées et que la proposition est plus courte, celle-ci est signalée comme ne couvrant qu’une partie de la crise. Vous récupérez les positions, mais tout ce que le marché a fait en dehors de cette portion est exclu de la réponse.

    Choisir **Aucun préréglage**, une plage rapide ou une date de votre choix écarte la crise : le rejeu suivant porte sur une période et ne comporte aucune marque de ce type.

---

## 🎭 Proxys {: #proxies }

Un proxy permet à la série de rendements d’un autre actif de remplacer celle d’une position dépourvue d’historique. Le backend accepte un proxy pour une position, ou son exclusion, comme paramètres de la requête ; aucun rejeu de l’application n’envoie ni l’un ni l’autre, que ce soit sur les trois onglets ci-dessus ou sur l’onglet **Risque et scénarios** de la page de détail d’un actif.

Une position faisant l’objet d’un proxy est rejouée sur les rendements de son proxy au lieu d’être écartée. Un proxy dont les rendements ne sont pas exploitables sur la fenêtre est refusé comme choix invalide, jamais écarté en silence.

!!! warning "Un proxy est un choix, pas un fait"

    Un résultat avec proxy ne dit plus ce qui serait arrivé à cette position ; il dit ce qui serait arrivé **si cette position s’était comportée comme son substitut** au cours de cet épisode.

    Cette condition fait partie de la réponse : un indice large utilisé comme proxy pour une position concentrée sous-estimera l’ampleur des mouvements qu’aurait connus cette position, et aucune partie de l’arithmétique ne peut détecter cette inadéquation. Le résultat indique quelles positions ont fait l’objet d’un proxy.
