# ⚙️ Moteur de portefeuille — Modèle mathématique

## 💡 Vue d'ensemble

Cette page définit formellement le modèle mathématique qui sous-tend le moteur de calcul de portefeuille de LibreFolio. Toutes les autres pages de métriques ([NAV](nav.md), [Valeur comptable](book-value.md), [P&L période](period-pnl.md), [Rendement sur coût](yield-on-cost.md), [PRU](../weighted-average-cost.md), [Capital versé](deposited-capital.md)) font référence à cette page pour leurs règles de calcul précises.

---

## 📐 1. Notation et ensembles

| Symbole | Signification |
|--------|---------|
| $V(u)$ | Tous les courtiers visibles pour l'utilisateur $u$ |
| $S \subseteq V(u)$ | Périmètre de courtiers sélectionnés (filtrés) |
| $A$ | Ensemble des actifs avec des positions |
| $C^*$ | Devise cible |
| $[t_0, t_1]$ | Cadre d'évaluation demandé |
| $q(a,b,t)$ | Quantité de l'actif $a$ chez le courtier $b$ à la date $t$ |
| $p(a,t)$ | Prix de valorisation de l'actif $a$ à la date $t$ |
| $\mathrm{fx}(c_1, c_2, t)$ | Taux de change de la devise $c_1$ vers la devise $c_2$ à la date $t$ |

---

## 📐 2. Prix de valorisation {: #2-valuation-price }

