# 📊 Croissance composée

Un indice de référence de croissance composée représente les **intérêts composés** — la valeur croît de façon exponentielle, ce qui signifie que les rendements sont réinvestis.

---

## 💡 Signification financière

C’est le modèle de croissance naturel pour la plupart des actifs financiers et l’hypothèse standard dans l’analyse des flux de trésorerie actualisés (DCF). La croissance composée produit une courbe exponentielle qui s’accélère avec le temps — le fondement de la constitution d’un patrimoine à long terme.

---

## 🔢 Formule mathématique

$$
y(t) = y_0 \cdot (1 + o) \cdot (1 + r)^t
$$

où :

- $y_0$ est la valeur de départ (le premier point de la série de base affichée sur le graphique),
- $o$ est le **Décalage**, sous forme décimale (par ex. 0,05 pour 5 %) : un décalage vertical exprimé en fraction de $y_0$, appliqué une seule fois à la valeur de départ,
- $r$ est le taux de croissance annuel (décimal),
- $t$ est le temps en années depuis le premier point, une année étant comptée comme 365 jours calendaires (Actual/365 Fixed).

Avec $o = 0$, il s’agit de la formule des **intérêts composés** $A = P(1 + r)^t$ avec capitalisation annuelle. La formule généralisée avec $n$ périodes de capitalisation par an est :

$$
A = P \cdot \left(1 + \frac{r}{n}\right)^{n \cdot t}
$$

L’indice de référence de croissance composée ne propose pas d’option de fréquence de capitalisation : il utilise la forme annuelle $y_0(1+o)(1+r)^t$ ci-dessus, calculée jour par jour (voir ci-dessous), de sorte que ses seuls paramètres sont le taux annuel et le décalage.

Lorsque $n \to \infty$ (capitalisation continue) :

$$
A = P \cdot e^{r \cdot t}
$$

---

## 🔄 Calcul itératif (pas quotidien)

Dans LibreFolio, la courbe composée est calculée **itérativement** : chaque point correspond à la valeur précédente multipliée par le facteur quotidien élevé au nombre de jours écoulés depuis le point précédent :

$$
\text{dailyFactor} = (1 + r)^{1/365}
$$

Le premier point est $y_0(1+o)$ (le décalage est appliqué une seule fois, au début). Ensuite, pour chaque point de données successif, avec $\Delta d_i$ le nombre de jours calendaires depuis le point précédent (1 pour des jours consécutifs, davantage lors des week-ends et jours fériés) :

$$
y_{i+1} = y_i \cdot \text{dailyFactor}^{\,\Delta d_i}
$$

Le facteur est calculé une seule fois et chaque point est enchaîné au précédent. Cela est mathématiquement équivalent à la forme fermée $y_0(1+o)(1+r)^t$, et suit le même principe que les banques qui accumulent des intérêts composés au quotidien. Comme les dates peuvent comporter des écarts, chaque point coûte tout de même un appel à la fonction puissance, avec l’écart en jours comme exposant.

!!! tip "Règle des 72"

    Un raccourci mental rapide : un investissement qui croît à $r$ % par an double
    approximativement en $72 / r$ années. À 7 % → ~10,3 ans.

---

## ⚙️ Paramètres

| Paramètre | Clé | Valeur par défaut | Description |
|---|---|---|---|
| Taux annuel | `annualRate` | 8 | Taux de croissance composé en pourcentage par an. |
| Décalage | `offset` | 0 | Décalage vertical en % de la valeur de base. |

---

## 🔍 Interprétation

La courbe est une droite sur une échelle **logarithmique** — c’est le signe révélateur d’une croissance exponentielle. Superposer un indice de référence de croissance composée sur un graphique à échelle logarithmique est la manière la plus claire de juger si un actif croît plus vite ou plus lentement qu’un taux cible.

:material-link: [Intérêts composés sur Wikipédia](https://en.wikipedia.org/wiki/Compound_interest){ target="_blank" }
