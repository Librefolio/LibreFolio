# 📉 EMA — Moyenne Mobile Exponentielle

L'EMA suit la **tendance** en lissant le bruit des prix d'une séance à l'autre, en accordant davantage de poids aux observations récentes qu'aux plus anciennes.

---

## 💡 Signification financière

Les traders superposent des EMA de différentes périodes sur un graphique de prix : lorsqu'une EMA de courte période croise *au-dessus* d'une EMA de longue période, cela signale un élan haussier (un « golden cross ») ; le croisement inverse signale un ralentissement (un « death cross »).

Sur le graphique de l’actif, l’EMA est tracée au-dessus du prix, dans le même volet :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Graphique de l’actif avec une superposition EMA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 Formule mathématique

L'EMA est définie par la récurrence du premier ordre :

$$
EMA_t = \alpha \cdot P_t + (1 - \alpha) \cdot EMA_{t-1}
$$

où $P_t$ est le cours de clôture à l'instant $t$ et $\alpha$ est le **coefficient de lissage**.

**Correspondance $N$ → $\alpha$.**
Les traders spécifient une « période » $N$ (en séances). Le coefficient est dérivé en égalisant l'*âge moyen* des données d'une EMA avec celui d'une moyenne mobile simple (SMA) de même fenêtre :

$$
\text{Age}_{SMA} = \frac{N-1}{2}, \qquad
\text{Age}_{EMA} = \frac{1-\alpha}{\alpha}
$$

En les égalant :

$$
\alpha = \frac{2}{N+1}
$$

Par exemple, $N = 14 \implies \alpha = 2/15 \approx 0.133$.

**Initialisation et préchauffage.**
La récurrence a besoin d'une valeur de départ. LibreFolio calcule l'EMA avec pandas-ta-classic, qui délègue à TA-Lib. La série n'a **aucune valeur pour les $N-1$ premières séances** (les valeurs correspondantes sont renvoyées comme manquantes, jamais remplies), et l'EMA démarre à la séance $N$. Comme l'influence de cette valeur de départ ne s'estompe que progressivement, le backend demande un historique supplémentaire afin que l'EMA puisse se stabiliser : au moins $N$ points sont requis, et $6N$ points au total sont demandés (une tolérance de stabilisation de $10^{-6}$ sur la valeur normalisée). Avec des historiques très courts, les premières valeurs visibles peuvent donc encore dépendre de la valeur de départ.

---

## ⚙️ Paramètres

| Paramètre | Clé | Défaut | Description |
|---|---|---|---|
| Période ($N$) | `period` | 14 | Fenêtre d'observation en séances. Plus élevée → lissage plus fort, réaction plus lente. |
| Décalage | `offset` | 0 | Décalage vertical en % de la valeur de base. |

---

## 🎛️ Équivalent en traitement du signal — Filtre passe-bas IIR du premier ordre

La récurrence $y[n] = \alpha\,x[n] + (1-\alpha)\,y[n-1]$ est précisément un **filtre passe-bas IIR (à réponse impulsionnelle infinie) du premier ordre**. Sa fonction de transfert dans le domaine $z$ est :

$$
H(z) = \frac{\alpha}{1 - (1-\alpha)\,z^{-1}}
$$

La fréquence de coupure à $-3\,\text{dB}$ (normalisée) est :

$$
\omega_c = \cos^{-1}\!\left(1 - \frac{\alpha^2}{2(1-\alpha)}\right)
$$

Lorsque $\alpha$ est petit ($N$ grand), la bande passante se rétrécit considérablement, atténuant tout sauf la composante continue (la tendance de long terme).

!!! tip "Position du pôle"

    Le pôle unique se situe à $z = 1-\alpha$. Pour $N = 200$, $\alpha \approx 0.01$, donc
    le pôle est à $z = 0.99$ — extrêmement proche du cercle unité, ce qui explique le
    lissage important et le retard de groupe élevé.

:material-link: [EMA sur Wikipédia](https://en.wikipedia.org/wiki/Exponential_smoothing){ target="_blank" }
