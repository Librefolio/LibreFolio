# 📊 Modèle de trésorerie à trois poches {: #three-pool-cash-model }

Le graphique de croissance répartit la trésorerie que détient un portefeuille selon son origine : le capital que l’utilisateur y a apporté, ou les rendements que le portefeuille a générés. Trois pools suivent cette provenance :

$$
\mathrm{Cash}(t) \approx \sum_b K_b(t) + \sum_b R_b(t)
$$

| Poche | Périmètre | Signification |
|------|-------|---------|
| $K_b$ | Par courtier | Capital externe encore chez le courtier $b$ |
| $R_b$ | Par courtier | Rendements générés encore chez le courtier $b$ |
| $W$ | Global | Rendements sortis du système (restaurables lors d'un nouveau dépôt) |

```mermaid
flowchart LR
    DEP["DEPOSIT"] -->|"d’abord W"| R["R_b rendements"]
    DEP -->|"le reste"| K["K_b capital"]
    INC["DIVIDEND, INTEREST,<br>gain de change"] --> R
    R -->|"1er"| OUT["BUY, FEE, TAX"]
    K -->|"2e"| OUT
    K -->|"1er"| WD["WITHDRAWAL"]
    R -->|"2e"| WD
    WD -->|"part des rendements"| W["W rendements retirés"]
    W -.->|"restauré par le prochain dépôt"| R
```

Les dépenses prélèvent d’abord les rendements et le capital en dernier ; un retrait fait l’inverse. Les rendements retirés sont mémorisés dans $W$, et le prochain dépôt les restaure en premier.

!!! info "Propriétés clés"

    - $\mathrm{CapitalBaseline}$ est la somme historique des flux de liquidités et de capital en nature ; $\sum K_b$ est la part de la trésorerie actuelle qui est du capital externe. Elles divergent après un BUY ou un SELL.
    - Un BUY chez le courtier $b_1$ ne consomme que $R_{b_1}$, jamais $R_{b_2}$. La trésorerie ne se téléporte pas entre courtiers : seuls des virements explicites déplacent les soldes des pools.
    - Un virement ou une conversion dont les deux jambes sont dans le périmètre déplace $R$ et $K$ de la source vers la destination sans toucher $W$. Tout écart entre les deux jambes — une autre devise, le taux d’un autre jour, une autre quote-part de propriété — constitue un résultat.
    - Une jambe de trésorerie dont l’autre jambe est hors du périmètre, ou qui a perdu sa paire, déplace les pools comme un DEPOSIT ou un WITHDRAWAL de son montant ([exemple E](#e-cash-from-outside-the-view)).
    - Un résultat de change sur des liquidités en devise étrangère va dans $R_b$ ; une perte supérieure à $R_b$ est imputée sur $K_b$, comme le fait une FEE. La $\mathrm{CapitalBaseline}$ ne bouge pas ([ci-dessous](#exchange-result-on-foreign-cash)).
    - Le produit d'une **vente à découvert** va dans $K_b$ : il est dû tant que les unités ne sont pas rachetées. Le rachat le retire de $K_b$, et seul le gain ou la perte va dans $R_b$.

---

## 📐 Règles de mise à jour par courtier {: #6-three-pool-cash-model-per-broker-k_b-r_b-w }

*§6 du modèle du [Moteur de portefeuille](index.md).*

$K$ et $R$ sont maintenus **par courtier** $b$ ; $W$ est global, puisque ce qu’il contient a entièrement quitté le système.

### 🔁 Une transaction à la fois, par ordre de date {: #update-rules-per-transaction-on-broker-b-chronological }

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

!!! example "Une conversion avec spread, et deux quotes-parts"

    Avec $C^* = \mathrm{EUR}$, un courtier avec $K = 1\,000$, $R = 300$ convertit 650 EUR en 715 USD à un taux de référence de 0,92 EUR par USD ($Y = 657{,}80$). Ensuite, $K = 1\,000$ et $R = 307{,}80$ : le capital est toujours égal à ce qui a été déposé, et le spread de 7,80 est un résultat.

    Entre courtiers détenus à des parts différentes, $A$ à 100 % envoyant 400 à $B$ à 50 % donne $X = 400$, $Y = 200$ : une perte de 200, prélevée d’abord sur les rendements.

Chaque départ enregistre sa division $(\rho, X)$ jusqu’à ce que son arrivée la reprenne, une fois.

- **Départ inconnu.** Une arrivée sans division enregistrée, ou avec $X = 0$, va entièrement à $K_d$.
- **Même jour.** Lorsque les deux jambes tombent le même jour, l’arrivée est appliquée après les autres mouvements de ce jour, quels que soient leurs identifiants de transaction, afin qu’elle trouve toujours la division de son départ.
- **Non interne.** Un virement ou une conversion dont l’autre jambe est hors de $S$, ou qui a perdu sa paire, ne suit pas cette règle : il déplace les pools comme un DEPOSIT ou un WITHDRAWAL (la dernière ligne du tableau).

!!! example "Trésorerie venue de l’extérieur de la vue de $B$"

    Dans une vue du seul courtier $B$, $650$ arrivant d’un courtier $A$ hors de la vue fait détenir à un $B$ vide $K_B = 650$, $R_B = 0$. Un $B$ détenant $K_B = 100$, $R_B = 100$ finit à $K_B = 750$, $R_B = 100$.

    Si ce $B$ envoie plutôt $150$ hors de la vue, il conserve $K_B = 0$, $R_B = 50$, et $W = 50$.

    Le prochain afflux — un dépôt ou une autre jambe venue de l’extérieur — restaure d’abord ces $50$ dans $R_B$, et un BUY ultérieur dépense d’abord $R_B$, comme d’habitude. Dans la vue de $A$ et $B$ ensemble, la même paire est interne et suit la règle ci-dessus.

Si les dates de départ et d'arrivée diffèrent, le virement est en transit : soustrait de $s$ le jour du départ, ajouté à $d$ le jour de l'arrivée. Entre ces dates, $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$ du montant en transit — la réconciliation ci-dessous lit cette trésorerie avec le mélange courant des pools jusqu'à ce que l'arrivée rapporte la division du départ.

### 💱 Résultat de change sur les liquidités étrangères {: #exchange-result-on-foreign-cash }

Chaque mouvement de trésorerie entre dans la trésorerie du courtier, et dans ses pools, au taux de sa propre date ; le solde détenu ensuite suit le taux ([§5](portfolio-aggregation.md#5-portfolio-aggregation)).

Chaque jour $t$ où le taux d’une devise étrangère détenue en trésorerie dans $S$ change — y compris son premier taux connu — chaque courtier $b$ détenant des liquidités étrangères est réévalué. Cela se fait après les mouvements de trésorerie de ce jour et avant que les transactions du jour ne mettent à jour les pools :

$$
\varepsilon_b(t) = \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t) - \mathrm{Cash}^{\text{replay}}_b(t)
$$

$$
\mathrm{Cash}^{\text{replay}}_b \mathrel{+}= \varepsilon_b, \qquad
R_b \mathrel{+}= \varepsilon_b, \qquad
\text{si } R_b < 0\text{ : } K_b \mathrel{+}= R_b,\; R_b = 0
$$

$\mathrm{Cash}^{\text{replay}}_b(t)$ est la trésorerie que le rejeu transporte pour $b$ : sa valeur à la réévaluation précédente plus chaque mouvement ultérieur au taux de sa propre date. Un gain va aux rendements ; une perte les consomme d’abord puis le capital, exactement comme des frais.

La ligne de base du capital ne bouge pas. Un résultat de change est un résultat, pas une contribution, donc il est dans la NAV, le P&L total, le ROI, le TWRR et le MWRR, jamais dans le capital versé.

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

- **Trésorerie en transit.** Le départ a quitté les pools, tandis que $\mathrm{Cash}_{\text{like}}$ compte encore la trésorerie en transit, et la variation de son taux de change pendant le trajet. Donc $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$, et jusqu’à l’arrivée l’échelle lit cette trésorerie avec le mélange courant des pools.
- **Trésorerie négative (découvert).** Les deux pools sont bornés à zéro par courtier, donc un courtier dont la trésorerie descend en dessous de zéro laisse des pools qui ne somment plus à sa trésorerie — également les jours suivants, car les valeurs bornées sont conservées.

!!! example "650 en transit"

    Un courtier avec $K = 1\,000$, $R = 300$ envoie $650$ en $C^*$ à un courtier vide de $S$. Il conserve $K = 650$, $R = 0$ ; l’échelle est $1\,300 / 650 = 2$, donc pendant le transit $\mathrm{CashFromCapital} = 1\,300$ et $\mathrm{CashFromReturns} = 0$. À l’arrivée, la division revient : $1\,000$ et $300$.

---

## 📝 Exemples détaillés

### 🧾 A — Dépôt → Achat → Vente avec gain

| Étape | Tx | $K$ | $R$ | Trésorerie |
|------|----|-----|-----|------|
| 1 | DEPOSIT €1,000 | 1,000 | 0 | 1,000 |
| 2 | BUY €1,000 | 0 | 0 | 0 |
| 3 | SELL P=€1,200, C=€1,000 | 1,000 | 200 | 1,200 |

TotalPnL = 1,200 − 1,000 = **+€200** ✓

### 💸 B — Dividende puis retrait

| Étape | Tx | $K$ | $R$ | $W$ | Trésorerie |
|------|----|-----|-----|-----|------|
| 1 | DEPOSIT €1,000 | 1,000 | 0 | 0 | 1,000 |
| 2 | DIVIDEND €50 | 1,000 | 50 | 0 | 1,050 |
| 3 | WITHDRAWAL €100 (K d'abord) | 900 | 50 | 0 | 950 |
| 4 | WITHDRAWAL €950 (K=900→0, R=50→0, W+=50) | 0 | 0 | 50 | 0 |
| 5 | RE-DEPOSIT €30 (restaure min(30,W=50)=30) | 0 | 30 | 20 | 30 |

Après l'étape 5 : Trésorerie=30, K=0, R=30 ✓ (rendements restaurés depuis W)

### 🧪 C — Régression de vente totale {: #c-full-sell-regression }

| Étape | Tx | $K$ | $R$ | Trésorerie |
|------|----|-----|-----|------|
| 1 | DEPOSIT €1,000, BUY 1@€1,000 | 0 | 0 | 0 |
| 2 | SELL 1@€1,005 (C=1000, G=5) | 1,000 | 5 | 1,005 |

Le capital revient correctement à $K$ ; seul un gain de €5 va à $R$. **Pas** la totalité des €1,005 à $R$.

### 💱 D — Dollars détenus pendant que le taux varie

Un seul courtier, devise de reporting EUR, taux en EUR par USD ; $\varepsilon$ est le [résultat de change sur les liquidités](#exchange-result-on-foreign-cash).

| Étape | Événement | $\varepsilon$ | $K$ | $R$ | Trésorerie | TotalPnL |
|------|-------|---------------|-----|-----|------|----------|
| 1 | DEPOSIT 1,000 USD à 0.90 | — | 900 | 0 | 900 | 0 |
| 2 | Le taux monte à 0.95 | +50 | 900 | 50 | 950 | +50 |
| 3 | Le taux chute à 0.85 ($R$ = 50 − 100, $K$ absorbe −50) | −100 | 850 | 0 | 850 | −50 |
| 4 | BUY de 1,000 USD à 0.85 (€850) | — | 0 | 0 | 0 | MV − 900 |

La CapitalBaseline reste à €900 tout au long : les résultats de change sont des profits et pertes, pas du capital. Après l'étape 4, le TotalPnL est la valeur de marché MV du titre moins les €900 déposés — −50 le jour de l'achat si MV est égale aux €850 payés.

### 🔀 E — Liquidités provenant de l'extérieur de la vue {: #e-cash-from-outside-the-view }

La vue du courtier $B$ seul ; le courtier $A$ en est exclu, donc chaque virement entre eux est un flux externe de la vue, comme dans [Vues filtrées](deposited-capital/filtered-views.md#filtered-views).

| Étape | Tx chez $B$ | $K$ | $R$ | $W$ | Trésorerie |
|------|-----------|-----|-----|-----|------|
| 1 | DEPOSIT €100, INTEREST €100 | 100 | 100 | 0 | 200 |
| 2 | CASH\_TRANSFER €150 vers $A$, comme un WITHDRAWAL (K=100→0, R=100→50, W+=50) | 0 | 50 | 50 | 50 |
| 3 | CASH\_TRANSFER €100 depuis $A$, comme un DEPOSIT (restaure min(100,W=50)=50, les 50 autres vont à K) | 50 | 100 | 0 | 150 |
| 4 | BUY €100 (R d'abord) | 50 | 0 | 0 | 50 |

L'achat de l'étape 4 est entièrement constitué de rendements réinvestis, sans aucun nouveau capital. Il en va de même pour une jambe de virement qui a perdu sa paire, dans toutes les vues. Dans la vue de $A$ et $B$ réunis, les deux virements sont au contraire des paires internes et déplacent les poches d'un courtier à l'autre, sans toucher $W$.

---

## ⚙️ Implémentation

Le modèle à 3 poches fonctionne dans une **boucle unique par transaction** (pilotée par les événements, et non par delta quotidien) :

1. Prendre la variation de la transaction dans le pool de PRU de sa position, calculée avant le rejeu — pour un SELL, le coût qu'elle retire ($C$ = PRU avant vente × quantité vendue, aux taux historiques)
2. Mettre à jour K/R/W selon les règles propres au type de transaction, avec ce $C$ pour un SELL

La série d'entrée ROI/TWRR/MWRR est dérivée des variations d'un jour à l'autre de `cumulative_external_cash_flow`, la base de capital. Elle n'est pas dérivée du champ `external_cash_flow`, qui ne concerne que les liquidités.
