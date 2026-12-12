# 🗂️ Étape 2 : Sélectionner les fichiers

Le panneau de chaque courtier liste ses relevés stockés, les fichiers que vous venez de téléverser étant déjà cochés. Cochez les fichiers à lire et cliquez sur **Analyser (N)**.

L’importateur de chaque fichier est détecté automatiquement : modifiez-le dans la colonne **Plugin** s’il est erroné, et pour un CSV que vous avez créé vous-même, choisissez **[CSV générique](../generic-csv.md)**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2" alt="Étape 2 de l’assistant : Configuration de l’analyseur" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Chaque **lot de rapports** forme une seule carte, cochée en bloc. **Lire comme**, dans son en-tête, modifie la façon dont le lot est lu, et le menu **⋮** de chaque fichier peut le retirer du lot (**Lire seul avec ‹plugin›**, **Retirer du lot**) — [détails](../danske-bank/index.md#how-the-set-is-read).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Carte de lot de rapports dans Sélectionner les fichiers, avec la liste Lire comme ouverte : Danske Bank (détecté) et Lire les fichiers un par un" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="Menu ⋮ d’un fichier de liquidités dans un lot de rapports : Aperçu, Retirer du lot et Supprimer" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Analyser est désactivé ?** Un fichier coché n’a pas de plugin, ou un lot coché est incomplet ou seulement partiellement coché (un tiret dans sa case à cocher) : choisissez le plugin, utilisez **Téléverser le fichier manquant**, ou cochez ou décochez le lot.

<nav class="lf-step-nav" markdown>
[← Étape 1 : Téléverser](upload.md){ .lf-step-nav__prev }
[Étape 3 : Analyser →](parse.md){ .lf-step-nav__next }
</nav>
