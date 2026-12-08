# 🧠 Export IA d'actif

Exportez un actif, avec son historique de marché et, si vous le détenez, votre position, afin d'interroger une IA sur
l'actif ou sur votre position dans celui-ci. Les options et la manière de coller se trouvent dans la
[vue d'ensemble de l'export IA](index.md).

---

## 📍 Où le trouver

Sur la page de détail d'un actif, sélectionnez **Export IA** dans la barre d'outils de la page. Il s'ouvre d'abord sur
**Analyse de marché de l'actif**.

L'export porte sur l'actif ouvert sur la page, dans la devise affichée par la page, en prenant comme date d'export le dernier jour
de la plage de dates de la page. Votre position compte les courtiers dans lesquels vous détenez une part supérieure à 0 %,
chacun à **votre part**, tant dans les positions que dans les lots FIFO ; les courtiers qui sont seulement partagés avec vous sont
exclus. Le panneau [Analyse des lots FIFO](../dashboard/positions.md#fifo-lots-analysis) de l'application affiche quant à
lui les montants complets de chaque courtier ; ses lots et ceux de l'export peuvent donc différer pour un courtier que
vous codétenez.

Si vous ne détenez aucune part dans un courtier, les exports qui lisent votre position s'arrêtent avec un message l'indiquant ;
**Historique de marché uniquement (sans positions)** et **Analyse de marché de l'actif** fonctionnent toujours.

---

## 📤 Données exportées

| Choix | Ce que vous obtenez |
| :--- | :--- |
| **Position et historique de marché (complet)** | Vos positions dans l'actif (coût, valeur, P&L, performance, lots FIFO), un contexte de marché compact et le repli |
| **Historique de marché uniquement (sans positions)** | Prix, rendements, indicateurs, états, événements et repli, sans vos positions |

---

## 🎯 Analyses

| Analyse | Ce que fait l'IA |
| :--- | :--- |
| **Revue de position** | Examine la valeur, le coût, le P&L, les courtiers et les lots de votre position, avec le contexte de marché ; elle nécessite une position dans l'actif |
| **Analyse de marché de l'actif** | Analyse l'historique des prix, les rendements, la tendance, le momentum, la volatilité, le repli et les événements |

---

## 🔗 Voir aussi

- 🧠 **[Vue d'ensemble de l'export IA](index.md)** — options, collage et confidentialité
- 🔍 **[Page de détail de l'actif](../assets/detail/index.md)** — où commence l'export
