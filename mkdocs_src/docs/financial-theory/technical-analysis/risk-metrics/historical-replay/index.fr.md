# ⏮️ Rejeu historique

Le rejeu historique applique les mouvements d'un épisode passé réel au portefeuille tel qu'il est composé aujourd'hui, en posant la question de ce que ce même épisode ferait maintenant.

C'est la question *que me ferait 2008 ?* à laquelle on répond par l'arithmétique plutôt que par le souvenir. La valeur de la réponse dépend entièrement du fait de comprendre [quel portefeuille](#whose-portfolio-is-being-replayed) est soumis à cet épisode. Une position trop récente pour l'épisode est écartée : voir [Positions sans historique suffisant](missing-history.md).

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

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Le bloc Que se passe-t-il si… ? du tableau de bord après un rejeu historique du préréglage Crise financière mondiale : un encadré d'un actif écarté faute de taux de change, sa part de valeur comptée comme liquidités à rendement nul ; le rendement total et le montant ; et le tableau des actifs rejoués avec pondération, rendement, contribution, impact et effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

À l'écran, la **Contribution** de chaque position est sa pondération multipliée par son propre rendement sur l'épisode, et les contributions s'additionnent pour donner le total : sans rééquilibrage, $W_p(T) - 1 = \sum_i w_i \, (W_i(T) - 1)$.

---

## 🧭 Rien n'est rééquilibré {: #nothing-is-rebalanced }

Les pondérations $w_i$ multiplient des indices de richesse d'actifs qui divergent. Seules les pondérations **de départ** sont imposées : à partir de la deuxième période, la composition effective est celle qu'a produite la capitalisation.

C'est délibéré, et c'est le sens même du *buy and hold*. Lors d'un krach, les actifs qui chutent le plus voient leur part dans le portefeuille diminuer d'elle-même — aucune règle ne les vend, et aucune règle ne les reconstitue. Un rejeu rééquilibré achèterait ce qui a chuté et rapporterait un résultat différent pour le même épisode.

!!! example "Deux positions face à un krach"

    50 % dans une action qui chute de 40 % et 50 % dans une obligation qui gagne 10 %. Après l'épisode, l'action vaut 0,30 et l'obligation 0,55 : le total est de −15 %, et l'action pèse maintenant $0.30 / 0.85 \approx 35\%$ du portefeuille sans aucune vente.

!!! info "Les liquidités rapportent exactement zéro"

    La part de liquidités ajoute une constante à la richesse du portefeuille à chaque période. Lors d'un krach, les liquidités conservent leur valeur et rendent la perte rejouée plus faible que ne le laisseraient penser les seules positions investies.

    Sur une période longue ou inflationniste, un rendement nominal nul constitue une perte réelle que le rejeu ne montre pas, car le rejeu s'exprime en termes nominaux.

---

## ❓ Quel portefeuille est rejoué {: #whose-portfolio-is-being-replayed }

C'est le point sur lequel le résultat est le plus souvent mal interprété.

!!! warning "Ce n'est pas ainsi que votre portefeuille s'est comporté"

    Le rejeu projette les positions **d'aujourd'hui** dans le passé. Il répond à la question *comment le portefeuille que je détiens maintenant se serait-il comporté dans cet épisode ?* — et non à *comment me suis-je comporté ?* Les deux coïncident uniquement si la composition n'a jamais changé.

    La performance passée réelle est un fait documenté et est rapportée ailleurs ; ce chiffre est une hypothèse sur une composition qui, dans bien des cas, n'existait pas à ces dates.

Il existe une seconde conséquence, plus discrète. Le portefeuille détenu aujourd'hui est celui qui a **survécu** à toutes les décisions prises depuis : les positions vendues parce qu'elles se comportaient mal n'en font pas partie.

Le projeter dans le passé transporte cette sélection avec lui, si bien que le rejeu d'un mauvais épisode peut paraître plus confortable que l'épisode ne l'a réellement été. L'arithmétique est juste ; elle s'applique à des positions choisies avec le bénéfice de tout ce qui s'est produit ensuite.

---

## 💡 Interprétation {: #interpretation }

Le rejeu produit un rendement composé pour l'épisode, et en dessous, un rendement pour chaque position rejouée. Lisez-les comme un **énoncé conditionnel** : *cette composition, sur ces dates précises, sans rééquilibrage, des liquidités à plat — et à plat avec elles toutes les positions [écartées](missing-history.md#what-takes-its-place) par le moteur — et un proxy seulement là où il a été choisi*.

Sur une sélection d'actifs, il n'y a pas de composition à capitaliser et rien n'est maintenu à plat : les rendements par actif se tiennent seuls, pour les actifs qui ont pu être rejoués.

Sa force est que chaque chiffre qu'il contient s'est réellement produit : la trajectoire de repli, le regroupement des mauvais jours et la vitesse de la reprise sont ceux que le marché a délivrés, ce qu'un résumé distributionnel ne peut pas reproduire. Sa faiblesse en est l'image inversée : c'est **un** épisode, et le prochain stress n'en sera pas une copie.

Un rejeu n'est donc ni une prévision ni une probabilité. C'est une mesure d'exposition à un événement connu — utile parce que l'événement est connu, et limitée pour la même raison.

---

## ⚠️ Limites {: #limitations }

!!! warning "Un épisode n'est qu'un échantillon"

    Rejouer une seule portion historique dit ce que cette portion ferait. Cela ne borne pas ce qu'une portion future pourrait faire : le pire épisode des archives donne le pire cas *des archives*.

!!! warning "La composition est figée à celle d'aujourd'hui"

    Les positions ouvertes après l'épisode, les positions clôturées depuis et chaque changement de taille entre-temps sont absents par construction. Plus la plage de rejeu est éloignée d'aujourd'hui, plus le portefeuille rejoué est une construction plutôt qu'un historique.

!!! warning "Les rendements sont pris tels qu'ils sont mesurés"

    Le rejeu prépare ses séries de rendements comme le reste de l'analyse, mais sur la fenêtre de son épisode et pour les actifs qu'il rejoue, chaque proxy à la place de la position qu'il représente.

    Ces séries partagent un même calendrier, construit comme décrit dans [Qualité des données](../data-quality/alignment.md#alignment-what-missing-data-actually-costs) : chaque date de la fenêtre à laquelle au moins un de ces actifs possède une cotation propre, conservée chaque fois que chacun d'eux peut être valorisé, au besoin à un cours reporté depuis une date antérieure. Les lacunes, les cours reportés et la conversion de devise parviennent tous au rejeu par ces séries.

---

## 🔗 Voir aussi {: #related }

- ⚡ **[Choc hypothétique](../hypothetical-shock.md)** — la même question avec un scénario choisi plutôt qu'historique
- 📉 **[Perte maximale](../max-drawdown.md)** — la pire chute le long d'une trajectoire, et [combien de temps a pris la reprise](../max-drawdown.md#recovery-time)
- 📍 **[Repli actuel](../current-drawdown.md)** — où en est le portefeuille aujourd'hui, avant qu'aucun scénario ne soit appliqué
- 🧩 **[Contribution au risque](../risk-contribution.md)** — quelles positions portent le risque sur lequel un épisode agirait
- 🧩 **[Positions sans historique suffisant](missing-history.md)** — ce que le rejeu laisse de côté, ce qu'il maintient à plat à leur place, et la période commune qui les ramène
- 🧪 **[Qualité des données](../data-quality/index.md)** — les séries sur lesquelles le rejeu a été exécuté et ce que l'analyse rapporte à leur sujet
