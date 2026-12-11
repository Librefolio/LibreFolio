# ⏮️ Rejeu historique

Le rejeu historique applique les mouvements d'un épisode passé réel au portefeuille tel qu'il est composé aujourd'hui, en posant la question de ce que ce même épisode ferait maintenant.

C'est la question *que me ferait 2008 ?* à laquelle on répond par l'arithmétique plutôt que par le souvenir — et la valeur de la réponse dépend entièrement du fait de bien comprendre quel portefeuille est soumis à cet épisode.

---

## 🔢 Comment le rejeu est calculé {: #how-the-replay-is-computed }

Vous choisissez un épisode — une plage de dates — et l'analyse prend les rendements réels de chaque position sur cette plage. Chaque actif reçoit une unité de richesse au départ et se capitalise de façon autonome :

$$
W_i(t) = W_i(t-1) \cdot \left(1 + r_i(t)\right), \qquad W_i(0) = 1
$$

La richesse du portefeuille à chaque étape est la somme pondérée de ces indices de richesse des actifs, plus la part de liquidités :

$$
W_p(t) = c + \sum_i w_i \, W_i(t)
$$

et le rendement du portefeuille sur la période est la variation de cette richesse :

$$
r_p(t) = \frac{W_p(t)}{W_p(t-1)} - 1
$$

La part de liquidités $c$ vaut par défaut ce que les pondérations d'actifs laissent de reste, $c = 1 - \sum_i w_i$, et la somme des pondérations et des liquidités doit valoir $1$. Toutes les séries doivent partager un même calendrier ; les rendements inférieurs à $-100\%$ et les pondérations négatives sont refusés.

---

## 🧭 Rien n'est rééquilibré {: #nothing-is-rebalanced }

Les pondérations $w_i$ multiplient des indices de richesse d'actifs qui divergent. Seules les pondérations **de départ** sont imposées : à partir de la deuxième période, la composition effective est celle qu'a produite la capitalisation.

C'est délibéré, et c'est le sens même du *buy and hold*. Lors d'un krach, les actifs qui chutent le plus voient leur part dans le portefeuille diminuer d'elle-même — aucune règle ne les vend, et aucune règle ne les reconstitue. Un rejeu rééquilibré serait un exercice différent, car le rééquilibrage achète ce qui a chuté et rapporterait un résultat différent pour le même épisode.

!!! info "Les liquidités rapportent exactement zéro"

    La part de liquidités ajoute une constante à la richesse du portefeuille à chaque période. Ce n'est pas un choix neutre, c'est un choix précis, avec des conséquences dans les deux sens : pendant un krach, les liquidités sont la partie du portefeuille qui conserve sa valeur, et elles rendent la perte rejouée plus faible que ne le laisseraient penser les seules positions investies. Sur une période longue ou inflationniste, un rendement nominal nul constitue une perte réelle que le rejeu ne montre pas, car le rejeu s'exprime en termes nominaux.

---

## ❓ Quel portefeuille est rejoué {: #whose-portfolio-is-being-replayed }

C'est le point sur lequel le résultat est le plus souvent mal interprété.

!!! warning "Ce n'est pas ainsi que votre portefeuille s'est comporté"

    Le rejeu projette les positions **d'aujourd'hui** dans le passé. Il répond à la question *comment le portefeuille que je détiens maintenant se serait-il comporté dans cet épisode ?* — et non à *comment me suis-je comporté ?* Les deux coïncident uniquement si la composition n'a jamais changé, et ils divergent chaque fois qu'une position a été achetée, vendue ou redimensionnée. La performance passée réelle est un fait documenté et est rapportée ailleurs ; ce chiffre est une hypothèse sur une composition qui, dans bien des cas, n'existait pas à ces dates.

Il existe une seconde conséquence, plus discrète. Le portefeuille détenu aujourd'hui est celui qui a **survécu** à toutes les décisions prises depuis : les positions vendues, y compris celles vendues parce qu'elles se comportaient mal, n'en font pas partie. Le projeter dans le passé transporte cette sélection avec lui, si bien que le rejeu d'un mauvais épisode peut paraître plus confortable que l'épisode ne l'a réellement été — non parce que l'arithmétique est fausse, mais parce qu'elle s'applique à un ensemble de positions choisies avec le bénéfice de tout ce qui s'est produit ensuite.

---

## 🧩 Positions sans historique suffisant {: #holdings-without-enough-history }