$$
\operatorname{mark}(a,t)=
\begin{cases}
\text{MARKET}(a,t) & \text{cotation actif-système du même jour}\\
\operatorname{avg}(\text{TRADE}(a,t)) & \text{observations d'achat/vente du même jour, ou estimations de coût de transfert}\\
\text{dernière observation avant }t & \text{reportée (LOCF)}\\
\varnothing & \text{aucune observation à la date }t\text{ ou avant}
\end{cases}
$$

- Le résolveur unifié est le cerveau unique de valorisation : `MARKET → TRADE_AVG → CARRIED → MISSING`.
- Les cotations de marché et les opérations d'achat/vente sont des observations. Un ajustement ne l'est jamais, entrant ou sortant, avec ou sans coût de base : son coût de base est un coût, pas ce que l'actif valait ce jour-là.
- Le coût d'un transfert d'actif entrant (son coût de base unitaire, dans la devise du coût de base) est une observation TRADE, estimée, uniquement tant que l'actif n'a, ce jour-là ou avant, ni cotation de marché ni autre opération — ni achat ni vente, ni ajustement, ni transfert d'actif sortant ; les autres transferts d'actifs entrants ne l'interrompent pas. Il est reporté jusqu'à ce qu'une cotation ou une opération réelle le remplace, et ne prévaut jamais sur elles : un titre coté déplacé entre courtiers conserve sa cotation reportée ([Coût de transfert comme estimation](price-resolution.md#transfer-cost-estimate)).
- `CARRIED` est le report de la dernière observation (last-observation-carried-forward). Il transmet la métadonnée d'obsolescence `days_back`.
- `estimated=True` signifie d'origine TRADE. Une cotation MARKET reportée et obsolète est obsolète, pas estimée.
- Les marques restent en devise native ; chaque consommateur convertit vers $C^*$ à la date de valorisation $t$.
- Le taux de change du coût de base reste fixé à la date de transaction.
- La trésorerie reste dans la devise dans laquelle elle a été enregistrée, courtier par courtier, et est valorisée au taux de $t$ (§5) ; chaque mouvement de trésorerie est toujours comptabilisé, et chaque flux de trésorerie externe entre dans le capital, au taux de sa propre date.
- Le PRU n'est **jamais** utilisé comme prix de valorisation. Une position dont l'actif n'a aucune marque du tout ($\varnothing$) est comptée à son coût de base, comme une estimation déclarée, pas comme un prix (§3).

Voir [Résolution des prix](price-resolution.md) pour le contrat du résolveur et la sémantique de qualité des données.

---

## 📐 3. État de position {: #3-position-state }

Une position $(a, b)$ est **détenue** à $t$ lorsque sa quantité dépasse le seuil de poussière $\varepsilon = 10^{-5}$ unités : $q(a,b,t) > \varepsilon$. Pour chaque position détenue :

$$
\mathrm{MV}(a,b,t) =
\begin{cases}
\dfrac{q(a,b,t)}{qbq(a)}\cdot \operatorname{mark}(a,t)\cdot \mathrm{fx}\bigl(\mathrm{ccy}_{mark}, C^*, t\bigr) & \operatorname{mark}(a,t) \neq \varnothing\\
\mathrm{CB}(a,b,t) & \operatorname{mark}(a,t) = \varnothing \text{ et le coût de } (a,b) \text{ est complet}
\end{cases}
$$

$$
\mathrm{CB}(a,b,t) = q(a,b,t) \cdot w(a,b,t)
$$

$$
\mathrm{UGL}(a,b,t) = \mathrm{MV}(a,b,t) - \mathrm{CB}(a,b,t)
$$

Où $w(a,b,t)$ est le [prix de revient unitaire (PRU)](../weighted-average-cost.md) de la position $(a,b)$ à la date $t$, maintenu en $C^*$ aux taux historiques (§4) : le coût de base ne prend aucun taux de change à $t$, donc pour un actif étranger, l'effet de taux de change fait partie de $\mathrm{UGL}$.

Le second cas couvre un actif sans aucune observation à ce jour — ni cotation, ni achat ni vente, ni estimation de coût de transfert le jour $t$ ou avant, comme pour une position reçue via des ajustements, ou via des transferts d'actifs sans coût de base. La position est valorisée à son coût de base, source de valorisation `ESTIMATED_AT_COST` : une estimation déclarée, pas un prix. Elle ne rapporte aucun prix unitaire, ne bouge pas avec les taux de change, et son $\mathrm{UGL}$ est nul, sans effet de prix ni effet de taux de change. Le choix est fait jour par jour, sans anticipation : à partir de la première observation, la marque l'emporte, même ancienne et reportée. Une position dont le coût est incomplet (§4) n'a pas de valeur de marché un tel jour (`MISSING`) et est exclue de $\mathrm{MV}(t)$. Les sources de valorisation se classent donc `MARKET_PRICE` > `LAST_TRADE_PRICE` > `ESTIMATED_AT_COST` > `MISSING` ([Résolution des prix](price-resolution.md)).

Une quantité de $\varepsilon$ unités ou moins — la poussière qu'une vente de presque toutes les unités peut laisser derrière elle — n'est pas détenue : elle n'a pas d'état de position, donc pas de valeur de marché, pas de coût de base, pas de tranche d'allocation et pas d'instantané, et une poussière sans marque ne rend pas la journée incomplète. Le même seuil décide quelles positions les lignes de performance prennent en compte (§7), afin que le portefeuille et ses lignes comptent les mêmes positions ; ce qu'il advient du coût de la poussière est en §7.

---

## 📐 4. Mise à jour itérative du PRU

Maintenu par position $(a,b)$ avec un état de pool $(\hat{q}, \hat{c})$, le coût $\hat{c}$ conservé en $C^*$ :

**Acquisition** (qté $> 0$, montant $P$ payé en devise $c$ à la date $d$) :

$$
\hat{q}_{\text{new}} = \hat{q} + q_{\text{tx}}, \quad
\hat{c}_{\text{new}} = \hat{c} + P \cdot \mathrm{fx}(c, C^*, d), \quad
w = \frac{\hat{c}_{\text{new}}}{\hat{q}_{\text{new}}}
$$

$P$ est la trésorerie payée pour un achat, ou le coût de base unitaire forcé multiplié par $q_{\text{tx}}$ pour un transfert d'actif ou un ajustement ; $\mathrm{fx}(C^*, C^*, d) = 1$. Lorsqu'aucun taux n'existe le jour $d$ ou avant, ou que l'acquisition n'a pas de coût de base, la quantité entre et le coût n'entre pas : le coût de la position est signalé comme incomplet plutôt que compté à zéro.

**Réduction** (qté $< 0$) :

$$
w_{\text{pre}} = \frac{\hat{c}}{\hat{q}}, \quad
\hat{q}_{\text{new}} = \hat{q} - |q_{\text{tx}}|, \quad
\hat{c}_{\text{new}} = \hat{q}_{\text{new}} \cdot w_{\text{pre}}
$$

**Division** (liée à un événement de division) : $\hat{q}$ change, $\hat{c}$ ne change pas.

!!! info "Ordre"

    Pour une même date : les ajouts sont traités avant les réductions. Cela garantit qu'une vente lit le PRU correct, y compris les achats du même jour.
    Le revenu de trésorerie de la date (dividendes, intérêts) vient avant les deux, afin qu'un revenu réinvesti le même jour — un
    réinvestissement automatique du courtier — atteigne le pool de rendements $R$ avant l'achat qui le dépense.

---

## 📐 5. Agrégation du portefeuille {: #5-portfolio-aggregation }

$$
\mathrm{MV}(t) = \sum_{(a,b) \in S} \mathrm{MV}(a,b,t)
$$

$$
\mathrm{NAV}(t) = \mathrm{MV}(t) + \mathrm{Cash}(t) + \mathrm{InTransit}(t)
$$

$$
\mathrm{Book}(t) = \mathrm{OCB}(t) + \mathrm{Cash}(t) + \mathrm{InTransitBook}(t)
$$

$$
\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)
$$

$\mathrm{MV}(t)$ et $\mathrm{OCB}(t)$ parcourent les positions détenues à $t$ (§3) : la poussière, au seuil ou en dessous, n'est ni dans l'un ni dans l'autre, donc ni dans la NAV ni dans la valeur comptable.

$\mathrm{Cash}(t)$ est la trésorerie de chaque courtier, conservée dans les devises dans lesquelles elle a été enregistrée et valorisée au taux de $t$ :

$$
\mathrm{Cash}(t) = \sum_{b \in S} \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t)
$$

