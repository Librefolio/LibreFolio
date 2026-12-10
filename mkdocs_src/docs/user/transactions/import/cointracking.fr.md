# <img src="https://cointracking.info/favicon.ico" alt=""> CoinTracking

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis CoinTracking et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Le **staking en crypto** est importé comme des transactions **Récompense** : les unités que vous avez reçues, sans trésorerie.
  Le fichier n'en donne aucune valeur : dans l'espace de travail groupé, **Remplir depuis l’historique des prix** écrit la clôture de l'actif
  ce jour-là, par unité, dans la devise du prix. Un jour sans prix enregistré reste à remplir par vos soins ; les valeurs
  peuvent toujours être modifiées.
- Des frais payés en argent (EUR, USD…) sont des **Frais** [liés](../form.md) à l'achat, à la vente, au dépôt, au
  retrait ou aux intérêts de leur ligne. Sur un dépôt ou un retrait de coin, et sur une récompense de staking en crypto, ils restent des
  **Frais** à part entière, non liés. Des frais payés en coin sont importés comme un **Ajustement** qui retire cette coin.
- Les **échanges d'une coin contre une autre** (ou d'une devise contre une autre) ne sont pas importés : un avertissement les liste. Ajoutez-les
  à la main.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !
