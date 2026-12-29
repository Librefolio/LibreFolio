# 🔀 2. Routes et cibles

Où chaque Actif peut être acheté, et la part du portefeuille total qu'il doit atteindre.

## 🔀 Routes

Comme dans le PAC : pour chaque Courtier, choisissez les Actifs qu'il peut acheter, puis,
uniquement là où vous en avez besoin, un **Achat minimum**, un **Achat maximum**, une
**Priorité** et une **Marge sur le prix**. Voir
[Routes](../pac-allocator/routing-targets.md#routing) dans l'allocateur PAC.

Une route ne force jamais un achat : l'**Achat minimum** ne s'applique que si le plan
achète à cet endroit. Pour que le plan atteigne une valeur donnée d'un Actif, donnez à l'Actif
lui-même un minimum dans la colonne **Limites** de l'étape **Cibles** (voir
[Cibles](#targets)).

## ⚖️ Cibles {: #targets }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-targets" alt="L'étape Cibles du Rééquilibreur : la note sur ce qu'il faut écrire dans la colonne Limites ; pour chaque Actif son poids aujourd'hui, son pourcentage cible et ses champs min et max, avec un maximum de 9000 sur Apple ; et la ligne Total à 100 %, avec le maximum des limites">
</div>

Ici, les cibles répartissent le **total qui entre dans le plan**, que l'étape nomme
dans sa première ligne : les positions au prix du jour, plus les liquidités et les
versements que vous avez choisis. Appelons-le $F$. Une cible $w_i$ par ligne, en pourcentage,
et les cibles doivent totaliser exactement $100\%$ :

$$
\sum_i w_i = 100\%
$$

La valeur idéale d'une ligne à la fin du plan est $w_i\,F$.

Les lignes sont les Actifs et, si vous en ajoutez, les **lignes de liquidités**.
**Ajouter des liquidités** transforme les liquidités d'un Courtier dans une devise en une ligne du tableau des cibles, avec une cible et des limites, comme un Actif. Sa cible compte dans les
$100\%$. C'est ainsi que vous gardez volontairement une partie du portefeuille en
liquidités : l'argent qui n'aboutit ni dans un Actif ni dans une ligne avec une cible
compte comme hors cible.

**Toutes les liquidités**, un choix de **Ajouter des liquidités**, est une ligne unique pour toutes les
liquidités sans cible propre : sa cible dit *gardez cette part du portefeuille en liquidités, où
qu'elles soient*. Elle fonctionne [comme dans le PAC](../pac-allocator/cash-targets.md#all-the-cash),
sauf que la base comprend déjà tout, donc rien ne s'y ajoute.

!!! example "10 % en liquidités"

    Le total qui entre dans le plan est de 10 000,00 EUR, avec des cibles de 60 % sur l'ETF A,
    30 % sur l'ETF B et 10 % sur **Toutes les liquidités**. Le plan vise à garder
    1 000,00 EUR en liquidités, chez n'importe quel Courtier.

Une colonne **Aujourd’hui** indique le poids de chaque ligne aujourd'hui sur le même total, à
titre informatif uniquement : ce n'est pas une cible. Sur **Toutes les liquidités**, c'est le poids
de ces liquidités aujourd'hui. Sans cette ligne, les liquidités sans ligne de liquidités ne figurent pas dans le tableau, donc
**Aujourd’hui** peut totaliser moins de $100\%$ : la ligne **Total** indique alors quelle
part du total ces liquidités représentent aujourd'hui.

**Tout équilibrer**, **Équilibrer à 100 %**, l'équilibrage des lignes sélectionnées et
**Copier la répartition actuelle** fonctionnent comme dans le PAC. **Copier la répartition actuelle**
ne pondère que les Actifs, pas les liquidités, et laisse les cibles des lignes de liquidités
telles quelles.

La colonne **Limites** contient un minimum et un maximum pour la valeur de chaque ligne à la
fin du plan, comme dans le PAC, mais un pourcentage est compté sur $F$ : `35%` signifie
$35\%$ du total qui entre dans le plan. Un champ vide ne fixe aucune limite. Une limite
est une contrainte stricte : le plan ne peut pas se terminer en dehors de cette limite, sauf que l'arrondi au
centime peut entraîner un léger dépassement de limite pour une ligne de liquidités dont la plage est très étroite,
et une note sur le résultat indique alors l'ampleur du dépassement. **Vérifiez les limites** et la
ligne **Total** fonctionnent comme dans le PAC, sur le même total.

La valeur à la fin du plan inclut ce que vous détenez déjà, et avec
**Investir seulement**, rien n'est vendu. Ainsi, un minimum sur un Actif ne conduit le plan à acheter
que si ce minimum est supérieur à la valeur actuelle de l'Actif, et un maximum inférieur à la valeur
actuelle de l'Actif ne laisse aucun plan possible.

### 🚫 Ne jamais acheter un Actif {: #never-buy }

Comme dans le PAC, une cible de 0 % ou un champ vide n'empêche pas le plan
[d'acheter un Actif avec l'argent qui reste](../pac-allocator/routing-targets.md#never-buy).

- **Vous n'en détenez pas** : donnez-lui un maximum de `0`.
- **Vous en détenez** : excluez-le chez chaque courtier dans **Routes**, pour ne plus en acheter. Un maximum de `0` demanderait de tout
  vendre : avec **Investir seulement**, il n'y a alors aucun plan.

---

<nav class="lf-step-nav" markdown>
[← 1. Scénario, liquidités, courtiers et positions](scenario.md){ .lf-step-nav__prev }
[3. Stratégie et calcul →](strategy.md){ .lf-step-nav__next }
</nav>
