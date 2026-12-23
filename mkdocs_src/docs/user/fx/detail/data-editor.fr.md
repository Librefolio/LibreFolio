# ✏️ Éditeur de données et import CSV

L’éditeur de données vous permet d’ajouter, de modifier et de supprimer un par un les taux enregistrés d’une paire, ou d’en charger plusieurs d’un coup depuis un fichier CSV, et de les exporter. Rien n’est enregistré tant que vous n’avez pas cliqué sur **Enregistrer**.

---

## 📝 Ouvrir l’éditeur

Cliquez sur ✏️ (**Modifier les taux**) sur le graphique. L’éditeur s’ouvre sous le graphique, et les autres panneaux se replient pendant que vous modifiez.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-editor" alt="Éditeur de données FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il liste les taux de la période sélectionnée avec leur **Date**, leur **Taux** et leur **Statut** (**Original**, **Modifié**, **Supprimé** ou **Nouveau**).

- Une date marquée ⚠️ et accompagnée d’un nombre de jours n’a pas de taux propre (un week-end ou un jour férié) et reprend le taux précédent. L’interrupteur ⚠️ situé en haut masque ces jours.
- Double-cliquez sur un point du graphique (appui long sur mobile) pour accéder à sa date dans l’éditeur.

---

## ✍️ Modifier les taux

### ➕ Ajouter un taux

Cliquez sur **Ajouter une ligne** : une ligne apparaît le jour suivant la dernière ligne, jamais au-delà d’aujourd’hui. Modifiez sa date avec le sélecteur de date si nécessaire, puis saisissez le taux.

### ✏️ Modifier un taux

Cliquez sur un taux et saisissez la nouvelle valeur.

### 🗑️ Supprimer des taux

Cliquez sur 🗑️ dans une ligne, ou sélectionnez des lignes et cliquez sur la corbeille en haut. **Rétablir** ramène une ligne jusqu’à l’enregistrement.

### 💾 Enregistrer vos modifications

Vos modifications apparaissent sur le graphique sous forme d’une ligne **Aperçu** violette. **Enregistrer (N)** les enregistre toutes ; **Annuler** les abandonne. Un taux doit être supérieur à zéro : un taux nul, négatif ou vide est ignoré. Un taux que la base de données ne peut pas conserver — plus de 14 chiffres avant le séparateur décimal, ou inférieur à 0,0000000001 — est refusé lors de l’enregistrement et n’est pas stocké. La limite s’applique au taux tel qu’il est stocké : LibreFolio conserve chaque paire dans l’ordre alphabétique ; ainsi, sur la page USD/EUR, elle s’applique à 1 ÷ le taux que vous saisissez.

Si le serveur refuse certains de vos taux, par exemple un taux trop grand ou trop petit pour être stocké, il enregistre les autres. Un avertissement nomme ensuite jusqu’à cinq dates refusées, chacune avec sa raison, et indique combien d’autres dates ont été refusées ; il reste affiché pendant 20 secondes, afin que vous puissiez les noter et les saisir à nouveau. S’il refuse l’enregistrement entier, par exemple parce qu’une date est postérieure à demain, parce qu’aucun des taux ne peut être stocké, ou parce qu’il contient plus de 10 000 taux nouveaux et modifiés, rien n’est enregistré : le message en explique la raison, et l’éditeur reste ouvert avec vos modifications. Découpez un CSV plus volumineux en plusieurs fichiers, chacun importé et enregistré séparément.

!!! warning "Les données synchronisées écrasent les modifications manuelles"

    Une synchronisation ultérieure des mêmes dates remplace vos valeurs par celles du fournisseur. Pour un contrôle manuel complet, utilisez une paire sans fournisseur — voir [Configuration du fournisseur](provider.md).

---

## 📤 Exporter les taux {: #export-rates }

1. Dans l’éditeur, cliquez sur **Exporter**.
2. Dans **Exporter les taux**, choisissez **CSV** ou **JSON**, puis cliquez sur **Exporter**.

Le fichier contient tous les taux enregistrés de la paire, quelle que soit la période, avec leur date, leurs devises, le taux, la source et l’heure de téléchargement. Les devises sont dans l’ordre alphabétique, comme LibreFolio enregistre la paire.

