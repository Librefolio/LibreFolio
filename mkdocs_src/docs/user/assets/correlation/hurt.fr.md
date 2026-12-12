# 📉 À quel point chacun de ces actifs a-t-il souffert ? {: #how-much-did-each-hurt }

Cette section place chaque actif sur la même échelle de dommage : ses pires pertes sur la période, et de combien il reste encore sous son pic.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="Le tableau À quel point chacun de ces actifs a-t-il souffert ? : une ligne par actif avec Mauvais jour, Mauvais mois, Pire chute et sa durée, Sous le pic maintenant et Hausse jusqu'au pic" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Mauvais jour** — la perte moyenne sur les 5 % de jours les plus mauvais (CVaR à 95 %) → [VaR conditionnelle](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Mauvais mois** — la même chose sur de véritables périodes d'un mois → [VaR conditionnelle](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Pire chute** — la plus profonde baisse depuis un pic ; *a duré N j* compte les jours jusqu'à ce que l'actif y revienne, ou jusqu'à la fin de la période → [Perte maximale](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Sous le pic maintenant** — de combien il se situe sous son plus haut niveau de la période → [Repli actuel](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Hausse jusqu'au pic** — le gain nécessaire pour y revenir : 20 % en dessous demande +25 % → [Ce qu'il faut pour revenir](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back)

**Comment le lire**

- **Chaque colonne a son propre horizon**, d'un jour à la période entière : comparez les actifs dans une colonne, n'additionnez jamais les colonnes.
- **Pas un classement** : le tableau s'ouvre dans l'ordre de votre sélection. Cliquez sur un titre de colonne pour trier, ou survolez-le (sur téléphone, appuyez longuement) pour savoir ce qu'il mesure.
- **Sur une période courte**, **Mauvais jour** et **Mauvais mois** peuvent rester vides alors que les colonnes de repli sont remplies : ils demandent plus d'historique.

---

*[⬅️ Retour à l'onglet Corrélation](index.md)*