où $N_{b,c}(t)$ est le solde du courtier $b$ dans la devise $c$ après ses mouvements datés du jour $t$ ou avant, mis à l'échelle par la [part de propriété](../../../../user/brokers/sharing.md) du courtier, et $\mathrm{fx}(c, C^*, t)$ est le dernier taux du jour $t$ ou avant ($1$ pour $c = C^*$). Le même terme figure dans la NAV et dans la valeur comptable, donc l'effet de taux de change sur la trésorerie s'annule dans l'UGL : il est comptabilisé comme résultat de change (§6) et appartient au P&L total.

### 🔀 Deux chiffres du P&L latent {: #two-unrealized-figures }

$\mathrm{InTransit}(t)$ et $\mathrm{InTransitBook}(t)$ contiennent la même trésorerie en transit, et les titres circulant entre deux courtiers de $S$ à la valeur de marché, $\mathrm{MV}^{\mathrm{tr}}(t)$, dans le premier et au coût historique, $\mathrm{CB}^{\mathrm{tr}}(t)$, dans le second. La trésorerie s'annule, donc avec $\mathrm{OCB}(t)$ le coût de base des positions détenues (§3) :

$$
\mathrm{UGL}(t) = \bigl[\mathrm{MV}(t) - \mathrm{OCB}(t)\bigr] + \bigl[\mathrm{MV}^{\mathrm{tr}}(t) - \mathrm{CB}^{\mathrm{tr}}(t)\bigr]
$$

Le moteur rapporte deux chiffres de P&L latent :

| Chiffre | Définition | Où il apparaît |
|--------|-----------|----------------|
| P&L latent du portefeuille | $\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)$, titres en transit inclus | `unrealized_gain_loss` du résumé et des points d'historique du rapport de portefeuille (`POST /portfolio/report`) et des résumés de portefeuille et de courtier de l'export IA ; [Valeur comptable — P&L latent](book-value.md) |
| P&L latent de période | $\mathrm{MV}(t) - \mathrm{OCB}(t)$ à chaque frontière de période, positions détenues uniquement | `period_unrealized_gain_loss_start`, `_end`, `_delta` et leur ventilation par devise ; la **Variation non réalisée** du tableau de bord ; le $\Delta\mathrm{UGL}$ du [P&L période](period-pnl.md) et les lignes par position du §7 |

Ils ne diffèrent que par les titres en transit : un jour où aucun ne circule, ils sont égaux. Un titre en transit à une frontière de période est dans la NAV, donc dans le P&L période, mais dans l'état d'aucune position : sa part du résultat est dans le résidu du §7, pas dans $\Delta\mathrm{UGL}$.

### 🏦 Le courtier dans son ensemble {: #whole-broker }

Chaque montant du courtier $b$ — ses quantités, sa trésorerie et ses flux — compte à la [part de propriété](../../../../user/brokers/sharing.md) $s_b$ du courtier : la part d'un propriétaire, $1$ pour un éditeur ou un lecteur. La vue **courtier dans son ensemble**, destinée à la page courtier, fixe $s_b = 1$ pour chaque courtier, comme un éditeur le voit, quelle que soit la part de l'utilisateur ; le tableau de bord conserve la part du propriétaire. Un courtier valant 10 000 € détenu à 30 % vaut 3 000 € sur le tableau de bord et 10 000 € dans son ensemble ; détenu à 0 %, 0 € et 10 000 €.

Pour un courtier unique, les ratios sont identiques dans les deux vues : chaque flux et chaque valeur est multiplié par la même constante $s_b$, qui s'annule dans le TWRR, le MWRR, le ROI simple, les pondérations et les pourcentages de période. Seuls les montants changent.

---

## 📐 6. Modèle de trésorerie à trois pools — Par courtier $(K_b, R_b, W)$ {: #6-three-pool-cash-model-per-broker-k_b-r_b-w }

Trois pools d'accumulateurs suivent la provenance de la trésorerie. $K$ et $R$ sont maintenus **par courtier** $b$ ; $W$ est global (sort entièrement du système).

| Pool | Portée | Signification |
|------|-------|---------|
| $K_b$ | Par courtier | Capital externe encore chez le courtier $b$ sous forme de trésorerie |
| $R_b$ | Par courtier | Rendements générés encore chez le courtier $b$ sous forme de trésorerie |
| $W$ | Global | Rendements ayant quitté le système (masqués, restaurables en cas de nouveau dépôt) |

!!! info "Propriété clé"

    Un achat chez le courtier $b_1$ ne peut consommer que $R_{b_1}$, jamais $R_{b_2}$. La trésorerie ne se téléporte pas entre courtiers — seuls des virements explicites déplacent les soldes des pools.

### 🔁 Règles de mise à jour (par transaction sur le courtier $b$, chronologiquement)

