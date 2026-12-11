# 📐 PPO — Oscillateur de Prix en Pourcentage

Le PPO est le cousin du MACD, avec des modifications qui comptent beaucoup en pratique : il exprime le momentum en **pourcentage** du prix plutôt qu'en unités de prix brutes, ce qui le rend directement comparable entre des actifs de niveaux de prix différents.

---

## 💡 Signification Financière

Une lecture MACD de 2 € signifie quelque chose de très différent pour une action à 10 € que pour une action à 500 €. Le PPO élimine cette ambiguïté : un PPO de 2 % est 2 %, quel que soit le prix de l'instrument, donc analyser un portefeuille entier pour trouver « quels actifs ont le momentum le plus fort en ce moment » devient pertinent avec le PPO d'une manière qui ne l'est pas avec le MACD brut.

---

## 🔢 Formules Mathématiques

1. **Ligne PPO** — l'écart entre une moyenne mobile **simple** rapide et une lente (le plugin ne transmet pas de mode de moyenne mobile, c'est donc le défaut de la bibliothèque, la SMA, qui s'applique ; le MACD utilise des EMA), divisé par la moyenne lente et remis à l'échelle en pourcentage :

    $$
    PPO_t = 100 \cdot \frac{SMA_{rapide}(C_t) - SMA_{lente}(C_t)}{SMA_{lente}(C_t)}
    $$

2. **Ligne de Signal** — un lissage **exponentiel** (EMA) de la ligne PPO elle-même :

    $$
    Signal_t = EMA_{signal}(PPO_t)
    $$

3. **Histogramme** — le momentum du momentum :

    $$
    Histogramme_t = PPO_t - Signal_t
    $$

---

## ⚙️ Paramètres

La période rapide doit être inférieure à la période lente ; sinon le plugin rejette la requête.

| Paramètre | Clé | Défaut | Description |
|---|---|---|---|
| Période Rapide | `fastPeriod` | 12 | Fenêtre de la moyenne mobile à court terme (séances). Plage 2–200 ; doit être inférieure à la période lente. |
| Période Lente | `slowPeriod` | 26 | Fenêtre de la moyenne mobile à long terme (séances), également le dénominateur de normalisation du PPO. Plage 2–500. |
| Période de Signal | `signalPeriod` | 9 | Lissage EMA appliqué à la ligne PPO (séances). Plage 2–100. |

---

## 🎛️ Équivalent en Traitement du Signal — Filtre Passe-Bande à Gain Normalisé

La sortie passe-bande du MACD (voir [MACD](macd.md)) a une amplitude qui évolue avec le niveau absolu de l'entrée. Le PPO divise une sortie passe-bande comparable (moyenne mobile rapide moins lente) par une estimation passe-bas du niveau propre du signal ($SMA_{lente}$) — c'est exactement le **Contrôle Automatique de Gain (CAG)** , une technique standard en traitement du signal pour maintenir la comparabilité de l'amplitude de sortie d'un filtre, quel que soit le niveau continu de l'entrée.

```mermaid
flowchart LR
    C["💹 Clôture"] --> EF["📉 SMA rapide"]
    C --> ES["📉 SMA lente"]
    EF --> DIFF["➖ SMA rapide − SMA lente"]
    ES --> DIFF
    DIFF --> AGC["🎚️ ÷ SMA lente ×100 (CAG)"]
    AGC --> PPO["📐 Ligne PPO"]
    PPO --> SIG["🔁 EMA(périodeSignal)"]
    PPO --> HIST["📊 Histogramme = PPO − Signal"]
    SIG --> HIST
```

!!! info "Mêmes croisements, échelle différente"

    Toute règle de croisement qui s'applique au MACD (la ligne croise le signal,
    l'histogramme change de signe) s'applique de manière identique au PPO —
    seules les unités changent, du prix au pourcentage.
    Utilisez le PPO plutôt que le MACD lorsque vous comparez le momentum *entre*
    différents instruments ; utilisez le MACD lorsque vous travaillez sur un seul
    instrument dans ses unités natives.

:material-link: [Oscillateur de Prix en Pourcentage sur StockCharts](https://school.stockcharts.com/doku.php?id=technical_indicators:price_oscillators_ppo){ target="_blank" }
