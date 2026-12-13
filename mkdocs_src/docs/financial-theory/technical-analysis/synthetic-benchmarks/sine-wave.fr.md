# 🌊 Onde sinusoïdale

Un indice de référence sinusoïdal représente une **oscillation périodique**. C’est le seul indice de référence sans croissance dans LibreFolio.

---

## 💡 Signification financière

Utile pour :

- Modéliser la **saisonnalité** (par exemple, les matières premières agricoles, les devises liées au tourisme).
- Fournir une référence visuelle pour les **motifs cycliques** que les traders soupçonnent dans les données.
- Tester le pipeline de rendu avec une forme d’onde analytique connue.

---

## 🔢 Formule mathématique

$$
y(t) = y_0 \cdot \left(1 + \frac{\text{offset}}{100} + \frac{A}{100} \cdot \sin\!\left(\frac{2\pi t}{T}\right)\right)
$$

où :

- $A$ est l’amplitude en % de la valeur de base : la demi-amplitude (de zéro au pic), de sorte que la courbe se déplace de $A$ % au-dessus et au-dessous de sa ligne médiane et que l’amplitude crête à crête vaut $2A$ %,
- $T$ est la période en jours,
- $t$ est le nombre de jours depuis le premier point de données,
- $y_0$ est la valeur de base (premier point de données),
- $\text{offset}$ est un décalage vertical en % de la valeur de base.

---

## ⚙️ Paramètres

| Paramètre | Clé | Par défaut | Description |
|---|---|---|---|
| Amplitude | `amplitude` | 15 | Demi-amplitude (de zéro au pic) en % de la valeur de base ; l’amplitude crête à crête vaut le double de cette valeur. |
| Période | `period` | 45 | Durée d’un cycle complet en jours. |
| Décalage | `offset` | 0 | Décalage vertical en % de la valeur de base. |

---

## 🔍 Interprétation

Si le prix réel suit approximativement la référence sinusoïdale, le marché présente une composante cyclique détectable à cette fréquence. Les écarts par rapport à la sinusoïde suggèrent des chocs non périodiques ou une dérive de tendance. L’ajustement du paramètre de période permet de balayer différentes longueurs de cycle — ce qui revient à effectuer une analyse spectrale manuelle.

:material-link: [Onde sinusoïdale sur Wikipédia](https://en.wikipedia.org/wiki/Sine_wave){ target="_blank" }