| Icône & Type | Formules de mise à jour | Logique & Description |
|:---:|---|---|
| ![](../../../../static/icons/transactions/deposit.png){: width="24" }<br>**DÉPÔT**<br>$D > 0$ | $r = \min(D,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= D - r$ | Restaure d'abord les rendements précédemment retirés depuis le tracker global $W$, puis ajoute le reste au capital $K_b$. |
| ![](../../../../static/icons/transactions/withdrawal.png){: width="24" }<br>**RETRAIT**<br>$X > 0$ | $k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | Consomme d'abord le capital $K_b$, puis déplace les rendements restants $\rho$ vers le tracker global $W$. |
| ![](../../../../static/icons/transactions/dividend.png){: width="24" } ![](../../../../static/icons/transactions/interest.png){: width="24" }<br>**DIVIDENDE / INTÉRÊT**<br>$I > 0$ | $R_b \mathrel{+}= I$ | Les rendements augmentent directement le pool de rendements $R_b$. |
| ![](../../../../static/icons/transactions/fee.png){: width="24" } ![](../../../../static/icons/transactions/tax.png){: width="24" }<br>**FRAIS / IMPÔT**<br>$F > 0$ | $R_b \mathrel{-}= F$<br>$\text{si } R_b < 0\text{ : } K_b \mathrel{+}= R_b,\; R_b = 0$ | Consomme d'abord les rendements $R_b$ ; si $R_b$ devient négatif, il est prélevé sur le capital $K_b$. |
| ![](../../../../static/icons/transactions/buy.png){: width="24" }<br>**ACHAT**<br>$B > 0$ | $\rho = \min(B,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$K_b \mathrel{-}= (B - \rho)$ | Consomme d'abord les rendements $R_b$, puis prélève le reste sur le capital $K_b$. |
| ![](../../../../static/icons/transactions/sell.png){: width="24" }<br>**VENTE** | $G = P - C$<br>$K_b \mathrel{+}= C$<br>$R_b \mathrel{+}= G$<br>$\text{si } R_b < 0\text{ : } K_b \mathrel{+}= R_b, \quad R_b = 0$ | Le coût de base $C = |q_s| \cdot w_{\text{pre}}$ retourne au capital $K_b$ ; le gain $G$ va aux rendements $R_b$ (si $G < 0$, il se comporte comme des frais).<br><br>!!! warning "Ordre critique"<br><br> $C$ doit être calculé **avant** que le pool de PRU ne soit réduit (une vente totale donnerait sinon $C = 0$). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**VIREMENT / CONVERSION FX**<br>(Interne, $s \to d$, $X > 0$ part, $Y > 0$ arrive) | **Jambe de départ ($s$) :**<br>$\rho = \min(X,\, R_s)$<br>$R_s \mathrel{-}= \rho$<br>$\kappa = X - \rho$<br>$K_s \mathrel{-}= \kappa$<br><br>**Jambe d'arrivée ($d$) :**<br>$K_d \mathrel{+}= \kappa$<br>$R_d \mathrel{+}= \rho + (Y - X)$<br>$\text{si } R_d < 0\text{ : } K_d \mathrel{+}= R_d,\; R_d = 0$ | Le départ prend d'abord les rendements $R_s$, puis le capital $K_s$. L'arrivée rapporte ce que le départ a pris à chaque pool. $X$ et $Y$ sont en $C^*$ au taux de la date propre à chaque jambe, chacun pondéré par la part de propriété de son courtier, de sorte qu'ils peuvent différer : le spread de conversion par rapport au taux de référence, la variation de taux pendant le trajet de la trésorerie, deux courtiers détenus à des parts différentes. Aucune jambe n'est un flux externe, donc la ligne de base du capital ne bouge pas et le P&L total compte déjà l'écart $Y - X$ : c'est un **résultat**, comptabilisé comme le [résultat de change sur les liquidités au repos](#exchange-result-on-foreign-cash) — un gain pour les rendements, une perte prélevée d'abord sur les rendements puis sur le capital, comme des frais. Avec $Y = X$ : $K_d \mathrel{+}= \kappa$, $R_d \mathrel{+}= \rho$.<br>Une conversion FX a ses deux jambes chez le même courtier ($s = d$), en deux devises.<br>Le tracker global $W$ n'est **jamais** touché (le capital reste dans le système). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**VIREMENT / CONVERSION FX**<br>(Jambe externe ou orpheline sur $b$ : $Y > 0$ arrive, ou $X > 0$ part) | **Entrante ($Y$), comme un dépôt :**<br>$r = \min(Y,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= Y - r$<br><br>**Sortante ($X$), comme un retrait :**<br>$k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | Une jambe dont l'autre jambe se trouve chez un courtier hors de $S$, ou qui a perdu sa paire — le lien effacé, ou la ligne appariée disparue — est un flux externe : la ligne de base du capital la compte à son montant, comme un dépôt ou un retrait. Ses pools évoluent comme le feraient ce dépôt ou ce retrait : une arrivée restaure d'abord les rendements retirés $W$ dans $R_b$, le reste est du capital $K_b$ ; un départ prend d'abord le capital $K_b$, puis les rendements $R_b$, qui vont à $W$. Contrairement à une paire interne, cette jambe **touche** $W$, et elle n'enregistre ni ne reprend aucune division. |

Par exemple, avec $C^* = \mathrm{EUR}$, un courtier avec $K = 1\,000$, $R = 300$ convertit 650 EUR en 715 USD à un taux de référence de 0,92 EUR par USD ($Y = 657{,}80$) : ensuite, $K = 1\,000$ et $R = 307{,}80$ — le capital est toujours égal à ce qui a été déposé, et le spread de 7,80 est un résultat. Entre courtiers détenus à des parts différentes, $A$ à 100 % envoyant 400 à $B$ à 50 % donne $X = 400$, $Y = 200$ : une perte de 200, prélevée d'abord sur les rendements.

Chaque départ enregistre sa division $(\rho, X)$ jusqu'à ce que son arrivée la reprenne, une fois. Une arrivée dont le départ est inconnu — aucune division enregistrée, ou $X = 0$ — va entièrement à $K_d$. Lorsque les deux jambes tombent le même jour, l'arrivée est appliquée après les autres mouvements de ce jour, quels que soient leurs identifiants de transaction, afin qu'elle trouve toujours la division de son départ. Un virement ou une conversion dont l'autre jambe est hors de $S$, ou qui a perdu sa paire, n'est pas interne et ne suit pas cette règle : il déplace les pools comme un dépôt ou un retrait (la ligne du dessus). Dans une vue du seul courtier $B$, $650$ arrivant d'un courtier $A$ hors de la vue fait détenir à un $B$ vide $K_B = 650$, $R_B = 0$ ; un $B$ détenant $K_B = 100$, $R_B = 100$ finit à $K_B = 750$, $R_B = 100$. Si le $B$ détenant $K_B = 100$, $R_B = 100$ envoie $150$ hors de la vue, il conserve $K_B = 0$, $R_B = 50$, et $W = 50$ : le prochain afflux — un dépôt ou une autre jambe venue de l'extérieur — restaure d'abord ces $50$ dans $R_B$, et un achat ultérieur dépense d'abord $R_B$, comme d'habitude. Dans la vue de $A$ et $B$ ensemble, la même paire est interne et suit la règle ci-dessus.

Si les dates de départ et d'arrivée diffèrent, le virement est en transit : soustrait de $s$ le jour du départ, ajouté à $d$ le jour de l'arrivée. Entre ces dates, $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$ du montant en transit — la réconciliation ci-dessous lit cette trésorerie avec le mélange courant des pools jusqu'à ce que l'arrivée rapporte la division du départ.

### 💱 Résultat de change sur les liquidités étrangères {: #exchange-result-on-foreign-cash }

Chaque mouvement de trésorerie entre dans la trésorerie du courtier, et dans ses pools, au taux de sa propre date ; le solde détenu ensuite suit le taux (§5). Chaque jour $t$ où le taux d'une devise étrangère détenue en trésorerie dans $S$ change — y compris son premier taux connu — après les mouvements de trésorerie de ce jour et avant que les transactions du jour ne mettent à jour les pools, chaque courtier $b$ détenant des liquidités étrangères est réévalué :

$$
\varepsilon_b(t) = \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t) - \mathrm{Cash}^{\text{replay}}_b(t)
$$

$$
\mathrm{Cash}^{\text{replay}}_b \mathrel{+}= \varepsilon_b, \qquad
R_b \mathrel{+}= \varepsilon_b, \qquad
\text{si } R_b < 0\text{ : } K_b \mathrel{+}= R_b,\; R_b = 0
$$

$\mathrm{Cash}^{\text{replay}}_b(t)$ est la trésorerie que le rejeu transporte pour $b$ : sa valeur à la réévaluation précédente plus chaque mouvement ultérieur au taux de sa propre date. Un gain va aux rendements ; une perte les consomme d'abord puis le capital, exactement comme des frais. La ligne de base du capital ne bouge pas : un résultat de change est un résultat, pas une contribution, donc il est dans la NAV, le P&L total, le ROI, le TWRR et le MWRR, jamais dans le capital versé.

### 🧮 Agrégation pour la sortie

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t)
$$

