# 📈 Rendement net annualisé

## 💡 Objectif

LibreFolio n'affiche le rendement annualisé que lorsque la fenêtre observée est suffisamment longue pour que la capitalisation ait un sens. La conversion partagée est :

$$
\boxed{r_{\mathrm{ann}} = (1+r_{\mathrm{cum}})^{365/d}-1}
$$

où $d$ est le nombre de jours calendaires. C'est l'inverse de :

$$
r_{\mathrm{cum}}=(1+r_{\mathrm{ann}})^{d/365}-1
$$

L'implémentation renvoie `None` lorsque :

- $r_{\mathrm{cum}} \leq -1$
- $d < 30$
- le calcul produit un débordement

!!! warning "Garde-fou des trente jours"

    Un rendement d'une semaine annualisé sur 365 jours peut exploser en pourcentages dénués de sens. LibreFolio supprime donc l'annualisation en dessous de 30 jours et affiche une valeur vide au lieu d'un CAGR mathématiquement correct mais trompeur.

```mermaid
xychart-beta
    title "Le même gain de 1 %, annualisé"
    x-axis "Jours dans la fenêtre" [7, 14, 30, 90, 180, 365]
    y-axis "Rendement annualisé (%)" 0 --> 70
    bar [68.0, 29.6, 12.9, 4.1, 2.0, 1.0]
```

Plus la fenêtre est courte, plus une semaine chanceuse est multipliée : 1 % en 7 jours donne 68 % par an, $(1.01)^{365/7}-1$. Les deux barres à gauche de 30 jours sont les valeurs que LibreFolio n'affiche jamais.

## 🧾 Vue des positions

Pour une position ouverte dans « Vos positions » / le résumé du portefeuille :

$$
r_{\mathrm{net}} =
\frac{
\mathrm{MarketComponent}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
}{
\mathrm{CostBasis}
}
$$

où :

$$
\mathrm{MarketComponent} =
\begin{cases}
\mathrm{CurrentValue}-\mathrm{CostBasis}, & \text{la valeur de marché existe}\\
0, & \text{sans prix / valorisé au coût}
\end{cases}
$$

Fenêtre d'annualisation :

$$
d = t_{\mathrm{report}} - t_{\mathrm{first\ lot\ affecting}}
$$

Les types de transactions affectant les lots sont :

$$
\{\text{BUY},\ \text{SELL},\ \text{ADJUSTMENT},\ \text{TRANSFER},\ \text{REWARD}\}
$$

Cela inclut les successions en nature, les transferts entre courtiers, les récompenses reçues en nature et les positions initialisées par ajustement. L'ancienne détection limitée aux BUY/SELL manquerait ces positions.

## 🪟 Vue de la période {: #period-view }

Pour la contribution par actif sur la période :

$$
\mathrm{PnL}_{period} =
\Delta \mathrm{UGL}
+ \mathrm{Realized}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
$$

Le pourcentage de la période, chacune de ses parties et le rendement annualisé reposent sur **une seule base** : ce que
valait la position au début, plus tout ce qui y est entré pendant la période.

$$
\mathrm{Base} = |\mathrm{StartValue}| + \sum_{e\,\in\,(t_{\mathrm{from}},\ t_{\mathrm{end}}]} E_e
\qquad
r_{\mathrm{period}} = \frac{\mathrm{PnL}_{period}}{\mathrm{Base}}
$$

| Ce qui entre | Compté à ($E_e$) |
|---|---|
| Un achat | son coût, en $C^*$, celui à partir duquel le résultat est mesuré |
| Une vente qui ouvre ou étend une position courte | ce qu'elle rapporte, en taille |
| Des unités venues d'un autre courtier du périmètre | leur valeur à l'arrivée ; leur coût historique si elles étaient parties avant la période |
| Des unités reçues en récompense | leur valeur à la réception, qui est aussi un revenu |
| Des unités reçues de toute autre façon | le coût qu'elles portent ; rien pour des unités gratuites |

Une vente ne retire rien à la base, et racheter une position courte n'y ajoute rien. Ce qui a été acheté jusqu'à la fin de
$t_{\mathrm{from}}$ est déjà dans $\mathrm{StartValue}$.

!!! example "Un achat au bout de dix jours"

    La position vaut 100 au début. Dix jours plus tard, vous en achetez 900 de plus, et à la fin elle a perdu 200 :

    $$
    r_{\mathrm{period}} = \frac{-200}{100 + 900} = -20\%
    $$

    Sur la seule valeur de début, on lirait −200 %, une perte plus grande que l'argent investi.

Quand le coût de quelque chose qui est entré est inconnu, la base est inconnue et il n'y a pas de pourcentage.

??? info "Ce que cette base ne distingue pas"

    - **Quand l'argent est arrivé.** 900 achetés le deuxième jour et 900 achetés le dernier jour pèsent autant.
    - **Le même argent utilisé deux fois.** Achat pour 1 000, vente à 1 100, nouvel achat à 1 100 : la base est 2 100.
    - **Une position courte peut perdre plus de 100 %**, car sa perte n'a pas de plafond.

