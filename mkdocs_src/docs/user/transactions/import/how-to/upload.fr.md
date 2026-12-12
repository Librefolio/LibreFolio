# 📤 Étape 1 : Téléverser

Faites glisser vos relevés dans l’assistant, ou cliquez pour les choisir (CSV, XLSX ou XLS), et attribuez chacun à son courtier — ou tous à la fois avec **Attribuer un courtier aux téléversements**. Un courtier manquant peut être créé depuis la même liste (**Créer nouveau**).

- Chaque relevé que vous téléversez est conservé : pour en réutiliser un, sautez cette étape avec **Suivant : Sélectionner les fichiers**.
- Pour retirer des fichiers de la liste avant de les téléverser, cochez-les : la barre au-dessus du tableau affiche **Retirer** avec le nombre de fichiers qu’elle retire.
- Lorsqu’un compte arrive en plusieurs exports (par ex. [Danske Bank](../danske-bank/index.md)), téléversez-les ensemble : s’il en manque un, l’assistant reste ici et le nomme.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1" alt="Étape 1 de l’assistant : Téléverser" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🧭 Un fichier dans le mauvais courtier {: #wrong-broker }

Lorsque vous cliquez sur **Suivant : Sélectionner les fichiers**, l’assistant vérifie chaque fichier que vous venez de téléverser par rapport au **Plugin d’importation par défaut** de son courtier. Si ce plugin ne peut pas lire un fichier, celui-ci appartient probablement à un autre courtier, et l’assistant vous interroge à son sujet avant de continuer (*Ce fichier peut appartenir à un autre courtier*). De haut en bas, il affiche :

- **Attribué à** — le courtier dans lequel se trouve le fichier, avec son icône, et son plugin par défaut, marqué *ne peut pas le lire* ;
- **Notes du plugin** — pourquoi ce plugin ne peut pas lire le fichier, lorsqu’il l’indique : dans votre langue lorsqu’une traduction existe ;
- **Déplacer vers** — le courtier dont le plugin par défaut *peut le lire*. Lorsque les plugins par défaut de plusieurs courtiers le lisent, l’invite liste ces courtiers à la place : choisissez-en un, le premier est déjà sélectionné.

Choisissez ensuite :

- **Déplacer**, avec l’icône du courtier choisi sous **Déplacer vers** — le fichier est téléversé chez ce courtier, dans la même session, et retiré du mauvais. Si le déplacement échoue, une erreur l’indique et le fichier reste où il était ;
- **Conserver ici** — le fichier reste, et l’assistant le lit avec un autre plugin qui le peut, comme avant : vous le voyez dans la colonne **Plugin** de **Sélectionner les fichiers** ;
- **Supprimer** — le fichier est supprimé.

Une invite par fichier, à tour de rôle (*Fichier 1 sur 3*) ; la fermer conserve le fichier. Si vous supprimez tous les fichiers que vous venez de téléverser, l’assistant reste sur **Téléverser**, prêt pour d’autres. Lorsqu’aucun de vos courtiers n’a de plugin par défaut qui lit le fichier, l’invite nomme les plugins qui le lisent — ou indique qu’aucun ne le peut — et ne propose que de le conserver ou de le supprimer.

Les courtiers sans plugin d’importation par défaut ne sont jamais interrogés, et les relevés que vous réutilisez sans les téléverser à nouveau non plus.

<nav class="lf-step-nav" markdown>
[← Comment importer des transactions](index.md){ .lf-step-nav__prev }
[Étape 2 : Sélectionner les fichiers →](select-files.md){ .lf-step-nav__next }
</nav>