$$
\mathrm{CashFromReturns}(t) = \sum_{b \in S} R_b(t)
$$

### ⚖️ Invariant de réconciliation

$$
\mathrm{Cash}_{\text{like}}(t) \approx \sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)
$$

Les deux pools sont d'abord bornés à zéro par courtier. Si les pools ne sont pas vides et que l'écart dépasse encore $0{,}01$, les pools **sommés** sont mis à l'échelle de $\mathrm{Cash}_{\text{like}}$, la trésorerie plus la trésorerie en transit — une mise à l'échelle agrégée, non par courtier, chaque résultat étant borné à zéro :

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t) \cdot \frac{\mathrm{Cash}_{\text{like}}(t)}{\sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)}, \qquad
\mathrm{CashFromReturns}(t) = \mathrm{Cash}_{\text{like}}(t) - \mathrm{CashFromCapital}(t)
$$

Sinon $\mathrm{CashFromCapital}(t) = \min\bigl(\sum_b K_b(t),\, \mathrm{Cash}_{\text{like}}(t)\bigr)$ et $\mathrm{CashFromReturns}$ est le reste, borné à zéro. Les résultats de change sur les liquidités au repos sont comptabilisés dans les pools (ci-dessus) ; la mise à l'échelle absorbe deux écarts :

