# 🔁 Relier les événements {: #relink-events }

Un dividende, un paiement d'intérêts ou un ajustement peut être lié à l'**événement** de l'actif (le dividende annoncé par le fournisseur, une division…). Le lien est perdu lorsque la [modification de la devise d’un actif](../assets/create-edit/edit.md#changing-the-currency) supprime les événements vers lesquels il pointait, et un dividende que vous avez enregistré avant le téléchargement de son événement n'en a jamais eu. **Relier les événements**, dans la barre d'outils au-dessus du tableau, trouve ces transactions et propose l'événement à lier.

La fenêtre liste vos **dividendes, intérêts et ajustements** qui ont un actif et aucun événement, sur les courtiers où vous êtes au moins Éditeur, les plus récents en premier. Chaque ligne indique l'actif, la date, le type et ce qui a été trouvé :

| Ce que vous voyez | Signification | Ce que vous pouvez faire |
|--------------|---------|-----------------|
| **Un événement ce jour-là** | Exactement un événement du même actif, le même jour, du type correspondant | **Lier** la ligne |
| **Aucun événement ce jour-là** | L'actif n'a aucun événement de ce type ce jour-là | Rien ici : ajoutez l'événement, ou liez-en un autre dans la transaction |
| **N événements ce jour-là** | Plus d'un candidat | Rien ici : LibreFolio ne devine jamais. Choisissez le bon dans la transaction |

**Lier toutes les lignes avec un seul événement** lie d'un coup toutes les lignes du premier type, en un seul enregistrement : si l'une est refusée, aucune n'est liée. Rien n'est lié tant que vous ne cliquez pas.

!!! info "L'événement doit être à la même date"

    Un candidat n'est proposé que s'il est **daté du même jour** que la transaction. Il doit aussi concerner le même actif et être du type correspondant : un dividende avec un dividende, un paiement d'intérêts avec un événement d'intérêts, un ajustement avec un ajustement de prix ou une division.

    Par exemple, vous avez enregistré un dividende le **12 mars**. Un événement du même actif daté du **12 mars** est proposé. Un événement daté du **10 mars** ne l'est **pas**, même s'il est le seul à proximité : la ligne affiche *Aucun événement ce jour-là*.

    C'est ce qui se produit lorsque votre courtier a crédité le dividende quelques jours après l'événement. Ouvrez la transaction et choisissez vous-même l'événement dans **Événement lié** ([Formulaire de transaction](form.md)).
