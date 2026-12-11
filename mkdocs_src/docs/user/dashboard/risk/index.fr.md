# 🛡️ Onglet Risque

L'onglet **Risque** du [Tableau de bord](../index.md) montre à quel point votre portefeuille est risqué, à travers des questions simples — de ce qui s'est réellement passé à ce qui pourrait arriver. Il se situe entre **Allocation** et **Transactions**, et la page de chaque courtier possède le même onglet pour ce courtier uniquement.

Chaque bloc ci-dessous suit le même schéma : ce à quoi il répond, une capture d'écran, ses outils et comment les lire.

- 📉 **[Combien cela peut-il me coûter ?](hurt.md){: #how-much-can-it-hurt }** — les pertes que votre portefeuille a réellement subies
- 📈 **[Comment cela évolue-t-il ?](move.md){: #how-does-it-move }** — le jumeau positif du premier : les meilleurs moments de la période, et à quoi ressemblaient les journées
- 🧩 **[Suis-je aussi diversifié que je le pense ?](diversification.md){: #diversification }** — quelles positions portent le risque, et lesquelles évoluent ensemble
- ⚖️ **[Suis-je rémunéré pour ce risque ?](paid.md){: #being-paid }** — le rendement par rapport au risque, position par position et par rapport à un indice de référence
- 🔮 **[Et si… ?](what-if.md){: #what-if }** — une crise passée, un choc que vous choisissez, ou une simulation
- 🚩 **[Avertissements et données manquantes](#notices)** — ce qui manquait aux données, et que faire à ce sujet

---

## 🚩 Avertissements et données manquantes {: #notices }

Un indicateur de risque ne vaut que ce que valent les prix qui le sous-tendent. Lorsque des données manquent ou sont obsolètes, l'onglet l'indique, ainsi que ce que cela a changé.

**Outils affichés**

- **Qualité des données** — prix et taux manquants ou obsolètes, et les positions qu'ils excluent → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **La bannière en haut** liste les prix et taux de change manquants ou obsolètes : corrigez-les avec ses boutons, ou avec **Synchroniser** en haut à droite.
- **Une paire de devises sans route de taux de change** reçoit son propre bouton dans la bannière, un par paire (infobulle **Ajouter une paire FX**) : il ouvre la fenêtre **Ajouter une nouvelle paire de devises** directement, déjà remplie avec cette paire, et l'onglet recalcule automatiquement une fois la paire enregistrée et ses taux téléchargés → [Ajouter une paire de devises](../../fx/add-pair.md)
- **L'avertissement au-dessus des blocs** indique quels résultats sont partiels, et pourquoi.
- **Une bannière à l'intérieur d'un bloc** nomme un indicateur qui n'a pas pu être calculé, avec la raison.
- **Un tiret (—)** signifie qu'un indicateur n'a pas pu être mesuré : il ne signifie jamais zéro.
- **Pour réessayer**, appuyez sur **Actualiser**, ou relancez l'outil Et si… ?

---

## 🔎 Bon à savoir {: #good-to-know }

- **L'onglet du Tableau de bord couvre votre portefeuille** — chaque courtier que vous détenez avec une part supérieure à 0 %, à votre quote-part — sur la plage de dates et dans la devise du Tableau de bord. Un filtre de courtier le restreint comme il restreint les autres onglets : le risque est alors celui des courtiers conservés par le filtre, et un sous-titre l'indique.
- **Sur la page d'un courtier**, l'onglet affiche les mêmes blocs pour ce courtier uniquement.
- **Changer la période ou la devise** recalcule chaque bloc et efface les résultats de l'outil Et si… ? : relancez-les.
- **Les détails de calcul**, repliés en bas de chaque bloc, indiquent sur combien de données reposent les chiffres.

---

## 📐 Taux sans risque {: #risk-free-rate }

**Le taux sans risque**, à côté de **Comparer avec** dans le bloc *Suis-je rémunéré pour ce risque ?* (sur l'onglet d'un actif unique, sous la ligne avec la période et la devise), est ce que vous pourriez gagner sans prendre de risque : 0 % tant que vous ne l'avez pas défini, appliqué lorsque vous appuyez sur Entrée ou quittez le champ. Sharpe et Sortino comptent le rendement au-dessus de ce taux ; **Gains / pertes** et la semi-déviation comptent à partir de celui-ci, et leurs phrases nomment le taux utilisé. Il s'agit d'une valeur unique pour toutes les pages Risque. Le ⓘ à côté suggère où en lire un : le dernier rendement d'un bon du Trésor à court terme → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)

---

## 🔗 Liens connexes {: #related }

- 🧪 **[Onglet Corrélation](../../assets/correlation/index.md)** — les mêmes questions, posées à une sélection d'actifs que vous choisissez
- 📚 **[Métriques de risque](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la théorie derrière chaque indicateur ; l'icône de livre de chaque bloc l'ouvre
- 📊 **[Tableau de bord](../index.md)** — les autres onglets, la plage de dates, la devise et le filtre de courtier
- 🏦 **[Courtiers](../../brokers/index.md)** — la page de chaque courtier, avec son propre onglet Risque
- 🛠️ **[Détails techniques](../../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — pour les développeurs : comment cet onglet fonctionne à l'intérieur
