# 🕸️ Corrélation {: #correlation }

Cette section répond à la question *lesquels évoluent ensemble ?* — pour repérer les actifs qui constituent en réalité le même pari, et ceux qui amortissent les autres.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La section Corrélation avec cinq actifs : la matrice triangulaire avec sa légende, les cinq boutons d'ordre et les badges type, secteur et région ; Les plus semblables associent RE Loan Roma à RE Loan Milano à 0,94, quasi identiques, et la liste Ceux qui se compensent est vide" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Coefficient de corrélation (ρ)** — à quel point deux actifs ont évolué ensemble, de −1 (toujours en sens opposé) à +1 (toujours ensemble) → [Corrélation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md#interpretation)
- **Tri par similarité** — l'ordre par défaut : les actifs étroitement liés se retrouvent côte à côte, de sorte que les groupes redondants apparaissent en blocs → [Corrélation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md#why-the-matrix-answers-am-i-diversified)

**Comment le lire**

- **Un carré par paire** : bleu quand les deux actifs évoluent ensemble, rouge quand ils vont en sens opposé, gris quand ils évoluent indépendamment. Survolez-le ou touchez-le pour obtenir la valeur en toutes lettres.
- **Partez des deux listes** : **Les plus semblables** désignent les paires qui constituent presque la même exposition ; **Ceux qui se compensent** désignent celles qui s'amortissent mutuellement. Une liste vide est en soi un résultat. Cliquez sur une paire pour la retrouver dans la matrice.
- **Un tiret n'est pas un zéro** : la paire n'a pas pu être mesurée — historique trop court, ou cours qui n'a jamais bougé.
- **Les boutons d'ordre** réorganisent la matrice ; ils ne modifient jamais une valeur. Les cinq sont toujours présents — par similarité, type, secteur, région et nom ; celui pour lequel la sélection n'a pas de données est grisé, et le toucher en explique la raison : aucun type, secteur ou région connu pour ces actifs, ou leurs détails encore en cours de chargement ou non chargés — rechargez la page pour réessayer.
- **Au-dessus de la matrice**, une ligne de badges par type, secteur et région indique ce que contient la sélection, chaque groupe avec le nombre d'actifs qu'il couvre.

---

*[⬅️ Retour à l'onglet Corrélation](index.md)*
