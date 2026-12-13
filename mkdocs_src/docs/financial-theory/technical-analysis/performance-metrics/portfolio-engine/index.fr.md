# ⚙️ Moteur de portefeuille — Modèle mathématique

## 💡 Vue d'ensemble

Ces pages définissent formellement le modèle mathématique qui sous-tend le moteur de calcul de portefeuille de LibreFolio. Les pages de métriques ([NAV](nav.md), [Valeur comptable](book-value.md), [P&L période](period-pnl/index.md), [Rendement sur coût](yield-on-cost.md), [PRU](../weighted-average-cost.md), [Capital versé](deposited-capital/index.md)) en tirent leurs règles de calcul.

```mermaid
flowchart LR
    TX["Transactions,<br>cotations, taux FX"] --> RP["§9 Un rejeu quotidien"]
    RP --> MK["§2 Prix de valorisation"]
    RP --> WAC["§4 Pool PRU"]
    MK --> PS["§3 État de position"]
    WAC --> PS
    RP --> CP["§6 Pools de trésorerie K, R, W"]
    PS --> AG["§5 NAV et valeur comptable"]
    CP --> AG
    PS --> PC["§7–8 Contribution de période,<br>réalisé"]
    AG --> L2["§10 Métriques de performance"]
```

Le rejeu est l'unique passage dans le temps : chaque état qu'il retourne est lu selon les mêmes règles jour par jour. Les métriques du §10 viennent après lui et ne le réalimentent jamais.

| Section | Page |
|---|---|
| §1 | [Notation et ensembles](#1-notation-and-sets), ci-dessous |
| §2–§4 | [Valorisation et état de la position](position-state.md) |
| §5 | [Agrégation du portefeuille](portfolio-aggregation.md) |
| §6 | [Modèle de trésorerie à trois pools](cash-pools.md) |
| §7–§8 | [Contribution de période et gain/perte réalisé](period-contribution.md) |
| §9 | [Un rejeu quotidien](daily-replay.md) |
| §10 | [Métriques de performance (couche 2)](#10-performance-metrics-layer-2), ci-dessous |

---

## 📐 Notation et ensembles {: #1-notation-and-sets }

*§1 du modèle.*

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

## 📐 Métriques de performance (couche 2) {: #10-performance-metrics-layer-2 }

*§10 du modèle.*

Calculées **après** les états quotidiens, comme une passe séparée :

| Métrique | Formule | Référence |
|--------|---------|-----------|
| P&L total | $\mathrm{NAV}(t) - \text{CapitalBaseline}(t)$ | [Capital versé](deposited-capital/index.md) |
| P&L période | $\mathrm{NAV}(t_1) - \mathrm{NAV}(t_0) - \text{ECF}_{[t_0,t_1]}$ | [P&L période](period-pnl/index.md) |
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
- 📊 [P&L période](period-pnl/index.md) — gain/perte fenêtré avec contribution
- 💸 [Capital versé](deposited-capital/index.md) — détails des 3 pools et exemples travaillés
- 📈 [PRU](../weighted-average-cost.md) — méthode de coût itérative
- 📈 [Aperçu des métriques de performance](../index.md) — toutes les métriques de performance en un coup d'œil
