# ![](../../../static/icons/asset-types/index.png){: width="32" style="vertical-align: middle;" } Indices et indices de référence

Un **indice** est une mesure statistique d'un segment du marché financier. Il suit la performance d'un groupe d'actifs et sert d'**indice de référence** par rapport auquel les investisseurs mesurent la performance de leur propre portefeuille.

---

## 🔑 Caractéristiques clés

| Propriété | Détail |
|----------|--------|
| **Négociable ?** | Pas directement — mais les ETF et les contrats à terme (futures) suivent les indices |
| **Exemples** | S&P 500, MSCI World, FTSE 100, DAX, Nikkei 225 |
| **Utilisation dans LibreFolio** | Indice de référence en lecture seule pour le signal [Comparaison d'actifs](../../../user/assets/detail/signals.md) ; les transactions ne sont pas autorisées |
| **Cotation** | Calculée à partir des pondérations des constituants ; l'indice n'est pas négocié sur une bourse |

---

## 📊 Comment les indices sont construits

### 📈 Méthodes de pondération

| Méthode | Formule | Exemple |
|--------|---------|---------|
| **Pondération par capitalisation boursière** | Poids ∝ capitalisation boursière de l'entreprise | S&P 500, MSCI World |
| **Pondération par prix** | Poids ∝ cours de l'action | Dow Jones, Nikkei 225 |
| **Pondération équipondérée** (ou **équipondération**) | Tous les constituants ont le même poids | S&P 500 Equal Weight |

### 🔄 Rééquilibrage

Les indices sont périodiquement rééquilibrés — des constituants sont ajoutés, retirés ou repondérés. Cela se produit généralement tous les trimestres. Les ETF qui suivent l'indice doivent ajuster leurs **positions** en conséquence.

---

## 📐 Utiliser les indices de référence dans LibreFolio

LibreFolio propose deux types d'indices de référence :

### 📊 Indices de référence réels (Comparaison d'actifs)

Comparez le graphique de votre actif à celui d'un autre actif réel (par exemple, comparez votre action à l'ETF S&P 500). Cela utilise la superposition du signal **Comparaison d'actifs**.

Tout actif peut être marqué comme **indice de référence de comparaison** à l'aide d'un indicateur distinct (`is_benchmark`, partagé entre les utilisateurs). L'indicateur ne dépend pas du type d'actif : un indice n'est pas marqué automatiquement, et un actif qui n'est pas un indice peut l'être. Les actifs marqués sont listés en premier dans les sélecteurs de comparaison (sélecteurs de risque et de graphique).

### 🎯 Benchmarks synthétiques

Courbes de référence mathématiques qui répondent à la question « et si mon actif avait progressé de X % par an ? » :

- **[Croissance linéaire](../../technical-analysis/synthetic-benchmarks/linear.md)** — Modèle d'intérêt simple
- **[Croissance composée](../../technical-analysis/synthetic-benchmarks/compound.md)** — Modèle d'intérêt composé
- **[Onde sinusoïdale](../../technical-analysis/synthetic-benchmarks/sine-wave.md)** — Référence cyclique pour la saisonnalité

---

## 🔗 Voir aussi

- 📊 **[ETF](etfs.md)** — Instruments qui suivent les indices
- 🎯 **[Benchmarks synthétiques](../../technical-analysis/synthetic-benchmarks/index.md)** — Courbes de référence mathématiques
- 📈 **[Rendements et taux de croissance](../../fundamentals/returns.md)** — Mesurer la performance par rapport à l'indice de référence
