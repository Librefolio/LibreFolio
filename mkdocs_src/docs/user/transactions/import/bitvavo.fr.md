# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis Bitvavo et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Les **récompenses de staking** (statut `Distributed`) sont importées comme des transactions **Récompense** : les unités que vous avez reçues, sans liquidités.
  Le fichier n'en donne aucune valeur : dans l'espace de travail groupé, **Remplir depuis l’historique des prix** écrit la clôture de l'actif ce
  jour-là, par unité, dans la devise du prix. Un jour sans prix enregistré est laissé à remplir par vous ; les valeurs
  peuvent toujours être modifiées.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !

## ⚠️ Limites {: #limits }

- **Des frais en euros comptent deux fois.** Le montant d'un achat ou d'une vente (`Received / Paid Amount`) inclut déjà les frais, et les frais (`Fee amount`) sont aussi importés comme une ligne **Frais** distincte. Tant que LibreFolio ne relie pas les deux, votre trésorerie est inférieure à celle de Bitvavo de la somme de ces frais. Après l'import, supprimez les lignes **Frais**, ou retirez les frais du montant de chaque transaction et conservez-les, [liés à la transaction](../form.md).
