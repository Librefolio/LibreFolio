# 🧠 Export IA courtier

Exportez un courtier, avec ses positions, ses liquidités, ses coûts et ses lots, pour demander à une IA une revue, une explication de sa performance ou des idées concernant vos moins-values fiscales. Les options et la manière de coller figurent dans la [vue d’ensemble de l’export IA](index.md).

---

## 📍 Où le trouver

Sur la page de détail d’un courtier, sélectionnez **Export IA** dans la barre d’outils, à côté de **Actualiser** : il fonctionne depuis n’importe quel onglet. Il s’ouvre d’abord sur **Revue du courtier**.

L’export ne couvre **que ce courtier**, dans la devise affichée par la page, avec le dernier jour de la plage de dates de la page comme date d’export. Vous pouvez exporter tout courtier que vous pouvez ouvrir, y compris un courtier partagé avec vous.

Le courtier est compté **dans son ensemble**, tel que sa page le présente : pour un courtier que vous détenez conjointement, les montants, les positions et les lots correspondent à l’ensemble du courtier, et non à votre part. Votre rôle et votre quote-part figurent dans les données, et l’IA a pour consigne de n’appliquer votre quote-part que lorsque celle-ci est nécessaire. L’[export du tableau de bord](portfolio.md) compte, lui, votre quote-part.

---

## 📤 Données d’export

| Choix | Ce que vous obtenez |
| :--- | :--- |
| **Vue d’ensemble et historique du courtier** | Positions, liquidités, concentration, performance, flux, coûts, une synthèse FIFO économique, un contexte de marché compact par actif et le repli |
| **Historique des actifs du courtier** | Prix détaillés, rendements, indicateurs, états et événements pour les actifs détenus chez ce courtier, avec la couverture associée |

---

## 🎯 Analyses

| Analyse | Ce que fait l’IA |
| :--- | :--- |
| **Revue du courtier** | Examine les positions, les liquidités, la concentration, la performance, les coûts et la synthèse FIFO économique, avec le contexte de marché, en sections fixes |
| **Performance du courtier et facteurs de marché** | Explique ce qui a déterminé le résultat du courtier sur la période, avec des actualités datées qu’elle vérifie sur le web pour les mouvements qui comptent : utilisez une IA capable de rechercher sur le web |
| **Stratégies d’imputation des moins-values** | Montre ce que les lots FIFO de ce courtier représentent pour vos moins-values fiscales, demande ce dont elle a besoin, puis compare les pistes possibles |

**Performance du courtier et facteurs de marché** et **Stratégies d’imputation des moins-values** répondent selon la forme courte décrite dans la [vue d’ensemble](index.md#short-answers) : d’abord la réponse, en une page environ, puis quelques questions de suivi qu’il vaut la peine de poser.

??? note "🧾 Stratégies d’imputation des moins-values — elle demande d’abord, puis compare"

    Vos moins-values fiscales viennent de vous, jamais des données : une moins-value réalisée dans LibreFolio peut déjà avoir été utilisée, avoir expiré ou ne pas être prise en compte sur le plan fiscal. L’IA a pour consigne de ne pas deviner votre pays ni votre régime fiscal à partir de votre devise, de vos courtiers ou de votre langue.

    - **Sans vos moins-values**, la première réponse est courte : ce que montrent les lots de ce courtier, une cartographie des positions qui comptent et jusqu’à cinq questions : votre pays de résidence fiscale et votre régime fiscal ; chaque moins-value encore utilisable, avec son montant, son échéance et son courtier ; ce que vous souhaitez en faire ; les positions qui ne doivent pas être vendues ; les ventes déjà prévues cette année.
    - **Avec elles**, elle recherche sur le web les règles de votre pays qui déterminent la réponse, chacune avec sa source et sa date, et compare les pistes possibles : laisser expirer les moins-values, réaliser des plus-values pour les utiliser, ou réaliser des moins-values à dessein lorsque tel est votre objectif.

    Cet export ne porte que sur ce courtier : vos lots, plus-values et moins-values chez d’autres courtiers n’y figurent pas. L’IA le précise et demande si vos moins-values se trouvent chez ce courtier, car dans de nombreux régimes une moins-value ne s’impute sur une plus-value qu’auprès du même intermédiaire.

    **Les transferts ressemblent ici à des transactions.** Un lot provenant d’un autre courtier s’ouvre le jour du transfert, et un lot sortant est clôturé à la valeur de ce jour. L’IA est avertie de cela : lorsque les données montrent des transferts, elle indique que certaines dates d’ouverture et certains résultats réalisés peuvent correspondre à des transferts, et vous demande lesquels.

    Les lots FIFO relèvent du calcul économique de LibreFolio, et non de votre situation fiscale légale : l’IA qualifie une position de candidate, jamais de déductible, et vous invite à confirmer les règles auprès de votre courtier ou d’un conseiller.

---

## 🔗 Voir aussi

- 🧠 **[Vue d’ensemble de l’export IA](index.md)** — options, collage et confidentialité
- 🏦 **[Courtiers](../brokers/index.md)** — la page de détail d’un courtier et ses onglets