Un épisode de 2008 ne peut pas être rejoué sur un fonds lancé en 2019 : il n'y a aucun rendement à appliquer. L'analyse ne comble pas le manque par une hypothèse et ne s'arrête pas : elle **écarte la position** et rejoue les autres.

Chaque position est jugée sur ses propres cotations, non sur le calendrier partagé. Elle ne participe que si elle est valorisée aux deux extrémités de la fenêtre, à sept jours calendaires près — ceux du [seuil d'obsolescence](data-quality.md#staleness-threshold) : au début, une cotation dans les sept jours précédant le début de la fenêtre — ou, pour un historique qui commence à l'intérieur de la fenêtre, une première cotation au plus tard sept jours après le début de la fenêtre ; à la fin, une dernière cotation dans les sept jours précédant la fin de la fenêtre. Le test s'exécute avant la préparation des séries de rendements, et l'ordre importe. Les séries rejouées partagent un même calendrier (voir [Limites](#limitations)) : une position démarrant tard, si elle était conservée, déplacerait le début de ce calendrier et raccourcirait le rejeu de toutes les autres positions pour s'ajuster au sien.

### 🏷️ Pourquoi une position est écartée {: #why-a-holding-is-left-out }

Chaque position écartée porte exactement une raison :

| Raison | Ce que montrent les cotations de la position |
|---|---|
| Aucun cours sur la période | Aucune cotation à l'intérieur de la fenêtre, ni dans les sept jours précédant son début. |
| Première cotation après le début de la période | Son historique commence à l'intérieur de la fenêtre, plus de sept jours après le début. |
| Aucun cours récent au début de la période | Elle a été cotée avant la fenêtre, mais pas dans les sept jours précédant son début — une lacune dans un historique plus ancien, ou un rythme clairsemé comme une NAV mensuelle. |
| Aucun cours récent à la fin de la période | Aucun cours dans les sept derniers jours de la fenêtre. Les cotations ne sont lues que jusqu'à la fin de la fenêtre, si bien qu'une lacune et une radiation se ressemblent à cet endroit et partagent cette raison. |
| Aucun taux de change vers votre devise | Aucun taux de change de sa devise vers la devise dans laquelle l'analyse est exprimée. |
| Écartée par vous | L'utilisateur l'a écartée manuellement, lorsque cela est possible — voir [Proxies](#proxies). |

### ⚖️ Ce qui prend sa place {: #what-takes-its-place }

Le sort d'une position écartée dépend de l'existence ou non de pondérations dans le rejeu.

**Sur un portefeuille** — l'onglet Risque du tableau de bord ou de la page d'un courtier — la position quitte le rejeu, mais sa pondération reste. La pondération exclue est ajoutée à la part de liquidités $c$, ce qui signifie qu'elle est rejouée comme **rapportant exactement zéro** sur tout l'épisode. Ce zéro appartient au total, non à la position : la position n'obtient aucun rendement propre, et les rendements par position ne listent que les positions rejouées — un zéro parmi elles énoncerait un rendement que personne n'a mesuré.

Ce traitement mérite qu'on s'y arrête, car il n'est pas neutre. Écarter une position ne rend pas le portefeuille plus petit ; cela met cette fraction du portefeuille à plat. Dans un épisode où tout a chuté, une position de 10 % maintenue à plat constitue l'affirmation implicite qu'elle aurait été le meilleur actif que vous déteniez. Personne ne fait cette affirmation volontairement — le moteur l'applique de lui-même — c'est pourquoi le résultat nomme chaque position écartée, avec sa raison et sa part de la valeur.

**Sur une sélection d'actifs sans pondérations** — l'[onglet Corrélation](../../../user/assets/correlation/index.md) de la page Actifs — il n'y a pas de part de liquidités pour porter quoi que ce soit. L'actif est simplement omis : il n'obtient aucun rendement, et non un rendement nul, et les chiffres parlent pour les actifs rejoués. Une sélection n'a pas de composition à additionner, si bien que ces rendements par actif constituent la réponse entière.

### 🔎 Ce que montre le résultat {: #what-the-result-shows }

Sur ces trois onglets, le rejeu indique ce qu'il a écarté avant les chiffres qu'il rapporte :

- un avertissement **au-dessus de tout le reste** lorsque plus de la moitié de la valeur du portefeuille est écartée, précisant la part que le résultat couvre encore : au-delà de ce point, le total ne parle que pour une minorité du portefeuille, le reste étant maintenu à plat à côté ;
- dès qu'une position est écartée, un encadré **au-dessus du total, lorsqu'il y en a un, et du tableau** liste les positions écartées, **regroupées par raison**, chacune sous forme de badge avec son icône et son nom — pour un portefeuille, avec en plus sa part de la valeur, sous une ligne indiquant quelle part de la valeur est comptée comme liquidités à rendement nul. La [période commune](#the-common-period), lorsqu'elle existe, est proposée dans le même encadré ;
- le tableau ne liste que les positions **rejouées**, des pires aux meilleures — un clic sur le titre d'une colonne trie selon cette colonne — chacune sur une ligne : son **Poids** ; son **Rendement**, le sien sur la période ; sa **Contribution**, le produit du poids par ce rendement, de sorte que les contributions s'additionnent pour donner le total ; son **Impact**, le montant gagné ou perdu ; et son **Effet**, une barre dans une colonne que vous pouvez élargir en faisant glisser le bord de son titre. La barre montre la contribution pour un portefeuille et le rendement pour une sélection. Elle part d'une ligne de zéro au milieu de la colonne — les pertes à gauche en rouge, les gains à droite en vert — sur une échelle commune à toutes les lignes, la plus grande amplitude atteignant le bord. Une position écartée n'a [aucun rendement propre](#what-takes-its-place), elle n'obtient donc pas de ligne, et non une ligne à zéro ;
- une colonne sans rien à montrer est omise, et non remplie de tirets : une sélection d'actifs n'a ni pondérations, ni contributions, ni montants, son tableau n'affiche donc que le **Rendement** et l'**Effet** ;
- lorsque toutes les positions sont écartées, aucun chiffre : le résultat indique qu'il n'y a **rien à rejouer** et liste les raisons.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="Et si… ? dans l'onglet Corrélation après exécution du rejeu : l'encadré des actifs écartés, sous forme de badges regroupés par raison, avec le bouton de période commune, au-dessus du tableau des actifs rejoués, avec Rendement et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📆 La période commune {: #the-common-period }

Lorsque ce sont les bords de la fenêtre qui ont fait écarter des positions — un démarrage tardif, une lacune avant la fenêtre, aucun cours récent à sa fin — l'analyse propose la partie de la fenêtre où elles sont valorisées elles aussi. Cette partie commence le lendemain de la plus tardive des premières cotations situées dans la fenêtre pour une position dépourvue de cours au début, de sorte que cette cotation devienne son cours de départ ; elle se termine à la plus précoce des dernières cotations d'une position dépourvue de cours récent à la fin. Avant d'être proposée, une seconde lecture des cotations sur cette fenêtre plus courte la confirme : chaque position qu'elle ramène, comme chaque position déjà couverte par la fenêtre, doit être valorisée aux deux extrémités de cette fenêtre plus courte, faute de quoi rien n'est proposé. Une position écartée pour absence de cours dans la fenêtre, ou pour absence de taux de change, n'en fait jamais partie : aucune fenêtre plus courte ne la ramènerait.

Sur ces onglets, la proposition est un bouton à l'intérieur de l'encadré qui liste ce qui a été écarté : il affiche ses dates et le nombre de positions qu'il ramène, et un clic le rejoue — y compris lorsque rien du tout n'a pu être rejoué sur la fenêtre d'origine. Lorsque le rejeu a porté sur l'une des crises prédéfinies — toujours choisie dans le menu, aux dates propres de la crise — et que la proposition est plus courte, elle est signalée comme ne couvrant qu'une partie de la crise. C'est le compromis : vous récupérez les positions, mais vous rejouez une portion plus courte que l'épisode, et tout ce que le marché a fait en dehors de cette portion ne figure plus dans la réponse. Choisir **Aucun préréglage**, une plage rapide ou une date de votre choix met la crise de côté : le rejeu suivant porte sur une période, non plus sur la crise, et ne comporte aucune telle mention.

### 🎭 Proxies {: #proxies }

Un proxy permet à la série de rendements d'un autre actif de tenir lieu d'une position dépourvue d'historique. Le rejeu le prend en charge, mais aucun écran ne le propose encore : le backend accepte, comme paramètres de la requête, un proxy pour une position ou l'exclusion de celle-ci, alors qu'aucun rejeu de l'application n'envoie ni l'un ni l'autre. Une position faisant l'objet d'un proxy est rejouée sur les rendements de son proxy au lieu d'être écartée, et un proxy sans rendements exploitables sur la fenêtre est refusé comme choix invalide, jamais abandonné silencieusement. Aucun rejeu de l'application, ni sur les trois onglets ci-dessus ni sur l'onglet **Risque & Scénarios** de la page de détail d'un actif, ne propose de proxy ni d'exclusion manuelle.

!!! warning "Un proxy est un choix, pas un fait"

    Remplacer une position par un proxy change la signification du résultat. Il ne dit plus ce qui serait arrivé à cette position ; il dit ce qui serait arrivé **si cette position s'était comportée comme son substitut** au cours de cet épisode. Cette condition fait partie de la réponse, ce n'est pas une note en bas de page — un indice large servant de proxy à une position concentrée sous-estimera la façon dont cette position aurait évolué, et aucune partie de l'arithmétique ne peut détecter l'inadéquation. Le résultat consigne les positions ayant fait l'objet d'un proxy.

---

## 💡 Interprétation {: #interpretation }

Le rejeu produit un rendement composé pour l'épisode, et en dessous, un rendement pour chaque position rejouée. Lisez-les comme un **énoncé conditionnel** : *cette composition, sur ces dates précises, sans rééquilibrage, des liquidités à plat — et toutes les positions écartées par le moteur à plat avec elles — et un proxy seulement là où il a été choisi*. Sur une sélection d'actifs, il n'y a pas de composition à capitaliser et rien n'est maintenu à plat : les rendements par actif se tiennent seuls, pour les actifs qui ont pu être rejoués.

Sa force est que chaque chiffre qu'il contient s'est réellement produit. La séquence des rendements est celle que le marché a délivrée — la trajectoire de repli, le regroupement des mauvais jours, la vitesse de la reprise sont bien réels, ce qu'un résumé distributionnel ne peut précisément pas reproduire. Sa faiblesse en est l'image inversée : c'est **un** épisode. Il s'est produit une fois, et le prochain stress n'en sera pas une copie.

Un rejeu n'est donc ni une prévision ni une probabilité. C'est une mesure d'exposition à un événement connu — utile parce que l'événement est connu, et limitée pour la même raison.

---

## ⚠️ Limites {: #limitations }

!!! warning "Un épisode n'est qu'un échantillon"

    Rejouer une seule portion historique dit ce que cette portion ferait. Cela ne borne pas ce qu'une portion future pourrait faire, et choisir le pire épisode des archives ne transforme pas le résultat en scénario du pire — cela en fait le pire cas *des archives*.

!!! warning "La composition est figée à celle d'aujourd'hui"

    Les positions ouvertes après l'épisode, les positions clôturées depuis et chaque changement de taille entre-temps sont absents par construction. Plus la plage de rejeu est éloignée d'aujourd'hui, plus le portefeuille rejoué est une construction plutôt qu'un historique.

!!! warning "Les rendements sont pris tels qu'ils sont mesurés"

    Le rejeu prépare ses séries de rendements comme le reste de l'analyse, mais sur la fenêtre de son épisode et pour les actifs qu'il rejoue, chaque proxy à la place de la position qu'il représente. Ces séries partagent un même calendrier, construit comme décrit dans [Qualité des données](data-quality.md#alignment-what-missing-data-actually-costs) : chaque date de la fenêtre à laquelle au moins un de ces actifs possède une cotation propre, conservée chaque fois que chacun d'eux peut être valorisé, au besoin à un cours reporté depuis une date antérieure. Les lacunes, les cours reportés et la conversion de devise parviennent tous au rejeu par ces séries. Voir [Qualité des données](data-quality.md) pour ce que l'analyse rapporte sur les séries utilisées.

---

## 🔗 Voir aussi {: #related }

- ⚡ **[Choc hypothétique](hypothetical-shock.md)** — la même question avec un scénario choisi plutôt qu'historique
- 📉 **[Perte maximale](max-drawdown.md)** — la pire chute le long d'une trajectoire, et [combien de temps a pris la reprise](max-drawdown.md#recovery-time)
- 📍 **[Repli actuel](current-drawdown.md)** — où en est le portefeuille aujourd'hui, avant qu'aucun scénario ne soit appliqué
- 🧩 **[Contribution au risque](risk-contribution.md)** — quelles positions portent le risque sur lequel un épisode agirait
- 🧪 **[Qualité des données](data-quality.md)** — les séries sur lesquelles le rejeu a été exécuté
