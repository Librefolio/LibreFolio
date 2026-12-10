# 🧙 Comment importer des transactions

L’**assistant d’importation** transforme les relevés que vous téléchargez depuis votre courtier en transactions. Vous vérifiez ce qu’il a lu et levez ses doutes ; rien n’est enregistré tant que vous n’avez pas appuyé sur **Enregistrer tout**.

---

## 🚀 Guide étape par étape

1. Exportez un relevé de transactions depuis votre courtier : sa page dans **[Courtiers pris en charge](../index.md)** indique quel fichier utiliser.
2. Sur la page **[Transactions](../../index.md)**, cliquez sur **Importer** (:material-file-upload:).
3. Déposez le relevé dans l’assistant, attribuez-le à son courtier et suivez les étapes ci-dessous.
4. Cliquez sur **Importer N transactions** : les lignes s’ouvrent dans l’espace de travail groupé, pas encore enregistrées.
5. Jetez-y un dernier coup d’œil et cliquez sur **Enregistrer tout**.

<div class="lf-screenshot-carousel" data-carousel="carousel-import-wizard" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="import-modal" data-title="📥 Modale d’importation rapide" alt="Modale d’importation rapide">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step1" data-title="🧙 Étape 1 : Téléverser le fichier de relevé" alt="Étape 1 de l’assistant">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step2" data-title="⚙️ Étape 2 : Sélectionner les fichiers &amp; l’analyseur" alt="Étape 2 de l’assistant">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step3" data-title="🧠 Étape 3 : Analyse &amp; lecture" alt="Étape 3 de l’assistant">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step4-resolution" data-title="🗂️ Résolution des actifs" alt="Résolution des actifs">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-duplicate" data-title="⚠️ Détection des doublons" alt="Détection des doublons">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-bulk-staging" data-title="📦 Étape 4 : Vérification &amp; import" alt="Vérification et import">
</div>

---

## 🧙 Les étapes de l’assistant d’importation

Quatre étapes sont toujours présentes ; les autres n’apparaissent que lorsque vos fichiers en ont besoin, et la barre de progression n’affiche que les étapes de l’importation en cours.

| Étape | Quand elle s’affiche |
| :--- | :--- |
| 1 · **[Téléverser](upload.md){: #wrong-broker }** | Toujours |
| 2 · **[Sélectionner les fichiers](select-files.md)** | Toujours |
| 3 · **[Analyser](parse.md)** | Toujours |
| 🧬 **[Unifier les actifs](extra-steps.md){: #only-when-needed }** | Le même titre apparaît sous plus d’un nom ou code |
| 🔧 **[Corrections](extra-steps.md)** | L’importateur a consigné des lignes qu’il n’a pas pu comprendre entièrement |
| 🧹 **[Doublons](extra-steps.md)** | Le même mouvement figure dans deux des fichiers importés ensemble |
| 4 · **[Vérification](review.md){: #review }** | Toujours |
| ⚖️ **[Aligner sur la banque](review.md)** | Lots de rapports uniquement, lorsque les chiffres de la banque diffèrent de ceux de LibreFolio |

---

## 🧭 Première importation guidée {: #guided-first-import }

La première fois que vous ouvrez l’assistant, une bulle de guide vous accompagne :

- son indicateur **Étape N sur M** ne compte que les étapes que vous voyez ; les astuces des étapes facultatives attendent une importation qui en a besoin ;
- il ne fait que pointer : il ne clique jamais, ne téléverse ni ne modifie à votre place ;
- il se termine en mettant en évidence **Enregistrer tout**, sans l’appuyer ;
- **X** ignore uniquement l’astuce en cours.

Pour le revoir, choisissez **Relancer au prochain déclenchement** pour le **Guide d’importation** dans **[Paramètres → Préférences → Prise en main et guides](../../../settings/preferences.md#onboarding-and-guides)** : il démarre à votre prochaine importation.

---

## 🔗 Voir aussi

- 🏦 **[Courtiers pris en charge](../index.md)** — quel fichier exporter
- 🛠️ **[Fonctionnement interne de l’assistant d’importation](../../../../developer/frontend/components/features/import-wizard.md)** — pour les développeurs
