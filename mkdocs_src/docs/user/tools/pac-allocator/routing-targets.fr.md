# 🔀 Routes et cibles

## 🔀 Routes {: #routing }
Pour chaque courtier, choisissez les actifs qu'il peut acheter : **Tout autoriser**,
**Tout exclure**, ou cliquez sur chacun.

Ensuite, uniquement là où vous en avez besoin, définissez des limites sur chaque route. Elles sont mesurées
comme les ordres de ce courtier, en unités ou en montant. Avec $q$ l'achat de
l'actif sur ce courtier :

- **Achat minimum** $q_{\min}$ : si le plan achète là-bas, il achète au moins
  ce montant, donc $q = 0$ ou $q \ge q_{\min}$.
- **Achat obligatoire** $q_{\text{req}}$ : acheté quoi qu'il arrive,
  $q \ge q_{\text{req}}$. Si les ressources ne suffisent pas, le plan devient
  impossible.
- **Achat maximum** $q_{\max}$ : le maximum que le plan peut acheter là-bas,
  $q \le q_{\max}$.

Deux autres réglages façonnent la façon dont le plan achète là-bas :

- **Priorité** ($0$ = préféré) : elle ne départage que les plans également
  proches de la cible.
- **Marge sur le prix** $m$ : chaque achat est compté à $p\,(1 + m)$ au lieu
  du prix $p$ d'une unité, pour couvrir une hausse du prix avant l'ordre. Une
  marge de $0.5\%$ sur un prix de $100$ compte $100.50$. La différence est une
  réserve, non investie. Par montant, un ordre de $A$ achète
  $A / \big(p\,(1 + m)\big)$ unités.

Les champs vides ne restreignent rien.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="L'étape Routes : pour chaque courtier, ses paramètres d'ordre, Autoriser tout, Exclure tout et combien d'actifs il peut acheter ; sur le premier courtier, des actifs exclus et un actif autorisé avec son Achat minimum, Achat obligatoire, Achat maximum, Marge sur le prix et Priorité">
</div>

## ⚖️ Cibles

Ici, vous répartissez l'argent que vous investissez maintenant entre les actifs : un poids cible $w_i$
par actif, en pourcentage, décimales autorisées. Pour calculer, les cibles doivent totaliser
exactement $100\%$ :

$$
\sum_i w_i = 100\%
$$

Deux actions vous aident à y parvenir :

- **Tout équilibrer** remet à l'échelle chaque cible, en conservant leurs ratios :

    $$
    w_i' = \frac{w_i}{\sum_j w_j} \cdot 100\%
    $$

    Si elles sont toutes à $0$, chaque actif reçoit une part égale. L'arrondi maintient le
    total à exactement $100\%$. Pour ne modifier que certaines lignes, **Équilibrer à 100 %** sur
    une ligne donne à cet actif ce qui manque, ou retire l'excédent, et
    **Équilibrer les lignes sélectionnées à 100 %** remet à l'échelle uniquement les lignes que vous cochez.
    Elle n'apparaît pas quand le total est déjà de $100\%$, et elle est désactivée, avec son motif, quand un objectif n'est pas un nombre ou quand les lignes non cochées font déjà $100\%$ ou plus.

- **Copier la répartition actuelle** lit combien chacun de ces actifs pèse
  aujourd'hui dans les courtiers que vous cochez, en comptant uniquement ces actifs et non
  les liquidités. Avec $H_i$ la valeur de marché de l'actif $i$ détenu là-bas aujourd'hui — ce
  qu'il vous a coûté, pour un actif sans aucun prix, dont la **Valorisation** indique
  *valorisé au coût · aucun prix* :

    $$
    w_i = \frac{H_i}{\sum_j H_j} \cdot 100\%
    $$

    Les poids cibles sont arrondis à $0.01$ point de pourcentage et totalisent toujours
    exactement $100\%$, et un actif que vous avez saisi à la main obtient $0$. Ce ne sont
    que des poids cibles, une base à modifier et non un conseil : vous les voyez avant de les utiliser,
    et une cible que vous avez modifiée n'est pas écrasée sans votre confirmation.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="L'étape Cibles de l'allocateur PAC : un pourcentage cible par actif, avec sa barre de répartition, totalisant 100 % ; Équilibrer tout, désactivé car les cibles sont déjà équilibrées ; et Copier la répartition actuelle">
</div>
