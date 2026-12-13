# 🧩 Étapes qui n’apparaissent qu’en cas de besoin {: #only-when-needed }

Selon ce que **Analyser** trouve, jusqu’à trois étapes peuvent précéder **Vérification**, dans cet ordre. Ouvrez celle que l’assistant vous montre :

??? abstract "🧬 Unifier les actifs — lorsque le même titre apparaît sous plus d’un nom ou code"

    Vos fichiers décrivent le même titre plus d’une fois — sous deux noms ou codes, ou dans deux fichiers. Unifiez-le ici, sinon il devient deux actifs dont les transactions sont réparties entre eux.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-assets-step" alt="Assistant d’importation — étape Unifier les actifs avec un groupe proposé">
    </div>

    Chaque carte correspond à un titre : une bordure **verte unie** signifie que le titre est unifié, une bordure **ambre en pointillés** qu’il faut confirmer, une bordure **grise** qu’il n’y a rien à décider.

    - **Confirmer** ou **Séparer** une proposition ; fusionnez ou séparez des cartes avec **⋮** (**Fusionner avec…**, **Retirer du groupe**) ou par glisser-déposer.
    - **Cliquez sur un badge de code** pour en faire le code principal (⭐) — choisissez celui sur lequel les prix sont cotés ; les autres restent comme alternatives.
    - **Renommer** avec le crayon ; un titre déjà présent dans votre bibliothèque (**dans l’archive**) conserve son nom.
    - **Continuer** attend qu’aucune proposition ne soit ouverte : **Tout confirmer (N)** les règle d’un coup, et **Rétablir le regroupement automatique** recommence.

??? warning "🔧 Corrections — lorsque l’importateur a consigné des lignes qu’il n’a pas pu comprendre entièrement"

    L’importateur a consigné des lignes qu’il n’a pas pu comprendre entièrement — aujourd’hui, des lignes issues de relevés de [Crédit Agricole](../credit_agricole/index.md) et de [Danske Bank](../danske-bank/index.md).

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-fix-step" alt="Assistant d’importation — étape Corrections avec des lignes signalées">
    </div>

    Les lignes sont regroupées par question. Donnez une réponse à chacune :

    - **Corriger** : choisissez le type et, le cas échéant, le titre et la quantité, puis **Appliquer la correction**. Des frais ou un impôt peuvent relever de **Aucun instrument (frais du courtier)**.
    - **Séparer** : séparez le prix des commissions, impôts ou intérêts courus indiqués sur votre avis d’opéré. Chaque charge devient des **Frais** ou un **Impôt** (les intérêts courus sont des **Frais**) [lié à l’opération](../../form.md#linked-charges) : dans l’éditeur groupé, il attend sous l’opération, dans un groupe fermé que la pastille **N frais** ouvre ([Frais liés dans l’espace de travail](../../bulk-workspace.md#bulk-linked-charges)), et il reste lié une fois enregistré. Si vous décochez l’opération dans **Vérification**, ou si elle y est décochée comme doublon, ses frais arrivent comme des lignes à part entière. Une importation ne lie jamais des lignes que vous avez enregistrées avant.
    - **Conserver la ligne telle que consignée** : acceptez ce que l’importateur a lu.

    **Ligne N du fichier** affiche la ligne d’origine, et **Rétablir** annule une réponse. **Continuer** attend toutes les réponses ; **Conserver les N lignes restantes telles que lues** répond à toutes celles qui sont ouvertes.

??? note "🧹 Doublons — lorsque le même mouvement figure dans deux des fichiers importés ensemble"

    Le même mouvement figure dans deux des fichiers que vous importez ensemble, comme un relevé annuel et un relevé trimestriel. Les correspondances avec des transactions déjà enregistrées n’ouvrent pas cette étape : **Vérification** les signale.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicates-step" alt="Assistant d’importation — étape Doublons avec une paire inter-fichiers">
    </div>

    - **Priorité des fichiers** : faites glisser les fichiers dans l’ordre auquel vous faites confiance et cliquez sur **Recalculer par priorité**. Chaque groupe conserve la copie du fichier le plus prioritaire — jamais une copie déjà enregistrée ou en attente dans l’espace de travail groupé.
    - **Conserver** : cochez les copies à importer, ligne par ligne ; **Réinitialiser les valeurs par défaut** rétablit le choix automatique.
    - **Comparer** affiche les copies côte à côte, les différences étant mises en évidence.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-nway-compare" alt="Modale de comparaison à N voies avec les différences par champ mises en évidence">
    </div>

    Les groupes sont listés sous **Chevauchement total** (copies identiques) et **Chevauchement partiel** (quelque chose diffère).

<nav class="lf-step-nav" markdown>
[← Étape 3 : Analyser](parse.md){ .lf-step-nav__prev }
[Étape 4 : Vérification →](review.md){ .lf-step-nav__next }
</nav>
