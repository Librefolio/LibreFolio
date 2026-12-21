# 🔬 Analyse des lots (FIFO / LIFO) {: #fifo-lots-analysis }

Quels achats composent une position, où sont-ils détenus, et comment chacun s'est-il comporté ? L'**Analyse des lots**
répond lot par lot : chaque achat ouvre un *lot*, et chaque vente clôt les lots ouverts selon l'ordre de la méthode
que vous choisissez.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-panel" alt="Le panneau Analyse des lots d'un actif : ses avertissements repliés en haut, le graphique PRU / Prix du marché avec une bulle par lot, et les barres de durée de vie et de conservation des lots ci-dessous" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚪 Ouvrir le panneau

1. Sur une position, choisissez **Analyser les lots** (le menu **⋮**, ou un clic droit).
2. Le panneau s'ouvre sous les positions, pour les courtiers de la page : votre filtre de courtiers du tableau de bord,
   le courtier lui-même sur sa propre page. Le tableau des positions et son graphique restent à l'écran.
3. **Voir l'actif** (↗) ouvre l'actif ; **✕** ferme le panneau, tout comme le bouton Précédent du navigateur.

Le panneau comporte [cinq blocs](lot-blocks.md) : le graphique des prix, la chronologie des lots, le tableau des lots,
la comparaison de valeur et le détail d'un lot.

## ⚖️ FIFO ou LIFO

Choisissez la méthode dans l'en-tête du panneau :

- **FIFO** (Premier entré, premier sorti) : une vente clôt d'abord le lot ouvert le **plus ancien**. Le panneau s'ouvre en FIFO.
- **LIFO** (Dernier entré, premier sorti) : le lot ouvert le **plus récent** d'abord, la méthode que la loi italienne
  désigne pour le régime fiscal auto-déclaré ([Fiscalité](../../../financial-theory/fundamentals/taxation.md#italy)).

Les lots sont les mêmes dans les deux méthodes, donc les lots que vous avez sélectionnés restent sélectionnés. Ce qui
change, c'est le lot que chaque vente a clôturé, et les chiffres qui en découlent. Au sein d'une même journée, les
achats comptent avant les ventes. Le choix n'est pas enregistré.

!!! example "Une vente, deux méthodes"

    Vous achetez 10 actions en janvier à 100 € et 10 en juin à 120 €, puis vendez 10 en septembre à 130 €. En FIFO, la
    vente clôt le lot de janvier : +300 €. En LIFO, elle clôt le lot de juin : +100 €.

## 🎁 Les récompenses dans les lots

Lorsque la position comporte des [**Récompenses**](../../../financial-theory/instruments/transaction-types/reward.md)
(staking, airdrops), l'en-tête affiche **Récompenses à part** / **Récompenses dans les lots** :

- **Récompenses à part** : chaque récompense ouvre son propre lot, à sa valeur à la réception.
- **Récompenses dans les lots** : les unités de chaque récompense rejoignent, au prorata, les lots détenus la veille,
  sans coût. Chaque lot indique alors ce que ses unités vous ont réellement coûté, en comptant les récompenses qu'elles
  ont produites.

Une récompense sans lot à rejoindre conserve son propre lot, à un coût nul, avec une note. Le choix n'est pas enregistré
et revient à **Récompenses à part** lorsque vous ouvrez un autre actif ou changez de courtiers.

---

## 🔗 Comment les blocs s'articulent

- **Une seule sélection** : cliquez sur les bulles, les barres ou les lignes du tableau pour choisir des lots ; si aucun
  n'est sélectionné, tous les lots visibles comptent. Le filtre **Ouverts / Clôturés**, sur la chronologie, s'applique à
  tous les blocs.
- **Double-clic pour naviguer** : d'un marqueur du graphique vers les lots de cette transaction, d'une barre de la
  chronologie vers sa ligne de tableau, et inversement.
- **Montants complets du courtier** : sur un courtier que vous codétenez, votre part n'est pas appliquée ici, contrairement
  aux cartes KPI et à la vue Portefeuille.

🔗 **Théorie** : [Moteur FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) ·
[Analyse des lots FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) ·
[Appariement FIFO](../../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) ·
[Fiscalité](../../../financial-theory/fundamentals/taxation.md)

---

## ⚠️ Quand le panneau vous avertit

- **Une bannière repliée** liste ce qui manque (un taux, un prix, un coût d'achat), avec une pastille par lot concerné
  qui retrouve sa bulle. Pour un taux de change, elle dispose des boutons du tableau de bord : **Ajouter Paire** ou
  **Synchroniser les taux**. Elle liste aussi les revenus et les coûts qu'aucun lot n'a pu absorber, comme un dividende
  versé après la vente de tous les lots.
- **Un message rouge** signifie que les quantités ou les transferts de certaines transactions ne concordent pas, si bien
  que les lots ne peuvent pas être reconstruits. Il liste chaque transaction à corriger, avec **Aller à la transaction**.
  Pendant ce temps, le panneau masque les lots et ne conserve que les lignes **PRU** et le **Prix du marché**.
- **Valorisés au coût** : avant le premier prix de l'actif, ses lots sont valorisés à ce qu'ils ont coûté, sans
  plus-value ni moins-value de marché, et la bannière nomme ces jours.

Chaque méthode a sa propre bannière : avec des lots dans deux devises, un taux peut manquer dans une méthode et pas dans
l'autre. Corrigez ce qui manque comme pour la [bannière de qualité des données](../index.md#data-quality-banner).

---

## 🔗 Voir aussi

- 🧩 **[Les cinq blocs](lot-blocks.md)** — chaque graphique et tableau du panneau
- 📋 **[Positions](holdings.md)** — les positions depuis lesquelles le panneau s'ouvre
