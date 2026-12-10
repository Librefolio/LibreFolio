# 📦 Étape 4 : Vérification {: #review }

Chaque ligne à importer dans une seule grille — statut, date, type, titre, courtier, quantité, liquidités et étiquettes, plus le fichier lorsque vous en importez plusieurs.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-bulk-staging" alt="Grille Vérification et import" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🗂️ Associer chaque titre

Le panneau **Résoudre les actifs** au-dessus de la grille liste les titres de vos fichiers. Associez chacun :

- Recherchez **Dans cette importation** et **Dans l’archive** (votre bibliothèque) depuis un seul champ. Les correspondances probables viennent en premier, avec un badge de confiance (**Exact** à **Faible**) ; une correspondance unique est déjà sélectionnée.
- **Créer « … »** ouvre le formulaire de nouvel actif, prérempli avec le nom et les codes du relevé.
- ✏️ **Inspecter / modifier** ouvre l’actif choisi ; **Fusionner** apparaît lorsque deux de vos actifs correspondent.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Panneau de résolution des actifs" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Si le code du relevé diffère de celui de l’actif ou de celui du fournisseur de prix, LibreFolio demande lequel est le principal. Le code du fournisseur, celui qui comporte des prix, est présélectionné ; les autres restent comme alternatives. Une note ambre sur un nouvel actif, comme une échéance possible, n’est qu’un conseil.

## 🚦 Lire les badges de statut

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicate" alt="Badges de détection des doublons" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Badge | Signification | Coché initialement ? |
| :--- | :--- | :--- |
| **✓ Unique** | Rien de similaire n’est enregistré | ✅ |
| **ℹ Doublon possible** | Une transaction enregistrée a le même type, la même date, la même quantité et le même montant, mais une autre description | ✅ — vérifiez-la |
| **⚠ Doublon probable** | Une transaction enregistrée correspond, description comprise | ⬜ |
| **⧉ Doublon dans le lot** | Copie exacte d’une autre ligne de cette importation, ou de l’espace de travail groupé | ⬜ |
| **≈ Doublon possible dans le lot** | La même chose, avec une autre description | ✅ — vérifiez-la |
| **✗ Non résolu** | Son titre n’est pas encore associé | ✅ — associez-le ou décochez-le |
| **⛔ Avant l’ouverture** | Datée avant la date d’ouverture du courtier | Ne peut pas être importée |
| **⏮ Déjà dans LibreFolio** | Lots de rapports : ligne antérieure à l’historique conservé par LibreFolio ; masquée derrière un compteur | Ne peut pas être importée |

Cliquez sur un badge de doublon pour comparer la ligne avec sa jumelle ; une bannière explique pourquoi des lignes sont décochées. Une conversion de devise est une seule ligne, importée en entier.

Des frais ou un impôt que le relevé rattache à une opération, à un dividende ou à un intérêt sont des [frais liés](../../form.md), affichés comme dans le tableau Transactions : **↳** avant leur type, et la pastille **N frais** après le type de la ligne à laquelle ils appartiennent. Pointez le type d’un frais, ou touchez-le, pour voir à quelle ligne il appartient. Chaque frais se place juste sous sa ligne tant que vous ne triez pas une colonne. Les marques montrent ce que l’importation conservera : décochez une ligne et ses frais perdent leur **↳**, car ils arriveront comme des lignes à part entière.

## ⛔ Lignes antérieures à la date d’ouverture du courtier {: #opening-date }

Les lignes datées avant la date d’ouverture du courtier ne peuvent pas être importées (le jour d’ouverture lui-même convient). Si la date est erronée, la bannière propose **Définir l’ouverture à ‹date›** — la date de la ligne la plus ancienne — et **Modifier la date du courtier** ; les lignes sont alors vérifiées à nouveau.

## 📥 Importer les lignes

**Importer N transactions** est activé dès qu’au moins une ligne est cochée et que chaque ligne cochée a son titre. Une dernière vérification des doublons s’exécute d’abord : des doublons modifiés entre fichiers vous renvoient à **Doublons**, et une sélection modifiée vous garde ici avec un message — vérifiez les cases cochées et cliquez à nouveau.

