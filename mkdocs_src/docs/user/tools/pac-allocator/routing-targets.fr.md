# 🔀 2. Routes et cibles

Ces deux étapes indiquent quel courtier peut acheter quel actif, et comment répartir l’argent entre les actifs.

## 🔀 Routes {: #routing }
1. Pour chaque courtier, choisissez les actifs qu’il peut acheter : **Tout autoriser**, **Tout exclure**, ou cliquez sur chacun d’eux.
2. Définissez des limites sur une route d’ordre uniquement là où vous en avez besoin. Elles sont mesurées comme les ordres de ce courtier, en unités ou en montant. Les champs vides ne restreignent rien.

| Paramètre | Ce que cela fait |
|---|---|
| **Achat minimum** $q_{\min}$ | Si le plan y achète, il achète au moins cette quantité : $q = 0$ ou $q \ge q_{\min}$ |
| **Achat maximum** $q_{\max}$ | Le maximum que le plan peut y acheter : $q \le q_{\max}$ |
| **Priorité** | Un simple départage ($0$ = prioritaire), entre des plans également bons et avec le même nombre d’opérations |
| **Marge sur le prix** $m$ | Chaque achat est comptabilisé à $p\,(1 + m)$ au lieu du prix unitaire $p$, pour couvrir une hausse du prix avant l’ordre |

Une route d’ordre ne force jamais un achat. Pour que le plan achète au moins une valeur donnée d’un actif, donnez à cet actif un minimum à l’étape **Cibles**.

La marge sur le prix est une réserve, non investie, et le plan la compte comme un coût : la partie **Coût de la marge** de **Frais et commissions**.

!!! example "Une marge sur le prix de 0,5 %"

    Un actif au prix de 100,00 est comptabilisé à 100,50. En montant, un ordre de 1 005,00 achète 10 unités, et 5,00 reste
    de côté comme marge.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="L’étape Routes : pour chaque courtier, ses paramètres d’ordre, Tout autoriser, Tout exclure et combien d’actifs il peut acheter ; sur le premier courtier, les actifs exclus et un actif autorisé avec son Achat minimum, son Achat maximum, sa Marge sur le prix et sa Priorité">
</div>

## ⚖️ Cibles

