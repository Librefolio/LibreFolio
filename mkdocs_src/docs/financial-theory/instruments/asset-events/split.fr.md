# ✂️ Division

Une **division d'actions** (ou un regroupement d'actions) est une opération sur titres qui modifie le nombre d'actions en circulation tout en maintenant la capitalisation boursière totale constante.

---

## 📖 Définition

Lors d'une division d'actions, une entreprise divise ses actions existantes en plusieurs nouvelles actions. La **valeur totale** de la position d'un investisseur reste identique — seuls le nombre d'actions et le prix par action changent.

### Division d'actions

L'entreprise augmente le nombre d'actions. Chaque action existante devient plusieurs actions à un prix proportionnellement inférieur.

| Ratio | Signification |
|-------|---------------|
| **2:1** | Chaque action devient 2 actions à la moitié du prix |
| **3:1** | Chaque action devient 3 actions au tiers du prix |
| **4:1** | Chaque action devient 4 actions au quart du prix |
| **10:1** | Chaque action devient 10 actions au dixième du prix |

### Regroupement d'actions

L'entreprise réduit le nombre d'actions. Plusieurs actions existantes sont fusionnées en un nombre inférieur d'actions à un prix proportionnellement plus élevé.

| Ratio | Signification |
|-------|---------------|
| **1:2** | Toutes les 2 actions deviennent 1 action au double du prix |
| **1:10** | Toutes les 10 actions deviennent 1 action à 10× le prix |
| **1:20** | Toutes les 20 actions deviennent 1 action à 20× le prix |

---

## 📉 Impact sur le prix de marché

Une division provoque une **variation de prix immédiate et proportionnelle** qui est mathématiquement neutre :

$$
P_{\text{après}} = \frac{P_{\text{avant}}}{\text{ratio de division}}
$$

$$
Q_{\text{après}} = Q_{\text{avant}} \times \text{ratio de division}
$$

Où $P$ est le prix par action et $Q$ la quantité d'actions.

!!! example "Exemple : division Apple 4:1 (août 2020)"

    - **Avant la division** : 100 actions × 500 $ = 50 000 $ de valeur totale
    - **Après la division** : 400 actions × 125 $ = 50 000 $ de valeur totale
    - **Variation du prix** : −75 % (mais valeur de la position inchangée)

!!! example "Exemple : regroupement d'actions 1:10"

    - **Avant** : 1 000 actions × 0,50 $ = 500 $ de valeur totale
    - **Après** : 100 actions × 5,00 $ = 500 $ de valeur totale
    - **Raison** : L'entreprise veut relever le cours de l'action au-dessus du seuil minimal de cotation exigé par la bourse

---

## 📊 Pourquoi les entreprises divisent leurs actions

### Divisions d'actions

- **Accessibilité** : Un prix de l'action plus bas rend le titre plus accessible aux investisseurs particuliers
- **Liquidité** : Un plus grand nombre d'actions en circulation peut augmenter le volume d'échanges
- **Psychologie** : Un prix nominal plus bas peut attirer davantage d'acheteurs
- **Options** : Un prix de l'action plus bas réduit le capital nécessaire aux contrats d'options (100 actions par contrat)

### Regroupements d'actions

- **Conformité de cotation** : Les bourses exigent un cours minimal de l'action (par exemple, 1,00 $ sur le NASDAQ)
- **Perception des investisseurs institutionnels** : Certains fonds imposent des exigences de prix minimal
- **Souvent un signal d'alerte** : Les regroupements d'actions sont fréquemment associés à des entreprises en difficulté

---

## 📈 Ajustement des prix historiques

Lors de l'analyse des prix historiques sur plusieurs divisions, les fournisseurs de données proposent généralement des **prix ajustés** — tous les prix historiques sont divisés par le ratio de division cumulé afin que le graphique présente une courbe lisse.

Par exemple, si Apple valait 100 $ avant une division 4:1, le prix historique ajusté devient 25 $ pour correspondre à l'échelle après division.

---

## 🧮 Comment LibreFolio gère les divisions

Dans LibreFolio, un événement `SPLIT` est enregistré avec :

- **Date** : date d'effet de la division
- **Montant** : le ratio de division (par exemple, `2` pour une division 2:1, `0.1` pour un regroupement d'actions 1:10)
- **Notes** : description facultative (par exemple, « division d'actions 4:1 »)

Les événements de division apparaissent comme des **marqueurs sur le graphique** et aident à expliquer les discontinuités soudaines de prix. Lorsque vous utilisez des **prix ajustés** provenant de fournisseurs comme Yahoo Finance, la division est déjà intégrée aux données de prix.

### Effet sur le portefeuille

Une division **redistribue le coût existant d'une position sur une nouvelle quantité** : le coût total reste identique, le nombre d'actions change. Dans le registre des transactions, elle est portée par des transactions `ADJUSTMENT` liées à l'événement `SPLIT`, et ces lignes n'ajoutent ni ne retirent jamais de coût ni de capital.

- **Une interprétation commune.** Le moteur de portefeuille, les rejeux du prix de revient unitaire (PRU), l'analyse des lots, le rendement sur coût et le récapitulatif du courtier reconnaissent toutes ces lignes grâce à un module partagé, de sorte qu'ils s'accordent sur ce que fait une division.
- **Ratio valide.** Le ratio doit être un nombre fini supérieur à zéro ; une division avec tout autre ratio ne peut pas être utilisée.
- **Aucun coût d'achat nécessaire.** Un `ADJUSTMENT` entrant lié à l'événement, sans coût, est une remise à l'échelle de la position, et non une acquisition ; il ne nécessite donc aucun coût d'achat.
- **Protégé contre les modifications.** Tant que de tels ajustements entrants sans coût existent, le magasin d'événements refuse de modifier le type de ce `SPLIT` ou de le supprimer : sans cette division, il s'agirait d'acquisitions à coût inconnu.

---

## 🔗 Voir aussi

- 📅 **[Vue d'ensemble des événements d'actifs](index.md)** — Tous les types d'événements
- 💸 **[Types de transactions](../transaction-types/index.md)** — Comment les divisions affectent les transactions du portefeuille
- 📚 **[Types d'actifs](../asset-types/index.md)** — Types d'actifs susceptibles de faire l'objet d'une division