Le même actif chez plusieurs courtiers ([Global](../../../../user/dashboard/positions/index.md#global-or-broker)) a la somme de
leurs bases, mais un transfert entre deux d'entre eux n'est pas de l'argent nouveau et ne compte pour rien.

### 📅 Fenêtre d'annualisation

$$
r_{\mathrm{ann}} =
\operatorname{annualize}\left(r_{\mathrm{period}},\ t_{\mathrm{last}}-t_{\mathrm{first}}\right)
$$

Pour une position détenue à la fin, $t_{\mathrm{last}} = t_{\mathrm{end}}$ et la fenêtre commence au plus ancien lot FIFO
encore ouvert :

$$
t_{\mathrm{first}}=\max(t_{\mathrm{from}},\ t_{\mathrm{oldest\ open\ lot}})
$$

- **Chez chaque courtier.** Un transfert ouvre un lot daté de son arrivée chez le courtier récepteur. Une division d'actions
  rééchelonne les lots ouverts et conserve leurs dates.
- **Poussière.** Les plus anciens lots qui détiennent ensemble $10^{-5}$ unités ou moins, le résidu laissé par une vente, sont
  mis de côté. Les quantités sont à la part du propriétaire dans le courtier.

### 🔚 Positions clôturées dans la période {: #closed-in-period }

Une position est clôturée lorsque sa quantité à $t_{\mathrm{end}}$, à la part du propriétaire dans le courtier, est
inférieure ou égale au seuil de poussière de $10^{-5}$ unités. La base est la même ; la fenêtre est la durée pendant laquelle
elle a été détenue dans la période :

$$
t_{\mathrm{first}} = \max(t_{\mathrm{from}},\ t_{\mathrm{first\ opening}}), \qquad t_{\mathrm{last}} = \text{dernier jour où sa quantité est tombée au seuil de poussière ou en dessous}
$$

$t_{\mathrm{first\ opening}}$ est la première acquisition de la position chez ce courtier, pas celle du dernier lot : les jours
à zéro entre deux clôtures à l'intérieur de la période restent dans la fenêtre. Détenue moins de 30 jours, elle n'a pas de
rendement annualisé (`—`).

Quand des unités sont sorties d'une manière que le résultat ne compte pas, la fenêtre est la période entière : unités
déplacées vers un courtier hors du périmètre, encore en transit à $t_{\mathrm{end}}$, ou sorties à une valeur que personne
ne connaît ; ou une position courte rachetée avec des unités reçues de l'extérieur du périmètre. Leur gain manque au résultat, et une fenêtre plus courte grossirait ce qui manque. Une position ouverte dans la période
n'a alors pas de rendement annualisé : la période entière compterait des jours où elle n'existait pas encore.

??? example "Exemple : une position vendue 90 jours après le début d'une période d'un an"

    À $t_{\mathrm{from}}$, la position vaut 1 100 pour un coût de 1 000. Tout est vendu 90 jours plus tard pour 1 250 :

    $$
    \mathrm{PnL}_{period} = (0 - 100) + (1\,250 - 1\,000) = +150
    \qquad
    r_{\mathrm{period}} = \frac{150}{1\,100} = 13{,}64\%
    $$

    $$
    r_{\mathrm{ann}} = 1{,}1364^{365/90} - 1 \approx +68{,}0\%
    $$

    Les +100 non réalisés du départ ressortent de $\Delta\mathrm{UGL}$, le réalisé ajoute +250.

??? example "Exemple : moitié vendue, moitié transférée vers un autre courtier"

    À $t_{\mathrm{from}}$, la position détient 10 unités, d'une valeur de 1 100 pour un coût de 1 000. Cinq sont vendues pour
    625 ; cinq sont transférées vers un autre courtier du périmètre et valent 600 à leur arrivée :

    $$
    \mathrm{PnL}_{period} = \underbrace{(0 - 100)}_{\Delta\mathrm{UGL}} + \underbrace{(625 - 500)}_{\text{Réalisé}} + \underbrace{(600 - 500)}_{\text{tronçon}} = +125
    \qquad
    r_{\mathrm{period}} = \frac{125}{1\,100} = 11{,}36\%
    $$

    Le courtier qui a reçu les cinq unités et les a ensuite vendues à 660 les compte à partir de leur valeur à l'arrivée, dans
    le résultat comme dans la base : $(660 - 500) - (600 - 500) = +60$ sur $600$, soit 10 %.

## 🧬 Lots FIFO

Le rendement annualisé d'un lot FIFO est net des revenus, frais et impôts alloués :

$$
\mathrm{NetTotalPnL}_i =
\mathrm{MarketPnL}_i
+ \mathrm{RealizedPnL}_i
+ \mathrm{Income}_i
- \mathrm{Fees}_i
- \mathrm{Taxes}_i
$$

$$
\mathrm{NetTotalReturn}_i =
\frac{\mathrm{NetTotalPnL}_i}{\mathrm{OpeningValue}_i}
$$

La valeur annualisée utilise `net_total_return`, et non le `total_return` brut :

$$
r_{\mathrm{ann},i} =
\operatorname{annualize}
\left(
\mathrm{NetTotalReturn}_i,\ 
t_{\mathrm{lot\ end}}-t_{\mathrm{opening}}
\right)
$$

où $t_{\mathrm{lot\ end}}$ est la date de clôture pour les lots entièrement clôturés, sinon la date de fin de l'analyse.

## 🔗 Voir aussi

- 🧭 [Résolution des prix](price-resolution.md) — source des valorisations de marché et d'origine transactionnelle
- 📉 [ROI simple](roi.md) — contexte de rendement global et au niveau des positions
- 📊 [P&L période](period-pnl/index.md) — décomposition de la période
- 🔬 [Analyse des lots FIFO](../fifo-engine/fifo-lot-analysis/index.md) — métriques nettes par lot
- ⚙️ [Moteur de portefeuille](index.md) — modèle mathématique complet
