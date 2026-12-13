# <img src="https://cointracking.info/favicon.ico" alt=""> CoinTracking

!!! warning "Bêta — les retours de la communauté sont les bienvenus"

    Ce plugin a été développé à partir de **fichiers d'export d'exemple** et se trouve actuellement en **bêta**. Nous serons ravis de recevoir tout signalement pour l'améliorer ou pour mettre à jour la documentation sur la manière d'obtenir l'export.

## 📥 Comment exporter

Exportez l'historique de vos transactions au format **CSV** depuis CoinTracking et importez-le dans LibreFolio. Pour le déroulement pas à pas de l'import, consultez le **[Guide d'import](how-to/index.md)**.

## 📝 Remarques

- Développé à partir d'exports d'exemple — certains cas limites ne sont peut-être pas encore couverts.
- **Les récompenses de staking en crypto** sont importées comme des transactions **Récompense** : les unités reçues, sans liquidités.
  Le fichier ne leur attribue aucune valeur : dans l'espace de travail groupé, **Remplir depuis l'historique des prix** inscrit le cours de clôture de l'actif
  ce jour-là, par unité, dans la devise du prix. Un jour sans prix enregistré reste à renseigner ; les valeurs
  peuvent toujours être modifiées.
- Des frais payés en devise (EUR, USD…) sont des **Frais** [liés](../form.md#linked-charges) à l'achat, à la vente, au dépôt,
  au retrait ou à l'intérêt de la ligne concernée. Sur un dépôt ou un retrait de crypto, ainsi que sur une récompense de staking en crypto, ces frais restent des
  **Frais** autonomes, non liés. Des frais payés en crypto sont importés comme un **Ajustement** qui déduit cette crypto.
- **Les échanges d'une crypto contre une autre** (ou d'une devise contre une autre) ne sont pas importés : un avertissement les liste. Ajoutez-les
  à la main.
- Vous avez trouvé un problème ou vous souhaitez documenter les étapes d'export ? [Ouvrez un signalement](../../../community/contribute.md) — les contributions sont les bienvenues !
