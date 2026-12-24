# 🪙 Les liquidités dans les cibles

À l’[étape Cibles](routing-targets.md#targets), une ligne peut aussi être des liquidités : celles d’un courtier dans une
devise, ou toutes les liquidités sans cible propre.

## 💶 Les liquidités comme cible {: #cash-as-a-target }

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

??? info "Arrondi et fourchette de liquidités étroite"

    L’arrondi au centime peut entraîner un léger dépassement de limite pour une entrée de liquidités dont la fourchette est très étroite. Une note sur le résultat
    indique alors de combien.

## 🧺 Toutes les liquidités {: #all-the-cash }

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

---

<nav class="lf-step-nav" markdown>
[← 2. Routes et cibles](routing-targets.md){ .lf-step-nav__prev }
[3. Change (uniquement si nécessaire) →](fx.md){ .lf-step-nav__next }
</nav>
