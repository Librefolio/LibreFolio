# 📐 Un rejeu quotidien {: #9-one-daily-replay }

*§9 du modèle du [Moteur de portefeuille](index.md).*

| Plage | Plage de dates | Rôle |
|-------|-----------|------|
| Rejeu | $[\min(t_{\mathrm{first}},\ t_0),\ t_1]$ | Chaque jour, avec les mêmes règles : trésorerie, qté, PRU, pools, prix, FX, états de position et de portefeuille |
| Cadre | $[t_0,\ t_1]$ | Les jours dont les états sont retournés |

Il y a un seul rejeu, du premier mouvement $t_{\mathrm{first}}$ (ou $t_0$, s'il est antérieur) à $t_1$. Les états sont retournés à partir de $t_0$, donc l'état d'un jour ne dépend pas du cadre dans lequel il est lu.

Un mouvement daté avant $t_0$ suit les mêmes règles que tout autre. Il est converti au taux de sa propre date et déplace les pools de PRU et les pools de trésorerie K/R/W ; chaque jour où le taux d'une devise étrangère détenue change, la trésorerie est réévaluée et le résultat de change entre dans les pools ([§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)).

```mermaid
flowchart LR
    D["Jour suivant"] --> Q{"Quelque chose de nouveau ?"}
    Q -->|"non"| C["Reporter l'état précédent"]
    Q -->|"mouvement, taux, cotation, division,<br>frontière de transit, prix ou taux devenant obsolète"| N["Calculer un nouvel état"]
```

Un jour où aucun terme du modèle ne change porte l'état du jour précédent. Le premier jour rejoué et le début du cadre sont toujours calculés.

**Quand un prix devient obsolète.** Un prix reporté est obsolète dès que sa dernière observation $o$ (une cotation ou une opération d'achat/vente) date de plus de $\theta = 7$ jours. L'indicateur est calculé pour chaque jour, mais le moteur démarre un nouvel état au premier jour obsolète, $o+\theta+1$, seulement si le prix est encore reporté à ce moment-là :

$$
\text{bascule d'obsolescence à } o+\theta+1 \iff \text{aucune observation de l'actif ne tombe dans } (o,\ o+\theta+1]
$$

Une observation plus récente dans cet intervalle est un changement à part entière et renouvelle l'âge du prix : avec une cotation du vendredi suivie d'une cotation du lundi, vendredi + 8 jours n'est pas une bascule, car le prix alors utilisé est celui du lundi et n'est pas obsolète.

**Quand un taux devient obsolète.** Un taux lu pour valoriser les titres détenus (la devise de l'actif et de ses cotations face à $C^*$) devient obsolète de la même manière : lorsque la ligne stockée dont il provient, datée $r$, date de plus de $\theta$ jours, le jour $r+\theta+1$ démarre un nouvel état, à moins qu'une ligne plus récente ne le remplace avant.

L'état porte alors la paire `CCY/C*` avec la date $r$ de sa ligne, et le rapport la liste dans `data_quality.stale_fx_pairs` sous la forme `{pair, last_rate_date, stale_days}` pour le jour de valorisation. Le taux reste le dernier connu : l'obsolescence est un indicateur, pas une valeur différente.

## 🪜 États quotidiens comme paliers {: #daily-states-as-steps }

Entre deux jours qui changent l'état, chaque valeur du rapport est identique. Le rapport de portefeuille retourne donc **un point par intervalle sans nouveauté**, et non un par jour calendaire : chaque point vaut de son `date` à son `through`, tous deux inclus.

La réponse porte `range {start, end}`, la fenêtre après découpage aux jours qui ont un état.

```json
{
  "range": {"start": "2026-10-23", "end": "2026-10-26"},
  "history": [
    {"date": "2026-10-23", "through": "2026-10-25", "nav_value": {"code": "EUR", "amount": "10450.00"}, "twrr": "0", "roi": "0.045000"},
    {"date": "2026-10-26", "through": "2026-10-26", "nav_value": {"code": "EUR", "amount": "10462.50"}, "twrr": "0.001196", "roi": "0.046250"}
  ],
  "mwrr_line": [
    {"date": "2026-10-23", "annualized": "0", "cumulative": "0"},
    {"date": "2026-10-25", "annualized": "0", "cumulative": "0"},
    {"date": "2026-10-26", "annualized": "0.156557", "cumulative": "0.001196"}
  ]
}
```

Un fonds détenu le vendredi 23, le samedi 24, le dimanche 25 et le lundi 26 octobre, coté le vendredi et le lundi (les chiffres sont illustratifs, et les autres champs d'un point sont omis). La NAV du samedi est la NAV du palier qui le contient : $\mathrm{NAV}(t)$ est lu dans le point avec `date` $\le t \le$ `through`, avec une recherche par date et sans calcul.

- **Quelles séries.** `history`, `allocation_history.*`, `broker_pnl_history[].points` et `pnl_candles.points`. Les séries d'événements (revenus, coûts, dépôt, financement d'acquisition) sont inchangées : un point par événement.
- **Paliers maximaux.** Deux paliers adjacents ne portent jamais des valeurs identiques ; les paliers d'un courtier sont maximaux pour son propre P&L, pas pour celui du portefeuille.
- **Lacunes.** Un jour couvert par aucun palier n'a pas de valeur : un courtier qui commence au milieu de la fenêtre, ou un jour sans bougie de P&L (un actif détenu n'a pas pu être valorisé).
- **TWRR et ROI** restent à l'intérieur des paliers. Un jour calme, le facteur TWRR vaut exactement 1 et le ROI ne change pas. Le premier point du TWRR est 0, étant relatif à la période, sauf si la période s'ouvre sur un [jour qui part de zéro](twrr.md#zero-start-day) : c'est alors le rendement de ce jour. Et le capital du ROI est celui de la carte ([Le ROI d'une période](roi.md#dashboard-period-roi)).
- **Pas de TWRR sur un palier avec une NAV inférieure à 0, ou après une perte totale.** Un tel palier porte `null`, selon la même règle que la carte ([Quand aucun TWRR n'est affiché](twrr.md#when-no-twrr)). La chaîne continue de composer à travers, de sorte que le TWRR revient une fois la NAV de nouveau positive. Un portefeuille que vous avez vidé conserve, à NAV 0, [le TWRR qu'il avait atteint](twrr.md#emptied).
- **MWRR** bouge chaque jour, parce que le temps passe, et avec plusieurs flux il n'a pas de forme fermée. Il ne siège pas dans les paliers mais dans `mwrr_line`, une série de **vraies valeurs**, chacune égale au [MWRR](mwrr.md) de la période se terminant ce jour-là, selon la même règle que la carte (aucun taux lorsque la valeur du portefeuille ou le capital net investi n'est pas positif).
- **Points de `mwrr_line`.** Un au `date` et un au `through` de chaque palier, le premier fixé à 0. À l'intérieur d'un palier de plus de 62 jours, elle ajoute le dernier jour de chaque mois calendaire strictement à l'intérieur, au plus 24 par palier, répartis uniformément.
- **Qualité des données** suit la même idée : `incomplete_nav_ranges`, `incomplete_book_value_ranges`, `incomplete_allocation_ranges` et `incomplete_valuation_ranges` sont des listes de `{start, end}` avec les jours consécutifs fusionnés. `missing_fx_pairs[].dates` ne retient que les dates des mouvements, et `missing_fx_pairs[].ranges` les jours de valorisation, fusionnés.
