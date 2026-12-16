# <img src="https://avanza.se/favicon.ico" alt=""> Avanza

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis Avanza et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Un **Courtage (SEK)** sur une ligne en SEK est une ligne **Frais** [liée à son opération](../form.md#linked-charges). Le montant
  de l'opération ne l'inclut pas : avec les frais, il donne le `Belopp` du fichier.
- Une ligne dans une autre devise garde le montant du fichier, sans ligne Frais.
- **Ränta** est un **Intérêt** ; un intérêt qui vous est facturé (un montant négatif) devient des **Frais**.
- Des frais qu'Avanza restitue (une ligne **Övrigt** «Återbetalning … avgift» au montant positif) sont un **Intérêt**, décrit *Fee refund*, et une note les liste. Toute autre ligne **Övrigt** est laissée de côté, avec un avertissement.
- Une ligne avec un montant et sans devise est laissée de côté, avec un avertissement : la devise n'est jamais devinée.
- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Une ligne dont le montant a le mauvais signe pour son type (une vente ou un dividende qui retire de l'argent, un achat qui en apporte) est laissée de côté, avec un avertissement : le signe n'est jamais inversé. Saisissez-la à la main.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !

??? info "Données d'une version antérieure"

    Un achat ou une vente peut contenir son courtage dans son montant, sans ligne **Frais**. La trésorerie est juste. Pour obtenir les lignes séparées, supprimez ces transactions et importez à nouveau le fichier :
    importer la même période sans les supprimer ajoute ces opérations une seconde fois.

    Un intérêt qui vous est facturé peut avoir été enregistré comme **Intérêt** reçu : supprimez aussi ces transactions avant d'importer
    à nouveau le fichier. Il en va de même pour une vente qui a coûté plus qu'elle n'a rapporté, dont le montant peut être faux.
