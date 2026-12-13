# 🏦 4. Importez votre premier relevé (créer un courtier et des actifs à la volée)

Votre tableau de bord est encore vide, que vous y arriviez directement ou après les écrans de bienvenue.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="empty-state" alt="Le Tableau de bord d'un nouveau compte, sans aucune transaction pour l'instant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le moyen le plus rapide de le remplir est d'importer votre historique de transactions. Vous n'avez pas besoin de configurer d'abord des courtiers ou des actifs : l'assistant d'importation les crée au fur et à mesure.

---

## 📋 Étapes

1. **Ouvrez l'assistant d'importation** : sur la page **[Transactions](../transactions/index.md)**, cliquez sur **Importer** (:material-file-upload:). La page de détail d'un courtier propose le même bouton, avec ce courtier déjà sélectionné.

2. **Téléversez votre relevé** : déposez le rapport de votre courtier (`.csv`, `.xlsx` ou `.xls`) dans l'assistant et affectez-le à son courtier ; **Créer un nouveau** si le courtier n'existe pas encore. Chaque rapport que vous téléversez est conservé, dans **[Fichiers et téléversements](../files/index.md#broker-reports)** : la prochaine fois, sautez cette étape et cochez le rapport à l'étape suivante.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1" alt="Étape de téléversement de l'assistant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

3. **Sélectionnez les fichiers et analysez** : cochez les rapports à importer. Chacun reçoit l'analyseur de son courtier ; modifiez-le par fichier si nécessaire, **CSV générique** pour un format inconnu. LibreFolio lit chaque ligne et récapitule ce qu'il a trouvé : transactions, titres, anomalies et doublons probables.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Étape d'analyse de l'assistant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

4. **Vérifiez et importez** : associez chaque titre à votre bibliothèque d'actifs, ou créez-le **à la volée** avec les informations lues dans le relevé. Les doublons probables arrivent décochés ; les lignes antérieures à la date d'ouverture du courtier sont exclues. Plus d'informations dans **[Association des actifs](../transactions/import/index.md#asset-mapping)**.
    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Étape de vérification de l'assistant : résolution des actifs" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

5. **Enregistrez depuis l'éditeur groupé** : **Importer N transactions** déplace les lignes cochées dans l'éditeur groupé, pas encore enregistrées. Jetez-y un dernier coup d'œil, puis cliquez sur **Tout enregistrer**.

??? note "🧩 Étapes supplémentaires — uniquement lorsque vos fichiers en ont besoin"

    L'assistant ajoute une étape uniquement lorsque vos fichiers l'exigent ; un rapport unique et propre les saute
    toutes :

    - **Unifier les actifs** — le même titre apparaît sous des noms ou des codes différents.
    - **Corrections** — certaines lignes n'ont pas pu être entièrement lues.
    - **Doublons** — le même mouvement figure dans deux fichiers que vous importez ensemble.
    - **[Aligner avec la banque](../transactions/import/how-to/align-with-the-bank.md)** — après l'étape **Vérifiez et importez**, pour une banque dont les fichiers indiquent ses soldes, comme Danske Bank ou Crédit Agricole, lorsqu'ils diffèrent de ceux de LibreFolio.

    Voir **[Étapes qui n'apparaissent qu'en cas de besoin](../transactions/import/how-to/extra-steps.md)**.

La première fois que vous ouvrez l'assistant, un guide vous accompagne à travers les étapes dont vos fichiers ont besoin ; il ne clique jamais et n'enregistre jamais à votre place (voir **[Premier import guidé](../transactions/import/how-to/index.md#guided-first-import)**).

Pour le déroulé complet, voir **[Comment importer des transactions](../transactions/import/how-to/index.md)** ; pour les courtiers et formats de fichiers pris en charge, voir **[Importer depuis un courtier](../transactions/import/index.md)**.

---

## 📈 Retour au tableau de bord {: #5-back-to-the-dashboard }

Revenez au **Tableau de bord** : la valeur de votre portefeuille, votre allocation (par type, secteur et zone géographique) et l'historique de votre performance sont désormais renseignés.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="Le Tableau de bord avec un portefeuille : les cartes de période en haut, les Soldes de trésorerie, le graphique Croissance du portefeuille et l'anneau Allocation des actifs" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Voir aussi

- 🧙 **[Comment importer des transactions](../transactions/import/how-to/index.md)** — Chaque étape de l'assistant

<nav class="lf-step-nav" markdown>
[← 3. Configuration d'accueil et visite rapide](welcome.md){ .lf-step-nav__prev }
[Et ensuite ? →](index.md#6-whats-next){ .lf-step-nav__next }
</nav>
