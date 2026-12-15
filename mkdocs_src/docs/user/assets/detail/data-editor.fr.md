# ✏️ Éditeur de données

L’éditeur de données vous permet de corriger et de compléter à la main les données d’un actif : ses cours quotidiens et ses événements, comme les dividendes. Utilisez-le pour corriger un cours erroné fourni par un fournisseur, ajouter l’historique d’un actif qui n’en a pas, combler une lacune ou enregistrer un événement manqué par le fournisseur.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-editor" alt="Éditeur de données de l’actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Modifier les prix et les événements

1. En mode **Prix**, cliquez sur **✏️ Modifier les prix et les événements** en haut à droite du graphique. L’éditeur s’ouvre sous le graphique, avec un onglet **Prix** et un onglet **Événements**.
2. Apportez les modifications nécessaires :
    - **Ajouter une ligne** ajoute une ligne à une date libre : modifiez la date si nécessaire, puis renseignez les valeurs.
    - Cliquez sur une cellule pour la modifier.
    - **Supprimer**, dans le menu **⋮** d’une ligne, marque la ligne pour suppression. **Annuler**, dans le même menu, rétablit une ligne supprimée et annule aussi les modifications d’une ligne modifiée ou nouvelle. Cochez plusieurs lignes pour les supprimer ensemble : la barre en haut du tableau propose **Supprimer** avec le nombre de lignes marquées (une ligne déjà marquée n’est pas comptée à nouveau).
    - **Importer un CSV** charge de nombreuses lignes d’un coup ([ci-dessous](#import-from-csv)).
    - **Exporter** ouvre une fenêtre dans laquelle vous choisissez le format de fichier et télécharge les cours de l’actif (dans l’onglet **Prix**) ou les événements (dans l’onglet **Événements**) sous forme de fichier de sauvegarde.
3. Cliquez sur **Enregistrer (n)**, où *n* compte vos modifications, ou sur **Annuler** pour les abandonner. Les deux ferment l’éditeur et font réapparaître les autres panneaux ; c’est aussi le cas de ✕, sans enregistrer.

Tant que vous n’avez pas enregistré, les cours nouveaux et modifiés apparaissent sur le graphique sous forme de ligne violette. Un cours enregistré en dehors des dates affichées élargit celles-ci pour l’inclure.

---

## 💰 Onglet Prix

- **Clôture** est obligatoire et doit être supérieure à 0 ; **Ouverture**, **Plus haut**, **Plus bas** et **Volume** sont facultatifs, avec une valeur de 0 ou plus, et la gomme dans une cellule efface sa valeur. LibreFolio ne conserve aucun cours négatif : une ligne qui en contient un, ce qui ne peut arriver que par un fichier importé, n’est pas enregistrée et est comptée comme ignorée.
- Les cours sont dans la devise de l’actif, indiquée à côté des onglets (*Prix en USD*).
- **Lignes obsolètes** correspondent à des jours sans cours propre, remplis avec le dernier cours connu. Lorsqu’il y en a, un décompte ⚠️ et un interrupteur apparaissent : activez-le pour les masquer.
- **Le serveur nomme les cours qu’il refuse.** Si le serveur refuse certains de vos cours, par exemple une clôture supérieure au **Plus haut** de la ligne ou inférieure à son **Plus bas**, il enregistre les autres. Un avertissement nomme alors jusqu’à cinq dates refusées, chacune avec sa raison, et compte les autres ; il reste affiché 20 secondes, afin que vous puissiez les noter et les saisir de nouveau. S’il refuse l’enregistrement entier, par exemple parce qu’une date est postérieure à demain, rien n’est enregistré : le message en indique la raison et l’éditeur reste ouvert avec vos modifications.

---

## 📅 Onglet Événements

Chaque ligne possède un **Type** (Dividende, Intérêt, Division, Ajustement de prix ou Échéance), un **Montant** dans la devise de l’actif (par action pour un dividende, le ratio pour une division) et des **Notes** facultatives. Voir [Événements de l’actif](events.md) pour savoir ce que fait chaque type.

- **Les événements issus d’un fournisseur sont en lecture seule** : une modification serait écrasée lors de sa prochaine synchronisation. Vous pouvez en supprimer un, mais le fournisseur le rajoute lors de sa prochaine synchronisation ; pour le supprimer définitivement, modifiez les paramètres du fournisseur de l’actif.
- **Modifier l’un de vos événements modifie cet événement**, y compris son **Type** : aucun second événement n’est ajouté. Une transaction qui y est liée reste liée et est lue selon le nouveau type : un **Ajustement** lié à une division, par exemple, ne compte plus comme une division une fois que l’événement est un Ajustement de prix.
- **Les modifications de vos événements sont enregistrées toutes ensemble, ou pas du tout.** Les suppressions, modifications et nouvelles lignes passent en une seule étape, les suppressions d’abord. Si quoi que ce soit est refusé, aucune modification d’événement n’est stockée, suppressions comprises : *Échec de l’enregistrement : …* vous en indique la raison, dans votre langue, et vos modifications restent dans l’éditeur pour que vous puissiez les corriger. Les modifications de cours issues du même enregistrement sont tout de même enregistrées, car les cours sont enregistrés en premier.

Un enregistrement est refusé, avec un message qui nomme l’événement en cause, lorsque :

- **un événement est dans une autre devise que celle de l’actif** : cela vient d’une ligne CSV, qui conserve la devise dans laquelle elle a été écrite ([ci-dessous](#import-from-csv)) ;
- **le nouveau Type d’un événement est celui qu’un autre de vos événements possède à cette date** : échanger les types de deux événements au cours d’un même enregistrement fonctionne, tout comme supprimer cet autre événement dans le même enregistrement ;
- **vous supprimez un événement auquel une transaction est liée** : le message nomme l’événement et le nombre de transactions qui l’utilisent. Supprimez d’abord le lien dans ces transactions ;
- **vous modifiez le Type d’une division dont les ajustements liés n’ont pas de coût d’achat** : sans la division, ces unités compteraient comme achetées à un prix inconnu. Le message compte ces ajustements, y compris ceux chez un courtier que vous ne pouvez pas voir ; attribuez-leur d’abord un coût d’achat, puis modifiez le Type ;
- **un Montant a trop de chiffres** : un événement conserve au plus 12 chiffres avant la virgule et 15 chiffres significatifs, avec autant de décimales que ceux-ci le permettent ;
- **le ratio d’une division n’est pas supérieur à 0** : écrivez 2 pour une division 2 pour 1, 0,5 pour un regroupement 1 pour 2 ;
- **un Type ne fait pas partie des cinq** : cela vient aussi d’une ligne CSV.

---

## 📥 Importer depuis un CSV {: #import-from-csv }

**Importer un CSV** ouvre une fenêtre dans laquelle vous déposez un fichier ou collez son texte, et chaque ligne est vérifiée avant l’importation. La première ligne doit nommer les colonnes, dans n’importe quel ordre.

=== "Prix"

    ```text
    date;currency;close;open;high;low;volume
    2024-01-15;USD;145.50;144.00;146.20;143.80;1500000
    2024-01-16;USD;146.10;;;;
    ```

    `date`, `currency` et `close` sont obligatoires : indiquez la devise de l’actif.

=== "Événements"

    ```text
    date;currency;type;amount;notes
    2024-03-15;USD;DIVIDEND;1.25;Q1 payout
    2024-06-01;;SPLIT;2;2:1 split
    ```

    `date`, `type` et `amount` sont obligatoires. `type` vaut l’une des valeurs `DIVIDEND`, `INTEREST`, `SPLIT`, `PRICE_ADJUSTMENT` et `MATURITY_SETTLEMENT` : toute autre valeur est refusée lors de l’enregistrement.

    `value` est accepté à la place de `amount`, de sorte qu’un fichier d’événements exporté par LibreFolio (la sauvegarde proposée lorsque vous [changez la devise d’un actif](../create-edit/edit.md)) se réimporte, ses autres colonnes étant ignorées. Attention à deux limites :

    - **Un événement par date et par type** : les lignes qui ont à la fois la même date et le même type sont toutes écartées comme doublons ; un dividende et une division le même jour s’importent ensemble.
    - **Lignes marquées `PROVIDER`** : lorsque l’actif a un fournisseur, elles sont écartées et l’éditeur vous indique combien ; synchronisez l’actif pour les charger. Lorsque l’actif n’a pas de fournisseur, elles sont ajoutées comme vos propres événements.

    Dans ce fichier, une note qui commence par `=`, `+`, `-` ou `@` est précédée d’une apostrophe, afin qu’un tableur l’affiche comme du texte au lieu de l’exécuter comme une formule : l’importation supprime cette apostrophe et la note revient telle qu’elle était.

- Les dates sont au format `YYYY-MM-DD`, et les décimales peuvent utiliser `.` ou `,`.
- Un nombre de plus de 15 chiffres significatifs est arrondi à 15, et le compteur sous le tableau indique combien avant l'importation (*1 valeur arrondie à 15 chiffres significatifs*).
- Les colonnes sont séparées par `;` ou `,` ; avec `,`, écrivez les décimales avec `.`.
- Les autres colonnes sont ignorées, de sorte qu’un fichier de cours exporté par LibreFolio s’importe tel quel.
- La colonne `currency` n’est jamais convertie. Sur une ligne de cours, elle n’est pas vérifiée non plus : le cours est stocké tel quel dans la devise de l’actif. Une ligne d’événement conserve sa devise, et une ligne dans une autre devise que celle de l’actif est refusée lors de l’enregistrement ; une devise vide prend celle de l’actif. Ainsi, avant d’importer une sauvegarde effectuée avant un changement de devise, convertissez ses montants et indiquez la nouvelle devise de l’actif.
- Une ligne de cours met à jour le cours de sa date ; une ligne d’événement met à jour votre événement ayant la même date et le même type. Une ligne qui correspond uniquement à un événement d’un fournisseur est écartée, car un import ne modifie jamais ceux-ci ; les autres sont ajoutées. Rien n’est stocké avant que vous cliquiez sur **Enregistrer**.

---

## 🖱️ Aller directement depuis le graphique

Avec l’éditeur ouvert, double-cliquez sur un point du graphique (ou maintenez-le enfoncé sur un téléphone) pour aller à cette date : dans l’onglet **Événements** lorsque la date a un événement, dans **Prix** sinon.

---

## 🔗 Voir aussi

- 📈 **[Graphique interactif](chart.md)** — Visualisation du graphique avec marqueurs d’événements
- 📅 **[Événements de l’actif](events.md)** — Types d’événements et leurs sources
- 📚 **[Événements de l’actif (théorie financière)](../../../financial-theory/instruments/asset-events/index.md)** — Analyse détaillée de l’impact de chaque type d’événement
- 🔌 **[Fournisseurs](../providers/index.md)** — Récupération automatique des cours
- 🛠️ **[Composants de l’éditeur de points de données](../../../developer/frontend/components/core-ui/data-editor.md)** — Pour les développeurs : comment l’éditeur vérifie, fusionne et enregistre les lignes
