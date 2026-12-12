# 🧠 Étape 3 : Analyser

LibreFolio lit chaque fichier, le vérifie et le résume dans un tableau :

| Colonne | Ce qu’elle compte |
| :--- | :--- |
| 📊 | Transactions lues |
| 🏦 | Titres trouvés |
| ✗ | Titres pas encore associés à vos actifs — vous les associez dans **Vérification** |
| 🔴 | Problèmes de validation : lignes qui n’ont pas pu devenir des transactions |
| 🔧 | Champs à remplir avant l’enregistrement (en rouge lorsqu’un champ bloque l’enregistrement) |
| ⚠️ ℹ️ | Deux nombres : les avertissements (en ambre) nécessitent un coup d’œil, comme des lignes ignorées ; les notes (en bleu) expliquent un choix effectué par l’importateur, sans rien à corriger |

Les tuiles sous le tableau comptabilisent ce qui sera réellement importé ; **Tout afficher**, ou **Voir le détail** dans le menu **⋮** d’une ligne, ouvre les détails, avec les avertissements et les notes listés séparément.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Étape 3 de l’assistant : Analyse" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Avertissements et notes** : **Continuer** liste d’abord les avertissements, puis les notes ; lisez-les, puis cliquez sur **Continuer quand même**. Un avertissement concernant des lignes que l’importateur a omises, parce qu’il ne les connaît pas ou ne peut pas les lire, comporte un lien pour ouvrir un ticket sur GitHub.
- **Un fichier a échoué** : une bannière en indique la raison. Corrigez son plugin dans **Sélectionner les fichiers**, puis analysez à nouveau. **Tout réanalyser** n’apparaît dans l’analyse qu’une fois qu’au moins un fichier a été lu ; si aucun ne l’a été, revenez à **Sélectionner les fichiers** et cliquez sur **Analyser (N)**.

<nav class="lf-step-nav" markdown>
[← Étape 2 : Sélectionner les fichiers](select-files.md){ .lf-step-nav__prev }
[Étapes qui n’apparaissent qu’en cas de besoin →](extra-steps.md){ .lf-step-nav__next }
</nav>
