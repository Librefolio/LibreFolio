# 📈 Comment chacun a-t-il évolué ? {: #how-did-each-move }

Cette section est le revers de la précédente : pour chaque actif sélectionné, ses meilleurs moments sur la période et à quoi ressemblaient ses journées.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="Le tableau Comment chacun a-t-il évolué ? : une ligne par actif avec Meilleur jour, Meilleurs 30 jours et Plus forte remontée avec leurs dates, Gains / pertes, Jours positifs et Semi-écart." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Meilleur jour** — la meilleure journée de la période, avec sa date sous le chiffre → [Meilleur jour](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day)
- **Meilleurs 30 jours** — les meilleurs 30 jours que l'actif a réellement traversés, d'un jour à un autre, avec les dates : le pendant de **Mauvais mois**, lu sur les mêmes fenêtres d'un mois qui se chevauchent. Ce chiffre peut être négatif : un actif qui n'a fait que baisser a tout de même une meilleure période de 30 jours → [Meilleurs 30 jours](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Plus forte remontée** — la plus forte hausse d'un point bas vers un point haut ultérieur, avec ses dates et sa durée : le pendant de **Pire chute** → [Plus forte remontée](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally)
- **Gains / pertes** — pour chaque euro perdu lors des mauvais jours, combien ont été gagnés lors des bons jours : *1,22×* signifie 1,22 gagné pour 1 perdu. Un mauvais jour est un jour sous votre taux sans risque, 0 % tant que vous n'en avez pas défini un → [Gains contre pertes (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md)
- **Jours positifs** — la part des jours en gain ; un jour exactement à zéro ne compte pas → [Jours positifs](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
- **Semi-écart** — la semi-déviation : l'ampleur des variations de l'actif à la baisse, sur une base annuelle, dans la même unité que la volatilité → [Déviation à la baisse](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)

Quatre colonnes supplémentaires sont masquées au départ : ouvrez le sélecteur de colonnes dans l'en-tête de la section, à côté de l'icône du manuel, pour les afficher.

- **Jour moyen ±** — le jour de hausse moyen et le jour de baisse moyen → [Jour moyen](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Série positive** — la plus longue suite de jours consécutifs en gain, avec ses dates → [Série positive](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Sous le pic, moy.** — de combien l'actif se situait sous son plus haut niveau lors d'un jour moyen de la période : tout le temps passé sous un pic, pas seulement la pire chute. Un actif qui n'a jamais baissé affiche 0,0 % → [Sous le pic, en moyenne](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
- **Jours extrêmes** — combien de fois plus souvent sont survenus des jours très amples, à la hausse comme à la baisse, qu'une courbe en cloche ne le prédirait : *1×* correspond à la courbe en cloche, *2,4×* signifie des queues plus épaisses → [Jours extrêmes](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Comment le lire**

- **Comparez les actifs dans une colonne**, n'additionnez jamais les colonnes : un jour, 30 jours et la période entière sont des horizons différents.
- **Pas un classement** : le tableau s'ouvre dans l'ordre de votre sélection. Cliquez sur un titre de colonne pour trier, ou survolez-le (sur téléphone, appuyez longuement) pour savoir ce qu'il mesure.
- **Un tiret en dit la raison.** Survolez-le ou touchez-le : un actif qui n'a jamais gagné sur la période n'a ni meilleur jour, ni jour de hausse moyen, ni série positive ; un actif sans jour perdant n'a pas de jour de baisse moyen ; un actif sans jour sous votre taux sans risque n'a pas de **Gains / pertes** ; un actif dont le cours n'a jamais bougé n'a pas de **Jours extrêmes**.
- **Un actif qui n'a jamais monté** affiche **0,0 %** sous **Plus forte remontée**, sans dates : un zéro mesuré, pas un chiffre manquant.
- **Sur une période courte**, **Plus forte remontée** et **Sous le pic, moy.** peuvent être les seuls chiffres renseignés : les autres colonnes demandent plus d'historique.
- **Les mêmes jours que le tableau ci-dessus.** Chaque chiffre est mesuré sur la même période que *À quel point chacun de ces actifs a-t-il souffert ?*, et le choix d'un indice de référence sous *Comparé à* ne modifie jamais ce tableau.

---

*[⬅️ Retour à l'onglet Corrélation](index.md)*
