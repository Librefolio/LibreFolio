# <img src="https://bux.com/it/wp-content/themes/vo-theme/assets/images/favicon/favicon-32x32.png" alt=""> BUX

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis BUX et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Un dividende dont la ligne donne le montant brut et l'impôt, et dont la somme fait le montant net, est importé brut, avec
  une ligne **Impôt** [liée](../form.md#linked-charges), même quand l'impôt en prend la totalité.
- Tout autre dividende est le montant net, sans ligne Impôt.
- Une ligne avec un montant et sans devise est laissée de côté, avec un avertissement : la devise n'est jamais devinée.
- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Une ligne dont le montant a le mauvais signe pour son type (une vente ou un dividende qui retire de l'argent, un achat qui en apporte) est laissée de côté, avec un avertissement : le signe n'est jamais inversé. Saisissez-la à la main.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !

??? info "Données d'une version antérieure"

    Un dividende peut être le montant net, sans ligne **Impôt**. La trésorerie est juste. Pour obtenir les lignes séparées, supprimez ces transactions et importez à nouveau le fichier :
    importer la même période sans les supprimer ajoute ces opérations une seconde fois.