- **Trésorerie en transit.** Le départ a quitté les pools, tandis que $\mathrm{Cash}_{\text{like}}$ compte encore la trésorerie en transit — et la variation de son taux de change pendant le trajet — donc $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$. Jusqu'à l'arrivée, l'échelle lit cette trésorerie avec le mélange courant des pools. Un courtier avec $K = 1\,000$, $R = 300$ envoie $650$ en $C^*$ à un courtier vide de $S$ : il conserve $K = 650$, $R = 0$, l'échelle est $1\,300 / 650 = 2$, donc $\mathrm{CashFromCapital} = 1\,300$ et $\mathrm{CashFromReturns} = 0$ pendant le transit. À l'arrivée, la division revient : $1\,000$ et $300$.
- **Trésorerie négative (découvert).** Les deux pools sont bornés à zéro par courtier, donc un courtier dont la trésorerie descend en dessous de zéro laisse des pools qui ne somment plus à sa trésorerie — également les jours suivants, car les valeurs bornées sont conservées.

---

## 📐 7. Contribution de période {: #7-period-contribution }

Pour la période $[t_0, t_1]$, par position $(a,b)$ :

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{P\&L}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Ensemble des positions de contribution :

$$
\mathcal{P} = \text{positions avec activité ACHAT/VENTE/AJUSTEMENT/TRANSFERT D'ACTIF/RÉCOMPENSE ou quantité aux bornes}
$$

$\mathrm{UGL}(a,b,t)$ est l'état de position du §3 à la fin du jour $t$, celui que le portefeuille agrège (§5) : la marque du §2 — une marque dérivée d'une opération retraitée à travers toute division ultérieure —, le coût de base lorsque l'actif n'a aucune marque du tout, le taux de change de $t$ lui-même. Une position non détenue à $t$ compte 0. Une position détenue à $t$ dont $\mathrm{UGL}(a,b,t)$ est inconnu — aucun taux, un coût incomplet — rend $\Delta\mathrm{UGL}(a,b)$ inconnu, jamais le côté connu moins zéro. Quand chaque ligne est connue, les lignes s'additionnent au changement du portefeuille, celui des positions détenues — le P&L latent de période du [§5](#two-unrealized-figures), titres en transit exclus :

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

L'identité tient aussi avec la poussière : une ligne et l'état de portefeuille du §3 utilisent le même seuil, donc une position laissée avec $10^{-5}$ unités ou moins n'est détenue d'aucun côté — aucune valeur, aucun P&L latent, dans aucune ligne et pas dans $\Delta\mathrm{UGL}$. Son coût quitte le coût de base ouvert sans être vendu, donc il n'est ni dans $\Delta\mathrm{UGL}$ ni dans le P&L réalisé : il finit dans le résidu de la période (ci-dessous).

**Transferts d'actifs internes.** $T(a,b)$ répartit le résultat d'un titre déplacé entre deux courtiers de $S$ : chaque courtier répond de sa propre portion. Pour chaque TRANSFERT D'ACTIF lié de $a$ du courtier $s$ au courtier $d$ qui part après $t_0$ et arrive le jour $t_1$ ou avant, avec $V$ la valeur des unités déplacées le jour de l'arrivée (§3) et $C$ le coût historique que le pool de l'expéditeur a abandonné pour elles (§4) :

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

L'expéditeur répond des unités jusqu'à leur arrivée, transit inclus, le destinataire depuis leur arrivée ; les termes s'annulent, donc le total est inchangé. Un transfert d'actif déjà en transit à $t_0$, encore en transit à $t_1$, ou avec $V$ ou $C$ inconnu n'ajoute rien : les valeurs aux bornes tiennent.

??? example "Exemple : 10 unités déplacées du courtier A au courtier B"

    A détient 10 unités achetées à 80 ($C = 800$). Le prix est 100 à $t_0$, 120 le jour où elles passent à B ($V = 1\,200$), 150 à $t_1$ :

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1\,000 - 800) + (1\,200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1\,500 - 800) - 0 - (1\,200 - 800) = +300
    $$

    A répond de 100 → 120, B de 120 → 150 : +500 au total, le $\Delta\mathrm{UGL}$ du portefeuille ($700 - 200$). Sans $T$, A afficherait −200 et B +700.

Le P&L période au niveau du portefeuille expose aussi un résidu :

$$
\mathrm{Other} =
\mathrm{P\&L}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

Comme l'UGL ne peut pas contenir le résultat de change sur les liquidités (§5), Other se décompose en le résultat de change de chaque courtier sur la période et ce qui reste :

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \mathrm{Residual}
$$

Les frais/revenus non alloués sans `asset_id` sont regroupés par courtier comme autres effets de période, tout comme $\mathrm{FXonCash}_b$ : une ligne par courtier détenant des liquidités étrangères, affichée lorsque son résultat n'est pas nul. Voir [P&L période — Effet de change sur les liquidités](period-pnl.md#fx-on-cash).

Quand chaque ligne est connue, les lignes et les autres effets de période reconstituent ensemble $\mathrm{P\&L}_{period}$. Comme les lignes sont valorisées comme le portefeuille l'est, le résidu ne contient aucune différence de valorisation entre elles, seulement ce qu'aucune position ne détient : ce qui circule entre deux courtiers, le coût d'un change de devises, une cession exclue du P&L réalisé, le coût de la poussière.

