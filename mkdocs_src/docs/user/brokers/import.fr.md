# 📥 Transactions du courtier

L'onglet **Transactions** d'un courtier liste ses transactions, de la plus récente à la plus ancienne, pour la plage de dates choisie dans la barre d'outils. Pour consulter tout l'historique, choisissez **Tout** à cet endroit.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="transactions-tab" alt="Onglet Transactions du courtier">
</div>

Au-dessus de la liste, vous trouverez **Rapports téléversés**, **Voir dans Transactions** et le sélecteur de colonnes. Les propriétaires et les éditeurs disposent également d'**Importer** et d'**Ajouter une transaction** et, une fois que vous avez coché des lignes, de la barre au-dessus du tableau pour les modifier, les cloner ou les supprimer. Un lecteur voit le tableau sans cases à cocher, les rapports téléversés et **Voir dans Transactions**.

---

## ➕ Ajouter une transaction

1. Cliquez sur **Ajouter une transaction**. L'espace de travail des transactions s'ouvre sur un formulaire **Nouvelle transaction**, avec ce courtier déjà sélectionné.
2. Choisissez le **Type** et remplissez les champs obligatoires — voir [Formulaire de transaction](../transactions/form.md).
3. Cliquez sur **Appliquer** pour placer la ligne dans l'espace de travail, puis sur **Tout enregistrer** pour l'enregistrer.

Rien n'est enregistré avant **Tout enregistrer** : d'ici là, vous pouvez ajouter d'autres lignes, les modifier ou annuler (voir [L'espace de travail groupé](../transactions/bulk-workspace.md)).

---

## 🔎 Ouvrir, modifier ou supprimer des transactions

- **Double-cliquez** sur une ligne pour l'ouvrir en lecture seule (sur un téléphone, appuyez longuement dessus et choisissez **Voir**).
- Les propriétaires et les éditeurs peuvent modifier, cloner ou supprimer des lignes ici : utilisez les actions d'une ligne, ou cochez des lignes et utilisez la barre au-dessus du tableau.
- **Voir dans Transactions** ouvre la page [Transactions](../transactions/index.md), filtrée sur ce courtier, sur la période de la barre d'outils et sur les filtres de colonnes que vous avez définis ici.

---

## 🧙 Importer un relevé

**Importer** ouvre l'espace de travail en même temps que l'**Assistant d'importation** (BRIM, le module d'importation des rapports de courtier). L'assistant lit les fichiers exportés par votre courtier, vous permet de vérifier chaque ligne et transmet le résultat à l'espace de travail : rien n'est écrit avant **Tout enregistrer**.

- 📥 **[Importer depuis un courtier](../transactions/import/index.md)** — courtiers et formats pris en charge.
- 🧙 **[Comment importer des transactions](../transactions/import/how-to/index.md)** — l'assistant, étape par étape.

Le même assistant s'ouvre depuis **Importer** sur la page [Transactions](../transactions/index.md).

??? tip "🧩 Votre courtier n'est pas encore pris en charge — ce que vous pouvez faire"

    - **Demander un plugin** : ouvrez une [demande de plugin](https://github.com/Librefolio/LibreFolio/issues/new?template=plugin_request.yml) sur GitHub et envoyez par e-mail un échantillon masqué de l'export du courtier, comme l'explique le formulaire (sans jamais le joindre en public).
    - **Écrire un plugin** : le [Guide des plugins BRIM](../../developer/architecture/patterns/brim_plugin_guide/index.md) explique le contrat du plugin, et [Contribuer](../../community/contribute.md) présente le flux de travail.
    - Si des lignes importées continuent d'apparaître incorrectes, l'étape **Corrections** de l'assistant renvoie vers GitHub afin que vous puissiez signaler un éventuel bogue de l'importateur.

---

## 🗂️ Rapports téléversés

Le bouton **Rapports téléversés** ouvre la liste des fichiers de rapports stockés pour ce courtier :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-modal" alt="La fenêtre Fichiers d'Importation d'un courtier : un rapport téléversé avec la personne qui l'a téléversé, son statut, sa taille et sa date de téléversement, et les boutons Recharger et Téléverser" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Téléverser** des fichiers CSV ou Excel : ils sont affectés à ce courtier et listés à l'étape **Sélectionner des fichiers** de l'assistant. Les fichiers que vous téléversez ensemble forment un seul lot de rapports — c'est ainsi que l'on importe les banques qui répartissent un compte sur plusieurs exports, comme Danske Bank.
- **Prévisualiser** ou **Supprimer** un fichier. La suppression d'un rapport ne supprime jamais les transactions qui en ont été importées.
- Cochez plusieurs fichiers pour les **Télécharger** ou les **Supprimer** ensemble : la barre au-dessus du tableau affiche chaque action avec le
  nombre de fichiers qu'elle concerne. **Supprimer** ne compte que les fichiers que vous pouvez supprimer et n'est pas affiché lorsque vous ne pouvez en supprimer aucun.
- Vérifiez les badges **Statut** et **Lot de rapports** de chaque fichier — voir [Lots de rapports](../files/index.md#report-sets).
- **Gérer tous les fichiers** ouvre la page [Fichiers et téléversements](../files/index.md#broker-reports), filtrée sur ce courtier.

Le téléversement et la suppression de rapports nécessitent les droits Propriétaire ou Éditeur sur le courtier.

??? info "Données d'une version précédente"

    Un rapport qu'une version antérieure de LibreFolio a stocké sans courtier ne figure pas dans cette liste : la personne qui l'a téléversé et les administrateurs le trouvent sur la page [Fichiers et téléversements](../files/index.md#broker-reports).
