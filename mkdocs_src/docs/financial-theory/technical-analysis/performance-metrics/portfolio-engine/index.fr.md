# ⚙️ Moteur de portefeuille — Modèle mathématique

## 💡 Vue d'ensemble

Cette page définit formellement le modèle mathématique qui sous-tend le moteur de calcul de portefeuille de LibreFolio. Toutes les autres pages de métriques ([NAV](nav.md), [Valeur comptable](book-value.md), [P&L période](period-pnl/index.md), [Rendement sur coût](yield-on-cost.md), [PRU](../weighted-average-cost.md), [Capital versé](deposited-capital/index.md)) font référence à cette page pour leurs règles de calcul précises.

---

## 📐 1. Notation et ensembles {: #1-notation-and-sets }

<span id="1-notation-et-ensembles"></span>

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

## 📐 10. Métriques de performance (couche 2) {: #10-performance-metrics-layer-2 }

<span id="10-metriques-de-performance-couche-2"></span>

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
