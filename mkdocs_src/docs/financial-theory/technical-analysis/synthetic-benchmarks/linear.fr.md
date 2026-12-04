# 📈 Croissance linéaire

Un indice de référence de croissance linéaire représente **l'intérêt simple** — la valeur augmente d'un montant absolu fixe à chaque période.

---

## 💡 Signification financière

Ce modèle décrit le scénario dans lequel vous **ne réinvestissez pas** les revenus (dividendes, intérêts, coupons) : les paiements en espèces sont perçus mais mis de côté, de sorte que seul le capital initial génère un rendement.

Si au contraire vous **réinvestissez** ces revenus — manuellement ou automatiquement via des instruments de capitalisation (par ex. les ETF de capitalisation, qui réinvestissent les dividendes en interne et bénéficient d'un [report d'imposition](../../fundamentals/taxation.md#tax-deferral-advantage)) — vous devez vous attendre à une **[croissance composée](compound.md)**, où les rendements génèrent eux-mêmes des rendements.

En pratique, l'écart entre croissance linéaire et croissance composée se creuse considérablement sur de longs horizons. C'est pourquoi l'indice de référence linéaire apparaît comme une ligne droite, tandis que l'indice de référence composé s'incurve exponentiellement vers le haut.

!!! abstract "Plus-values et moins-values"

    Lors de la vente d'un actif au-dessus de son prix d'achat, la différence constitue une **plus-value** ;
    en dessous, une **moins-value**. Chaque juridiction a ses propres règles concernant les taux d'imposition,
    les seuils de durée de détention, la durée de report des moins-values et les méthodes d'appariement
    (FIFO, LIFO, identification spécifique). Pour un aperçu théorique, voir
    [Fiscalité et efficacité fiscale](../../fundamentals/taxation.md).

---

## 🔢 Formule mathématique

$$
y(t) = y_0 \cdot (1 + o + r \cdot t)
$$

où :

- $y_0$ est la valeur de départ (le premier point de la série de base affichée sur le graphique),
- $o$ est le **Décalage**, en décimal (par ex. 0,05 pour 5 %) : un décalage vertical exprimé en fraction de $y_0$,
- $r$ est le taux de croissance annuel (exprimé en décimal, par ex. 0,07 pour 7 %),
- $t$ est la durée en années depuis le premier point, calculée comme le nombre de jours calendaires écoulés divisé par une constante de 365 (Actual/365 Fixed) ; aucune autre convention de décompte des jours n'est appliquée.

Avec $o = 0$, on retrouve la formule de l'**intérêt simple** $A = P(1 + rt)$.

Dans la vue en pourcentage, la ligne est tracée selon $(o + r \cdot t) \times 100$.

---

## ⚙️ Paramètres

| Paramètre | Clé | Défaut | Description |
|---|---|---|---|
| Taux annuel | `annualRate` | 2 | Taux de croissance en pourcentage par an. |
| Décalage | `offset` | 0 | Décalage vertical en % de la valeur de base. |

---

## 🔍 Interprétation

La ligne est parfaitement droite sur une échelle linéaire. Tout point où le prix réel se situe *au-dessus* de la ligne signifie que l'actif a surperformé la cible ; tout point *en dessous* signifie une sous-performance. Comme la croissance est additive, la ligne s'incurve vers le bas sur une échelle logarithmique — ce qui permet de la distinguer facilement visuellement de la croissance composée.

:material-link: [Intérêt simple sur Wikipédia](https://en.wikipedia.org/wiki/Interest#Simple_interest){ target="_blank" }
