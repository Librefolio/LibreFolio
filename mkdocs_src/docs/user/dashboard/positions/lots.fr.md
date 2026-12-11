# 🔬 Analyse des lots (FIFO / LIFO) {: #fifo-lots-analysis }

Quels achats composent une position, où sont-ils détenus, et comment chacun a-t-il évolué ? L’**Analyse des lots** répond lot par lot : chaque achat ouvre un *lot*, et chaque vente clôt les lots ouverts dans l’ordre de la méthode que vous choisissez dans l’en-tête du panneau :

- **FIFO** (First-In, First-Out) : le lot ouvert le **plus ancien** d’abord. Le panneau s’ouvre en FIFO.
- **LIFO** (Last-In, First-Out) : le lot ouvert le **plus récent** d’abord — la méthode que le droit italien nomme pour le régime fiscal auto-déclaré (voir [Fiscalité](../../../financial-theory/fundamentals/taxation.md#italy)).

Le basculement est instantané et n’est pas enregistré : le panneau s’ouvre en FIFO la fois suivante. Les lots sont les mêmes dans les deux méthodes, donc les lots que vous avez sélectionnés le restent ; ce qui change, c’est le lot que chaque vente a clôturé, et les chiffres qui en découlent — quantité ouverte, P&L réalisé, valeur et rendement. Au sein d’une même journée, les achats comptent avant les ventes, dans les deux méthodes.

Lorsque la position comporte des [**Récompenses**](../../../financial-theory/instruments/transaction-types/reward.md) (staking, airdrops), chacune ouvre un lot propre à sa valeur à la réception, et l’en-tête du panneau affiche un sélecteur, **Récompenses séparées** / **Récompenses dans les lots** : il n’apparaît que lorsque le périmètre du panneau contient au moins une Récompense. **Récompenses dans les lots** lit les mêmes transactions d’une autre façon : les unités de chaque récompense rejoignent, proportionnellement, les lots détenus la veille, sans coût et sans revenu comptabilisé, de sorte que chaque lot montre ce que ses unités vous ont réellement coûté en comptant les récompenses qu’elles ont produites. Une récompense sans lot à rejoindre conserve le sien, à un coût nul, avec une note d’information. Le sélecteur fonctionne avec FIFO comme avec LIFO, n’est pas enregistré, et revient à **Récompenses séparées** lorsque vous ouvrez un autre actif ou changez les courtiers.

Choisissez **Analyser les lots** sur une position et le panneau s’ouvre, pour les courtiers de la page : votre filtre de courtiers sur le Tableau de bord, le courtier lui-même sur sa propre page. Sur le Tableau de bord, comme sur la page d’un courtier, il s’ouvre **sous les positions** : le tableau des positions et le graphique de rendement restent à l’écran. **Voir l’actif** (↗) ouvre l’actif ; **✕** ferme le panneau, et le bouton Retour du navigateur aussi.

<div class="lf-screenshot-carousel" data-carousel="carousel-fifo-lots-analysis" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-panel" data-title="🔍 Vue d’ensemble" alt="Vue d’ensemble de l’analyse des lots FIFO">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-wac-chart" data-title="📈 PRU / Prix de marché" alt="Graphique PRU et prix de marché">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-gantt-chart" data-title="🕒 Durée de vie et conservation des lots" alt="Diagramme de Gantt de la durée de vie et de la conservation des lots">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-table" data-title="📋 Tableau unifié des lots" alt="Tableau unifié des lots">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Comparaison des valeurs" alt="Graphique de comparaison des valeurs">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Comparaison des rendements" alt="Graphique de comparaison des rendements">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-custody-modal" data-title="🧾 Détail du lot (modale)" alt="Modale de détail du lot">
</div>

**Comment les blocs fonctionnent ensemble**

- **Une seule sélection** : cliquez sur les bulles, les barres ou les lignes du tableau pour sélectionner des lots ; si aucun n’est sélectionné, tous les lots visibles comptent. **Ouverts / Clôturés**, sur la chronologie, filtre chaque bloc. La sélection survit à un basculement entre **FIFO** et **LIFO**, même pour un lot que le filtre masque dans une méthode.
- **Double-cliquez pour naviguer** : d’un marqueur du graphique vers les lots de cette transaction, d’une barre de la chronologie vers sa ligne du tableau, et inversement.
- **Montants complets du courtier** : chez un courtier que vous détenez en copropriété, votre part n’est pas appliquée ici, contrairement aux cartes KPI et aux Détentions.

🔗 **Théorie** : [Moteur FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) · [Analyse des lots FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) · [Appariement FIFO](../../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) · [Fiscalité](../../../financial-theory/fundamentals/taxation.md)