---

## 📥 Import CSV

### 🔓 Ouvrir la fenêtre d’import

1. Dans l’éditeur, cliquez sur **Importer CSV**.
2. Dans **Importer des données CSV**, déposez un fichier `.csv` ou `.txt`, ou collez le texte dans la zone.
3. Vérifiez le sens en haut, puis cliquez sur **Importer (N)**.

Les lignes rejoignent l’éditeur : vérifiez-les, puis cliquez sur **Enregistrer**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-csv-import" alt="Fenêtre modale d’import CSV" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📄 Format du fichier

Deux colonnes, avec une ligne d’en-tête qui définit le sens :

```csv
date;EUR>USD
2024-01-02;1.1045
2024-01-03;1.0982
2024-01-04;1.0911
```

| Règle | Détails |
|------|---------|
| **Séparateur** | Point-virgule (`;`) |
| **En-tête** | `date` et le sens, par ex. `EUR>USD` |
| **Dates** | `YYYY-MM-DD` |
| **Taux** | Nombres positifs ; `.` ou `,` comme séparateur décimal, `_` facultatif pour les milliers (`1_000.50`) |

Le fichier CSV écrit par [Exporter](#export-rates) s’importe tel quel : ses colonnes `base` et `quote` donnent le
sens, ⇄ est donc désactivé, et les autres colonnes sont ignorées.

### ↔️ Sens

- `EUR>USD` signifie **1 EUR = X USD** ; `EUR<USD` correspond au sens inverse, **1 USD = X EUR**.
- L’en-tête doit nommer les deux devises de cette paire, dans un ordre ou dans l’autre.
- La barre en haut indique comment les taux sont interprétés (*Taux interprétés comme suit : 1 EUR = X USD*) ; ⇄ inverse le sens et réécrit l’en-tête.
- Un fichier dans le sens opposé à celui de la page garde ses taux tels qu’ils sont écrits : la colonne **Sens** affiche `USD → EUR` à côté de chacun. L’**Aperçu** du graphique les laisse de côté ; à l’enregistrement, LibreFolio stocke chaque taux dans l’ordre de sa paire et le graphique l’affiche.

??? example "📋 Exemples — les mêmes taux écrits dans les deux sens"

    ```csv
    date;EUR>USD
    2024-01-02;1.1045
    2024-01-03;1.0982
    ```

    ```csv
    date;USD>EUR
    2024-01-02;0.9053
    2024-01-03;0.9106
    ```

    Sur la page EUR/USD, les deux fichiers stockent les mêmes taux : `0.9053` (USD → EUR) est enregistré comme $1/0.9053 \approx 1.1046$ (EUR → USD).

### ⚠️ Erreurs courantes

La fenêtre d’import signale chaque ligne erronée ; seules les lignes valides sont importées.

| Message | Cause | Correction |
|---------|-------|-----|
| **Les devises de l’en-tête ne correspondent pas** | Autres devises dans l’en-tête, par ex. `GBP>JPY` sur la page EUR/USD, ou dans un fichier exporté | Utilisez les devises de cette paire |
| **En-tête attendu** ou **Colonnes obligatoires manquantes** | Pas de ligne d’en-tête, ou une colonne manque | Commencez par une ligne telle que `date;EUR>USD` |
| **Format de date non valide** | La date n’est pas au format `YYYY-MM-DD` | Corrigez la date |
| **Nombre non valide** | Le taux n’est pas un nombre | Corrigez la valeur |
| **Date en double** | La même date apparaît deux fois | Conservez une ligne par date |

??? info "🔀 Comment les lignes importées fusionnent — lorsque l’éditeur contient déjà certaines dates"

    - Une date déjà présente dans l’éditeur adopte le taux importé (**Modifié**) ; une nouvelle date est ajoutée
      (**Nouveau**). Les dates absentes du fichier restent telles quelles.
    - Les dates hors de la période sélectionnée sont également enregistrées, en remplaçant tout taux stocké ces jours-là ;
      après l’enregistrement, la période s’élargit pour les afficher.
