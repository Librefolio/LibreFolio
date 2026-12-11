# 📉 Combien cela peut-il me coûter ? {: #how-much-can-it-hurt }

Combien pourriez-vous perdre, et à quel point cela a-t-il déjà été mauvais ? Chaque chiffre ici correspond à ce que votre portefeuille a réellement subi au cours de la période ; les dépôts et les retraits ne comptent pas comme des gains ou des pertes.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Le bloc Combien cela peut-il me coûter ? : les cartes Une mauvaise journée, Trente mauvaises journées et La pire chute, chacune avec son montant, et leurs lignes de détail (la pire journée et sa date, la pire période de 30 jours et sa date, les dates de la pire chute et sa durée, la récupération nécessaire, le Repli à risque, la Moyenne au-delà du seuil, l'indice d'Ulcer) ; puis le Temps passé sous le sommet, et la Distribution des rendements quotidiens avec le seuil de VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Une mauvaise journée**, **Trente mauvaises journées** — votre perte moyenne lors des 5 % de jours les plus mauvais, ou des 5 % de périodes de 30 jours les plus mauvaises → [VaR conditionnelle](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Seuil de VaR** — sur la *Distribution des rendements quotidiens* : la perte quotidienne que seuls les 5 % de jours les plus mauvais ont dépassée ; une ligne pointillée le marque sur le graphique, et survoler une barre indique combien de jours y sont tombés et si elle se situe au-delà du seuil ; la molette ou deux doigts permettent de zoomer sur le graphique, et avec de nombreuses barres un curseur apparaît en dessous → [Valeur à risque](../../../financial-theory/technical-analysis/risk-metrics/value-at-risk/index.md)
- **Les meilleurs jours** — sur le même graphique, la queue droite en vert : le gain que seuls les 5 % de jours les meilleurs ont dépassé, le miroir du seuil de VaR ; la ligne sous le graphique indique où il commence, et survoler une barre verte indique qu'elle fait partie des meilleurs jours
- **La pire journée** — sous *Une mauvaise journée* : la journée la plus mauvaise de la période, et sa date → [Pire réalisation](../../../financial-theory/technical-analysis/risk-metrics/worst-realization.md)
- **La pire période de 30 jours** — sous *Trente mauvaises journées* : la pire période de 30 jours que le portefeuille a réellement traversée, et sa date. *Trente mauvaises journées* est elle-même une moyenne des 5 % de périodes de 30 jours les plus mauvaises, qu'aucune période unique n'a jamais affichée
- **La pire chute** — la baisse la plus profonde d'un sommet à un plus bas ultérieur, quand elle a commencé et pris fin, et combien de temps elle a duré → [Perte maximale](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Repli à risque** — à quelle distance sous son sommet se trouvait le portefeuille, en mettant de côté ses 5 % de jours les plus mauvais → [Repli à risque](../../../financial-theory/technical-analysis/risk-metrics/drawdown-at-risk.md)
- **Moyenne au-delà du seuil** — à quelle distance sous son sommet il se trouvait, en moyenne, lors de ces pires journées → [Repli à risque conditionnel](../../../financial-theory/technical-analysis/risk-metrics/conditional-drawdown-at-risk.md)
- **Sous le sommet, aujourd'hui** — à quelle distance sous son dernier sommet le portefeuille se trouve aujourd'hui → [Repli actuel](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Indice d'Ulcer** — sous *La pire chute*, à côté du Repli à risque : quelle profondeur et quelle durée avaient les chutes ; plus il est bas, plus c'est calme → [Indice d'Ulcer](../../../financial-theory/technical-analysis/risk-metrics/ulcer-index.md)

**Comment le lire**

- **Des horizons différents** : les cartes vont d'un jour à un mois jusqu'à la pire chute, ne les additionnez donc jamais.
- **Le montant** à côté de chaque pourcentage est cette perte appliquée à votre valeur nette.
- **Chaque carte a la même forme** : un titre et un sous-titre, le pourcentage avec son montant, puis des lignes de détail avec le nom à gauche et le chiffre à droite. Une date est écrite selon les conventions de votre langue.
- **Sous le sommet, aujourd'hui** n'apparaît que tant que votre portefeuille est sous son dernier sommet.
- **Les icônes ? et ⓘ** à côté d'un chiffre ouvrent sa page théorique.

---

*[⬅️ Retour à l'onglet Risque](index.md)*