??? example "Exemple : une vente qui laisse 0,00001 unité"

    10 unités sont achetées à 100 000 avant la période, et le prix est 100 000 à $t_0$ : la NAV est 1 000 000 et le P&L latent est de 0. Dans la période, 9,99999 unités sont vendues à 120 000 pour 1 199 998,80 : le P&L réalisé est $9{,}99999 \times 20\,000 = 199\,999{,}80$, et il reste 0,00001 unité ; le prix est aussi 120 000 à $t_1$, donc elles valent 1,20 pour un coût de 1,00. C'est de la poussière : elles ne sont dans aucune ligne et pas dans la NAV, donc le $\Delta\mathrm{UGL}$ de la ligne et celui du portefeuille valent tous deux 0, et la NAV à $t_1$ est la trésorerie de la vente. $\mathrm{P\&L}_{period} = 1\,199\,998{,}80 - 1\,000\,000 = 199\,998{,}80$, et

    $$
    \mathrm{Other} = 199\,998{,}80 - 0 - 199\,999{,}80 = -1{,}00
    $$

    le coût de la poussière. Valorisée dans la NAV, la poussière aurait mis $1{,}20 - 1{,}00 = 0{,}20$ dans le $\Delta\mathrm{UGL}$ du portefeuille qu'aucune ligne n'aurait eu.

---

## 📐 8. P&L réalisé {: #8-realized-gain-loss }

Sur une cession de $|q_s|$ unités d'une position $(a,b)$ à la date $t$ — une vente, ou un ajustement sortant non lié à une division :

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

$P$ est ce pour quoi les unités partent, dans sa devise $c_P$ : le produit d'une vente, dans la devise de sa trésorerie ; $0$ pour un ajustement sortant, qui n'a aucune valeur quel que soit le coût de base porté par la ligne ([Ajustements sortants](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)), de sorte qu'il réalise $-C$. $w_{\text{pre}}$ est le PRU en $C^*$ **avant** la réduction du pool (même valeur que celle utilisée par la règle de vente à 3 pools ci-dessus) : les unités partent à leur coût historique, sans conversion à $t$, tandis que $P$ se convertit à $t$. Une cession dont $P$ ne peut être converti, ou prélevée d'une position dont le coût est incomplet, est exclue du P&L réalisé.