??? info "⚖️ Aligner sur la banque — après Vérification, uniquement pour un lot de rapports tel que Danske Bank"

    Pour un lot de rapports tel que [Danske Bank](../danske-bank/align-with-the-bank.md), LibreFolio compare ce qu’il contiendra avec les soldes et positions de la banque. Des cartes affichent chaque point — **Point de départ**, **Après l’écart**, **Contrôle de fin de période** — au-dessus des corrections proposées, toutes cochées. Décochez celles que vous ne voulez pas et cliquez sur **Continuer** ; si la comparaison a échoué, continuez sans elles.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Aligner sur la banque : les cartes Point de départ, Après l’écart et Contrôle de fin de période au-dessus des corrections proposées étiquetées gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

## 💾 Enregistrer dans l’espace de travail groupé {: #save }

Les lignes arrivent dans l’espace de travail groupé sans être enregistrées. Vérifiez-les ou modifiez-les, puis cliquez sur **Enregistrer tout** : le bouton attend les lignes listées en rouge et demande une confirmation avant d’enregistrer les valeurs listées en ambre que vous n’avez pas vérifiées (**Enregistrer quand même**). Une ligne dont la quantité comporte plus de 10 décimales, dont le montant en liquidités comporte plus de 6 décimales, ou dont le coût de base unitaire comporte plus de 12 décimales est refusée à **Enregistrer tout**, avec le maximum dans le message (*Quantité : au maximum 10 décimales*) : LibreFolio ne l’arrondit jamais.
Les dates de transaction peuvent remonter jusqu’à l’an 1 et aller jusqu’à demain. Une ligne datée d’avant 1900 est marquée en ambre dans la vérification (une note au-dessus du tableau les compte) et l’espace de travail groupé demande une fois de les confirmer, car une telle date est généralement une faute de frappe ; une fois confirmée, elle est enregistrée comme n’importe quelle autre. Une ligne datée d’après demain est refusée à **Enregistrer tout**, avec le dernier jour autorisé dans le message (*Date : au plus tard le 2026-10-18* lorsque aujourd’hui est le 17 octobre 2026).

Une ligne qui apporte des unités — un **Ajustement** qui ajoute des unités, ou le côté récepteur d’un **Transfert d’actif** — conserve le coût inscrit dans le relevé, même 0, en **Manuel**. Si le relevé n’en donne aucun, elle démarre en **Auto** (💡 dans la colonne **Remplacement du coût de base**) : **Enregistrer tout** l’enregistre au [coût moyen](../../form.md#cost-basis) des unités déjà détenues, sauf si vous la passez en **Manuel**. S’il n’y a rien à moyenner, la ligne est refusée : choisissez **Manuel** et saisissez son coût, 0 pour un don.

Les lignes dont le coût manquant est signalé par l’importateur font exception : une position ajoutée par **Aligner sur la banque**, une nouvelle ligne d’une [scission](../danske-bank/index.md#demergers) de Danske Bank, une ligne `ADJUSTMENT` d’un fichier [CSV générique](../generic-csv.md) qui ajoute des unités sans coût. Elles sont listées en rouge, et leur formulaire s’ouvre en **Manuel** avec le coût vide : saisissez-le à la main, même s’il vaut 0 — choisir **Auto** ne les retire pas de la liste.

Une **Récompense** pour laquelle le fichier ne donne aucune valeur (le staking de Bitvavo ou de CoinTracking, une ligne `reward` d’un CSV générique) est listée en rouge de la même façon : elle attend la valeur d’une unité le jour où elle a été reçue. **Remplir depuis l’historique des prix**, dans la bannière bleue au-dessus de la grille, les remplit toutes d’un coup avec la clôture de l’actif ce jour-là, dans la devise du prix, et indique combien elle en a rempli, combien n’avaient pas de prix ce jour-là et combien relèvent d’un actif sans prix enregistrés. Celles-ci restent en rouge à remplir ; une valeur déjà saisie n’est jamais remplacée, et chaque valeur remplie peut encore être modifiée. Voir [Récompense](../../../../financial-theory/instruments/transaction-types/reward.md#the-value-on-receipt).

À l’arrivée des lignes, ainsi qu’après **⚡ Valider maintenant** ou un **Enregistrer tout** refusé, la grille passe à la page de la première ligne dont le [coût **Auto** a été refusé](../../form.md#cost-basis), et la met en évidence : la plus ancienne par la date, car la corriger peut permettre aux lignes ultérieures du même actif chez ce courtier de passer. La vérification automatique qui s’exécute pendant que vous modifiez ne le fait pas.

---

Retour à [Comment importer des transactions](index.md)
