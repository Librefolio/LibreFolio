# LibreFolio — les données de $username

Téléchargées le $date (UTC). Ce sont vos données, dans des fichiers que vous pouvez ouvrir partout et réimporter dans
LibreFolio un par un, sur cette instance ou sur une autre.

## Ce qu'il y a ici

| Dossier ou fichier | Ce qu'il contient |
|---|---|
| `account/` | Votre profil, vos réglages, ceux des plugins et les données d'actifs que vous avez corrigées à la main. À lire, pas à réimporter. |
| `brokers/<courtier>/transactions.csv` | Toutes les transactions d'un courtier que vous pouvez voir. |
| `brokers/<courtier>/reports.zip` | Les rapports téléversés pour ce courtier, tels quels. Seulement pour les courtiers dont vous êtes propriétaire. |
| `assets/<actif>/prices.csv`, `events.csv` | Les prix et les événements (dividendes, fractionnements) de chaque actif de vos transactions. |
| `fx/<paire>/rates.csv` | Les taux de change entre les devises de vos données. |
| `files/` | Les fichiers que vous avez téléversés. |
| `MISSING.txt` | Seulement si un fichier a été supprimé pendant le téléchargement : les noms de ceux qui manquent. |

S'il manque un fichier dans un dossier, c'est qu'il n'y avait rien à écrire.

## Comment les réimporter

Commencez par les transactions : elles ont besoin de leur courtier, et l'importation vous aide à créer les actifs.

**Transactions.** Créez le courtier, puis ouvrez **Transactions**, **Importer**, choisissez son `transactions.csv` et le
plugin **CSV générique**. Les frais et les taxes reviennent liés à leur opération, et les conversions de devises en paires.
Guide : https://librefolio.github.io/LibreFolio/fr/user/transactions/import/generic-csv/

> Importez soit `transactions.csv`, soit les rapports du même courtier, pas les deux : ils contiennent les mêmes opérations.

**Deux actifs avec le même code.** Si deux actifs d'un fichier ont le même ISIN ou le même symbole, le premier le garde.
Le second est écrit avec son code suivant (`asset_symbol`) ou avec son seul nom (`asset_name`) : vérifiez quel actif
l'importation lui propose.

**Transferts entre deux courtiers.** Un fichier correspond à un seul courtier, donc chaque transfert est coupé en deux : les
parts sortent d'un fichier et entrent dans un autre comme `ADJUSTMENT`, les espèces comme `WITHDRAWAL` et `DEPOSIT`.
Importez les deux courtiers, puis liez les deux moitiés avec les suggestions de l'espace de travail groupé.
Guide : https://librefolio.github.io/LibreFolio/fr/user/transactions/bulk-workspace/

**Rapports.** Extrayez `reports.zip` et importez un rapport comme la première fois, avec le plugin de son courtier.
Guide : https://librefolio.github.io/LibreFolio/fr/user/transactions/import/

**Prix et événements.** Ouvrez l'actif, **Modifier prix et événements**, choisissez l'onglet, puis **Importer
CSV**. Si l'actif a un fournisseur, les événements venus de lui sont laissés de côté : une synchronisation les ramène.
Guide : https://librefolio.github.io/LibreFolio/fr/user/assets/detail/data-editor/

**Taux de change.** Ouvrez la paire, puis son éditeur de données et **Importer CSV**.
Guide : https://librefolio.github.io/LibreFolio/fr/user/fx/detail/data-editor/

**Fichiers.** Téléversez-les à nouveau depuis la page **Fichiers**.
Guide : https://librefolio.github.io/LibreFolio/fr/user/files/

Une apostrophe devant un texte qui commence par `=`, `+`, `-` ou `@` empêche un tableur de l'exécuter comme une formule.
L'importation l'enlève.

## Ce qui n'est pas ici

- Les données des autres personnes : leurs courtiers, leurs fichiers, leurs réglages.
- Les rapports des courtiers que vous pouvez voir mais dont vous n'êtes pas propriétaire.
- Votre mot de passe et les clés que vous avez données aux plugins : `plugin_settings.json` dit seulement si chacune est définie.
- Le lien entre un dividende et l'événement de son actif.
- Ce qui n'existe que dans votre navigateur, comme les brouillons de l'AI Export et les réglages des graphiques.
