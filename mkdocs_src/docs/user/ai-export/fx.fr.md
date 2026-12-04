# 🧠 Export IA FX

Exportez une paire de devises, avec ses taux, sa tendance et votre exposition directe à celle-ci, pour interroger une IA
sur la paire ou sur ce que cela signifie pour ce que vous détenez. Les options et la procédure de collage figurent dans la
[Vue d'ensemble de l'export IA](index.md).

---

## 📍 Où le trouver

Sur la page de détail d'une paire, sélectionnez **Export IA** dans la barre d'outils de la page. L'export s'ouvre d'abord sur
**Analyse de la paire de devises**.

L'export couvre la paire ouverte sur la page, avec le dernier jour de la plage de dates de la page comme
date d'export. Votre exposition compte les courtiers que vous possédez avec une part supérieure à 0 %, chacun à hauteur de **votre
part** ; les courtiers qui sont uniquement partagés avec vous sont exclus. Si vous ne possédez aucun courtier, les exports qui s'appuient sur
votre exposition s'arrêtent avec un message l'indiquant ; **Historique du marché FX** et **Analyse de la paire de devises** fonctionnent toujours.

Si LibreFolio détient des taux pour seulement une partie de la période choisie, l'export utilise ceux-ci et indique
quelles dates il couvre : il n'utilise jamais de taux futurs.

---

## 📤 Données d'export

| Choix | Ce que vous obtenez |
| :--- | :--- |
| **Marché FX et exposition** | Le taux actuel, un contexte compact de marché et de timing, et votre exposition directe à la paire |
| **Historique du marché FX** | Taux détaillés, rendements, volatilité, indicateurs, états et événements, avec couverture |

---

## 🎯 Analyses

| Analyse | Ce que fait l'IA |
| :--- | :--- |
| **Analyse de la paire de devises** | Analyse la direction de la paire, ses rendements, sa tendance, son momentum, sa volatilité et ses événements, avec un contexte macroéconomique daté |
| **Impact de l'exposition FX** | Décrit comment vos liquidités et vos positions sont directement liées à la paire, sans examiner l'intérieur des fonds ; cela nécessite au moins un tel lien |

---

## 🔗 Voir aussi

- 🧠 **[Vue d'ensemble de l'export IA](index.md)** — options, collage et confidentialité
- 🔍 **[Page de détail de la paire](../fx/detail/index.md)** — point de départ de l'export