Répartissez l’argent que le plan peut investir, la **Base des cibles**, entre les actifs, les éventuelles
[liquidités avec une cible](#cash-as-a-target) et [**Toutes les liquidités**](#all-the-cash) : une cible $w_i$ par ligne dans la
colonne **Cible %** ; les décimales sont autorisées. Pour le calcul, les cibles doivent totaliser exactement 100 %.

Trois actions vous aident à y parvenir :

- **Tout équilibrer** remet à l’échelle toutes les cibles et conserve leurs proportions. Si elles valent toutes 0, chaque ligne reçoit une part égale.
  L’arrondi maintient le total à exactement 100 %.
- **Équilibrer à 100 %**, sur une ligne, donne à cette ligne ce qui manque ou retire l’excédent. **Équilibrer les
  lignes sélectionnées à 100 %** ne remet à l’échelle que les lignes que vous cochez.
- **Copier la répartition actuelle** donne à chaque actif son poids actuel chez les courtiers que vous cochez, en comptant uniquement ces
  actifs et pas les liquidités. Un actif saisi manuellement reçoit 0.

!!! example "Tout équilibrer"

    Des cibles de 30 %, 30 % et 20 % totalisent 80 %. **Tout équilibrer** les fait passer à 37,5 %, 37,5 % et 25 %.

**Copier la répartition actuelle** ne donne que des poids, une base à modifier et non un conseil. Une cible que vous avez modifiée n’est pas
écrasée sans votre confirmation. Un actif sans aucun prix pèse ce qu’il vous a coûté.
Une ligne de liquidités garde sa propre cible : si le total dépasse 100 %, équilibrez de nouveau.

### 📏 Limites

La colonne **Limites** contient un **min** et un **max** de la valeur de chaque actif à la fin du plan :

- un montant dans la devise de valorisation, par exemple `500` ;
- ou un pourcentage de l’argent que le plan peut investir, par exemple `35%` ;
- un champ vide ne fixe aucune limite.

Contrairement à une cible, une limite est une contrainte stricte : le plan ne termine jamais en dessous d’un minimum ni au-dessus d’un maximum.

### 💶 Les liquidités comme cible {: #cash-as-a-target }

**Ajouter des liquidités** transforme les liquidités d’un courtier dans une devise en une ligne, comme un actif. Donnez-lui une cible pour y
garder une part de l’argent, un min ou un max, ou les deux. Sans cible, la ligne ne porte que ses limites et ne compte pas dans les
100 %.

La cible est une part de l’argent du plan, pas de votre patrimoine. Pour garder 10 % de votre **patrimoine** en liquidités, utilisez le
[Rééquilibrage de portefeuille](../portfolio-rebalancer/index.md).

!!! example "Garder une part en liquidités"

    Vous investissez 1 000,00 EUR avec des cibles de 60 % sur l’ETF A, 30 % sur l’ETF B et 10 % sur les liquidités en EUR d’un courtier.
    Avec des prix qui tombent juste et sans frais, le plan achète 600,00 de A et 300,00 de B, et laisse 100,00 dans ces liquidités.

Un **Compte externe** sert seulement à payer les courtiers : il ne reçoit aucun versement. Pour garder une partie d’un versement dans les
liquidités de ce compte, ajoutez-le comme **Courtier manuel**.

Une cible sur une ligne de liquidités arrête le calcul dans deux cas, et le message nomme ces liquidités :

- l’argent qui s’y trouve déjà n’a aucune route vers un achat : décochez-le à l’étape Liquidités, ajoutez une route ou retirez la cible ;
- aucun argent choisi ne peut y entrer : choisissez-y l’argent qui s’y trouve déjà, ajoutez une route qui les atteint ou retirez la cible.

### 🧺 Toutes les liquidités {: #all-the-cash }

**Toutes les liquidités** est une ligne unique pour les liquidités qui n’ont pas leur propre cible, chez tous les courtiers
et dans toutes les devises. Les versements que le plan ne dépose pas y comptent aussi. Il n’y en a qu’une.

Cliquez sur **Ajouter des liquidités**, choisissez **Toutes les liquidités** (*tout courtier, toute devise*), puis
donnez-lui une cible, un min ou un max. Sa cible compte dans les 100 %, comme celle de toute ligne.

- Une ligne de liquidités à 0 %, ou avec une cible vide, se trouve à l’intérieur, limites comprises : sa ligne indique
  *comprise dans « Toutes les liquidités »*.
- Une ligne de liquidités avec une cible supérieure à 0 % reste à l’extérieur. **Toutes les liquidités** s’appelle alors
  **Liquidités · tout le reste**.
- Elle ne déplace rien : sa cible ne demande ni change ni virement, elle prend l’argent là où il se trouve.

**Avec une cible supérieure à 0 %, la Base des cibles est tout l’argent que vous avez choisi**, y compris celui qui se
trouve là où vous ne pouvez pas acheter et celui qui reste sur le compte d’où vous versez. Avec des limites seules, la
base ne change pas.

Ses limites s’appliquent aux liquidités restantes à la fin du plan, pas à ce qui est dépensé en frais. Son minimum ne
s’ajoute pas aux minimums des lignes qu’elle contient : le plus grand des deux compte. La somme de ces minimums intérieurs
ne peut pas dépasser son maximum.

Avec une cible supérieure à 0 %, le calcul est refusé (*Aucune ligne de liquidités ne peut recevoir cette cible…*)
seulement lorsque toutes les liquidités qui pourraient contenir de l’argent ont leur propre ligne avec une cible et que
vous n’ajoutez aucun versement. Retirez l’une de ces lignes, ou **Toutes les liquidités**.

!!! example "10 % en liquidités, où qu’elles soient"

    Vous choisissez 1 500,00 EUR : 1 000,00 là où le plan peut acheter, et 500,00 chez un courtier où rien ne peut être acheté.
    Les cibles sont de 60 % sur l’ETF A, 30 % sur l’ETF B et 10 % sur **Toutes les liquidités** ; la base est donc de 1 500,00.

    Les 500,00 laissés là dépassent déjà les 150,00 demandés pour les liquidités. Avec des prix qui tombent juste et sans
    frais, le plan investit la totalité des 1 000,00 : 725,00 dans A et 275,00 dans B, chacun 175,00 sous sa valeur idéale.

### 🔍 Vérifier les limites

La ligne **Total** additionne les cibles, les minimums et les maximums. Sous le tableau, **Vérifiez les limites** liste
les problèmes au fur et à mesure de la saisie.

- Ces cas bloquent le calcul : une limite qui n’est ni un montant ni un pourcentage, un pourcentage supérieur à 100 %, un minimum
  supérieur à son maximum, des minimums en pourcentage qui totalisent plus de 100 %.
- Ces cas ne génèrent qu’un avertissement : un minimum, ou l’ensemble des minimums, supérieur à l’argent que le plan peut investir.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="L’étape Cibles de l’allocateur PAC : la note sur ce qu’il faut écrire dans la colonne Limites ; pour chaque actif, sa barre de répartition, son pourcentage cible et ses champs min et max ; la ligne Total à 100 % ; Tout équilibrer, désactivé car les cibles sont déjà équilibrées, Copier la répartition actuelle et Ajouter des liquidités">
</div>

??? info "Arrondi et fourchette de liquidités étroite"

    L’arrondi au centime peut entraîner un léger dépassement de limite pour une entrée de liquidités dont la fourchette est très étroite. Une note sur le résultat
    indique alors de combien.

??? info "Quand l’équilibrage n’est pas proposé"

    **Équilibrer à 100 %** n’est pas proposé lorsque le total est déjà de 100 %. L’action est désactivée, avec sa raison, lorsqu’une cible n’est
    pas un nombre ou lorsque les lignes que vous n’avez pas cochées totalisent déjà 100 % ou plus.

---

<nav class="lf-step-nav" markdown>
[← 1. Scénario, liquidités, courtiers et actifs](scenario.md){ .lf-step-nav__prev }
[3. Change (uniquement si nécessaire) →](fx.md){ .lf-step-nav__next }
</nav>