Un ajustement sortant ne déplace aucune trésorerie, donc aucun pool du §6 ne change, et aucun capital non plus : la ligne de base du capital ne bouge pas ([Capital versé — Ajustements sortants](deposited-capital.md#outgoing-adjustments)).

---

## 📐 9. Un rejeu quotidien

| Plage | Plage de dates | Rôle |
|-------|-----------|------|
| Rejeu | $[\min(t_{\mathrm{first}},\ t_0),\ t_1]$ | Chaque jour, avec les mêmes règles : trésorerie, qté, PRU, pools, prix, FX, états de position et de portefeuille |
| Cadre | $[t_0,\ t_1]$ | Les jours dont les états sont retournés |

Il y a un seul rejeu, du premier mouvement $t_{\mathrm{first}}$ (ou $t_0$, s'il est antérieur) à $t_1$. Un mouvement daté avant $t_0$ suit les mêmes règles que tout autre : il est converti au taux de sa propre date et déplace les pools de PRU et le K/R/W à 3 pools, et chaque jour où le taux d'une devise étrangère détenue change, la trésorerie est réévaluée et le résultat de change entre dans les pools (§6). Les états sont retournés à partir de $t_0$, donc l'état d'un jour ne dépend pas du cadre dans lequel il est lu. Un jour où aucun terme du modèle ne change porte l'état du jour précédent. Un jour le change lorsqu'il apporte un mouvement, un changement d'un taux que le jour lit, une cotation, une division, une frontière de transit, un prix devenant obsolète ou un taux devenant obsolète ; le premier jour rejoué et le début du cadre sont toujours calculés.

**Quand un prix devient obsolète.** Un prix reporté est obsolète dès que sa dernière observation $o$ (une cotation ou une opération d'achat/vente) date de plus de $\theta = 7$ jours. L'indicateur de chaque jour est calculé comme avant, mais le moteur démarre un nouvel état au premier jour obsolète, $o+\theta+1$, seulement si le prix est encore reporté à ce moment-là :

$$
\text{bascule d'obsolescence à } o+\theta+1 \iff \text{aucune observation de l'actif ne tombe dans } (o,\ o+\theta+1]
$$

Une observation plus récente dans cet intervalle est un changement à part entière et renouvelle l'âge du prix : avec une cotation du vendredi suivie d'une cotation du lundi, vendredi + 8 jours n'est pas une bascule, car le prix alors utilisé est celui du lundi et n'est pas obsolète.

**Quand un taux devient obsolète.** Un taux lu pour valoriser les titres détenus (la devise de l'actif et de ses cotations face à $C^*$) devient obsolète de la même manière : lorsque la ligne stockée dont il provient, datée $r$, date de plus de $\theta$ jours, le jour $r+\theta+1$ démarre un nouvel état, à moins qu'une ligne plus récente ne le remplace avant. L'état porte alors la paire `CCY/C*` avec la date $r$ de sa ligne, et le rapport la liste dans `data_quality.stale_fx_pairs` sous la forme `{pair, last_rate_date, stale_days}` pour le jour de valorisation. Le taux reste le dernier connu : l'obsolescence est un indicateur, pas une valeur différente.

### 🪜 États quotidiens comme paliers {: #daily-states-as-steps }

Entre deux jours qui changent l'état, chaque valeur du rapport est identique. Le rapport de portefeuille ne retourne donc pas un point par jour calendaire : il retourne **un point par intervalle sans nouveauté**, qui s'étend de son `date` à son `through`, tous deux inclus. La réponse porte `range {start, end}`, la fenêtre après découpage aux jours qui ont un état.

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
- **TWRR et ROI** restent à l'intérieur des paliers. Un jour calme, le facteur TWRR vaut exactement 1 et le ROI ne change pas. Le premier point du TWRR est fixé à 0, étant relatif à la période. Un palier sur lequel la NAV est nulle ou négative ne porte pas de TWRR (`null`), selon la même règle que la carte ([Quand aucun TWRR n'est affiché](twrr.md#when-no-twrr)) ; la chaîne continue de composer à travers, de sorte que le TWRR revient une fois la NAV de nouveau positive. Le capital du ROI est celui de la carte ([Le ROI d'une période](roi.md#dashboard-period-roi)).
- **MWRR** bouge chaque jour, parce que le temps passe, et avec plusieurs flux il n'a pas de forme fermée : il ne siège pas dans les paliers mais dans `mwrr_line`, une série de **vraies valeurs**, chacune égale au [MWRR](mwrr.md) de la période se terminant ce jour-là, selon la même règle que la carte (aucun taux lorsque la valeur du portefeuille ou le capital net investi n'est pas positif). La ligne a un point au `date` et au `through` de chaque palier ; à l'intérieur d'un palier de plus de 62 jours, elle ajoute le dernier jour de chaque mois calendaire strictement à l'intérieur, au plus 24 par palier, répartis uniformément. Son premier point est fixé à 0.
- **Qualité des données** suit la même idée : `incomplete_nav_ranges`, `incomplete_book_value_ranges`, `incomplete_allocation_ranges` et `incomplete_valuation_ranges` sont des listes de `{start, end}` avec les jours consécutifs fusionnés. `missing_fx_pairs[].dates` ne retient que les dates des mouvements, et `missing_fx_pairs[].ranges` les jours de valorisation, fusionnés.
---

## 📐 10. Métriques de performance (couche 2)

Calculées **après** les états quotidiens, comme une passe séparée :

| Métrique | Formule | Référence |
|--------|---------|-----------|
| P&L total | $\mathrm{NAV}(t) - \text{CapitalBaseline}(t)$ | [Capital versé](deposited-capital.md) |
| P&L période | $\mathrm{NAV}(t_1) - \mathrm{NAV}(t_0) - \text{ECF}_{[t_0,t_1]}$ | [P&L période](period-pnl.md) |
| TWRR | $\prod_i (1 + r_i) - 1$ (chaîne de sous-périodes) | [TWRR](twrr.md) |
| MWRR | XIRR résolvant $\sum \frac{CF_i}{(1+r)^{d_i/365}} = 0$ | [MWRR](mwrr.md) |
| ROI simple | $(\mathrm{NAV} - \text{NetInvested}) / \text{NetInvested}$ | [ROI](roi.md) |
| Rendement annualisé net | $(1+r_{\mathrm{net}})^{365/d}-1$, supprimé en dessous de 30 jours | [Rendement annualisé net](net-annualized-return.md) |
| Rendement sur coût | Revenu brut de transaction sur 365 jours glissants par unité historique éligible, divisé par le PRU unitaire résiduel à $t_1$ | [Rendement sur coût](yield-on-cost.md) |
| Effet timing | $\text{MWRR}_{\text{cum}} - \text{TWRR}_{\text{cum}}$ | [Effet timing](timing-effect.md) |

---

## 🔗 Voir aussi

- 💼 [NAV](nav.md) — valorisation par instantané
- 🧭 [Résolution des prix](price-resolution.md) — résolveur de valorisation unifié
- 📈 [Rendement annualisé net](net-annualized-return.md) — définitions des positions, de la période et du CAGR FIFO
- 💸 [Rendement sur coût](yield-on-cost.md) — revenu brut enregistré sur 365 jours glissants relatif au PRU unitaire résiduel
- 📖 [Valeur comptable](book-value.md) — agrégat du coût de base
- 📊 [P&L période](period-pnl.md) — gain/perte fenêtré avec contribution
- 💸 [Capital versé](deposited-capital.md) — détails des 3 pools et exemples travaillés
- 📈 [PRU](../weighted-average-cost.md) — méthode de coût itérative
- 📈 [Aperçu des métriques de performance](../index.md) — toutes les métriques de performance en un coup d'œil
