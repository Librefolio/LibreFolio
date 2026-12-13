# 🧙 Comment importer des transactions

L’**assistant d’importation** transforme les relevés que vous téléchargez depuis votre courtier en transactions. Vous vérifiez ce qu’il a lu et levez ses doutes ; rien n’est enregistré tant que vous n’avez pas appuyé sur **Enregistrer tout**.

---

## 🚀 Guide étape par étape

1. Exportez un relevé de transactions depuis votre courtier : sa page dans **[Courtiers pris en charge](../index.md)** indique quel fichier utiliser.
2. Sur la page **[Transactions](../../index.md)**, cliquez sur **Importer** (:material-file-upload:).
3. Déposez le relevé dans l’assistant, attribuez-le à son courtier et suivez les étapes ci-dessous.
4. Cliquez sur **Importer N transactions** : les lignes s’ouvrent dans l’espace de travail groupé, pas encore enregistrées.
5. Jetez-y un dernier coup d’œil et cliquez sur **Enregistrer tout**.

---

## 🧙 Les étapes de l’assistant d’importation

Quatre étapes sont toujours présentes ; les autres n’apparaissent que lorsque vos fichiers en ont besoin, et la barre de progression n’affiche que les étapes de l’importation en cours. Chaque page d’étape se termine par une barre vers l’étape précédente et l’étape suivante.

### 📤 1 · Téléverser {: #wrong-broker }

Déposez vos relevés et attribuez chacun à son courtier ; un relevé téléversé auparavant peut être réutilisé sans cette étape.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1"
         alt="Importer des transactions à l’étape Téléverser, la première de Téléverser, Sélectionner les fichiers, Analyser et Vérification : la zone de dépôt des relevés du courtier et Suivant : Sélectionner les fichiers">
</div>

→ **[Étape 1 : Téléverser](upload.md)**

### 🗂️ 2 · Sélectionner les fichiers

Cochez les relevés à importer, groupés par courtier, et vérifiez le plugin qui lit chacun d’eux.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2"
         alt="L’étape Sélectionner les fichiers : un panneau par courtier, chacun avec son relevé téléversé, les colonnes Plugin, Date et Statut, et le bouton Analyser">
</div>

→ **[Étape 2 : Sélectionner les fichiers](select-files.md)**

### 🧠 3 · Analyser

LibreFolio lit chaque ligne et résume ce qu’il a trouvé : transactions, actifs, problèmes et doublons probables.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3"
         alt="L’étape Analyser après un fichier : la barre de progression, la ligne du fichier avec ses compteurs et le résumé des transactions, actifs à résoudre, problèmes, champs à remplir et doublons probables">
</div>

→ **[Étape 3 : Analyser](parse.md)**

### 🧩 Étapes seulement si nécessaire {: #only-when-needed }

**Unifier les actifs** lorsque le même titre apparaît sous plus d’un nom ou code, **Corrections** lorsque l’importateur a consigné des lignes qu’il n’a pas pu comprendre entièrement, **Doublons** lorsque le même mouvement figure dans deux des fichiers importés ensemble.

<div class="lf-screenshot-carousel" data-carousel="import-extra-steps" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="import-wizard-assets-step" data-title="Unifier les actifs"
         alt="Assistant d’importation — étape Unifier les actifs avec un groupe proposé">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-fix-step" data-title="Corrections"
         alt="Assistant d’importation — étape Corrections avec des lignes signalées">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-duplicates-step" data-title="Doublons"
         alt="Assistant d’importation — étape Doublons avec une paire entre fichiers">
</div>

→ **[Étapes qui n’apparaissent que si nécessaire](extra-steps.md)**

### 📦 4 · Vérification {: #review }

Associez chaque titre à votre bibliothèque d’actifs, cochez les lignes à importer, puis **Importer N transactions**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution"
         alt="L’étape Vérification avec Résoudre les actifs ouvert, 1 actif non résolu : une carte par titre lu dans le relevé, AAPL, TSLA et NVDA associés à un actif de la bibliothèque, UNETF avec un champ de recherche vide">
</div>

→ **[Étape 4 : Vérification](review.md)**

### ⚖️ Aligner sur la banque, si nécessaire

Pour une banque dont les fichiers indiquent les soldes, LibreFolio les compare à ce qu’il détiendra et propose les corrections.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step"
         alt="Aligner sur la banque pour un lot Danske Bank : les cartes Point de départ, Après l’écart et Contrôle de fin de période au-dessus de deux corrections gap_fix, un Dépôt et un Retrait">
</div>

→ **[Aligner sur la banque](align-with-the-bank.md)**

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
